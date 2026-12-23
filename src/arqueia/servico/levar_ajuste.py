"""Levar um fine-tuning para o Ollama ou para o llama.cpp (RF-1013).

O Ollama não aceita mais adaptadores separados. Para ele, o ajuste sai já unido ao modelo original. Para o llama.cpp, basta o adaptador.
"""

from __future__ import annotations

import io
import shutil
import threading
import zipfile
from pathlib import Path
from typing import Any

from arqueia.abertos import fichas
from arqueia.abertos.ajuste import Ajustes
from arqueia.abertos.modelos import CASA
from arqueia.abertos.motor import Motor, Pedido
from arqueia.abertos.unir import unir
from arqueia.erros import ErroArqueia
from arqueia.exportar.pacote import nome_ollama

PROVAS = ("Bom dia! Tudo bem?", "Resuma em uma frase: o pedido chegou atrasado.", "Responda sim ou não: 7 é maior que 3?")
# Diferença média no logaritmo da chance. O mesmo modelo guardado em 4 e em 8 bits já difere cerca de 0,3 no menor do catálogo.
MARGEM = 0.8


def _pt(v: float) -> str:
    return f"{v:.2f}".replace(".", ",") if v >= 0.01 else "menos de 0,01"


def ficha(d: dict[str, Any], conferido: str = "") -> str:
    k = d["modelo"]
    f, q, r = fichas.FICHAS[k], fichas.arquivos()[k], d["receita"]
    fonte = d.get("fonte") or {}
    dados = f"{fonte['nome']}. Licença: {fonte['licenca']}. Como citar: {fonte['citar']}" if fonte.get("licenca") else "Pares da própria pessoa. A licença é a que ela decidir."
    antes, depois, total = d["ferramentas"]
    partes = {
        "O que é": [f"{f.nome}, de {f.criador}, com um fine-tuning feito na Arqueia em {str(d['quando'])[:10]}.", f.serve],
        "Como foi treinado": [f"{d['pares']} pares de pedido e resposta, {r['passos']} passos, técnica {'QLoRA' if r['tecnica'] == 'qlora' else 'LoRA'}."],
        "Como foi medido": [f"Erro em {d['prova']} pares que ele não estudou: de {_pt(d['erro'][0])} para {_pt(d['erro'][1])}. Menor é melhor.", f"Uso de ferramentas no teste da Arqueia: {antes} de {total} antes, {depois} de {total} depois."],
        "Limites": [f.limites, "Pode repetir trechos dos pares do treino. Não compartilhe se eles tiverem dados que não podem sair daqui."],
        "Licenças": [f"Modelo original: {fichas.LICENCAS[q['licenca']]}, {CASA}/{q['repo']}. Mantenha o aviso da licença ao distribuir.", f"Dados do ajuste: {dados}"],
    }
    if conferido:
        partes["Conferência do arquivo"] = [conferido]
    return f"# {d['nome']}\n\n" + "\n\n".join(f"## {t}\n\n" + "\n".join(f"- {x}" for x in l) for t, l in partes.items()) + "\n"


