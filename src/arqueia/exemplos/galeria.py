"""Os exemplos prontos. Cada um monta um projeto completo, já com os modelos treinados."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import TYPE_CHECKING, Any

from arqueia.armazenamento import arquivos as aq
from arqueia.dominio.blocos import BLOCOS, FAMILIAS
from arqueia.dominio.entradas import MAX_CELULA_TEXTO
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.exemplos import dados, equipes
from arqueia.familias.midia import pedacos as md
from arqueia.servico import entrada, leitura

if TYPE_CHECKING:
    from arqueia.servico.laboratorio import Laboratorio

PECA = (160, 52, 26, 24)


class Mesa:
    """Monta um grafo com poucas palavras."""

    def __init__(self, lab: Laboratorio, pid: str) -> None:
        self.lab, self.pid, self.g, self.k, self.prontos = lab, pid, Grafo(), 0, []

    def no(self, tipo: str, x: float, y: float, titulo: str | None = None, dentro: str | None = None, /, **p: Any) -> str:
        self.k += 1
        self.g.nos.append(No(id=f"n{self.k}", tipo=tipo, x=x, y=y, nome=titulo, pai=dentro, params={**BLOCOS[tipo].params, **p}))
        return f"n{self.k}"

    def liga(self, para: str, *de: str) -> None:
        self.g.fios += [Fio(de=d, para=para) for d in de]

    def cap(self, familia: str, x: float, y: float, nome: str, pecas: list[Any] | None = None, treinado: str | None = None, **p: Any) -> str:
        """``pecas``: tipos, ou pares (tipo, ajustes), ligados em sequência."""
        f = FAMILIAS[familia]
        c = self.no(f.capsula, x, y, nome, **p)
        antes, por = None, 4 if len(pecas or f.receita) > 5 else 3
        for i, q in enumerate(pecas or f.receita):
            tipo, ps = q if isinstance(q, tuple) else (q, {})
            n = self.no(tipo, 20 + (i % por) * (PECA[0] + PECA[2]), 60 + (i // por) * (PECA[1] + PECA[3] + 10), None, c, **ps)
            if antes:
                self.liga(n, antes)
            antes = n
        if treinado:
            self.prontos.append((c, treinado))
        return c

    def tabela(self, x: float, y: float, nome: str, t: Any, tipo: str = "tabela", **p: Any) -> str:
        return self.no(tipo, x, y, nome, arquivo=entrada.guardar_tabela(self.lab.dep, self.pid, t), **p)

    def textos(self, x: float, y: float, nome: str, texto: str, separador: str = "") -> str:
        return self.no("textos", x, y, nome, arquivo=self.lab.dep.guardar_dado(self.pid, texto.encode(), "txt"), separador=separador)

    def midia(self, x: float, y: float, nome: str, qual: str) -> str:
        return self.no("midia", x, y, nome, arquivo=entrada.guardar_midia(self.lab.dep, self.pid, *midia_pronta(qual)), quer={"desenhos": "imagem", "sons": "som", "videos": "video"}[qual])

    def decisor(self, x: float, y: float, agente: str, qual: str) -> None:
        """O núcleo do agente: um SLM que aprendeu com exemplos feitos a partir do que está ligado. Os exemplos acompanham o programa."""
        f = _pasta() / f"decisoes-{qual}.npz"
        arq = self.lab.dep.guardar_dado(self.pid, f.read_bytes(), "npz") if f.is_file() else None
        dado = self.no("decisoes", x, y + 23, "Exemplos de decisão", arquivo=arq)
        slm = self.cap("texto", x + 290, y, "Decisor", [("tokenizador", {"contexto": 24, "vocabulario": 900}), ("embedding", {"d": 48, "posicao": "rotativa"}), "atencao", "densa", "norma", "proxima"], f"decisor-{qual}", passos=300, lote=32, taxa=3)
        self.liga(slm, dado)
        self.liga(agente, slm)

    def dentro(self, cap: str, tipo: str) -> str:
        return next(n.id for n in self.g.nos if n.pai == cap and n.tipo == tipo)


def dado_pronto(lab: Laboratorio, pid: str, qual: str) -> tuple[str, str, str]:
    """(tipo do bloco, arquivo guardado, nome)."""
    if qual == "texto":
        return "textos", lab.dep.guardar_dado(pid, dados.historias().encode(), "txt"), "Histórias curtas"
    if qual == "instrucao":
        return "textos", entrada.guardar_tabela(lab.dep, pid, _estilos()), "Avisos em quatro estilos"
    nome, rotulo = {"imagem": ("desenhos", "Formas coloridas"), "som": ("sons", "Efeitos curtos"), "video": ("videos", "Bolas em movimento")}[qual]
    return "midia", entrada.guardar_midia(lab.dep, pid, *midia_pronta(nome)), rotulo


FAZ_MIDIA = {"desenhos": dados.desenhos, "sons": dados.sons, "videos": dados.videos}


def _pasta() -> Any:
    return files("arqueia.exemplos") / "treinados"


PROMPT = "Você é o assistente da {onde}. Ajude a equipe a decidir o dia.\n- Responda em português, em poucas frases.\n- Use as ferramentas para obter números e nunca invente dados.\n- Se faltar informação, pergunte."


def midia_pronta(qual: str) -> tuple[dict[str, Any], Any]:
    """Os tokens já cortados acompanham o programa: cortar de novo levaria segundos e daria no mesmo."""
    f = _pasta() / f"{qual}-dados.npz"
    if f.is_file():
        d = aq.desempacotar(f.read_bytes())
        return json.loads(str(d["desc"])), d["seq"]
    return md.importar(FAZ_MIDIA[qual]())


# ---------------------------------------------------------------- receitas
def _transformer(d: int, blocos: int, cabecas: int = 4, modo: str = "palavra", contexto: int = 32, vocab: int = 800, posicao: str = "aprendida", norma: str = "antes") -> list[Any]:
    corpo = [q for _ in range(blocos) for q in (("atencao", {"cabecas": cabecas, "norma": norma}), ("densa", {"norma": norma}))]
    return [("tokenizador", {"modo": modo, "contexto": contexto, "vocabulario": vocab}), ("embedding", {"d": d, "posicao": posicao}), *corpo, "norma", "proxima"]


def central(m: Mesa) -> None:
    av = m.textos(0, 8, "Avisos antigos", dados.avisos(), "Mensagem:")
    his = m.tabela(0, 128, "Entregas passadas", dados.entregas_passadas())
    hoje = m.tabela(0, 248, "Pedidos de hoje", dados.pedidos_de_hoje())
    mov = m.tabela(0, 368, "Movimento diário", dados.movimento(), "serie", valor="pedidos", data="dia")
    red = m.cap("texto", 290, 0, "Redator de avisos", _transformer(48, 2, contexto=56, posicao="rotativa"), "avisos", passos=1500)
    ris = m.cap("tabela", 290, 120, "Risco de atraso", ["colunas", ("floresta", {"arvores": 40}), "decisao"], alvo="atrasou")
    dem = m.cap("serie", 290, 360, "Demanda da semana", ["historico", "ciclo", "suave", "prever"])
    ap = m.no("aplicar", 610, 180, foco="sim")
    es = m.no("escolher", 910, 120, "Entregar primeiro", valor="atrasou: chance de sim", custo="minutos", limite=240)
    ro = m.no("rota", 1210, 60, "Rota do dia")
    ec = m.no("escrever", 910, 0, "Avisar clientes", comeco="Cliente: {cliente}. Região: {região}. Horário: 18h. Risco: alto. Mensagem:", confere="cliente, região", filtro="atrasou: chance de sim", corte=50)
    eq = m.no("dimensionar", 610, 370, "Entregadores", cada=38)
    ag = m.cap("agente", 1210, 210, "Assistente", instrucoes=PROMPT.format(onde="central de entregas"))
    co = m.dentro(ag, "condutor")
    me = m.no("memoria", 20, 146, None, ag, itens=["Segunda é dia de inventário"])
    gr = m.no("conhecimento", 206, 146, None, ag, fatos=[["Norte", "é atendido por", "Carla"], ["Sul", "é atendido por", "Bruno"], ["Leste", "é atendido por", "Bruno"], ["Bruno", "dirige", "a van azul"], ["Carla", "dirige", "a moto"]])
    m.liga(co, me, gr)
    m.liga(red, av)
    m.liga(ris, his)
    m.liga(dem, mov)
    m.liga(ap, hoje, ris)
    m.liga(es, ap)
    m.liga(ro, es)
    m.liga(ec, ap, red)
    m.liga(eq, dem)
    m.liga(ag, ap, ro, eq, ris, dem, red)
    m.decisor(610, 490, ag, "central")


def licao(m: Mesa) -> None:
    t = m.textos(0, 23, "Histórias curtas", dados.historias())
    c = m.cap("texto", 290, 0, "Contador de histórias", _transformer(64, 2, contexto=48, posicao="rotativa"), "historias", passos=3000, taxa=6)
    m.liga(c, t)


def estilos(m: Mesa) -> None:
    t = m.no("textos", 0, 23, "Avisos em quatro estilos", arquivo=entrada.guardar_tabela(m.lab.dep, m.pid, _estilos()))
    c = m.cap("texto", 290, 0, "Redator com estilo", _transformer(64, 2, contexto=72, posicao="rotativa"), "estilos", passos=3000, prompt="formal")
    m.liga(c, t)


def _estilos() -> Tabela:
    return Tabela.de_dicts(dados.estilos(), MAX_CELULA_TEXTO)


def metodos(m: Mesa) -> None:
    h = m.tabela(0, 380, "Entregas passadas", dados.entregas_passadas())
    c = m.no("comparar", 640, 370)
    for i, (nome, ps) in enumerate((("Árvore", ["arvore"]), ("Floresta", ["floresta"]), ("Árvores em sequência", ["boosting"]), ("Bayes", ["bayes"]), ("Vizinhos", ["escala", ("vizinhos", {"k": 21})]), ("Regressão", ["escala", "linear"]), ("Rede neural", ["escala", "rede"]))):
        q = m.cap("tabela", 290, i * 120, nome, ["colunas", *ps, "decisao"], alvo="atrasou")
        m.liga(q, h)
        m.liga(c, q)


def previsoes(m: Mesa) -> None:
    h = m.tabela(0, 320, "Movimento diário", dados.movimento(), "serie", valor="pedidos", data="dia")
    c, e = m.no("comparar", 640, 250), m.no("dimensionar", 640, 400, "Entregadores", cada=38)
    for i, (nome, ps) in enumerate((("Repetir a semana", ["semana"]), ("Ajuste contínuo", ["ciclo", "suave"]), ("Tendência", ["ciclo", "tendencia"]), ("Combinar dias", ["ciclo", "autorreg"]), ("Floresta no tempo", ["ciclo", "floresta_serie"]), ("Copo de provas", ["ciclo", "provas"]))):
        q = m.cap("serie", 290, i * 120, nome, ["historico", *ps, "prever"])
        m.liga(q, h)
        m.liga(c, q)
        if nome == "Ajuste contínuo":
            m.liga(e, q)


def lebre(m: Mesa) -> None:
    h = m.tabela(0, 260, "Vendas da loja", dados.loja(), "serie", valor="vendas", data="dia")
    c, e = m.no("comparar", 640, 230), m.no("dimensionar", 640, 390, "Atendentes", recurso="pessoas", cada=20)
    for i, (nome, ps) in enumerate((("LEBRE", ["lebre"]), ("LEBRE sem outras colunas", [("lebre", {"fora": ["procura", "anúncios", "dólar"]})]), ("Holt-Winters", ["holtwinters"]), ("ARIMA", ["ciclo", "arima"]), ("Árvores em sequência", ["ciclo", "boosting_serie"]))):
        q = m.cap("serie", 290, i * 120, nome, ["historico", *ps, "prever"])
        m.liga(q, h)
        m.liga(c, q)
        if not i:
            m.liga(e, q)


def preco(m: Mesa) -> None:
    h = m.tabela(0, 60, "Imóveis vendidos", dados.imoveis())
    r = m.cap("tabela", 290, 0, "Regressão", ["colunas", "escala", "linear", "decisao"], alvo="preço")
    b = m.cap("tabela", 290, 130, "Árvores em sequência", ["colunas", ("boosting", {"rodadas": 120, "prof": 3}), "decisao"], alvo="preço")
    c = m.no("comparar", 640, 60)
    m.liga(r, h)
    m.liga(b, h)
    m.liga(c, r, b)


def oficina(m: Mesa) -> None:
    t = m.tabela(0, 100, "Tarefas do dia", dados.tarefas())
    e = m.no("escolher", 300, 0, "O que cabe no dia", valor="importância", custo="minutos", limite=900)
    d = m.no("distribuir", 620, 0, "Quem faz o quê", tempo="minutos", pessoas=3)
    r = m.no("rota", 300, 190, "Por onde passar")
    a = m.cap("agente", 940, 80, "Assistente", instrucoes=PROMPT.format(onde="oficina"))
    m.liga(e, t)
    m.liga(d, e)
    m.liga(r, t)
    m.liga(a, e, d, r)
    m.decisor(300, 320, a, "oficina")


def clientes(m: Mesa) -> None:
    his, hoje = m.tabela(0, 60, "Quem já saiu ou ficou", dados.clientes_passados()), m.tabela(0, 200, "Clientes de agora", dados.clientes_de_agora())
    ris = m.cap("tabela", 290, 40, "Risco de saída", ["colunas", "escala", "linear", "decisao"], alvo="saiu")
    ap = m.no("aplicar", 610, 130, foco="sim")
    co = m.no("calcular", 900, 130, "Quanto está em jogo", nome="em jogo", formula="{saiu: chance de sim} / 100 * {mensalidade} * 12")
    re = m.no("regras", 1190, 20, "O que fazer", nome="ação", senao="acompanhar", regras=[
        {"coluna": "saiu: chance de sim", "op": ">=", "valor": "60", "resposta": "ligar hoje"},
        {"coluna": "reclamações", "op": ">=", "valor": "3", "resposta": "resolver a reclamação"},
        {"coluna": "saiu: chance de sim", "op": ">=", "valor": "30", "resposta": "mandar mensagem"},
    ])
    rs = m.no("resumir", 1480, 20, "Trabalho por ação", grupo="ação", conta="somar", coluna="em jogo")
    es = m.no("escolher", 1190, 230, "Quem recebe oferta", valor="em jogo", custo="custo da oferta", limite=600, grupo="plano", por_grupo=4)
    ag = m.cap("agente", 1480, 220, "Assistente", instrucoes=PROMPT.format(onde="área de clientes"))
    m.liga(ris, his)
    m.liga(ap, hoje, ris)
    m.liga(co, ap)
    m.liga(re, co)
    m.liga(rs, re)
    m.liga(es, co)
    m.liga(ag, re, es, ris)
    m.decisor(900, 360, ag, "clientes")


def combinar(m: Mesa) -> None:
    o = m.tabela(0, 0, "Ofertas recebidas", dados.ofertas())
    f = m.no("filtrar", 300, 0, "Chega a tempo", condicoes=[{"coluna": "prazo", "op": "<=", "valor": "8"}], ordenar="preço", ordem="menor")
    c = m.no("escolher", 600, 0, "Comprar gastando menos", objetivo="min", valor="quilos", custo="preço", minimo=500, grupo="fornecedor", por_grupo=2)
    r = m.no("resumir", 900, 0, "Total por fornecedor", grupo="fornecedor", conta="somar", coluna="preço")
    a = m.tabela(0, 170, "Interesse em cada projeto", dados.afinidades())
    p = m.no("pares", 300, 170, "Quem fica com o quê", a="pessoa", b="projeto", valor="interesse")
    d = m.no("dimensionar", 600, 170, "Caixas para o transporte", recurso="caixas", cada=25, coluna="quilos")
    m.liga(f, o)
    m.liga(c, f)
    m.liga(r, c)
    m.liga(p, a)
    m.liga(d, c)


def _midia(dado: str, nome_dado: str, nome: str, d: int, passos: int, qual: str) -> Any:
    def f(m: Mesa) -> None:
        t = m.midia(0, 23, nome_dado, dado)
        c = m.cap("texto", 290, 0, nome, _transformer(d, 2), qual, passos=passos)
        m.liga(c, t)

    return f


EXEMPLOS: dict[str, tuple[str, str, str, str, Any]] = {
    "central": ("Central de entregas", "caminhao", "Do dado à decisão", "Prevê atrasos, escolhe o que sai primeiro, traça a rota, avisa clientes e conversa com você.", central),
    "licao": ("Por dentro do Transformer", "atencao", "Texto", "Um contador de histórias pequeno, feito para ser aberto e desmontado, com cada conta à vista.", licao),
    "estilos": ("Um texto, quatro estilos", "fala", "Texto", "O prompt de sistema diz o estilo, e o mesmo aviso sai formal, informal, curto ou animado. Mostra como um SLM aprende a seguir instruções.", estilos),
    "metodos": ("Sete métodos, a mesma tabela", "comparar", "Tabela", "Árvore, floresta, árvores em sequência, Bayes, vizinhos, regressão e rede neural na mesma prova.", metodos),
    "preco": ("Estimar o preço de um imóvel", "linha", "Tabela", "Uma soma de pesos contra árvores que se corrigem. Quando vale a pena complicar?", preco),
    "previsoes": ("Seis jeitos de prever", "serie", "Série", "Da ideia mais simples à floresta, prevendo os mesmos dias.", previsoes),
    "lebre": ("A LEBRE e as outras colunas", "lebre", "Série", "Seis anos de vendas. Um método que aprende enquanto prevê descobre quais colunas ajudam, e é comparado aos clássicos.", lebre),
    "clientes": ("Clientes que podem sair", "pessoa", "Do dado à decisão", "Prevê quem vai cancelar, calcula quanto está em jogo, decide a ação e escolhe quem recebe oferta dentro do orçamento.", clientes),
    "combinar": ("Comprar e combinar", "pares", "Pesquisa operacional", "Atinge a meta gastando menos e forma as melhores duplas. Só otimização, sem modelo.", combinar),
    "oficina": ("Planejar o dia", "plano", "Pesquisa operacional", "Escolher tarefas, dividir entre pessoas e montar a rota, sem nenhum modelo treinado.", oficina),
    "equipe": ("Uma equipe na central", "pessoa", "Equipe de agentes", "Um supervisor decide quem responde: um agente cuida das entregas e outro das pessoas. Três SLMs pequenos, sem LLM.", equipes.supervisor),
    "manha": ("O resumo da manhã", "recorrente", "Equipe de agentes", "Três agentes em sequência, cada um com a sua parte: a demanda, a escala e o que sai primeiro.", equipes.sequencia),
    "retencao": ("Cada cliente, um caminho", "caminhos", "Equipe de agentes", "Um grafo com condição: quem tem risco alto de sair vai para a oferta, e os outros, para o acompanhamento.", equipes.grafo),
    "desenhos": ("Criar desenhos", "imagem", "Imagem", "O mesmo Transformer dos textos, aprendendo a pintar quadradinho por quadradinho.", _midia("desenhos", "Formas coloridas", "Desenhista", 48, 900, "desenhos")),
    "sons": ("Criar sons", "fala", "Som", "Subidas, descidas, sirenes e bipes, escritos em fatias de som.", _midia("sons", "Efeitos curtos", "Sonoplasta", 48, 700, "sons")),
    "videos": ("Criar vídeos", "tocar", "Vídeo", "Oito quadros minúsculos. Para acertar, ele precisa entender movimento.", _midia("videos", "Bolas em movimento", "Animador", 48, 700, "videos")),
}


def lista() -> list[dict[str, str]]:
    return [{"id": k, "nome": n, "icone": i, "tema": t, "como": c} for k, (n, i, t, c, _) in EXEMPLOS.items()]


def abrir(lab: Laboratorio, qual: str, nome: str = "") -> str:
    return montar(lab, qual, nome)[0]


def montar(lab: Laboratorio, qual: str, nome: str = "") -> tuple[str, Mesa]:
    if qual not in EXEMPLOS:
        raise ErroArqueia("Este exemplo não existe.")
    pid = lab.dep.criar(nome or EXEMPLOS[qual][0])
    try:
        m = Mesa(lab, pid)
        EXEMPLOS[qual][4](m)
        lab.dep.gravar_grafo(pid, m.g)
        g = lab.grafo(pid)
        for c, treinado in m.prontos:
            _por_treinado(lab, pid, g, c, treinado)
        for n in g.nos:
            if n.bloco.familia in ("tabela", "serie"):
                lab.modelos.salvar(pid, g, n.id)
    except Exception:
        lab.excluir(pid)
        raise
    return pid, m


def _por_treinado(lab: Laboratorio, pid: str, g: Grafo, cap: str, qual: str) -> None:
    """O treino foi feito antes, com este mesmo motor. Só vale se o desenho e os dados forem os mesmos."""
    f = _pasta() / f"{qual}.npz"
    if not f.is_file():
        return
    d = aq.desempacotar(f.read_bytes())
    r = json.loads(str(d.pop("ficha")))
    fonte = g.fonte(cap)
    assert fonte
    if r.pop("assinatura") != g.assinatura(cap):
        return
    ficha = lab.modelos._ficha(g, cap, fonte, **r, ms=round(1000 * r["medidas"]["segundos"]))
    ficha["leitura"] = leitura.ler("texto", r["medidas"], r["modelo"]["curva_prova"])
    lab.dep.guardar_versao(pid, cap, ficha, d)


__all__ = ["EXEMPLOS", "abrir", "lista"]
