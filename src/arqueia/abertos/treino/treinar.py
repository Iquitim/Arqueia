"""Fine-tuning com LoRA ou QLoRA. Roda no Python do complemento, longe do resto da Arqueia, e conversa por linhas de JSON.

Uso: python treinar.py pedido.json
Os pesos vêm só da pasta local. Nada é baixado, e nenhum código que venha com um modelo é executado.
"""

import json
import math
import os
import random
import sys
import time
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", USE_HUB_KERNELS="0", TOKENIZERS_PARALLELISM="false")

import torch  # noqa: E402
from peft import (  # noqa: E402
    LoraConfig,
    get_peft_model,
    get_peft_model_state_dict,
    prepare_model_for_kbit_training,
    set_peft_model_state_dict,
)
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig  # noqa: E402

ALVOS = ["q_proj", "k_proj", "v_proj", "o_proj"]
AQUECE = 0.1
TETO = 1024  # tokens que passam pela placa de uma vez


def _f(nome: str, diz_: str, /, **campos: str) -> dict:
    return {"type": "function", "function": {"name": nome, "description": diz_, "parameters": {"type": "object", "properties": {k: {"type": t} for k, t in campos.items()}, "required": list(campos)}}}


# Um ajuste curto costuma apagar o uso de ferramentas. Para isso não acontecer, o próprio modelo responde antes a estes
# pedidos, e as respostas dele entram no estudo. São outras ferramentas, e não as da prova que a Arqueia faz no fim.
CAIXA = [_f("buscar_cliente", "Procura um cliente pelo nome", nome="string"), _f("somar_vendas", "Soma as vendas de um mês", mes="string"), _f("criar_evento", "Cria um evento na agenda", titulo="string", dia="string"), _f("ler_estoque", "Diz quantas unidades há de um produto", produto="string"), _f("abrir_relatorio", "Mostra o relatório da semana"), _f("calcular_frete", "Calcula o frete para um CEP", cep="string")]
CHAMAR = ["Procure o cliente Marcos Lima", "Quanto vendemos em março?", "Marque reunião com o fornecedor na sexta", "Quantas canetas azuis temos?", "Me mostra o relatório da semana", "Qual o frete para 30140-071?", "Ache o cadastro da Júlia Prado", "Some as vendas de dezembro", "Crie um evento chamado Inventário no dia 12", "Ainda tem caixa de papelão no estoque?", "Abra o relatório", "Quanto custa enviar para 01310-100?", "Oi, tudo bem?", "O que você sabe fazer?", "Obrigado, era só isso", "Explique o que é estoque mínimo"]


def lembrar(tok, m, disp) -> list:
    """Como o modelo original responde quando tem ferramentas à mão."""
    out = []
    m.train(False)
    for i, pedido in enumerate(CHAMAR):
        caixa = [CAIXA[(i + j) % len(CAIXA)] for j in range(4)] if i >= 12 else [CAIXA[i % 6], CAIXA[(i + 2) % 6], CAIXA[(i + 3) % 6]]
        ini = tok.apply_chat_template([{"role": "user", "content": pedido}], tools=caixa, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        a = tok(ini, add_special_tokens=False, return_tensors="pt").input_ids.to(disp)
        with torch.no_grad():
            r = m.generate(input_ids=a, attention_mask=torch.ones_like(a), max_new_tokens=80, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id or 0)
        b = r[0, a.shape[1] :].tolist()
        out.append((a[0].tolist() + b, [-100] * a.shape[1] + b))
    m.train()
    return out


def diz(**x) -> None:
    print("@" + json.dumps(x, ensure_ascii=False), flush=True)


def carregar(p: dict):
    placa = p["onde"] == "placa"
    op = {"local_files_only": True, "trust_remote_code": False}
    if p["tecnica"] == "qlora":
        op |= {"quantization_config": BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True), "device_map": {"": 0}, "dtype": torch.bfloat16}
    else:
        op["dtype"] = torch.bfloat16 if placa else torch.float32
    tok = AutoTokenizer.from_pretrained(p["modelo"], local_files_only=True, trust_remote_code=False)
    m = AutoModelForCausalLM.from_pretrained(p["modelo"], **op)
    if p["tecnica"] == "qlora":
        m = prepare_model_for_kbit_training(m, use_gradient_checkpointing=True)
    else:
        m = m.to("cuda" if placa else "cpu")
        if placa:  # refaz contas na volta em vez de guardá-las: mais lento, mas cabe em placas menores
            m.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
            m.enable_input_require_grads()
    m.config.use_cache = False
    return tok, get_peft_model(m, LoraConfig(r=p["r"], lora_alpha=2 * p["r"], lora_dropout=0.05, target_modules=ALVOS, task_type="CAUSAL_LM"))


def codificar(tok, pares: list, limite: int) -> list:
    out = []
    for pedido, resposta in pares:
        ini = tok.apply_chat_template([{"role": "user", "content": pedido}], add_generation_prompt=True, tokenize=False, enable_thinking=False)
        a = tok(ini, add_special_tokens=False).input_ids
        b = tok(resposta + tok.eos_token, add_special_tokens=False).input_ids
        # Só a resposta conta no erro: o pedido é o que a pessoa escreve, e o modelo não precisa aprender a escrevê-lo.
        out.append((a + b, [-100] * len(a) + b) if len(a) + len(b) <= limite else None)
    return out


