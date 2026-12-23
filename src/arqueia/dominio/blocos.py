"""Catálogo único de blocos: o que recebem, o que entregam, ajustes e explicação.

A interface lê este catálogo. Nenhum bloco é descrito em outro lugar.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Any

from arqueia.dominio import receita


@dataclass(frozen=True)
class Campo:
    k: str
    nome: str
    tipo: str  # faixa, liga, escolha, coluna, colunas, texto, linha, numero, condicoes, regras, llm, ajuste
    ajuda: str = ""
    min: float = 0
    max: float = 0
    passo: float = 1
    un: str = ""
    opcoes: tuple[tuple[str, str], ...] = ()
    vazio: str = ""  # como a tela chama "nenhuma coluna escolhida"
    extra: bool = False  # aparece em "Mais ajustes"
    onde: str = ""  # "receita" ou "ficha": editado em um lugar próprio, e não no formulário


@dataclass(frozen=True)
class Bloco:
    tipo: str
    nome: str
    cat: str  # entrada, representacao, processamento, saida
    icone: str
    entra: tuple[str, ...]
    sai: str | None
    como: str
    grupo: str
    tecnico: str = ""
    em: str | None = None
    familia: str | None = None
    varias: bool = False
    aceita: tuple[str, ...] = ()
    params: dict[str, Any] = field(default_factory=dict)
    campos: tuple[Campo, ...] = ()


@dataclass(frozen=True)
class Familia:
    id: str
    nome: str
    capsula: str
    fontes: tuple[str, ...]
    primeira: str
    ultima: str
    receita: tuple[str, ...]


def faixa(k: str, nome: str, a: float, b: float, passo: float, ajuda: str, un: str = "", extra: bool = False) -> Campo:
    return Campo(k, nome, "faixa", ajuda, a, b, passo, un, extra=extra)


def liga(k: str, nome: str, ajuda: str, extra: bool = False) -> Campo:
    return Campo(k, nome, "liga", ajuda, extra=extra)


def escolha(k: str, nome: str, opcoes: list[tuple[str, str]], ajuda: str, extra: bool = False) -> Campo:
    return Campo(k, nome, "escolha", ajuda, opcoes=tuple(opcoes), extra=extra)


def coluna(k: str, nome: str, ajuda: str, vazio: str = "Escolher sozinho") -> Campo:
    return Campo(k, nome, "coluna", ajuda, vazio=vazio)


ATALHO = liga("atalho", "Conexão residual", "É o atalho da peça: soma o que entrou ao que saiu. Sem ele, a informação original se perde pelo caminho.", True)
NORMA = escolha("norma", "Normalização", [("antes", "Antes"), ("depois", "Depois"), ("sem", "Sem")], "Põe os números em uma faixa estável. Antes da peça é o mais usado hoje, e depois é o do artigo original.", True)

FONTES, MODELOS, USAR, TABELAS, DECIDIR, AGENTE = "Dados", "Modelos", "Usar modelos", "Trabalhar a tabela", "Decidir", "Agente"
P_TEXTO, P_TABELA, P_SERIE, P_AGENTE, P_EQUIPE = "Peças do SLM", "Peças de tabela", "Peças de série", "Peças do agente", "Peças da equipe"
INSTRUCOES = "Você ajuda a pessoa com os dados e modelos deste projeto. Responda em português, de forma curta. Use as ferramentas para obter números e nunca invente dados."
_B: list[Bloco] = []


def _b(tipo: str, nome: str, cat: str, icone: str, entra: str, sai: str | None, grupo: str, como: str, **x: Any) -> None:
    _B.append(Bloco(tipo, nome, cat, icone, tuple(entra.split()), sai, como, grupo, **x))


# ---------------------------------------------------------------- fontes
_b("textos", "Textos", "entrada", "texto", "", "texto", FONTES, "Os textos com que um modelo de linguagem aprende. Quanto mais parecidos com o que você quer que ele escreva, melhor.", params={"arquivo": None, "fonte": None, "separador": ""},
   campos=(Campo("separador", "Onde começa a resposta", "linha", "Opcional. Se cada linha tem uma pergunta e uma resposta, escreva aqui o que as separa, como “Mensagem:”. O modelo passa também por uma prova prática."),))
_b("tabela", "Tabela", "entrada", "tabela", "", "tabela", FONTES, "Uma planilha, com um caso por linha. Serve para ensinar um modelo ou para ser decidida por ele.", params={"arquivo": None, "fonte": None})
_b("serie", "Série", "entrada", "serie", "", "serie", FONTES, "Um valor por período, em ordem: vendas por dia, consumo por mês.", params={"arquivo": None, "fonte": None, "valor": None, "data": None},
   campos=(coluna("valor", "Coluna com o valor", "O número que você quer prever."), coluna("data", "Coluna com a data", "Usada para pôr em ordem e dar nome aos períodos.", "Sem data")))
_b("midia", "Imagens, sons e vídeos", "entrada", "imagem", "", "texto", FONTES, "Arquivos pequenos que viram uma sequência de tokens. O mesmo Transformer que escreve textos aprende a continuar essa sequência.", params={"arquivo": None, "fonte": None, "quer": "imagem"},
   campos=(escolha("quer", "Que tipo de arquivo", [("imagem", "Imagens"), ("som", "Sons"), ("video", "Vídeos")], "É o que o SLM vai aprender a criar."),))
_b("decisoes", "Exemplos de decisão", "entrada", "caminhos", "", "texto", FONTES, "Pedidos e o bloco que atende cada um. Com eles, um SLM aprende a decidir o que um agente deve usar. Suas correções na conversa entram aqui.", params={"arquivo": None, "fonte": None})

# ---------------------------------------------------------------- cápsulas
_b("cap_texto", "SLM", "processamento", "atencao", "texto", "modelo", MODELOS, "Modelo de linguagem pequeno, criado por você. Ele aprende a prever o próximo token. O que ele cria depende dos dados: textos, imagens, sons, vídeos ou decisões para um agente.", tecnico="small language model", familia="texto",
   params={"passos": 1500, "lote": 16, "taxa": 5, "semente": 1, "partida": "zero", "base": None, **receita.NOVAS, "prompt": ""},
   campos=(escolha("partida", "Técnica", [("zero", "Do zero"), ("ajuste", "Fine-tuning")], "Do zero começa com pesos sorteados. Fine-tuning continua de um SLM que você já treinou, com dados novos."),
           Campo("base", "Continuar de", "base", "Os pesos, o vocabulário e o desenho vêm dele. Os dados novos entram no passo 2."),
           faixa("passos", "Passos de treino", 50, 5000, 50, "Cada passo é uma rodada de estudo. O melhor ponto fica guardado, então passar da conta custa só tempo."),
           *(Campo(t.k, t.nome, t.tipo, t.ajuda, t.min, t.max, t.passo, t.un, t.opcoes, onde="receita") for t in receita.TECNICAS)))
_b("cap_tabela", "Modelo de tabela", "processamento", "arvore", "tabela", "modelo", MODELOS, "Aprende com uma tabela a responder uma coluna: um tipo, como sim ou não, ou um número.", familia="tabela",
   params={"alvo": None, "tarefa": "auto"},
   campos=(coluna("alvo", "O que prever", "A coluna que o modelo vai aprender a responder.", "Última coluna"),
           escolha("tarefa", "Tipo de resposta", [("auto", "Automático"), ("classificar", "Um tipo"), ("estimar", "Um número")], "No automático, uma coluna com poucos valores diferentes vira tipo.", True)))
_b("cap_serie", "Previsão", "processamento", "serie", "serie", "modelo", MODELOS, "Aprende com o passado de uma série para prever os próximos períodos.", familia="serie",
   params={"horizonte": 7}, campos=(faixa("horizonte", "Períodos à frente", 1, 30, 1, "Quanto mais longe, maior a incerteza."),))

_b("llm", "LLM aberto", "processamento", "fala", "", "nucleo", MODELOS, "Um modelo de linguagem grande, aberto e já treinado por outros, que roda neste computador. Escolha no catálogo, sem instalar mais nada. Como núcleo de um agente, entende pedidos livres e segue o prompt de sistema.", tecnico="large language model, open weights", params={"modelo": "", "ajuste": "", "pensar": False},
   campos=(Campo("modelo", "Modelo", "llm", ""), Campo("ajuste", "Fine-tuning", "ajuste", "Um treino curto que ensina o modelo a responder do seu jeito. O original continua guardado."),
           liga("pensar", "Raciocinar antes de responder", "O nome técnico é reasoning. Acerta mais em pedidos difíceis e demora mais.")))

# ---------------------------------------------------------------- usar modelos, trabalhar a tabela e decidir
_b("aplicar", "Prever casos", "saida", "lista", "tabela modelo", "tabela", USAR, "Passa cada linha da tabela pelo modelo e acrescenta a previsão como coluna nova.", varias=True, aceita=("tabela",),
   params={"foco": ""}, campos=(Campo("foco", "Resposta de interesse", "linha", "Para respostas por tipo: de qual delas mostrar a chance. Em branco, a menos comum."),))
_b("filtrar", "Filtrar e ordenar", "saida", "filtro", "tabela", "tabela", TABELAS, "Fica só com as linhas que interessam, na ordem que você quiser.",
   params={"condicoes": [], "juntar": "todas", "ordenar": None, "ordem": "maior", "quantos": 0},
   campos=(Campo("condicoes", "Ficar com as linhas em que", "condicoes"), escolha("juntar", "Com mais de uma condição", [("todas", "Todas valem"), ("alguma", "Basta uma")], ""),
           coluna("ordenar", "Ordenar por", "", "Manter a ordem"), escolha("ordem", "Primeiro", [("maior", "O maior"), ("menor", "O menor")], "Em textos, do Z ao A ou do A ao Z."),
           Campo("quantos", "Ficar com os primeiros", "numero", "Zero fica com todos.")))
_b("calcular", "Calcular coluna", "saida", "conta", "tabela", "tabela", TABELAS, "Cria uma coluna com uma conta feita em cada linha.",
   params={"nome": "resultado", "formula": ""},
   campos=(Campo("nome", "Nome da coluna nova", "linha"), Campo("formula", "Conta", "texto", "Colunas entre chaves, como {preço} * {quantidade}. Aceita + - * / ^ ( ) e as funções min(a; b), max(a; b), raiz, abs, arredondar e log.")))
_b("resumir", "Resumir por grupo", "saida", "comparar", "tabela", "tabela", TABELAS, "Junta as linhas parecidas e faz uma conta em cada grupo: quantas são, soma, média, maior ou menor.",
   params={"grupo": None, "conta": "contar", "coluna": None},
   campos=(coluna("grupo", "Um grupo para cada", "A coluna que separa os grupos.", "Tudo junto"), escolha("conta", "Conta", [("contar", "Contar"), ("somar", "Soma"), ("media", "Média"), ("maior", "Maior"), ("menor", "Menor")], ""), coluna("coluna", "Coluna da conta", "", "Escolha uma coluna")))
_b("regras", "Decidir por regras", "saida", "caminhos", "tabela", "tabela", DECIDIR, "Dá uma resposta a cada linha: se isto, faça aquilo. A primeira regra que valer decide.", tecnico="tabela de decisão",
   params={"regras": [], "senao": "nada a fazer", "nome": "decisão"},
   campos=(Campo("regras", "Regras, de cima para baixo", "regras"), Campo("senao", "Se nenhuma valer", "linha"), Campo("nome", "Nome da coluna nova", "linha")))
_b("escolher", "Escolher com limite", "saida", "plano", "tabela", "tabela", DECIDIR, "Acha a melhor combinação de linhas: a que rende mais sem passar de um limite, ou a que gasta menos para atingir uma meta.", tecnico="problema da mochila",
   params={"objetivo": "max", "valor": None, "custo": None, "limite": 100, "minimo": None, "maximo": 0, "grupo": None, "por_grupo": 1},
   campos=(escolha("objetivo", "O que você quer", [("max", "Render mais"), ("min", "Gastar menos")], "Render mais respeita um limite, como orçamento, tempo ou espaço. Gastar menos atinge uma meta, como quantidade ou cobertura."),
           coluna("custo", "Quanto cada um ocupa", "Dinheiro, tempo, peso, vagas ou espaço.", "Cada um ocupa 1"), Campo("limite", "Limite total", "numero", "Quanto cabe ao todo, na mesma medida."),
           coluna("valor", "O que vale a pena", "Retorno, nota, chance ou quantidade de cada um.", "Cada um vale 1"), Campo("minimo", "Meta", "numero", "Quanto a soma do que vale a pena precisa alcançar."),
           Campo("maximo", "No máximo quantos", "numero", "Zero não limita a quantidade.", extra=True), coluna("grupo", "Limitar por grupo", "Por exemplo, no máximo 2 por região ou por fornecedor.", "Sem limite por grupo"),
           Campo("por_grupo", "Quantos por grupo", "numero", "O máximo em cada grupo.")))
_b("pares", "Formar pares", "saida", "pares", "tabela", "tabela", DECIDIR, "Decide quem fica com quem, ou com o quê, para a soma ser a melhor. Cada linha da tabela é uma combinação possível, com a sua nota.", tecnico="problema de atribuição",
   params={"a": None, "b": None, "valor": None, "objetivo": "max", "por_a": 1, "por_b": 1},
   campos=(coluna("a", "De um lado", "Por exemplo, pessoas, máquinas ou salas.", "Escolha uma coluna"), coluna("b", "Do outro lado", "Por exemplo, projetos, pedidos ou turmas.", "Escolha uma coluna"),
           coluna("valor", "Nota de cada par", "Preferência, ganho, custo ou distância.", "Todas iguais"), escolha("objetivo", "A soma deve ser", [("max", "A maior"), ("min", "A menor")], "Maior para ganho ou preferência. Menor para custo ou distância."),
           faixa("por_a", "Pares para cada um do primeiro lado", 1, 20, 1, "Quantos cada um pode receber.", extra=True), faixa("por_b", "Pares para cada um do outro lado", 1, 20, 1, "Quantos cada um pode receber.", extra=True)))
_b("distribuir", "Dividir por igual", "saida", "distribuir", "tabela", "tabela", DECIDIR, "Divide as linhas em partes de tamanho parecido: tarefas entre pessoas, pedidos entre máquinas, alunos entre turmas.", tecnico="balanceamento de carga",
   params={"tempo": None, "pessoas": 3, "quem": "Pessoa"}, campos=(coluna("tempo", "Tamanho de cada item", "Horas, peso, valor ou quantidade.", "Todos iguais"), faixa("pessoas", "Em quantas partes", 1, 20, 1, ""), Campo("quem", "Como chamar cada parte", "linha", "Pessoa, turma, caixa, máquina.")))
_b("dimensionar", "Calcular quantos", "saida", "quantos", "modelo tabela", "tabela", DECIDIR, "Transforma demanda em quantidade: pessoas, máquinas, caixas, leitos ou o que for. A demanda vem de uma previsão ou de uma coluna.", tecnico="dimensionamento", aceita=("serie",),
   params={"recurso": "pessoas", "cada": 40, "coluna": None, "folga": True},
   campos=(Campo("recurso", "O que você quer contar", "linha", "Pessoas, máquinas, caixas, leitos."), Campo("cada", "Quanto cada um atende", "numero", "Quanto da demanda cabe em um."), coluna("coluna", "Demanda", "A coluna com a demanda de cada linha.", "Escolha uma coluna"),
           liga("folga", "Com folga", "Usa a parte de cima da faixa provável, para cobrir os períodos em que a previsão erra para baixo.")))
_b("rota", "Montar rota", "saida", "rota", "tabela", "tabela", DECIDIR, "Acha uma ordem curta para passar por todos os pontos e voltar ao início: visitas, coletas, inspeções ou entregas.", tecnico="caixeiro-viajante",
   params={"x": None, "y": None}, campos=(coluna("x", "Posição horizontal", "Longitude, ou x em um mapa.", "Primeira coluna x ou longitude"), coluna("y", "Posição vertical", "Latitude, ou y em um mapa.", "Primeira coluna y ou latitude")))
_b("escrever", "Escrever textos", "saida", "carta", "tabela modelo", "tabela", USAR, "Pede ao modelo de texto uma continuação para cada linha, a partir do começo que você montar. Depois confere se os dados da linha aparecem no texto.", varias=True, aceita=("texto",),
   params={"comeco": "", "confere": "", "filtro": None, "corte": 50, "tamanho": 40},
   campos=(Campo("comeco", "Começo do texto", "texto", "Escreva o nome da coluna entre chaves, como {cliente}, para usar o valor de cada linha."),
           Campo("confere", "Deve aparecer no texto", "linha", "Colunas separadas por vírgula. O texto que não trouxer esses valores é marcado."),
           coluna("filtro", "Só para as linhas com", "Uma coluna de chance. As linhas abaixo do corte ficam de fora.", "Todas as linhas"),
           faixa("corte", "A partir de", 0, 100, 5, "O corte da coluna acima.", "%"), faixa("tamanho", "Tamanho máximo", 5, 200, 5, "Em tokens. Este bloco usa temperatura 0: a mesma linha dá sempre o mesmo texto.", extra=True)))
_b("comparar", "Comparar modelos", "saida", "comparar", "modelo", "resultado", USAR, "Põe lado a lado modelos do mesmo tipo, nos mesmos casos, e diz se a diferença pode ser acaso.", varias=True, aceita=("texto", "tabela", "serie"))

# ---------------------------------------------------------------- agente
_ENTREGA = [("tudo", "Qualquer coisa"), ("texto", "Texto"), ("numeros", "Números"), ("lista", "Uma lista ou tabela")]
FICHA = (Campo("funcao", "Função", "linha", "O que ele faz, em uma frase. É por ela que os colegas o escolhem.", onde="ficha"), Campo("quando", "Quando chamar", "linha", "Em que pedidos os colegas devem chamá-lo.", onde="ficha"),
         Campo("recebe", "O que recebe", "escolha", "O que ele espera do colega anterior.", opcoes=tuple(_ENTREGA), onde="ficha"), Campo("devolve", "O que devolve", "escolha", "O que o colega seguinte pode esperar dele.", opcoes=tuple(_ENTREGA), onde="ficha"))
_b("cap_agente", "Agente", "saida", "agente", "nucleo modelo tabela resultado agente", "agente", AGENTE, "Lê o seu pedido e decide o que usar para responder. O núcleo é o modelo de linguagem que decide. O resto que você ligar vira ferramenta dele, inclusive outros agentes.", familia="agente", varias=True,
   params={"instrucoes": INSTRUCOES, "exemplos": False, "funcao": "", "quando": "", "recebe": "tudo", "devolve": "tudo"},
   campos=(Campo("instrucoes", "Prompt de sistema", "texto", "Quem o agente é, o que deve fazer e o que não pode."), *FICHA))
_b("cap_equipe", "Equipe", "saida", "pessoa", "agente", None, AGENTE, "Vários agentes respondem juntos a um pedido. Vale a pena quando separa assuntos, ferramentas ou modelos. Cada agente a mais custa tempo e traz uma chance de erro.", tecnico="multi-agent system", familia="equipe", varias=True,
   params={"forma": "supervisor", "falha": "tentar", "memoria": "separada", "passos": 12, "minutos": 10, "tokens": 60, "prova": []},
   campos=(escolha("forma", "Forma", [("supervisor", "Supervisor"), ("passagem", "Passagem"), ("sequencia", "Sequência"), ("grafo", "Grafo")], "Supervisor: um agente chama os outros e responde por todos. Passagem (handoff): um agente entrega a conversa a outro. Sequência: cada um recebe o resultado do anterior. Grafo: você desenha os caminhos, com condições e voltas."),
           escolha("falha", "Se um agente falhar", [("tentar", "Tentar de novo"), ("pular", "Seguir sem ele"), ("parar", "Parar")], "Tentar de novo: uma vez, e depois segue sem ele. A resposta diz quem faltou.", True),
           escolha("memoria", "Memória", [("separada", "Cada um com a sua"), ("partilhada", "Todos leem todas")], "Partilhada: cada agente também lê as anotações dos colegas. Só escreve nas suas.", True),
           faixa("passos", "Limite de passos", 2, 60, 1, "Cada vez que um agente trabalha é um passo. Ao chegar ao limite, a equipe para e diz onde.", extra=True), faixa("minutos", "Limite de tempo", 1, 60, 1, "O tempo que você leva para responder a uma permissão não conta.", " min", True),
           faixa("tokens", "Limite de tokens", 5, 500, 5, "Soma do que todos leram e escreveram em um pedido.", " mil", True)))
_b("pedido", "Pedido", "representacao", "fala", "", "pedido", P_AGENTE, "Por onde a sua mensagem entra.", em="agente")
_b("condutor", "Orquestrador", "processamento", "agente", "pedido apoio", "resposta", P_AGENTE, "Leva o pedido ao núcleo e cumpre o que ele decide: usar um bloco, chamar uma ferramenta ou responder.", em="agente", varias=True,
   params={"confianca": 60, "assunto": "", "limite": 6},
   campos=(faixa("confianca", "Confiança mínima", 0, 95, 5, "Com um SLM no núcleo: abaixo desta chance, ele pergunta em vez de agir.", "%"),
           Campo("assunto", "Palavras do assunto", "linha", "Com um SLM no núcleo: ele não responde a pedidos cheios de palavras que desconhece. Acrescente aqui as que o seu negócio usa, separadas por vírgula."),
           faixa("limite", "Máximo de passos", 1, 20, 1, "Com um LLM no núcleo: ao chegar ao limite, ele para e avisa.")))
_b("memoria", "Memória", "representacao", "memoria", "", "apoio", P_AGENTE, "Guarda o que você conta ao agente. Tudo fica visível e pode ser apagado.", em="agente", params={"itens": []})
_b("conhecimento", "Grafo de conhecimento", "representacao", "grafo", "", "apoio", P_AGENTE, "Fatos ligados entre si, como “Norte é atendido por Ana”. Responde perguntas que dependem de relações.", tecnico="knowledge graph", em="agente", params={"fatos": []})
_b("mcp", "Servidor MCP", "representacao", "ferramenta", "", "apoio", P_AGENTE, "Dá ferramentas e dados de fora ao agente, como arquivos, agenda ou um banco de dados. MCP é o padrão aberto que liga um agente a ferramentas. Cada uso pede a sua permissão.", tecnico="Model Context Protocol", em="agente",
   params={"nome": "", "transporte": "programa", "comando": "", "endereco": ""},
   campos=(escolha("transporte", "Como conectar", [("programa", "Programa deste computador"), ("endereco", "Endereço")], "Programa inicia um comando aqui. Endereço conversa com um serviço pela rede."),
           Campo("comando", "Comando", "linha", "Exatamente o que será executado."), Campo("endereco", "Endereço", "linha", "Por exemplo, http://localhost:8000/mcp.")))
_b("codigo", "Código não traduzido", "representacao", "codigo", "", "apoio", P_AGENTE, "Um trecho em Python de um projeto importado, que não tem bloco igual aqui. Vem desligado. Se for uma ferramenta que roda sozinha, dá para ler o código e ligar.", em="agente",
   params={"codigo": "", "motivo": "", "origem": "", "linha": 0, "funcao": "", "como": "", "parametros": [], "de": ""})
_b("a2a", "Agente A2A", "representacao", "caminhao", "", "apoio", P_AGENTE, "Um agente de fora, de outra pessoa ou empresa, a quem o seu pode pedir ajuda. A2A é o padrão aberto para agentes conversarem entre si. A resposta dele é informação, nunca ordem.", tecnico="Agent2Agent", em="agente",
   params={"nome": "", "endereco": ""}, campos=(Campo("endereco", "Endereço", "linha", "O endereço que o outro agente publica."),))
_b("resposta", "Resposta", "saida", "saida", "resposta", None, P_AGENTE, "O que volta para você, com a fonte de cada informação.", em="agente")

# ---------------------------------------------------------------- peças de equipe
_TAREFA = Campo("tarefa", "A parte dele", "texto", "Opcional. O que ele deve fazer com o pedido. Em branco, ele recebe o pedido como veio.")
_b("chegada", "Pedido", "representacao", "fala", "", "passe", P_EQUIPE, "Por onde o pedido entra na equipe.", em="equipe")
_b("membro", "Agente da equipe", "processamento", "agente", "passe", "passe", P_EQUIPE, "O lugar de um agente na equipe. O agente em si continua no canvas, com o que está ligado a ele.", em="equipe", varias=True, params={"agente": "", "tarefa": ""}, campos=(_TAREFA,))
_b("membro_fora", "Agente de fora", "processamento", "globo", "passe", "passe", P_EQUIPE, "Um agente de outra pessoa ou empresa, por A2A. Cada uso pede a sua permissão, e a resposta dele é informação, nunca ordem.", tecnico="Agent2Agent", em="equipe", varias=True, params={"endereco": "", "funcao": "", "quando": "", "tarefa": ""},
   campos=(Campo("endereco", "Endereço", "linha", "O endereço que o outro agente publica."), *(replace(c, onde="") for c in FICHA[:2]), _TAREFA))
_b("entrega", "Resposta", "saida", "saida", "passe", None, P_EQUIPE, "O que volta para você, com quem participou.", em="equipe", varias=True)

# ---------------------------------------------------------------- peças de texto
_b("tokenizador", "Tokens", "representacao", "token", "texto", "ids", P_TEXTO, "Corta o texto em tokens e dá um número a cada um. Token é a menor parte que o modelo lê: uma palavra, um trecho de palavra ou uma letra.", tecnico="tokenizador", em="texto", params={"modo": "palavra", "contexto": 32, "vocabulario": 800},
   campos=(escolha("modo", "Cortar por", [("palavra", "Palavra"), ("parte", "Parte"), ("letra", "Letra")], "Parte junta as letras que mais aparecem juntas (BPE) e é a melhor escolha para textos variados. Palavra é a mais fácil de ler."),
           faixa("contexto", "Janela de contexto", 8, 256, 8, "Quantos tokens o modelo enxerga de uma vez."), faixa("vocabulario", "Tamanho do vocabulário", 100, 6000, 100, "Quantos tokens diferentes ele conhece, no máximo. O que sobra vira “?”.", extra=True)))
_b("embedding", "Embedding", "representacao", "emb", "ids", "vetor", P_TEXTO, "Troca cada token por um vetor: uma lista de números, que é o endereço dele no espaço vetorial. O treino muda esses números, e tokens de uso parecido ficam próximos.", tecnico="vetor de cada token", em="texto", params={"d": 64, "posicao": "aprendida"},
   campos=(faixa("d", "Dimensões do embedding", 8, 512, 8, "Quantos números tem o vetor de cada token. Mais dimensões guardam mais detalhes e pesam mais."),
           escolha("posicao", "Saber a ordem", [("aprendida", "Aprendida"), ("rotativa", "Rotativa"), ("sem", "Sem")], "Aprendida soma uma lista por posição. Rotativa (RoPE) gira os números na atenção, como nos modelos atuais. Sem ordem, ele não sabe quem veio antes.")))
_b("atencao", "Atenção", "processamento", "atencao", "vetor", "vetor", P_TEXTO, "Cada token olha para os anteriores e busca neles o que ajuda. É a peça central do Transformer.", tecnico="autoatenção com máscara", em="texto", params={"cabecas": 4, "atalho": True, "norma": "antes"},
   campos=(faixa("cabecas", "Cabeças", 1, 16, 1, "Cada cabeça pode procurar um tipo de relação."), NORMA, ATALHO))
_b("densa", "Feed-forward", "processamento", "densa", "vetor", "vetor", P_TEXTO, "Uma rede densa. Depois de olhar em volta, cada token processa sozinho o que reuniu.", tecnico="rede densa (FFN)", em="texto", params={"expansao": 2, "ativacao": "gelu", "atalho": True, "norma": "antes"},
   campos=(faixa("expansao", "Expansão", 1, 8, 1, "Quanto espaço extra ela usa para pensar."), escolha("ativacao", "Função de ativação", [("gelu", "GELU"), ("relu", "ReLU"), ("swiglu", "SwiGLU")], "Decide o que passa adiante. SwiGLU é a mais usada em modelos atuais e tem um terço a mais de pesos aqui.", True), NORMA, ATALHO))
_b("vizinhanca", "Convolução causal", "processamento", "recorrente", "vetor", "vetor", P_TEXTO, "Mistura só os últimos tokens. É mais leve que a atenção, mas não enxerga longe.", tecnico="convolução 1D", em="texto", params={"janela": 3, "atalho": True, "norma": "antes"},
   campos=(faixa("janela", "Tokens vistos", 2, 8, 1, "Quantos tokens para trás ela mistura."), NORMA, ATALHO))
_b("norma", "Normalização", "processamento", "norm", "vetor", "vetor", P_TEXTO, "Mantém os números em uma faixa estável, para o treino não disparar.", tecnico="RMSNorm", em="texto")
_b("somar", "Somar caminhos", "processamento", "mais", "vetor", "vetor", P_TEXTO, "Junta dois ou mais caminhos paralelos.", em="texto", varias=True)
_b("proxima", "Próximo token", "saida", "saida", "vetor", None, P_TEXTO, "Dá uma nota, o logit, a cada token do vocabulário, e o softmax transforma as notas em chances.", tecnico="logits e softmax", em="texto", params={"divide": True, "vies": True},
   campos=(liga("divide", "Dividir pesos com o Embedding", "Usa a mesma tabela na entrada e na saída. Economiza pesos e costuma ajudar modelos pequenos.", True),
           liga("vies", "Viés na saída", "Uma nota fixa por token, somada no fim. Os modelos abertos atuais não usam, e o Ollama não a lê.", True)))

# ---------------------------------------------------------------- peças de tabela
_b("colunas", "Colunas", "representacao", "tabela", "tabela", "dados", P_TABELA, "Escolhe o que o modelo pode olhar. Tipos viram colunas de sim ou não, e vazios recebem o valor do meio.", em="tabela", params={"fora": []},
   campos=(Campo("fora", "O que ele pode olhar", "colunas", "Tire o que não estará disponível na hora de prever, ou o que entrega a resposta."),))
_b("escala", "Mesma escala", "representacao", "norm", "dados", "dados", P_TABELA, "Põe as colunas na mesma medida. Sem isso, números grandes pesam mais só por serem grandes.", tecnico="padronização", em="tabela")
_b("arvore", "Árvore", "processamento", "arvore", "dados", "palpite", P_TABELA, "Aprende uma sequência de perguntas de sim ou não. Dá para ler cada decisão.", tecnico="árvore de decisão", em="tabela", params={"prof": 3, "folha": 5},
   campos=(faixa("prof", "Perguntas em sequência", 1, 12, 1, "Perguntas demais fazem o modelo decorar."), faixa("folha", "Mínimo por ponta", 1, 50, 1, "Cada ponta da árvore precisa de pelo menos esta quantidade de casos.", extra=True)))
_b("floresta", "Floresta", "processamento", "floresta", "dados", "palpite", P_TABELA, "Várias árvores diferentes votam. Costuma errar menos que uma sozinha, mas é mais difícil de explicar.", tecnico="random forest", em="tabela", params={"arvores": 30, "prof": 6},
   campos=(faixa("arvores", "Árvores", 3, 200, 1, "Mais árvores deixam o voto mais estável."), faixa("prof", "Perguntas em sequência", 1, 12, 1, "O tamanho de cada árvore.")))
_b("boosting", "Árvores em sequência", "processamento", "degraus", "dados", "palpite", P_TABELA, "Cada árvore pequena corrige o erro das anteriores. É um dos métodos mais usados em tabelas.", tecnico="gradient boosting", em="tabela", params={"rodadas": 60, "prof": 2, "passo": 10},
   campos=(faixa("rodadas", "Correções", 5, 300, 5, "Correções demais fazem o modelo decorar."), faixa("prof", "Perguntas por árvore", 1, 6, 1, "O tamanho de cada correção."), faixa("passo", "Força de cada correção", 1, 50, 1, "Menor pede mais correções, e costuma errar menos.", "%", True)))
_b("bayes", "Bayes", "processamento", "sino", "dados", "palpite", P_TABELA, "Compara o caso com o jeito típico de cada grupo. Rápido e bom com poucos dados. Só responde tipos, não números.", tecnico="naive Bayes gaussiano", em="tabela")
_b("vizinhos", "Vizinhos", "processamento", "vizinhos", "dados", "palpite", P_TABELA, "Procura os casos mais parecidos e segue a maioria. Precisa das colunas na mesma escala.", tecnico="k-NN", em="tabela", params={"k": 9}, campos=(faixa("k", "Casos parecidos", 1, 51, 2, "Com poucos, ele segue até os enganos dos dados."),))
_b("linear", "Regressão", "processamento", "linha", "dados", "palpite", P_TABELA, "Dá um peso a cada coluna e soma tudo. Para números, a soma é a resposta. Para tipos, uma curva em S a transforma em chance.", tecnico="regressão linear ou logística", em="tabela", params={"freio": 10},
   campos=(faixa("freio", "Freio dos pesos", 0, 100, 1, "Segura pesos grandes, para não exagerar com poucos dados. O nome técnico é regularização L2.", extra=True),))
_b("rede", "Rede neural", "processamento", "densa", "dados", "palpite", P_TABELA, "Neurônios em camadas que, juntos, desenham respostas curvas. Precisa das colunas na mesma escala.", tecnico="MLP", em="tabela", params={"neuronios": 8, "camadas": 1, "voltas": 300},
   campos=(faixa("neuronios", "Neurônios por camada", 2, 64, 1, "Mais neurônios permitem respostas mais detalhadas."), faixa("camadas", "Camadas", 1, 4, 1, "Cada camada combina o que a anterior achou."), faixa("voltas", "Voltas de estudo", 50, 1000, 50, "Quantas vezes ela revê os dados.", extra=True)))
_b("votacao", "Votação", "processamento", "votacao", "palpite", "palpite", P_TABELA, "Tira a média de dois ou mais modelos paralelos.", tecnico="ensemble", em="tabela", varias=True)
_b("decisao", "Decisão", "saida", "saida", "palpite", None, P_TABELA, "Transforma a chance em resposta.", em="tabela", params={"corte": 50},
   campos=(faixa("corte", "Responder a partir de", 5, 95, 5, "Vale quando há só dois tipos de resposta. Mais baixo: deixa passar menos casos, mas dá mais alarmes falsos.", "%"),))

# ---------------------------------------------------------------- peças de série
_b("historico", "Histórico", "representacao", "serie", "serie", "dias", P_SERIE, "Entrega os períodos em ordem, sem nunca mostrar o futuro.", em="serie")
_b("ciclo", "Ciclo", "representacao", "ciclo", "dias", "dias", P_SERIE, "Aprende o que se repete, como os dias da semana, e separa isso do resto.", tecnico="sazonalidade", em="serie", params={"dias": 7}, campos=(faixa("dias", "Repete a cada", 2, 52, 1, "7 para semanas em dias, 12 para anos em meses. Um ciclo errado atrapalha.", " períodos"),))
_SERIES: list[tuple[str, str, str, str, str, dict[str, Any], tuple[Campo, ...]]] = [
    ("ultimo", "Repetir o último", "desfazer", "Diz que o próximo será igual ao último. É a referência mais simples.", "ingênuo", {}, ()),
    ("semana", "Repetir o ciclo", "recorrente", "Diz que será igual ao mesmo ponto do ciclo anterior.", "ingênuo sazonal", {"dias": 7}, (faixa("dias", "Repete a cada", 2, 52, 1, "O tamanho do ciclo.", " períodos"),)),
    ("media", "Média recente", "norm", "A média dos últimos períodos.", "média móvel", {"janela": 7}, (faixa("janela", "Períodos na média", 2, 60, 1, "Mais períodos: mais calma e reação mais lenta."),)),
    ("suave", "Ajuste contínuo", "ajuste", "Corrige o rumo um pouco a cada período.", "suavização exponencial", {"velocidade": 30}, (faixa("velocidade", "Velocidade", 5, 95, 5, "Quanto do erro de agora entra na próxima previsão.", "%"),)),
    ("tendencia", "Tendência", "linha", "Acompanha o nível e também a direção: se vem subindo, espera que continue.", "método de Holt", {"velocidade": 30, "embalo": 10}, (faixa("velocidade", "Velocidade", 5, 95, 5, "Quanto do erro de agora corrige o nível.", "%"), faixa("embalo", "Embalo", 0, 60, 5, "Quanto confia na direção recente.", "%"))),
    ("holtwinters", "Holt-Winters", "ondas", "Acompanha três coisas ao mesmo tempo: o nível, a direção e o ciclo. A velocidade de cada uma é aprendida com a série.", "suavização exponencial tripla", {"dias": 7}, (faixa("dias", "Repete a cada", 2, 52, 1, "7 para semanas em dias, 12 para anos em meses.", " períodos"),)),
    ("autorreg", "Combinar períodos", "densa", "Aprende quanto pesa cada período do passado recente.", "autorregressão", {"atras": 7}, (faixa("atras", "Olhar para trás", 1, 30, 1, "Quantos períodos entram na conta."),)),
    ("arima", "ARIMA", "integral", "Combina os últimos valores com os últimos erros, sobre as mudanças de um período ao outro. É o clássico da estatística para séries.", "autorregressivo integrado de médias móveis", {"atras": 3, "diferenca": True, "erros": 1},
     (faixa("atras", "Valores para trás", 1, 14, 1, "O p do ARIMA: quantos períodos entram na conta."), liga("diferenca", "Prever a mudança", "O d do ARIMA. Ligado, prevê quanto a série vai mudar, e acompanha séries que sobem ou descem."), faixa("erros", "Erros para trás", 0, 5, 1, "O q do ARIMA: quantos erros recentes corrigem a próxima previsão."))),
    ("floresta_serie", "Floresta no tempo", "floresta", "Várias árvores aprendem com os períodos anteriores. Pega relações que a soma simples não pega.", "random forest com defasagens", {"atras": 7, "arvores": 40}, (faixa("atras", "Olhar para trás", 1, 30, 1, "Quantos períodos entram na conta."), faixa("arvores", "Árvores", 10, 100, 10, "Mais árvores deixam a média mais estável."))),
    ("boosting_serie", "Árvores em sequência", "degraus", "Cada árvore pequena corrige o erro das anteriores, olhando os últimos períodos.", "gradient boosting com defasagens", {"atras": 7, "rodadas": 60, "prof": 2, "passo": 10},
     (faixa("atras", "Olhar para trás", 1, 30, 1, "Quantos períodos entram na conta."), faixa("rodadas", "Correções", 5, 300, 5, "Correções demais fazem o modelo decorar."), faixa("prof", "Perguntas por árvore", 1, 6, 1, "O tamanho de cada correção.", extra=True), faixa("passo", "Força de cada correção", 1, 50, 1, "Menor pede mais correções, e costuma errar menos.", "%", True))),
    ("provas", "Copo de provas", "copo", "Só muda quando os erros se acumulam. É inspirado na ideia da LEBRE, e não o cálculo dela.", "detecção de mudança", {"rigor": 5}, (faixa("rigor", "Rigor", 1, 20, 1, "O tamanho do copo. Maior: menos enganos, reação mais lenta."),)),
    ("lebre", "LEBRE", "lebre", "Aprende enquanto prevê e pode olhar as outras colunas da série. Só muda de estrutura quando as provas se acumulam, e guarda o registro de cada mudança.", "previsão online com estrutura por evidência", {"dias": 7, "fora": []},
     (faixa("dias", "Repete a cada", 1, 52, 1, "7 para semanas em dias, 12 para anos em meses. 1 diz que não há ciclo.", " períodos"), Campo("fora", "O que ela pode olhar", "colunas", "As outras colunas de números da série. Ela usa sempre o valor do período anterior."))),
]
for _t, _n, _i, _c, _tec, _p, _f in _SERIES:
    _b(_t, _n, "processamento", _i, "dias", "palpite", P_SERIE, _c, tecnico=_tec, em="serie", params=_p, campos=_f)
_b("votacao_serie", "Média de métodos", "processamento", "votacao", "palpite", "palpite", P_SERIE, "Tira a média de dois ou mais métodos paralelos.", tecnico="ensemble", em="serie", varias=True)
_b("prever", "Próximos períodos", "saida", "saida", "palpite", None, P_SERIE, "Entrega a previsão e a faixa provável.", em="serie")

BLOCOS: dict[str, Bloco] = {b.tipo: b for b in _B}
FAMILIAS: dict[str, Familia] = {f.id: f for f in (
    Familia("texto", P_TEXTO, "cap_texto", ("textos", "midia", "decisoes"), "tokenizador", "proxima", ("tokenizador", "embedding", "atencao", "densa", "atencao", "densa", "norma", "proxima")),
    Familia("tabela", P_TABELA, "cap_tabela", ("tabela",), "colunas", "decisao", ("colunas", "floresta", "decisao")),
    Familia("serie", P_SERIE, "cap_serie", ("serie",), "historico", "prever", ("historico", "ciclo", "suave", "prever")),
    Familia("agente", P_AGENTE, "cap_agente", (), "pedido", "resposta", ("pedido", "condutor", "resposta")),
    Familia("equipe", P_EQUIPE, "cap_equipe", (), "chegada", "entrega", ("chegada", "entrega")),
)}
METODOS_TABELA = ("arvore", "floresta", "boosting", "bayes", "vizinhos", "linear", "rede")
METODOS_SERIE = tuple(s[0] for s in _SERIES)
TROCAM_CICLO = ("semana", "holtwinters", "lebre")  # já cuidam do ciclo: dispensam a peça Ciclo
FAMILIAS_DE_METODOS: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "tabela": (("Fáceis de ler", ("linear", "arvore")), ("Muitas árvores juntas", ("floresta", "boosting")), ("Por chance e semelhança", ("bayes", "vizinhos")), ("Rede neural", ("rede",))),
    "serie": (("Simples", ("ultimo", "semana", "media")), ("Estatísticos", ("suave", "tendencia", "holtwinters", "autorreg", "arima")), ("Aprendizado de máquina", ("floresta_serie", "boosting_serie")), ("Feitos para mudanças", ("provas", "lebre"))),
}
GRUPOS = (FONTES, MODELOS, USAR, TABELAS, DECIDIR, AGENTE, P_TEXTO, P_TABELA, P_SERIE, P_AGENTE, P_EQUIPE)


def catalogo() -> dict[str, Any]:
    return {
        "blocos": {t: asdict(b) for t, b in BLOCOS.items()},
        "familias": {i: asdict(f) for i, f in FAMILIAS.items()},
        "grupos": GRUPOS,
        "metodos": {"tabela": METODOS_TABELA, "serie": METODOS_SERIE},
        "grupos_metodos": FAMILIAS_DE_METODOS,
        "trocam_ciclo": TROCAM_CICLO,
    }
