"""O que a Arqueia diz de cada modelo do catálogo. As notas vêm dos nossos testes, feitos um a um, e estão em ``medidas.json``."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

CONFERIDO = "2026-12-22"
CATEGORIAS = (("conversar", "Conversar", "fala"), ("agente", "Agente com ferramentas", "agente"), ("portugues", "Português", "texto"), ("codigo", "Escrever código", "planilha"), ("leves", "Leves", "degraus"))
FERRAMENTAS, PORTUGUES = 8, 6  # quantos pedidos cada teste tem
BOM_FERRAMENTAS, BOM_PORTUGUES = 6, 5  # a partir daqui o catálogo indica o uso
LEVE = 1 << 30
LICENCAS = {"apache-2.0": "Apache 2.0", "mit": "MIT"}  # as únicas que entram no catálogo de modelos


@dataclass(frozen=True)
class Ficha:
    nome: str
    criador: str
    frase: str
    serve: str
    limites: str
    codigo: bool = False  # o criador indica para código
    pensa: bool = True  # aceita raciocinar antes de responder
    sempre_pensa: bool = False
    ativo: float = 1.0  # parte dos pesos que trabalha em cada token
    ajuste_mb: tuple[int, int] = (0, 0)  # pico medido no treino, com LoRA e com QLoRA


FICHAS: dict[str, Ficha] = {
    "granite-4-350m": Ficha("Granite 4.0 350M", "IBM", "O menor de todos. Abre na hora, até em computador simples.", "Experimentar o caminho completo sem esperar: baixar, ligar a um agente e conversar.", "Erra bastante, mistura inglês e inventa. Não use para nada que importe.", pensa=False),
    "qwen3-06b": Ficha("Qwen3 0.6B", "Alibaba", "Pequeno e rápido, bom para aprender como tudo funciona.", "Primeiros testes e fine-tuning para uma tarefa só, com respostas curtas.", "Confunde fatos e quase não usa ferramentas sozinho.", ajuste_mb=(4276, 4058)),
    "qwen35-08b": Ficha("Qwen3.5 0.8B", "Alibaba", "O pequeno que melhor aprende uma tarefa por fine-tuning.", "Classificar mensagens, seguir um formato de resposta e reescrever textos curtos, depois de um fine-tuning.", "Sem fine-tuning, erra contas e raramente usa ferramentas.", ajuste_mb=(6098, 5724)),
    "smollm3-3b": Ficha("SmolLM3 3B", "Hugging Face", "Escreve bem em português e é aberto por inteiro, até nos dados de estudo.", "Conversar, resumir e reescrever em português.", "Usou poucas ferramentas nos nossos testes. Para agentes, prefira outro.", ajuste_mb=(9814, 3934)),
    "ministral3-3b": Ficha("Ministral 3 3B", "Mistral AI", "Acertou todas as ferramentas do nosso teste com só 2 GB.", "Ser o núcleo de um agente em um computador comum.", "Conhece menos fatos do que os maiores. Confira o que ele afirmar.", pensa=False),
    "granite42-3b": Ficha("Granite 4.2 3B", "IBM", "Equilibrado: bom português, usa ferramentas e aprende bem por fine-tuning.", "Agentes, conversa em português e fine-tuning. Foi o que mais aprendeu no nosso experimento.", "Às vezes responde sem usar a ferramenta que devia.", codigo=True, ajuste_mb=(9686, 5100)),
    "gemma4-e2b": Ficha("Gemma 4 E2B", "Google", "Feito para computadores e celulares comuns, e acerta as ferramentas.", "Agentes e conversa quando a memória é pouca.", "Tropeça em contas com mais de um passo.", codigo=True),
    "qwen35-4b": Ficha("Qwen3.5 4B", "Alibaba", "Um meio-termo forte, com janela de contexto muito longa.", "Conversar, escrever código e ler textos longos.", "Pede cerca de 4 GB livres.", codigo=True),
    "gemma4-e4b": Ficha("Gemma 4 E4B", "Google", "Mais capaz que o E2B, ainda leve para o que entrega.", "Agentes e conversa em um computador com 16 GB de memória.", "No processador, as respostas longas demoram.", codigo=True),
    "ministral3-8b": Ficha("Ministral 3 8B", "Mistral AI", "Um passo acima do 3B, para quem tem placa de vídeo.", "Agentes com muitas ferramentas e textos mais elaborados.", "Pede cerca de 7 GB. Sem placa, fica lento.", pensa=False),
    "granite42-8b": Ficha("Granite 4.2 8B", "IBM", "Voltado a trabalho: ferramentas, documentos e código.", "Agentes, extração de informações e código.", "Pede cerca de 6 GB. Sem placa, fica lento.", codigo=True),
    "gemma4-12b": Ficha("Gemma 4 12B", "Google", "Um dos melhores que ainda cabem em uma placa de 12 GB.", "Conversas difíceis, textos longos e código.", "Pede cerca de 8 GB. Sem placa, fica lento.", codigo=True),
    "gpt-oss-20b": Ficha("gpt-oss 20B", "OpenAI", "Grande, mas usa só uma parte de si em cada token, e por isso é rápido.", "Raciocínio, código e agentes, em computadores com 16 GB ou mais.", "Sempre raciocina antes de responder, e o download é grande.", codigo=True, sempre_pensa=True, ativo=0.17),
    "qwen38-27b": Ficha("Qwen3.8 27B", "Alibaba", "O maior do catálogo, para placas com 24 GB.", "As tarefas mais difíceis: código, pesquisa e agentes com muitos passos.", "Em placas menores, parte dele vai para a memória comum e a resposta demora.", codigo=True),
}
QUANT = {
    "Q4_K_M": ("4 bits", "Ocupa cerca de um quarto do original e perde pouca qualidade. É a escolha comum."),
    "Q4_0": ("4 bits", "Ocupa cerca de um quarto do original e perde pouca qualidade."),
    "QAT": ("4 bits, treinado assim", "O criador treinou o modelo já pensando em 4 bits, então a perda é menor."),
    "MXFP4": ("4 bits, o original", "É assim que o criador publicou o modelo."),
    "Q8_0": ("8 bits", "Quase igual ao original, com o dobro do tamanho da versão de 4 bits."),
}


def quant(nome: str) -> tuple[str, str]:
    n = nome.upper().replace("-", "_")
    if "QAT" in n or nome == "gemma-4-E4B_q4_0-it.gguf":
        return QUANT["QAT"]
    return next((v for k, v in QUANT.items() if k in n), ("arquivo próprio", ""))


@cache
def _json(nome: str) -> dict[str, Any]:
    return json.loads((Path(__file__).parent / nome).read_text(encoding="utf-8"))


def arquivos() -> dict[str, Any]:
    return _json("arquivos.json")


def medidas() -> dict[str, Any]:
    """Por modelo: ``ferramentas`` e ``portugues`` (acertos), e ``extra_mb``, a memória que ele pede além do arquivo."""
    return _json("medidas.json")


def categorias(k: str) -> list[str]:
    f, m, a = FICHAS[k], medidas().get(k, {}), arquivos()[k]["arquivos"][0]
    pt, fe = m.get("portugues", 0) >= BOM_PORTUGUES, m.get("ferramentas", 0) >= BOM_FERRAMENTAS
    return [c for c, sim in (("conversar", pt), ("agente", fe), ("portugues", pt), ("codigo", f.codigo), ("leves", a["tamanho"] < LEVE)) if sim]
