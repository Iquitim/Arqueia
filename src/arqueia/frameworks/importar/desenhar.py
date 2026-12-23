"""Do que foi lido para o canvas, com a conferência do que veio, do que mudou e do que falta (RF-1133 e 1134)."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from arqueia.dominio.blocos import BLOCOS, FAMILIAS
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.frameworks.importar.lido import FIM, INICIO, AgenteLido, EquipeLida, Lido, Trecho

COLUNA, LARGA, ALTURA = 186, 290, 86
MAX_TEXTO = 60_000
LOCAIS = re.compile(r"^(?:ollama(?:_chat)?/|openai/)?([\w.-]+(?::[\w.-]+)?)$")


def nome_no_ollama(modelo: str, tem: Callable[[str], bool]) -> str:
    """O mesmo modelo, quando ele já está neste computador."""
    m = LOCAIS.match(modelo.strip())
    return next((q for q in (m[1], f"{m[1]}:latest") if tem(q)), "") if m else ""


class Mesa:
    def __init__(self, l: Lido, tem: Callable[[str], bool]) -> None:
        self.l, self.tem, self.g, self.k = l, tem, Grafo(), 0
        self.de: dict[str, str] = {}  # agente lido → bloco
        self.condutor: dict[str, str] = {}
        self.falta: list[str] = []
        self.mudou: list[str] = []
        self.fora: list[dict[str, Any]] = []

    def no(self, tipo: str, x: float, y: float, nome: str | None = None, pai: str | None = None, **p: Any) -> str:
        self.k += 1
        self.g.nos.append(No(id=f"n{self.k}", tipo=tipo, x=x, y=y, nome=nome[:120] if nome else None, pai=pai, params={**BLOCOS[tipo].params, **p}))
        return f"n{self.k}"

    def fio(self, de: str, para: str, **x: Any) -> None:
        self.g.fios.append(Fio(de=de, para=para, **x))

    # -------------------------------------------------------- agentes
    def llms(self) -> dict[str, str]:
        """Um bloco para cada modelo que o projeto usa. O que não está neste computador fica por escolher."""
        out: dict[str, str] = {}
        for m in dict.fromkeys(a.modelo for a in self.l.agentes):
            daqui = nome_no_ollama(m, self.tem)
            i = out[m] = self.no("llm", 0, 40 + 130 * len(out), "LLM" if not m or " " in m else f"LLM: {m}"[:80], modelo=daqui)
            if not daqui:
                self.falta.append(f"Escolher o modelo de {self._quem(m)}. {'O projeto não diz qual era.' if not m else f'O projeto usa {m}, uma variável do sistema.' if ' ' in m else f'O projeto usava {m}, que não está neste computador.'}")
            assert i
        return out

    def _quem(self, modelo: str) -> str:
        l = [a.nome for a in self.l.agentes if a.modelo == modelo]
        return l[0] if len(l) == 1 else f"{', '.join(l[:-1])} e {l[-1]}" if len(l) < 5 else f"{len(l)} agentes"

    def agente(self, a: AgenteLido, x: float, y: float, llm: str) -> None:
        cap = self.no("cap_agente", x, y, a.nome, instrucoes=a.prompt[:MAX_TEXTO], funcao=a.funcao[:600], quando=a.quando[:600])
        antes = None
        for i, t in enumerate(FAMILIAS["agente"].receita):
            n = self.no(t, 20 + i * COLUNA, 60, None, cap, **({"limite": min(20, max(1, a.passos))} if t == "condutor" and a.passos else {}))
            if antes:
                self.fio(antes, n)
            if t == "condutor":
                self.condutor[a.chave] = n
            antes = n
        self.de[a.chave] = cap
        self.fio(llm, cap)
        for i, p in enumerate(a.prontos):
            self.fio(self.no(p.tipo, 20 + (i % 3) * COLUNA, 146 + (i // 3) * ALTURA, p.nome, cap, **p.params), self.condutor[a.chave])
            self.falta.append(f"Conferir o servidor MCP {p.nome}, de {a.nome}. A Arqueia pede a sua permissão antes de conectar.")
        for i, t in enumerate(a.trechos, len(a.prontos)):
            self.trecho(t, cap, i, self.condutor[a.chave])
        if not a.prompt:
            self.falta.append(f"Escrever o prompt de sistema de {a.nome}.")
        self.mudou += [f"{a.nome}: {f}" for f in a.faltou]

    def trecho(self, t: Trecho, cap: str, i: int, condutor: str = "") -> None:
        n = self.no("codigo", 20 + (i % 3) * COLUNA, 146 + (i // 3) * ALTURA, t.nome, cap, codigo=t.codigo, motivo=t.motivo, origem=t.arquivo, linha=t.linha, funcao=t.funcao, como=t.como, parametros=t.parametros, de=self.l.id)
        if condutor:
            self.fio(n, condutor)
        self.fora.append({**t.ver(), "no": n, "agente": self.g.no(cap).rotulo})

    # -------------------------------------------------------- equipes
    def equipe(self, e: EquipeLida, x: float, y: float) -> float:
        lugar, altura = _lugares(e)
        cap = self.no("cap_equipe", x, y, e.nome, forma=e.forma, **e.limites)
        largo = LARGA if e.forma == "grafo" else COLUNA
        pecas = {INICIO: self.no("chegada", 20, 60, None, cap)}
        for k in e.agentes:
            c, l = lugar[k]
            pecas[k] = self.no("membro", 20 + c * largo, 60 + l * ALTURA, None, cap, agente=self.de[k], tarefa=e.tarefas.get(k, "")[:MAX_TEXTO])
            self.fio(self.de[k], cap)
        pecas[FIM] = self.no("entrega", 20 + (1 + max(c for c, _ in lugar.values())) * largo, 60, None, cap)
        for q in e.caminhos:
            de, para = (q.para, q.de) if q.tipo == "consulta" else (q.de, q.para)  # quem é consultado entrega ao chefe
            ponta = INICIO in (q.de, q.para) or FIM in (q.de, q.para)
            self.fio(pecas[de], pecas[para], **({"rel": q.tipo} if e.forma == "grafo" and not ponta else {}), **({"se": q.se} if q.se else {}), **({"voltas": q.voltas} if q.voltas else {}))
        self.mudou += [f"{e.nome}: {f}" for f in e.faltou]
        dono = self.de[e.agentes[0]]
        for t in e.trechos:  # um passo ou uma condição em código fica no primeiro agente, solto: é só para consulta
            self.trecho(t, dono, sum(n.pai == dono and n.tipo == "codigo" for n in self.g.nos))
        return altura


def _lugares(e: EquipeLida) -> tuple[dict[str, tuple[int, int]], int]:
    """(coluna, linha) de cada agente: quanto mais longe do pedido, mais à direita."""
    fundo: dict[str, int] = {}
    fila = [(q.para, 1) for q in e.caminhos if q.de == INICIO]
    if e.forma == "supervisor":  # quem é chamado fica antes do chefe
        chefes = {k for k, _ in fila}
        fundo = {k: 2 if k in chefes else 1 for k in e.agentes}
        fila = []
    while fila:
        k, c = fila.pop(0)
        if k not in fundo and k != FIM:
            fundo[k] = c
            fila += [(q.para, c + 1) for q in e.caminhos if q.de == k]
    linha: dict[int, int] = {}
    out = {}
    for k in e.agentes:
        c = fundo.get(k, 1)
        l = linha.get(c, 1 if e.forma == "supervisor" and c == 1 else 0)
        out[k], linha[c] = (c, l), l + 1
    return out, 60 + ALTURA * max([1, *linha.values()])


def _nomes_unicos(l: Lido) -> None:
    vistos: dict[str, int] = {}
    for a in l.agentes:
        a.nome = a.nome[:80] or "Agente"
        n = vistos[a.nome.lower()] = vistos.get(a.nome.lower(), 0) + 1
        if n > 1:
            a.nome = f"{a.nome} {n}"


def desenhar(l: Lido, tem: Callable[[str], bool] = lambda _: False) -> tuple[Grafo, dict[str, Any]]:
    """``tem``: se um modelo do Ollama já está neste computador."""
    _nomes_unicos(l)
    m = Mesa(l, tem)
    llms = m.llms()
    y = 40.0
    for a in l.agentes:
        m.agente(a, 320, y, llms[a.modelo])
        y += 130
    y = 40.0
    for e in l.equipes:
        m.equipe(e, 700, y)
        y += 150
    if l.trechos and l.agentes:
        for i, t in enumerate(l.trechos):
            m.trecho(t, m.de[l.agentes[0].chave], 30 + i)
    if n := len({(t["nome"], t["linha"]) for t in m.fora if t["roda"]}):
        m.falta.append("Ler e ligar 1 ferramenta em Python. Ela vem desligada, e mostra o código antes." if n == 1 else f"Ler e ligar {n} ferramentas em Python. Elas vêm desligadas, e cada uma mostra o código antes.")
    if n := len({(t["nome"], t["linha"]) for t in m.fora if not t["roda"]}):
        m.falta.append(f"Refazer, com blocos da Arqueia, {'o trecho que não funciona' if n == 1 else f'os {n} trechos que não funcionam'} fora do código original.")
    g = m.g.conferir_forma()
    return g, {
        "framework": l.framework, "nome": l.nome, "arquivos": l.arquivos,
        "agentes": [{"nome": a.nome, "funcao": a.funcao, "modelo": a.modelo, "arquivo": a.arquivo, "linha": a.linha, "tem": len(a.trechos) + len(a.prontos)} for a in l.agentes],
        "equipes": [{"nome": e.nome, "forma": e.forma, "agentes": [l.agente(k).nome for k in e.agentes]} for e in l.equipes],
        "fora": m.fora, "mudou": m.mudou, "falta": m.falta, "segredos": l.segredos, "avisos": l.avisos,
    }
