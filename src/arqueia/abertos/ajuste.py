"""Fine-tuning de um modelo aberto: junta os pares, treina em outro processo, converte para o motor e compara antes e depois.

O resultado é um adaptador pequeno. O modelo original nunca muda.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from arqueia.abertos import complemento as cp
from arqueia.abertos import fichas, maquina
from arqueia.abertos.baixar import ATIVOS, Arquivo, Baixa
from arqueia.abertos.modelos import CASA, Abertos
from arqueia.abertos.motor import junto, pasta_do_motor
from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import agora
from arqueia.erros import ErroArqueia

MINIMO, BOM, MAXIMO = 20, 100, 20_000
LETRAS = 4000
LOTE, POSTO, LIMITE = 4, 16, 768  # pares por passo, tamanho do adaptador e tokens por par
FERRAMENTA = 20  # quanto do estudo é o próprio modelo usando ferramentas, em % dos pares
FAIXAS = {"passos": (20, 3000), "taxa": (1, 100), "r": (4, 64), "lote": (1, 8), "ferramentas": (0, 50)}
MOSTRAR = 6  # pedidos da prova respondidos antes e depois
_ID = re.compile(r"^[a-f0-9]{12}$")
MOTIVOS = {
    "longos": "Quase todos os pares são longos demais para este treino. Traga pedidos e respostas mais curtos.",
    "memoria": "Faltou memória na placa durante o treino. Feche outros programas, use menos pares por passo ou escolha um modelo menor.",
    "nao_melhorou": "O modelo não melhorou na prova em nenhum momento, e por isso nada foi guardado. Traga mais pares, ou pares mais parecidos entre si.",
}
FERRAMENTAS = [
    {"type": "function", "function": {"name": "guardar_lembrete", "description": "Guarda um lembrete da pessoa", "parameters": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}}},
    {"type": "function", "function": {"name": "prever_atraso", "description": "Diz a chance de um pedido atrasar", "parameters": {"type": "object", "properties": {"pedido": {"type": "integer", "description": "Número do pedido"}}, "required": ["pedido"]}}},
]
USOS = (("Anote para comprar etiquetas amanhã", "guardar_lembrete"), ("O pedido 412 vai atrasar?", "prever_atraso"), ("Lembre de ligar para a Ana às 15h", "guardar_lembrete"), ("Qual a chance de atraso do pedido 87?", "prever_atraso"))


def da_prova(pedido: str) -> bool:
    """Um em cada sete, escolhido pelo próprio texto. Pedidos iguais nunca ficam dos dois lados."""
    return hashlib.sha256(" ".join(pedido.lower().split()).encode()).digest()[0] % 7 == 0


def dividir(pares: list[tuple[str, str]]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    prova = [p for p in pares if da_prova(p[0])]
    if len(prova) < 3 or len(prova) > len(pares) // 3:  # com poucos pares, o sorteio pode sair torto
        prova = pares[:: max(2, len(pares) // max(3, len(pares) // 7))]
    fora = {" ".join(p[0].lower().split()) for p in prova}
    return [p for p in pares if " ".join(p[0].lower().split()) not in fora], prova


def limpar(pares: list[tuple[str, str]]) -> tuple[list[tuple[str, str]], list[str]]:
    """Tira vazios, repetidos e longos demais, e diz o que tirou."""
    out, vistos, vazios, longos, iguais = [], set(), 0, 0, 0
    for p, r in pares:
        p, r = str(p).strip(), str(r).strip()
        if not p or not r:
            vazios += 1
        elif len(p) > LETRAS or len(r) > LETRAS:
            longos += 1
        elif (p, r) in vistos:
            iguais += 1
        else:
            vistos.add((p, r))
            out.append((p, r))
    avisos = [f"{n} {t}" for n, t in ((vazios, "sem pedido ou sem resposta ficaram de fora."), (longos, f"com mais de {LETRAS} letras ficaram de fora."), (iguais, "repetidos entraram uma vez só.")) if n]
    return out[:MAXIMO], avisos


class Ajustes:
    def __init__(self, abertos: Abertos) -> None:
        self.ab, self.comp = abertos, cp.Complemento(abertos.pastas.raiz)
        self.rascunho = abertos.pastas.raiz / "ajuste-em-andamento"
        self.treino: dict[str, Any] | None = None
        self._p: subprocess.Popen[str] | None = None
        self._cancelou, self._trava = False, threading.Lock()
        abertos.ocupado, abertos.adaptador = self.ativo, self.adaptador

    # ------------------------------------------------------------ guardados
    @property
    def pasta(self) -> Path:
        return self.ab.pasta / "ajustes"

    def _pasta(self, i: str) -> Path:
        if not _ID.match(i):
            raise ErroArqueia("Este ajuste não existe.")
        return self.pasta / i

    def lista(self) -> list[dict[str, Any]]:
        out = []
        for f in self.pasta.glob("*/ajuste.json") if self.pasta.is_dir() else []:
            try:
                d = aq.ler_json(f)
            except ErroArqueia:
                continue
            if _ID.match(f.parent.name) and (f.parent / "ajuste.gguf").is_file():
                out.append({**d, "id": f.parent.name, "tamanho": (f.parent / "ajuste.gguf").stat().st_size})
        return sorted(out, key=lambda d: d.get("quando", ""), reverse=True)

    def adaptador(self, i: str, ref: str) -> Path | None:
        """O arquivo do ajuste, conferindo se é deste modelo. Sem ajuste, nada."""
        if not i:
            return None
        d = next((q for q in self.lista() if q["id"] == i), None)
        if d is None:
            raise ErroArqueia("O fine-tuning escolhido não está neste computador. Ele não viaja com o projeto. Escolha outro, ou use o modelo original, nos ajustes do LLM.")
        if d["modelo"] != self.ab.familia(ref):
            raise ErroArqueia(f"O fine-tuning {d['nome']} foi feito para outro modelo. Escolha outro nos ajustes do LLM.")
        return self._pasta(i) / "ajuste.gguf"

    def renomear(self, i: str, nome: str) -> None:
        f = self._pasta(i) / "ajuste.json"
        aq.gravar_json(f, {**aq.ler_json(f), "nome": nome.strip()[:80] or "Sem nome"})

    def apagar(self, i: str) -> None:
        d = self._pasta(i)
        self.ab.motor.parar()  # o motor pode estar com o arquivo aberto
        shutil.rmtree(d, ignore_errors=True)

    # ------------------------------------------------------------ pares
    def guardar_pares(self, pares: list[tuple[str, str]], fonte: dict[str, Any] | None = None) -> dict[str, Any]:
        bons, avisos = limpar(pares)
        if len(bons) < MINIMO:
            raise ErroArqueia(f"Há {len(bons)} {'par' if len(bons) == 1 else 'pares'} de pedido e resposta que dá para usar. São precisos ao menos {MINIMO}.")
        if self.ativo():
            raise ErroArqueia("Há um fine-tuning em andamento. Espere terminar antes de escolher outros dados.")
        estudo, prova = dividir(bons)
        self.rascunho.mkdir(parents=True, exist_ok=True)
        aq.gravar_json(self.rascunho / "pares.json", {"estudo": estudo, "prova": prova, "fonte": fonte})
        if len(bons) < BOM:
            avisos.append(f"Com menos de {BOM} pares ele aprende o formato, mas erra mais em pedidos novos.")
        letras = sorted(len(p) + len(r) for p, r in bons)
        return {"total": len(bons), "estudo": len(estudo), "prova": len(prova), "avisos": avisos, "amostra": [list(p) for p in bons[:: max(1, len(bons) // 5)][:5]], "letras": letras[len(letras) // 2], "passos": self.receita(len(estudo))["passos"]}

    @staticmethod
    def receita(estudo: int) -> dict[str, Any]:
        """Ponto de partida: três voltas pelos dados, com um mínimo para bases pequenas."""
        return {"passos": int(min(600, max(60, round(3 * estudo / LOTE / 10) * 10))), "taxa": 20, "r": POSTO, "lote": LOTE, "ferramentas": FERRAMENTA}

    # ------------------------------------------------------------ o que falta baixar
    def _original(self, k: str) -> tuple[dict[str, Any], Path]:
        q = fichas.arquivos().get(k, {}).get("original")
        if not q:
            raise ErroArqueia("Este modelo não aceita fine-tuning na Arqueia. Escolha um que aceite.")
        return q, self.ab.pasta / k / "original"

    def _baixa_original(self, k: str) -> Baixa:
        q, d = self._original(k)
        return Baixa(f"original:{k}", f"Pesos originais de {fichas.FICHAS[k].nome}", [Arquivo(f"{CASA}/{q['repo']}/resolve/{q['rev']}/{a['nome']}", d / a["nome"], a["tamanho"], a["sha256"]) for a in q["arquivos"]])

    def preparo(self, k: str) -> dict[str, Any]:
        """O selo do treino e o que ainda precisa vir da internet, com o tamanho e a origem de cada item."""
        b, m = self._baixa_original(k), self.ab.maquina()
        lora, qlora = (n * 2**20 for n in fichas.FICHAS[k].ajuste_mb)
        s = maquina.selo_treino(m, lora, qlora or lora, fichas.arquivos()[k]["parametros"])
        tipo = "placa" if s["onde"] == "placa" else "processador"
        refs = self.ab.refs(k)
        gguf = next((r for r in refs if r["tem"]), refs[0])
        itens = [
            {"id": cp.ID, "nome": "Peças de treino (PyTorch)", "tamanho": cp.OCUPA[tipo], "de": "pytorch.org, pypi.org e github.com", "tem": self.comp.serve(tipo), "para": "Servem para todos os modelos. Só vêm uma vez."},
            {"id": b.id, "nome": "Pesos originais", "tamanho": b.total, "de": "huggingface.co", "tem": all(a.destino.is_file() for a in b.arquivos), "para": "O treino parte deles. O arquivo que conversa já vem reduzido, e não serve para treinar."},
            {"id": gguf["ref"], "nome": "O modelo para conversar", "tamanho": gguf["tamanho"], "de": "huggingface.co", "tem": gguf["tem"], "para": "Compara as respostas de antes e de depois."},
        ]
        return {"selo": s, "itens": itens, "pronto": all(i["tem"] for i in itens), "ref": gguf["ref"], "faixas": FAIXAS, "minimo": MINIMO, "bom": BOM}

    def preparar(self, k: str) -> None:
        p = self.preparo(k)
        for i in p["itens"]:
            if i["tem"]:
                continue
            if i["id"] == cp.ID:
                self.ab.baixas.comecar(self.comp.baixa("placa" if p["selo"]["onde"] == "placa" else "processador"))
            elif i["id"].startswith("original:"):
                self.ab.baixas.comecar(self._baixa_original(k))
            else:
                self.ab.baixar(i["id"])

    def apagar_originais(self, k: str) -> None:
        _, d = self._original(k)
        self.ab.baixas.esquecer(f"original:{k}")
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)

    def _com_originais(self) -> list[str]:
        return [k for k, q in fichas.arquivos().items() if q.get("original") and (self.ab.pasta / k / "original").is_dir()]

    def pecas(self) -> dict[str, Any]:
        """O que só serve para treinar, e quanto isso ocupa."""
        com, c = self._com_originais(), self.comp.ver()
        pesos = sum(f.stat().st_size for k in com for f in (self.ab.pasta / k / "original").iterdir() if f.is_file())
        return {**c, "ocupa": (c["ocupa"] if c["tem"] else 0) + pesos, "originais": len(com)}

    def remover_pecas(self) -> None:
        """Os fine-tunings prontos não dependem disto e continuam."""
        if self.ativo():
            raise ErroArqueia("Há um fine-tuning em andamento. Pare o treino antes de remover as peças.")
        for k in self._com_originais():
            self.apagar_originais(k)
        self.comp.remover(lambda: self.ab.baixas.esquecer(cp.ID, 15))

    # ------------------------------------------------------------ treinar
    def ativo(self) -> bool:
        return bool(self.treino and self.treino["estado"] not in ("concluído", "falhou", "parado"))

    def treinar(self, k: str, nome: str, receita: dict[str, Any]) -> None:
        with self._trava:
            if self.ativo():
                raise ErroArqueia("Já há um fine-tuning em andamento.")
            p = self.preparo(k)
            if falta := next((i["nome"] for i in p["itens"] if not i["tem"]), None):
                raise ErroArqueia(f"Falta baixar: {falta}.")
            f = self.rascunho / "pares.json"
            if not f.is_file():
                raise ErroArqueia("Escolha primeiro com quais dados ele vai aprender.")
            d = aq.ler_json(f)
            q = {**self.receita(len(d["estudo"])), **{c: v for c, v in receita.items() if c in FAIXAS}}
            for c, (a, z) in FAIXAS.items():
                if not a <= q[c] <= z:
                    raise ErroArqueia(f"O ajuste {c} vai de {a} a {z}.")
            self._cancelou = False
            for resto in ("saida", "parar"):
                r = self.rascunho / resto
                shutil.rmtree(r) if r.is_dir() else r.unlink(missing_ok=True)
            self.treino = {"estado": "abrindo", "modelo": k, "ref": p["ref"], "nome": nome.strip()[:80] or f"{fichas.FICHAS[k].nome} ajustado", "receita": {**q, "tecnica": p["selo"]["tecnica"], "onde": p["selo"]["onde"]}, "pares": len(d["estudo"]), "prova": len(d["prova"]), "fonte": d.get("fonte"), "passo": 0, "curva": [], "na_prova": [], "falta": None, "mensagem": "", "id": None, "comecou": time.time()}
        threading.Thread(target=self._ir, args=(self.treino, d), daemon=True, name="ajuste").start()

    def parar(self, guardar: bool) -> None:
        """``guardar``: termina no melhor ponto até aqui. Sem isso, joga fora."""
        if not self.ativo():
            return
        if guardar:
            self.rascunho.joinpath("parar").touch()
            return
        self._cancelou = True
        if p := self._p:
            p.kill()

    def fechar(self) -> None:
        self.parar(False)

    def _ir(self, t: dict[str, Any], d: dict[str, Any]) -> None:
        try:
            self.ab.motor.parar()  # a memória da placa é do treino agora
            fim = self._rodar_treino(t)
            t["estado"] = "convertendo"
            self._converter(t)
            t["estado"] = "comparando"
            self._guardar(t, fim, self._comparar(t, d["prova"]))
            t["estado"] = "concluído"
        except ErroArqueia as e:
            t["estado"], t["mensagem"] = ("parado", "Treino descartado.") if self._cancelou else ("falhou", e.mensagem)
            t["detalhe"] = e.detalhe
        except Exception as e:
            t["estado"], t["mensagem"], t["detalhe"] = "falhou", "Algo deu errado no fine-tuning.", repr(e)
        finally:
            self._p = None
            shutil.rmtree(self.rascunho / "saida", ignore_errors=True)

    def _python(self, args: list[str], ouvir: Callable[[str], None]) -> tuple[int, str]:
        """Roda no Python do complemento. Devolve o código de saída e o fim do que ele escreveu."""
        env = cp.ambiente(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", USE_HUB_KERNELS="0", HF_HOME=str(self.rascunho / "hf"), PYTHONUNBUFFERED="1", PYTHONNOUSERSITE="1")
        fim: list[str] = []
        with subprocess.Popen([str(self.comp.python), *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=env, cwd=self.rascunho, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as p:  # noqa: S603 (scripts da Arqueia no Python do complemento)
            self._p = p
            job = junto(p)
            for l in p.stdout or ():
                fim = [*fim[-60:], l]
                ouvir(l)
            p.wait()
            del job
        if self._cancelou:
            raise ErroArqueia("Interrompido.")
        return p.returncode, "".join(fim)

    def _rodar_treino(self, t: dict[str, Any]) -> dict[str, Any]:
        q, fim, erro = t["receita"], {}, ""
        _, base = self._original(t["modelo"])
        pedido = {"modelo": str(base), "pares": str(self.rascunho / "pares.json"), "saida": str(self.rascunho / "saida"), "parar": str(self.rascunho / "parar"), "tecnica": q["tecnica"], "onde": q["onde"], "passos": q["passos"], "lote": q["lote"], "taxa": q["taxa"] * 1e-5, "r": q["r"], "ferramentas": q["ferramentas"], "limite": LIMITE, "semente": 1}
        aq.gravar_json(self.rascunho / "pedido.json", pedido)

        def ouvir(l: str) -> None:
            nonlocal fim, erro
            if not l.startswith("@{"):
                return
            x = json.loads(l[1:])
            if x["t"] == "lembrando":
                t["estado"] = "lembrando"
            elif x["t"] == "pronto":
                t.update(estado="medindo", aprende=x["aprende"], longos=x["longos"], tokens=x["tokens"])
            elif x["t"] == "prova":
                t["na_prova"].append([x["k"], round(x["erro"], 4)])
            elif x["t"] == "passo":
                t["passo"] = x["k"]
                t["curva"].append([x["k"], round(x["erro"], 4)])
                if x["por_passo"] and x["k"] >= 4:
                    t.update(estado="treinando", por_passo=x["por_passo"], falta=x["por_passo"] * (q["passos"] - x["k"]))
            elif x["t"] == "erro":
                erro = x["motivo"]
            elif x["t"] == "fim":
                fim = x

        codigo, texto = self._python([str(cp.RECEITAS / "treinar.py"), str(self.rascunho / "pedido.json")], ouvir)
        if erro or codigo or not fim:
            raise ErroArqueia(MOTIVOS.get(erro, "O treino parou antes do fim. Feche outros programas e tente de novo."), texto[-2000:])
        return fim

    def _converter(self, t: dict[str, Any]) -> None:
        _, base = self._original(t["modelo"])
        codigo, texto = self._python([str(pasta_do_motor() / "conversor/convert_lora_to_gguf.py"), "--base", str(base), "--outfile", str(self.rascunho / "saida/ajuste.gguf"), str(self.rascunho / "saida")], lambda _: None)
        if codigo or not (self.rascunho / "saida/ajuste.gguf").is_file():
            raise ErroArqueia("O treino terminou, mas não consegui preparar o resultado para o motor.", texto[-2000:])

    def _comparar(self, t: dict[str, Any], prova: list[list[str]]) -> dict[str, Any]:
        """As mesmas perguntas, com o ajuste desligado e ligado. Também confere se ele ainda usa ferramentas."""
        ad = self.rascunho / "saida/ajuste.gguf"

        def pede(texto: str, escala: float, ferramentas: Any = None) -> dict[str, Any]:
            r = self.ab.conversar(t["ref"], [{"role": "user", "content": texto}], ferramentas, adaptador=ad, escala=escala, temperatura=0.0, maximo=220, cancelou=lambda: self._cancelou, no_treino=True)
            if r["cancelado"]:
                raise ErroArqueia("Interrompido.")
            return r

        out = [{"pedido": p, "certa": r, "antes": pede(p, 0)["texto"], "depois": pede(p, 1)["texto"]} for p, r in prova[:: max(1, len(prova) // MOSTRAR)][:MOSTRAR]]
        usa = [sum(any(c["function"]["name"] == certo for c in pede(p, e, FERRAMENTAS)["chamadas"]) for p, certo in USOS) for e in (0, 1)]
        return {"respostas": out, "ferramentas": [*usa, len(USOS)]}

    def _guardar(self, t: dict[str, Any], fim: dict[str, Any], comparou: dict[str, Any]) -> None:
        i = uuid.uuid4().hex[:12]
        d = self.pasta / i
        d.mkdir(parents=True)
        shutil.move(str(self.rascunho / "saida/ajuste.gguf"), str(d / "ajuste.gguf"))
        aq.gravar_json(d / "ajuste.json", {**{c: t[c] for c in ("nome", "modelo", "receita", "pares", "prova", "fonte", "na_prova")}, "quando": agora(), "segundos": round(time.time() - t["comecou"]), "erro": [round(fim["antes"], 4), round(fim["melhor"], 4)], "melhor_passo": fim["passo"], "pico": fim["pico"], **comparou})
        t["id"] = i

    # ------------------------------------------------------------ mostrar
    def ver_treino(self) -> dict[str, Any] | None:
        if not self.treino:
            return None
        t = {k: v for k, v in self.treino.items() if k != "detalhe"}
        passo = max(1, len(t["curva"]) // 200)
        return {**t, "curva": t["curva"][::passo]}

    def baixando(self, k: str) -> bool:
        return any(b.estado in ATIVOS for b in self.ab.baixas.todas.values() if b.id in (cp.ID, f"original:{k}"))