def lote_de(ds: list, disp, vazio: int) -> dict:
    n = max(len(x) for x, _ in ds)
    return {
        "input_ids": torch.tensor([x + [vazio] * (n - len(x)) for x, _ in ds], device=disp),
        "labels": torch.tensor([y + [-100] * (n - len(y)) for _, y in ds], device=disp),
        "attention_mask": torch.tensor([[1] * len(x) + [0] * (n - len(x)) for x, _ in ds], device=disp),
    }


def pedacos(ds: list) -> list[list]:
    """Divide um passo em partes que cabem na memória. O teto vale para qualquer tamanho de par, e por isso o pico é previsível."""
    out: list[list] = []
    for x in sorted(ds, key=lambda q: len(q[0])):
        if out and len(x[0]) * (len(out[-1]) + 1) <= TETO:
            out[-1].append(x)
        else:
            out.append([x])
    return out


def erro_de(m, ds: list, disp, vazio: int):
    """A soma do erro nos tokens das respostas. Só eles passam pelo vocabulário inteiro, que é a conta que mais ocupa memória."""
    q = lote_de(ds, disp, vazio)
    certos = q["labels"][:, 1:]
    onde = (certos != -100).any(0).nonzero().flatten()
    z = m(input_ids=q["input_ids"], attention_mask=q["attention_mask"], logits_to_keep=onde).logits
    if z.shape[1] != len(onde):  # o modelo não conhece este atalho
        z = z[:, onde]
    return torch.nn.functional.cross_entropy(z.float().flatten(0, 1), certos[:, onde].flatten(), ignore_index=-100, reduction="sum")


def respostas(ds: list) -> int:
    return sum(sum(v != -100 for v in y) for _, y in ds)


def na_prova(m, ds: list, disp, vazio: int) -> float:
    m.train(False)
    with torch.no_grad():
        soma = sum(float(erro_de(m, d, disp, vazio)) for d in pedacos(ds))
    m.train()
    return soma / max(1, respostas(ds))


def treinar(p: dict) -> None:
    random.seed(p["semente"])
    torch.manual_seed(p["semente"])
    disp, parar = "cuda" if p["onde"] == "placa" else "cpu", Path(p["parar"])
    diz(t="abrindo")
    tok, m = carregar(p)
    vazio = tok.pad_token_id if tok.pad_token_id is not None else 0
    dados = json.loads(Path(p["pares"]).read_text(encoding="utf-8"))
    estudo, prova = (codificar(tok, dados[k], p["limite"]) for k in ("estudo", "prova"))
    longos = sum(q is None for q in (*estudo, *prova))
    estudo, prova = [q for q in estudo if q], [q for q in prova if q][:60]
    if len(estudo) < 8 or len(prova) < 2:
        diz(t="erro", motivo="longos")
        return
    if p["ferramentas"]:
        diz(t="lembrando")
        guarda = lembrar(tok, m, disp)
        if disp == "cuda":
            torch.cuda.empty_cache()
        vezes = max(1, round(len(estudo) * p["ferramentas"] / 100 / len(guarda)))
        estudo = estudo + guarda * vezes
    pesos = [q for q in m.parameters() if q.requires_grad]
    diz(t="pronto", aprende=sum(q.numel() for q in pesos), longos=longos, tokens=round(sum(len(x) for x, _ in estudo) / len(estudo)))
    opt = torch.optim.AdamW(pesos, lr=p["taxa"], weight_decay=0.01)
    total, cada = p["passos"], max(5, p["passos"] // 12)
    plano = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / max(1, AQUECE * total)) * (0.1 + 0.45 * (1 + math.cos(math.pi * min(1.0, k / total)))))
    antes = na_prova(m, prova, disp, vazio)
    melhor, ponto, onde = antes, None, 0
    diz(t="prova", k=0, erro=antes)
    fila: list = []
    t0 = time.monotonic()
    for k in range(1, total + 1):
        if len(fila) < p["lote"]:
            fila += random.sample(estudo, len(estudo))
        lote, e = [fila.pop() for _ in range(p["lote"])], 0.0
        for d in pedacos(lote):
            parte = erro_de(m, d, disp, vazio) / respostas(lote)
            parte.backward()
            e += float(parte.detach())
        torch.nn.utils.clip_grad_norm_(pesos, 1.0)
        opt.step()
        plano.step()
        opt.zero_grad(set_to_none=True)
        # O primeiro passo prepara a placa e demora mais. Ele não entra na conta do tempo.
        if k == 1:
            t0 = time.monotonic()
        diz(t="passo", k=k, erro=e, por_passo=(time.monotonic() - t0) / (k - 1) if k > 1 else None)
        if k % cada == 0 or k == total:
            t1 = time.monotonic()
            v = na_prova(m, prova, disp, vazio)
            if v < melhor:
                melhor, onde = v, k
                ponto = {n: q.detach().cpu().clone() for n, q in get_peft_model_state_dict(m).items()}
            diz(t="prova", k=k, erro=v)
            t0 += time.monotonic() - t1
        if parar.exists():
            break
    if ponto is None:
        diz(t="erro", motivo="nao_melhorou")
        return
    set_peft_model_state_dict(m, ponto)
    m.save_pretrained(p["saida"])
    diz(t="fim", antes=antes, melhor=melhor, passo=onde, pico=torch.cuda.max_memory_reserved() if disp == "cuda" else 0)


if __name__ == "__main__":
    try:
        treinar(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    except torch.cuda.OutOfMemoryError:
        diz(t="erro", motivo="memoria")
