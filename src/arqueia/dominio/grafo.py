"""O grafo do projeto: nós, fios e a conferência em linguagem simples."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from arqueia.dominio.blocos import BLOCOS, FAMILIAS
from arqueia.dominio.receita import NOVAS, conferir
from arqueia.erros import ErroArqueia, NaoAchado

MAX_NOS, MAX_FIOS = 600, 2000


class No(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    tipo: str
    x: float = 0
    y: float = 0
    nome: str | None = Field(default=None, max_length=120)
    pai: str | None = None
    aberta: bool = False
    params: dict[str, Any] = Field(default_factory=dict)
    afastou: dict[str, list[float]] | None = None

    @property
    def bloco(self):  # noqa: ANN201 (Bloco, sem repetir o import)
        return BLOCOS[self.tipo]

    @property
    def rotulo(self) -> str:
        return self.nome or self.bloco.nome


    @property
    def ajustes(self) -> dict[str, Any]:
        """Os ajustes que mudam o modelo. Os que só orientam a tela, ou ainda estão no padrão antigo, não contam."""
        if self.tipo == "cap_agente":
            return {k: v for k, v in self.params.items() if k not in ("exemplos", "funcao", "quando", "recebe", "devolve")}
        if self.tipo == "condutor":  # só muda quando ele responde ou pergunta, e não o que foi treinado
            return {k: v for k, v in self.params.items() if k != "assunto"}
        if self.tipo == "proxima" and self.params.get("vies", True):  # antes da 0.2.3 havia sempre o viés
            return {k: v for k, v in self.params.items() if k != "vies"}
        if self.tipo == "midia":
            return {k: v for k, v in self.params.items() if k not in ("quer", "fonte")}
        if self.tipo == "cap_texto":
            fora = {"prompt"} | {k for k, v in NOVAS.items() if self.params.get(k, v) == v}
            if self.params.get("partida", "zero") == "zero":
                fora |= {"partida", "base"}
            return {k: v for k, v in self.params.items() if k not in fora}
        return {k: v for k, v in self.params.items() if k != "fonte"}


class Se(BaseModel):
    """A condição de um caminho entre agentes. Lista fechada: não há código dentro de um projeto."""

    op: Literal["contem", "igual", "maior", "menor", "opcao", "senao"]
    valor: str = Field(default="", max_length=200)


class Fio(BaseModel):
    """Entre agentes, o fio também diz a relação, a condição e quantas vezes pode voltar."""

    de: str
    para: str
    rel: Literal["consulta", "passa", "depois"] | None = None
    se: Se | None = None
    voltas: int | None = Field(default=None, ge=1, le=50)


class Grafo(BaseModel):
    nos: list[No] = Field(default_factory=list, max_length=MAX_NOS)
    fios: list[Fio] = Field(default_factory=list, max_length=MAX_FIOS)

    def conferir_forma(self) -> Grafo:
        """Recusa o que a interface nunca produziria: tipos desconhecidos, ids repetidos e pontas soltas."""
        ids = {n.id for n in self.nos}
        if len(ids) != len(self.nos):
            raise ErroArqueia("O projeto tem blocos repetidos e não pode ser lido.")
        self._atualizar()
        ids = {n.id for n in self.nos}
        for n in self.nos:
            if n.tipo not in BLOCOS:
                raise ErroArqueia(f"Este projeto usa um bloco que esta versão não conhece: {n.tipo}.")
            if n.pai is not None and (n.pai not in ids or not self.no(n.pai).bloco.familia):
                raise ErroArqueia("O projeto tem uma peça fora do lugar e não pode ser lido.")
            n.params = {**n.bloco.params, **{k: v for k, v in n.params.items() if k in n.bloco.params}}
        self.fios = [f for f in self.fios if f.de in ids and f.para in ids]
        return self

    def _atualizar(self) -> None:
        """Projetos até a 0.2.0 guardavam o LLM e o prompt de sistema dentro do orquestrador. Hoje o LLM é um bloco, e o prompt é do agente."""
        por = {n.id: n for n in self.nos}
        for n in list(self.nos):
            a = por.get(n.pai or "")
            if n.tipo != "condutor" or a is None or "tipo" not in n.params:
                continue
            if n.params.get("instrucoes"):
                a.params.setdefault("instrucoes", n.params["instrucoes"])
            if n.params["tipo"] == "ollama" and (i := f"llm-{n.id}"[:40]) not in por:
                self.nos.append(No(id=i, tipo="llm", x=a.x - 300, y=a.y + 130, params={"modelo": str(n.params.get("modelo", ""))}))
                self.fios.append(Fio(de=i, para=a.id))
            del n.params["tipo"]

    # ------------------------------------------------------------ consulta
    def no(self, nid: str) -> No:
        for n in self.nos:
            if n.id == nid:
                return n
        raise NaoAchado("Este bloco não existe mais no projeto.")

    def familia(self, nid: str) -> str:
        f = self.no(nid).bloco.familia
        if not f:
            raise ErroArqueia("Este bloco não é um modelo.")
        return f

    def ligados(self, nid: str) -> list[No]:
        return [self.no(f.de) for f in self.fios if f.para == nid]

    def filhos(self, cap: str) -> list[No]:
        return [n for n in self.nos if n.pai == cap]

    def fonte(self, cap: str) -> No | None:
        fontes = FAMILIAS[self.familia(cap)].fontes
        return next((n for n in self.ligados(cap) if n.tipo in fontes), None)

    def decide(self, n: No) -> bool:
        """Um SLM ensinado com exemplos de decisão."""
        return n.tipo == "cap_texto" and (f := self.fonte(n.id)) is not None and f.tipo == "decisoes"

    def nucleo(self, cap: str) -> No | None:
        """O modelo de linguagem que decide pelo agente. Sem ele, valem só regras."""
        return next((n for n in self.ligados(cap) if n.tipo == "llm" or self.decide(n)), None)

    # ------------------------------------------------------------ agentes entre si
    def relacao(self, f: Fio) -> str:
        """Dentro de uma equipe, a forma dela diz a relação. No grafo e fora de equipes, quem diz é o fio."""
        pai = self.no(f.de).pai
        if pai is None:
            return f.rel or "consulta"
        if self.no(f.de).tipo == "chegada" or self.no(f.para).tipo == "entrega":
            return "depois"
        forma = self.no(pai).params["forma"]
        return {"supervisor": "consulta", "passagem": "passa", "sequencia": "depois"}.get(forma) or f.rel or "depois"

    def agente_de(self, peca: No) -> No | None:
        """O agente que ocupa este lugar na equipe. Sem o fio até a equipe, o lugar fica vago."""
        return next((n for n in self.ligados(peca.pai or "") if n.id == peca.params["agente"] and n.tipo == "cap_agente"), None)

    def colegas(self, cap: str) -> dict[str, str]:
        """Os agentes que este pode chamar, ou a quem pode passar a conversa: nome → bloco. Valem os fios diretos e as equipes de que ele faz parte."""
        out: dict[str, str] = {}
        eu = {cap} | {n.id for n in self.nos if n.tipo == "membro" and n.params["agente"] == cap}
        for f in self.fios:
            if not {f.de, f.para} & eu or not {self.no(f.de).tipo, self.no(f.para).tipo} <= {"cap_agente", "membro", "membro_fora"}:
                continue
            rel = self.relacao(f)
            outro = f.de if rel == "consulta" and f.para in eu else f.para if rel == "passa" and f.de in eu else None
            if outro and (n := self.no(outro)) and (n := self.agente_de(n) if n.tipo == "membro" else n):
                out[n.rotulo] = n.id
        return out

    def instrumentos(self, cap: str) -> list[str]:
        """O nome do que está ligado ao agente, sem o núcleo e sem os colegas."""
        usados = self.usados(cap)
        return [n.rotulo for n in self.ligados(cap) if n.tipo not in ("llm", "cap_agente") and not self.decide(n)] + [n.rotulo for n in self.filhos(cap) if n.id in usados and n.bloco.sai == "apoio"]

    def opcoes(self, cap: str) -> dict[str, str]:
        """O que o agente pode escolher: nome da opção → bloco. A memória tem duas ações."""
        out = {n.rotulo: n.id for n in self.ligados(cap) if n.tipo not in ("llm", "cap_agente") and not self.decide(n)} | self.colegas(cap)
        usados = self.usados(cap)
        for n in self.filhos(cap):
            if n.id in usados and n.bloco.sai == "apoio":
                out |= {f"{n.rotulo}: guardar": n.id, f"{n.rotulo}: ler": n.id} if n.tipo == "memoria" else {n.rotulo: n.id}
        return out

    def usados(self, cap: str) -> set[str]:
        """As peças que levam à saída da cápsula. As demais estão soltas e não fazem parte do modelo."""
        ultima = FAMILIAS[self.familia(cap)].ultima
        pilha = [n.id for n in self.filhos(cap) if n.tipo == ultima][:1]
        vistos: set[str] = set()
        while pilha:
            a = pilha.pop()
            if a not in vistos:
                vistos.add(a)
                pilha += [f.de for f in self.fios if f.para == a]
        return vistos

    def pecas(self, cap: str) -> list[tuple[No, list[str]]]:
        """Peças usadas, da entrada para a saída, com os ids de quem alimenta cada uma."""
        usados = self.usados(cap)
        entra = {i: [f.de for f in self.fios if f.para == i and f.de in usados] for i in usados}
        return [(self.no(i), entra[i]) for i in ordenar(entra)]

    def assinatura(self, cap: str) -> str:
        """Muda quando muda algo que altera o modelo. Mover ou renomear blocos não conta."""
        fonte = self.fonte(cap)
        corpo = [
            self.no(cap).ajustes,
            sorted([p.id, p.tipo, p.ajustes if p.tipo in ("condutor", "proxima") else p.params, de] for p, de in self.pecas(cap)),
            [fonte.tipo, fonte.ajustes] if fonte else None,
        ]
        return hashlib.sha256(json.dumps(corpo, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]

    def aprendiz(self, cap: str) -> No | None:
        """A única peça que aprende, quando há só uma. É ela que o teste de métodos troca."""
        from arqueia.dominio.blocos import METODOS_SERIE, METODOS_TABELA

        l = [p for p, _ in self.pecas(cap) if p.tipo in METODOS_TABELA + METODOS_SERIE]
        return l[0] if len(l) == 1 else None

    # ------------------------------------------------------------ conferência
    def problemas(self, cap: str) -> list[dict[str, Any]]:
        """``conserto``: os ajustes que resolvem, quando há um só jeito óbvio."""
        c, fam = self.no(cap), FAMILIAS[self.familia(cap)]
        out: list[dict[str, Any]] = []

        def falta(no: str, texto: str, conserto: dict[str, Any] | None = None) -> None:
            out.append({"no": no, "texto": texto, **({"conserto": conserto} if conserto else {})})

        self._conferir_fora(c, fam, falta)
        filhos = self.filhos(cap)
        for t in (fam.primeira, fam.ultima):
            n = sum(p.tipo == t for p in filhos)
            if n != 1:
                falta(cap, f"Falta a peça {BLOCOS[t].nome}." if n == 0 else f"Só pode haver uma peça {BLOCOS[t].nome}.")
        if out or fam.id == "equipe":  # quem confere os caminhos de uma equipe é ela
            return out
        try:
            pecas = self.pecas(cap)
        except ErroArqueia as e:
            return [{"no": cap, "texto": e.mensagem}]
        if fam.primeira not in {p.tipo for p, _ in pecas}:
            falta(cap, f"{BLOCOS[fam.primeira].nome} não chega até {BLOCOS[fam.ultima].nome}. Ligue as peças.")
        for p, de in pecas:
            if not de and p.tipo != fam.primeira and p.bloco.sai != "apoio":
                falta(p.id, f"{p.rotulo} não recebe nada. Ligue uma peça à entrada.")
            for q in de:
                if self.no(q).bloco.sai not in p.bloco.entra:
                    falta(p.id, f"{self.no(q).rotulo} não pode ser ligado a {p.rotulo}.")
        if fam.id == "texto" and not out:
            self._conferir_texto(pecas, falta)
            for r in conferir(c.params):
                falta(cap, r)
        return out

    def _conferir_fora(self, c: No, fam: Any, falta: Any) -> None:
        """O que chega de fora à cápsula: os dados de um modelo ou o núcleo de um agente."""
        if fam.id == "agente" and (n := self.nucleo(c.id)) and n.tipo == "llm" and not str(n.params["modelo"]).strip():
            falta(n.id, f"Escolha qual modelo {n.rotulo} usa. Ele é o núcleo de {c.rotulo}.")
        if not fam.fontes:
            return
        fonte = self.fonte(c.id)
        if fonte is None:
            falta(c.id, f"{c.rotulo} não tem com o que aprender. Ligue a ele {BLOCOS[fam.fontes[0]].nome}.")
        elif "arquivo" in fonte.params and not fonte.params["arquivo"]:
            falta(c.id, f"{fonte.rotulo} ainda está sem dados. {'Crie os exemplos em Detalhes.' if fonte.tipo == 'decisoes' else 'Clique no bloco e escolha um arquivo.'}")
        elif c.params.get("partida") == "ajuste" and not c.params.get("base"):
            falta(c.id, "Fine-tuning continua de um modelo pronto. Escolha de qual, em Continuar de.")

    def _conferir_texto(self, pecas: list[tuple[No, list[str]]], falta: Any) -> None:
        d = next((int(p.params["d"]) for p, _ in pecas if p.tipo == "embedding"), 0)
        rot = any(p.tipo == "embedding" and p.params["posicao"] == "rotativa" for p, _ in pecas)
        for p, _ in pecas:
            if p.tipo == "atencao":
                h = int(p.params["cabecas"])
                ok = max((q for q in range(1, h + 1) if d % q == 0 and (not rot or (d // q) % 2 == 0)), default=0)
                if d % h:
                    falta(p.id, f"{d} números não se dividem igualmente entre {h} cabeças." + (f" Use {ok}." if ok else ""), {"cabecas": ok} if ok else None)
                elif rot and (d // h) % 2:
                    falta(p.id, "Com a ordem rotativa, cada cabeça precisa de uma quantidade par de números." + (f" Use {ok} cabeças." if ok else ""), {"cabecas": ok} if ok else None)


def ordenar(entra: dict[str, list[str]]) -> list[str]:
    """Ordem topológica estável. Recusa voltas."""
    feitos: list[str] = []
    marca: dict[str, int] = {}

    def ir(i: str) -> None:
        if marca.get(i) == 2:
            return
        if marca.get(i) == 1:
            raise ErroArqueia("Há uma volta sem fim nas ligações. Remova uma delas.")
        marca[i] = 1
        for q in entra[i]:
            ir(q)
        marca[i] = 2
        feitos.append(i)

    for i in entra:
        ir(i)
    return feitos