class LevarAjuste:
    def __init__(self, ajustes: Ajustes) -> None:
        self.aj, self.ab = ajustes, ajustes.ab
        self.anda: dict[str, Any] | None = None

    def _dados(self, i: str) -> dict[str, Any]:
        d = next((q for q in self.aj.lista() if q["id"] == i), None)
        if d is None:
            raise ErroArqueia("Este fine-tuning não está neste computador.")
        return d

    def _original(self, k: str) -> tuple[str, Path]:
        r = next((r["ref"] for r in self.ab.refs(k) if r["tem"]), None)
        if r is None:
            raise ErroArqueia(f"Para unir, é preciso ter {fichas.FICHAS[k].nome} neste computador. Baixe no catálogo de modelos.")
        return r, self.ab.caminho(r)

    # ------------------------------------------------------------ só o adaptador
    def adaptador(self, i: str) -> tuple[str, bytes]:
        d = self._dados(i)
        q = fichas.arquivos()[d["modelo"]]
        a = q["arquivos"][0]["nome"]
        leia = (
            f"{d['nome']}\n\nEste é só o ajuste. Ele precisa do modelo original ao lado.\n\n"
            f"  1. Baixe {a} em {CASA}/{q['repo']}\n  2. Com o llama.cpp, nesta pasta, rode:\n     llama-server --model {a} --lora ajuste.gguf --jinja\n\n"
            "O Ollama não aceita mais ajustes separados. Para ele, volte à Arqueia e escolha Unir para o Ollama.\n"
        )
        s = io.BytesIO()
        with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("LEIA-ME.txt", leia)
            z.writestr("FICHA.md", ficha(d))
            z.write(self.aj._pasta(i) / "ajuste.gguf", "ajuste.gguf")
        return d["nome"], s.getvalue()

    # ------------------------------------------------------------ unido
    def unir(self, i: str, onde: Path) -> None:
        if self.anda and self.anda["estado"] in ("unindo", "conferindo"):
            raise ErroArqueia("Já há um modelo sendo preparado. Espere terminar.")
        d = self._dados(i)
        ref, original = self._original(d["modelo"])
        nome = nome_ollama(d["nome"])
        precisa = int(original.stat().st_size * 1.35)
        onde.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(onde).free < precisa + 2**30:
            raise ErroArqueia(f"Falta espaço nessa pasta. O arquivo ocupa cerca de {precisa / 1e9:.1f} GB.".replace(".", ",", 1))
        pasta, n = onde / nome, 2
        while pasta.exists():
            pasta, n = onde / f"{nome}-{n}", n + 1
        self.anda = {"id": i, "estado": "unindo", "parte": 0.0, "pasta": str(pasta), "nome": nome, "mensagem": ""}
        threading.Thread(target=self._ir, args=(self.anda, d, i, original, pasta), daemon=True, name="unir").start()

    def _ir(self, a: dict[str, Any], d: dict[str, Any], i: str, original: Path, pasta: Path) -> None:
        try:
            pasta.mkdir()
            ajuste, saida = self.aj._pasta(i) / "ajuste.gguf", pasta / "modelo.gguf"
            unir(original, ajuste, saida, lambda p: a.update(parte=round(p, 3)))
            a["estado"] = "conferindo"
            self.conferir(original, ajuste, saida)
            fala = "Antes de entregar, a Arqueia fez os mesmos pedidos ao modelo com o ajuste ligado e a este arquivo. As chances de cada resposta bateram dentro da margem."
            (pasta / "FICHA.md").write_text(ficha(d, fala), encoding="utf-8")
            (pasta / "Modelfile").write_text("FROM ./modelo.gguf\nPARAMETER temperature 0.3\n", encoding="utf-8")
            (pasta / "LEIA-ME.txt").write_text(f"{d['nome']}\n\n  1. Abra o terminal nesta pasta.\n  2. Rode: ollama create {a['nome']} -f Modelfile\n  3. Rode: ollama run {a['nome']}\n\nNo LM Studio ou no llama.cpp, abra direto o arquivo modelo.gguf.\n", encoding="utf-8")
            a["estado"] = "pronto"
        except Exception as e:
            shutil.rmtree(pasta, ignore_errors=True)  # a pasta é nossa e nasceu agora
            a.update(estado="falhou", mensagem=e.mensagem if isinstance(e, ErroArqueia) else "Não consegui gravar o arquivo. Confira a pasta e o espaço em disco.")

    def conferir(self, original: Path, ajuste: Path, unido: Path) -> float:
        """No processador e em um motor à parte, para não mexer na placa nem na conversa em andamento."""

        def ver(q: Pedido) -> list[dict[int, float]]:
            m = Motor(self.ab.pastas.registros / "conferencia")
            try:
                m.abrir(q)
                rs = [m.pedir("/completion", {"prompt": p, "n_predict": 1, "temperature": 0, "n_probs": 10, "cache_prompt": False, "samplers": ["temperature"]}) for p in PROVAS]
                return [{t["id"]: t["logprob"] for t in r["completion_probabilities"][0]["top_logprobs"]} for r in rs]
            finally:
                m.fechar()

        difs = []
        for a, b in zip(ver(Pedido(original, ajuste)), ver(Pedido(unido)), strict=True):
            comuns = set(a) & set(b)
            difs.append(sum(abs(a[k] - b[k]) for k in comuns) / len(comuns) if len(comuns) >= 5 else 99.0)
        media = sum(difs) / len(difs)
        if media > MARGEM:
            raise ErroArqueia("O arquivo unido respondeu diferente do modelo com o ajuste. Por isso a Arqueia não o entregou.", f"{difs}")
        return media
