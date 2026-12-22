"""O que cada tipo de dado aceita, os limites do motor e um exemplo bom e um ruim. A tela e o motor leem os mesmos números."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

MIN_LETRAS = 500  # texto
MIN_EXEMPLOS = 20  # decisões e mídia
MIN_JEITOS = 4  # jeitos de pedir cada opção
MAX_TEXTO_MB = 100
MAX_ARQUIVOS, MAX_MIDIA_MB, MAX_TIPOS = 5000, 300, 40
MAX_CELULA = 200  # letras em uma célula de tabela
MAX_CELULA_TEXTO = 4000  # e em uma de texto com instrução
COLUNAS_INSTRUCAO = ("instrução", "entrada", "resposta")
COLUNAS_DECISAO = ("pedido", "usar", "origem")
# O que os nossos experimentos mostraram ou o que os exemplos prontos usam. São conselhos: não impedem nada.
BOM_LINHAS, BOM_INSTRUCOES, BOM_JEITOS, BOM_POR_TIPO = 1000, 1000, 15, 100


@dataclass(frozen=True)
class Entrada:
    k: str
    nome: str
    tipo: str  # o bloco de dados
    aceita: tuple[str, ...]
    serve: str
    dentro: str
    minimo: str
    recomendado: str
    bom: tuple[str, ...]
    porque_bom: str
    ruim: tuple[str, ...]
    porque_ruim: str
    modelo: str  # nome do arquivo para baixar
    colar: tuple[str, ...] = ()  # colunas de quem pode ser escrito ali mesmo; ("texto",) é texto corrido


ENTRADAS = (
    Entrada("texto", "Textos", "textos", (".txt", ".md", ".csv", ".xlsx"),
            "Mensagens, descrições, histórias ou respostas parecidas entre si, no estilo que você quer que ele escreva.",
            "Um exemplo por linha, em português comum. A linha tem de caber na janela de contexto.",
            f"{MIN_LETRAS} letras", f"{BOM_LINHAS} linhas diferentes ou mais",
            ("Cliente: Ana. Produto: bolsa. Mensagem: Ana, sua bolsa chega amanhã.", "Cliente: Beto. Produto: tênis. Mensagem: Beto, seu tênis chega hoje."),
            "O mesmo formato em todas as linhas. Ele descobre o que muda e o que se repete.",
            ("ok", "RE: RE: Fwd: pedido 8812", "segue em anexo, abs"),
            "Linhas curtas, sem padrão e sem sentido sozinhas.", "textos.txt", ("texto",)),
    Entrada("instrucao", "Textos com instrução", "textos", (".csv", ".xlsx"),
            "O mesmo que Textos, mais uma coluna que diz como cada resposta foi escrita. É o que ensina o SLM a seguir um prompt de sistema.",
            "Três colunas: instrução, entrada e resposta. A instrução pode ficar vazia em parte das linhas.",
            f"{MIN_LETRAS} letras, com duas instruções ou mais", f"{BOM_INSTRUCOES} linhas ou mais, com as instruções misturadas",
            ("formal; Cliente: Ana. Mensagem:; Prezada Ana, seu pedido chega amanhã.", "informal; Cliente: Ana. Mensagem:; Oi, Ana! Amanhã chega aí."),
            "A mesma entrada com instruções diferentes mostra o que a instrução muda.",
            ("não seja formal; Cliente: Ana. Mensagem:; Oi, Ana!", "formal e curto; Cliente: Ana. Mensagem:; Chega amanhã."),
            "Ele costuma ignorar o “não” e seguir só uma de duas instruções juntas.", "textos-com-instrucao.csv", COLUNAS_INSTRUCAO),
    Entrada("decisao", "Decisões", "decisoes", (".csv", ".xlsx"),
            "Pedidos de verdade e o que o agente deve usar em cada um.",
            "Duas colunas: pedido e usar. Em usar, o nome do bloco ligado ao agente, escrito sempre igual.",
            f"{MIN_EXEMPLOS} pedidos, duas opções e {MIN_JEITOS} jeitos de pedir cada uma", f"{BOM_JEITOS} jeitos diferentes de pedir cada opção",
            ("qual o risco deste pedido?; Risco de atraso", "esse aqui vai atrasar?; Risco de atraso"),
            "O mesmo assunto com palavras diferentes.",
            ("risco; Risco de atraso", "risco?; risco"),
            "O mesmo pedido repetido, e o nome da opção escrito de dois jeitos.", "decisoes.csv", COLUNAS_DECISAO[:2]),
    Entrada("imagem", "Imagens", "midia", (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".zip"),
            "Desenhos, ícones ou símbolos simples, de poucas cores. Ele cria imagens de até 20 por 20 quadradinhos.",
            "Um zip com uma pasta para cada tipo, ou nomes como gato_01.png. O tipo vem da pasta ou do começo do nome.",
            f"{MIN_EXEMPLOS} imagens", f"{BOM_POR_TIPO} de cada tipo, centralizadas e com fundo liso",
            ("gato/01.png", "gato/02.png", "peixe/01.png"), "Cada pasta é um tipo, e a figura ocupa o quadro.",
            ("IMG_2231.jpg", "festa (3).jpg"), "Fotos cheias de detalhe somem nos quadradinhos, e o nome não diz o tipo.", "imagens.zip"),
    Entrada("som", "Sons", "midia", (".wav", ".zip"),
            "Efeitos curtos, bipes e toques. Ele guarda cerca de um segundo e meio de cada um.",
            "Arquivos WAV de 8 ou 16 bits, em um zip com uma pasta para cada tipo.",
            f"{MIN_EXEMPLOS} sons", f"{BOM_POR_TIPO} de cada tipo, com durações parecidas",
            ("sirene/01.wav", "sirene/02.wav", "bipe/01.wav"), "Sons curtos, um por arquivo, sem silêncio no começo.",
            ("reuniao.mp3", "gravacao-longa.wav"), "MP3 não abre, e de uma gravação longa sobra só o começo.", "sons.zip"),
    Entrada("video", "Vídeos", "midia", (".gif", ".zip"),
            "Movimentos simples, como uma bola andando. Cada vídeo vira 8 quadros de 8 por 8.",
            "GIFs animados, em um zip com uma pasta para cada tipo.",
            f"{MIN_EXEMPLOS} GIFs", f"{BOM_POR_TIPO} de cada tipo, com o movimento inteiro à vista",
            ("sobe/01.gif", "sobe/02.gif", "desce/01.gif"), "Um movimento por arquivo, com fundo parado.",
            ("trailer.mp4", "tela-gravada.gif"), "MP4 não abre, e muitos detalhes somem em 8 por 8.", "videos.zip"),
)
POR_CHAVE = {e.k: e for e in ENTRADAS}


def descrever() -> list[dict[str, Any]]:
    return [asdict(e) for e in ENTRADAS]
