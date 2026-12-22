"""As técnicas do treino de um SLM que têm alternativa: nome, limites, padrão, o que esperar e quando costuma dar errado.

Uma técnica nova é um registro aqui e uma conta em ``familias/texto/receita.py``. A tela lê esta lista.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Tecnica:
    k: str
    nome: str
    tipo: str  # faixa ou escolha
    padrao: Any
    ajuda: str
    min: float = 0
    max: float = 0
    passo: float = 1
    un: str = ""
    zero: str = ""  # como a tela chama o valor zero
    opcoes: tuple[tuple[str, str], ...] = ()
    mais: str = ""  # o que esperar ao aumentar
    menos: str = ""  # o que esperar ao diminuir
    efeitos: tuple[tuple[str, str], ...] = ()  # o que esperar de cada opção
    acima: float | None = None  # a partir daqui costuma estragar o treino
    abaixo: float | None = None
    aviso: str = ""
    fontes: tuple[str, ...] = ("textos", "midia", "decisoes")


OMITE_DECISOES = 25  # %: ensina a decidir pelo que sobra
TAXA_DE = {"adamw": 5, "sgd": 200}  # ‰: a taxa recomendada muda com o otimizador
ACIMA_DE = {"adamw": 20, "sgd": 800}

TECNICAS = (
    Tecnica("otimizador", "Otimizador", "escolha", "adamw", "A regra que transforma o gradiente em mudança nos pesos.",
            opcoes=(("adamw", "AdamW"), ("sgd", "SGD com momento")),
            efeitos=(("adamw", "Acerta o tamanho do passo de cada peso. É o mais usado em Transformers."), ("sgd", "O mesmo tamanho de passo para todos os pesos. A taxa certa é bem maior que a do AdamW."))),
    Tecnica("taxa", "Taxa de aprendizado (learning rate)", "faixa", 5, "Quanto os pesos mudam a cada passo. 5 ‰ é o mesmo que 0,005.", 0.5, 1000, 0.5, " ‰",
            mais="Aprende mais rápido, com mais risco de o treino disparar.", menos="Mais estável e mais lento. Pode precisar de mais passos.", aviso="Com este otimizador, uma taxa tão alta costuma piorar o resultado e pode fazer o treino disparar."),
    Tecnica("agenda", "Agenda da taxa (learning rate schedule)", "escolha", "cosseno", "Como a taxa muda do começo ao fim do treino.",
            opcoes=(("cosseno", "Cosseno"), ("linear", "Linear"), ("constante", "Constante")),
            efeitos=(("cosseno", "Desce devagar, depois rápido, e termina com ajustes finos."), ("linear", "Desce sempre no mesmo ritmo. O resultado costuma ser parecido com o do cosseno."), ("constante", "Não desce. O fim do treino oscila mais."))),
    Tecnica("aquece", "Aquecimento (warmup)", "faixa", 5, "Parte dos passos em que a taxa sobe de zero até o valor escolhido.", 0, 50, 1, "%", "sem aquecimento",
            mais="Começo mais calmo, com menos passos na taxa cheia.", menos="Chega antes à taxa cheia, com mais risco de tropeçar no começo.", acima=30, aviso="Sobra pouco treino na taxa cheia."),
    Tecnica("lote", "Tamanho do lote (batch)", "faixa", 16, "Quantos exemplos ele lê antes de cada correção.", 4, 64, 4,
            mais="Correções mais firmes, e cada passo demora mais.", menos="Passos mais rápidos e mais ruidosos.", abaixo=4, aviso="Com tão poucos exemplos por passo, o erro oscila muito."),
    Tecnica("decai", "Weight decay", "faixa", 1, "Encolhe um pouco os pesos a cada passo, para o modelo não depender demais de nenhum.", 0, 30, 0.5, "%", "desligado",
            mais="Segura mais a decoreba. Demais, ele aprende menos.", menos="Mais liberdade para os pesos, com mais risco de decorar.", acima=15, aviso="Encolher tanto assim costuma atrapalhar o aprendizado."),
    Tecnica("corte", "Corte do gradiente (gradient clipping)", "faixa", 1, "O tamanho máximo do gradiente. O que passa disso é reduzido.", 0, 10, 0.1, "", "sem corte",
            mais="Deixa passar correções maiores. Mais rápido e menos seguro.", menos="Correções menores e mais seguras. Com AdamW, muda pouco.", aviso="Sem corte, um lote estranho pode desfazer o que ele aprendeu.", abaixo=0),
    Tecnica("omite", "Omissão de tokens (token dropout)", "faixa", None, "Esconde parte das palavras em cada lote, para ele aprender a se virar com o que sobra.", 0, 60, 5, "%", "desligada",
            mais="Aceita melhor palavras que nunca viu, mas copia pior nomes e números.", menos="Confia mais em cada palavra, inclusive nas que são coincidência.", acima=40, aviso="Escondendo tanto, muitos exemplos ficam sem sentido.", fontes=("textos", "decisoes")),
    Tecnica("suaviza", "Suavização dos rótulos (label smoothing)", "faixa", 0, "Em vez de pedir 100% de chance para o token certo, pede um pouco menos e divide o resto.", 0, 40, 1, "%", "desligada",
            mais="Ele fica menos seguro de si e decora menos.", menos="Ele busca a certeza total.", acima=20, aviso="As chances que ele mostra ficam bem menores do que o acerto real."),
    Tecnica("paciencia", "Parada antecipada (early stopping)", "faixa", 0, "Termina o treino quando a prova fica este número de vezes seguidas sem melhorar. São 24 provas ao longo do treino.", 0, 12, 1, " provas", "desligada",
            mais="Espera mais antes de desistir.", menos="Para mais cedo e poupa tempo.", abaixo=2, aviso="Uma prova ruim pode ser só oscilação. Ele pode parar antes da hora."),
    Tecnica("semente", "Semente (seed)", "faixa", 1, "O sorteio dos pesos iniciais e da ordem dos exemplos.", 1, 50, 1,
            mais="Outro sorteio. Serve para ver se o resultado depende da sorte.", menos="Outro sorteio. Serve para ver se o resultado depende da sorte."),
)
POR_CHAVE = {t.k: t for t in TECNICAS}
NOVAS = {t.k: t.padrao for t in TECNICAS if t.k not in ("taxa", "lote", "semente")}  # as que a 0.2.1 tinha fixas no motor


def descrever() -> dict[str, Any]:
    """O que a tela precisa para montar a receita."""
    return {"tecnicas": [asdict(t) for t in TECNICAS], "omite_decisoes": OMITE_DECISOES, "taxa_de": TAXA_DE, "acima_de": ACIMA_DE, "piso": 5}


def conferir(params: dict[str, Any]) -> list[str]:
    """O que está fora dos limites. A tela não deixa chegar aqui, mas um arquivo editado à mão pode."""
    ruins = []
    for t in TECNICAS:
        v = params.get(t.k, t.padrao)
        if t.tipo == "escolha":
            ok = v in dict(t.opcoes)
        else:
            ok = v is None and t.padrao is None or isinstance(v, int | float) and not isinstance(v, bool) and t.min <= v <= t.max
        if not ok:
            ruins.append(f"{t.nome} está com um valor que a Arqueia não aceita: {v}.")
    return ruins
