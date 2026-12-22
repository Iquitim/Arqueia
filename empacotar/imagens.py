"""Ícones do programa e do arquivo .arqueia, e figuras do instalador, feitos a partir do símbolo da marca."""

from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).parents[1]
SIMBOLO, DESTINO = RAIZ / "marca/Arqueia-simbolo.png", RAIZ / "build/recursos"
TAMANHOS = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def _simbolo(lado: int) -> Image.Image:
    i = Image.open(SIMBOLO).convert("RGBA")
    i = i.crop(i.getbbox())
    i.thumbnail((lado, lado), Image.Resampling.LANCZOS)
    return i


def _ladrilho(lado: int) -> Image.Image:
    """Fundo claro com cantos redondos: o símbolo aparece igual na barra clara e na escura."""
    g = lado * 4
    f = Image.new("RGBA", (g, g), (0, 0, 0, 0))
    ImageDraw.Draw(f).rounded_rectangle((0, 0, g - 1, g - 1), g // 5, fill="#F6F0FF")
    s = _simbolo(int(g * 0.78))
    f.alpha_composite(s, ((g - s.width) // 2, (g - s.height) // 2))
    return f.resize((lado, lado), Image.Resampling.LANCZOS)


def _folha(lado: int) -> Image.Image:
    """Uma folha com o canto dobrado e o símbolo no meio, para não se confundir com o programa."""
    g = lado * 4
    f = Image.new("RGBA", (g, g), (0, 0, 0, 0))
    d = ImageDraw.Draw(f)
    e, r, c, b = int(g * 0.13), int(g * 0.87), int(g * 0.25), max(4, g // 40)
    d.polygon([(e, b), (r - c, b), (r, b + c), (r, g - b), (e, g - b)], fill="#FFFFFF", outline="#8B6BB8", width=b)
    d.polygon([(r - c, b), (r, b + c), (r - c, b + c)], fill="#D9C6F5", outline="#8B6BB8", width=b)
    s = _simbolo(int(g * 0.56))
    f.alpha_composite(s, ((g - s.width) // 2, int(g * 0.62) - s.height // 2))
    return f.resize((lado, lado), Image.Resampling.LANCZOS)


def _icone(nome: str, desenho: Callable[[int], Image.Image]) -> None:
    desenho(256).save(DESTINO / nome, sizes=[(t, t) for t in TAMANHOS], append_images=[desenho(t) for t in TAMANHOS[:-1]])


def gerar() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    _icone("arqueia.ico", _ladrilho)
    _icone("arquivo.ico", _folha)
    for z in (100, 200):
        w, h = 164 * z // 100, 314 * z // 100
        lado = Image.new("RGB", (w, h), "#F6F0FF")
        s = _simbolo(int(w * 0.72))
        lado.paste(s, ((w - s.width) // 2, int(h * 0.3)), s)
        lado.save(DESTINO / f"lado-{z}.bmp")
        t = Image.new("RGB", (55 * z // 100, 55 * z // 100), "white")
        s = _simbolo(int(t.width * 0.86))
        t.paste(s, ((t.width - s.width) // 2, (t.height - s.height) // 2), s)
        t.save(DESTINO / f"topo-{z}.bmp")


if __name__ == "__main__":
    gerar()
