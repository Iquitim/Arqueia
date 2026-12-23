"""A parte que se repete: a ordem do arquivo, os prompts e a equipe em Python comum. Cada framework troca o que tem de próprio."""

from __future__ import annotations

import json
import re
import sys

from arqueia.equipe.contrato import Condicao, Relacao
from arqueia.frameworks.contrato import Agente, Desenho, Llm, Tradutor
from arqueia.frameworks.mapa import Folha, entre_aspas, quebrar


def texto(t: str) -> str:
    return json.dumps(t, ensure_ascii=False)


def prompt(a: Agente) -> str:
    """O nome da constante que guarda o prompt de sistema."""
    return a.var.upper() if a.var.upper() != a.var else f"PROMPT_{a.var}"


def condicao(c: Condicao | None) -> str:
    if c is None:
        return "None"
    return '("senao", "")' if c.op == "senao" else f"({texto('contem' if c.op == 'opcao' else c.op)}, {texto(c.valor)})"


class Comum(Tradutor):
    assincrono = False  # as falas com o agente são corrotinas
    colega_nativo = False  # um agente já pode ser ferramenta de outro
    passagem_nativa = False
    fluxo_no_prompt = False  # no fluxo nativo, o agente recebe a conversa como ela é, sem a tarefa dele
    fluxo_nativo: tuple[str, ...] = ()  # as formas que o framework sabe cumprir com peças dele

    # -------------------------------------------------------- o que cada um diz
    def importar(self, d: Desenho) -> list[str]:
        raise NotImplementedError

    def modelo(self, l: Llm) -> str:
        raise NotImplementedError

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        raise NotImplementedError

    def perguntar(self, d: Desenho) -> str:
        """O código da função ``perguntar(agente, texto)``, que devolve a resposta em texto."""
        raise NotImplementedError

    def ferramenta(self, nome: str) -> str:
        return f"ferramentas.{nome}"

    def funcao_local(self, nome: str) -> str:
        """Uma função deste arquivo entregue ao agente como ferramenta."""
        return nome

    def colega(self, a: Agente) -> str:
        """O agente ``a``, como ferramenta de outro."""
        return f"perguntar_{a.var}"

    def antes_dos_agentes(self, d: Desenho, f: Folha) -> None:
        """O que os agentes precisam que já exista."""

    def nativo(self, d: Desenho, f: Folha) -> None:
        """A forma da equipe, com as peças do framework. Só é chamado para o que está em ``fluxo_nativo`` ou ``passagem_nativa``."""
        raise NotImplementedError

    # -------------------------------------------------------- escolhas
    def ordem(self, d: Desenho) -> list[Agente]:
        return d.em_ordem

    def parte_no_prompt(self, d: Desenho, a: Agente) -> bool:
        """Quando o recado entre os agentes é do framework, a tarefa de cada um vai no prompt."""
        return (self.usa_nativo(d) and (d.passam or self.fluxo_no_prompt)) or (self.colega_nativo and any(r.tipo == "consulta" and r.para == a.id for r in d.relacoes))

    def usa_nativo(self, d: Desenho) -> bool:
        if d.passam:
            return self.passagem_nativa and passagem_simples(d)
        qual = "sequencia" if d.fila is not None else "grafo"
        return qual in self.fluxo_nativo and not (d.fila is not None and len(d.fila) == 1)

    def sistema(self, d: Desenho, a: Agente) -> str:
        """A expressão do prompt de sistema."""
        partes = [prompt(a), "REGRAS"] + (["EQUIPE"] if len(d.agentes) > 1 else []) + (["CHEFE"] if d.de(a.id, "consulta") else [])
        return " + ".join(partes)

    def instrucoes(self, d: Desenho, a: Agente) -> str:
        papel = f"Você é {a.nome}." + (f" A sua função: {a.funcao}" if a.funcao else "")
        parte = f"\n\nA sua parte: {a.tarefa}" if a.tarefa and self.parte_no_prompt(d, a) else ""
        return f"{papel}\n\n{a.instrucoes}".strip() + parte

    # -------------------------------------------------------- o arquivo
    def escrever(self, d: Desenho, f: Folha) -> None:
        nativo = self.usa_nativo(d)
        oque = "um agente" if d.forma == "sozinho" else "uma equipe de agentes"
        f(f'{entre_aspas(f"{d.nome}: {oque} com {self.nome}.")[:-3]}\n\nUso: python equipe.py "escreva aqui o seu pedido"\n"""', d.no)
        f.pular()
        corpo = Folha()
        self._corpo(d, corpo, nativo)
        self._importacoes(d, f, corpo.texto)
        f.pular()
        f.linhas += corpo.linhas
        f.arrumar()

    def _importacoes(self, d: Desenho, f: Folha, corpo: str) -> None:
        linhas = _juntar(["import os", "import sys", *(["import asyncio"] if self.assincrono else []), "from dotenv import load_dotenv", *self.importar(d)])
        for l in linhas:
            if _padrao(l):
                f(l)
        f.pular()
        if self.ambiente:
            f("# Sem telemetria. Precisa vir antes de importar o framework.")
            for k, v in self.ambiente.items():
                f(f"os.environ.setdefault({texto(k)}, {texto(v)})")
            f.pular()
        for l in linhas:
            if not _padrao(l):
                f(l)
        f.pular()
        sem_textos = re.sub(r'""".*?"""|"[^"\n]*"|#[^\n]*', '""', corpo, flags=re.S)
        if "ferramentas." in sem_textos:
            f("import ferramentas")
        for modulo, nomes in (("caminhos", ("abertos", "percorrer", "vale")), ("conversa", ("CHEFE", "EQUIPE", "REGRAS", "juntar", "mensagem", "passar", "pedido_atual", "seguir_passagens"))):
            if usa := [n for n in nomes if re.search(rf"\b{n}\b", sem_textos) and f"def {n}(" not in sem_textos]:
                f(f"from {modulo} import {', '.join(usa)}")
        f.pular()
        f("load_dotenv()")
        if self.assincrono:
            f("LACO = asyncio.new_event_loop()  # um só para todas as conversas")

    def _corpo(self, d: Desenho, f: Folha, nativo: bool) -> None:
        f.titulo("Modelo de linguagem" if len(d.llms) == 1 else "Modelos de linguagem")
        for l in d.llms:
            f(self.modelo(l), l.no, *(a.no for a in d.agentes if a.llm == l.var))
        f.pular(2)
        f(self.perguntar(d))
        f.titulo("Agente" if len(d.agentes) == 1 else "Agentes")
        consultados = {q.id for a in d.agentes for q in d.de(a.id, "consulta")}
        if d.passam and not (nativo and self.passagem_nativa):
            for a in d.agentes:
                if any(r.tipo == "passa" and r.para == a.id for r in d.relacoes):
                    self._passar(d, a, f)
        self.antes_dos_agentes(d, f)
        for a in self.ordem(d):
            f.pular()
            f(f"{prompt(a)} = {entre_aspas(self.instrucoes(d, a))}", *a.blocos)
            f.pular()
            self.agente(d, a, self.ferramentas_de(d, a, nativo), f)
            if a.id in consultados and not self.colega_nativo:
                self._pergunta(d, a, f)
        f.pular(2)
        f.titulo("Como a equipe trabalha" if len(d.agentes) > 1 else "Conversa")
        if nativo:
            self.nativo(d, f)
        else:
            self._em_python(d, f)
        f.pular(2)
        f('if __name__ == "__main__":')
        f('    print(conversar(" ".join(sys.argv[1:]) or input("Escreva o seu pedido: ")))')

    def ferramentas_de(self, d: Desenho, a: Agente, nativo: bool) -> list[str]:
        t = [self.ferramenta(n) for n in a.ferramentas]
        t += [self.colega(q) if self.colega_nativo else self.funcao_local(self.colega(q)) for q in d.de(a.id, "consulta")]
        if not (nativo and self.passagem_nativa):
            t += [self.funcao_local(f"passar_para_{q.var}") for q in d.de(a.id, "passa")]
        return t

    def _pergunta(self, d: Desenho, a: Agente, f: Folha) -> None:
        """Um colega como ferramenta: o pedido original da pessoa vai junto da pergunta."""
        s, w = ("async ", "await ") if self.assincrono else ("", "")
        f.pular(2)
        blocos = (*a.blocos, *(r.de for r in d.relacoes if r.tipo == "consulta" and r.para == a.id))
        f(f"{s}def perguntar_{a.var}(pergunta: str) -> str:", *blocos)
        f(f"    {_doc(f'Pergunta a {a.nome}, um colega de equipe. {a.descricao}', 'pergunta', 'a pergunta completa, com todos os dados de que o colega precisa')}", *blocos)
        tarefa = f", tarefa={texto(a.tarefa)}" if a.tarefa else ""
        f(f"    return {w}perguntar({a.var}, mensagem(pedido_atual.get(), pergunta=pergunta{tarefa}))", *blocos)
        f.pular(2)

    def _passar(self, d: Desenho, a: Agente, f: Folha) -> None:
        blocos = (*a.blocos, *(r.de for r in d.relacoes if r.tipo == "passa" and r.para == a.id))
        f.pular(2)
        f(f"def passar_para_{a.var}(motivo: str) -> str:", *blocos)
        f(f"    {_doc(f'Entrega a conversa a {a.nome}, que passa a responder à pessoa. {a.descricao}', 'motivo', 'por que o pedido é assunto dele')}", *blocos)
        f(f"    return passar({texto(a.nome)}, motivo)", *blocos)
        f.pular(2)

    # -------------------------------------------------------- a equipe em Python comum
    def _esperar(self, chamada: str) -> str:
        return f"LACO.run_until_complete({chamada})" if self.assincrono else chamada

    def _em_python(self, d: Desenho, f: Folha) -> None:
        if d.passam and passagem_simples(d):
            self._quem_e_quem(d, f)
            a = d.entrada[0]
            f("def conversar(pedido: str) -> str:", d.no)
            f("    pedido_atual.set(pedido)")
            t = f"mensagem(pedido, tarefa={texto(a.tarefa)})" if a.tarefa else "pedido"
            f(f"    return seguir_passagens(trabalhar, {texto(a.nome)}, {t})", *a.blocos)
        elif not d.passam and d.fila is not None:
            self._em_linha(d, d.fila, f)
        else:
            self._em_grafo(d, f)

    def _quem_e_quem(self, d: Desenho, f: Folha) -> None:
        f("AGENTES = {")
        for a in d.agentes:
            f(f"    {texto(a.nome)}: {a.var},", *a.blocos)
        f("}")
        if d.passam:
            f.pular(2)
            f("def trabalhar(quem: str, texto: str) -> str:")
            f(f"    return {self._esperar('perguntar(AGENTES[quem], texto)')}")
        f.pular(2)

    def _em_linha(self, d: Desenho, fila: list[Agente], f: Folha) -> None:
        f("def conversar(pedido: str) -> str:", d.no)
        if d.relacoes and any(r.tipo == "consulta" for r in d.relacoes) and not self.colega_nativo:
            f("    pedido_atual.set(pedido)")
        antes: Agente | None = None
        for i, a in enumerate(fila):
            args = ["pedido"] + ([f"[({texto(antes.nome)}, resposta)]"] if antes else []) + ([f"tarefa={texto(a.tarefa)}"] if a.tarefa else [])
            m = f"mensagem({', '.join(args)})" if len(args) > 1 else "pedido"
            f(f"    {'return' if i == len(fila) - 1 else 'resposta ='} {self._esperar(f'perguntar({a.var}, {m})')}", *a.blocos)
            antes = a

    def _em_grafo(self, d: Desenho, f: Folha) -> None:
        self._quem_e_quem(d, f)
        tarefas = [a for a in d.agentes if a.tarefa]
        if tarefas:
            f("TAREFAS = {")
            for a in tarefas:
                f(f"    {texto(a.nome)}: {texto(a.tarefa)},", a.id)
            f("}")
        f("# De quem, para quem, em que condição e quantas voltas.")
        f("CAMINHOS = [")
        for r in d.fluxo:
            f(f"    ({ponta(d, r.de)}, {ponta(d, r.para)}, {condicao(r.se)}, {r.voltas}),", r.de, r.para)
        f("]")
        f.pular(2)
        f("def vez_de(quem: str, respostas: list) -> str:")
        t = "mensagem(pedido_atual.get(), respostas" + (', TAREFAS.get(quem, "")' if tarefas else "") + ")"
        f(f"    return {f'seguir_passagens(trabalhar, quem, {t})' if d.passam else self._esperar(f'perguntar(AGENTES[quem], {t})')}")
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        f("    pedido_atual.set(pedido)")
        f("    return juntar(percorrer(CAMINHOS, vez_de, pedido))")


def ponta(d: Desenho, i: str) -> str:
    return texto(i if i in ("inicio", "fim") else d.agente(i).nome)


def passagem_simples(d: Desenho) -> bool:
    """A conversa entra por um agente só, e dali em diante só muda de mãos."""
    return len(d.entrada) == 1 and not any(r.de != "inicio" and r.para != "fim" for r in d.fluxo)


def destinos(d: Desenho, i: str) -> list[Relacao]:
    return [r for r in d.fluxo if r.de == i]


def _padrao(linha: str) -> bool:
    return linha.split()[1].split(".")[0] in sys.stdlib_module_names


def _juntar(linhas: list[str]) -> list[str]:
    """Um ``from`` só por módulo, e tudo em ordem."""
    de: dict[str, set[str]] = {}
    for l in linhas:
        if l.startswith("from "):
            m, _, nomes = l[5:].partition(" import ")
            de.setdefault(m, set()).update(nomes.split(", "))
    return sorted({l for l in linhas if l.startswith("import ")}) + [f"from {m} import {', '.join(sorted(n))}" for m, n in sorted(de.items())]


def _doc(como: str, param: str, explica: str) -> str:
    return f"{entre_aspas(como)[:-3]}\n\n    Args:\n        {param}: {explica}\n    \"\"\""


def chamada(antes: str, args: list[str], f: Folha, *blocos: str) -> None:
    """``agente = Agent(...)``, em uma linha ou com um argumento em cada."""
    f(quebrar(args, antes, ")"), *blocos)
