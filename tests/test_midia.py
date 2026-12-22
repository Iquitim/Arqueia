import io
import wave

import numpy as np
import pytest
from PIL import Image

from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.servico import leitura


def png(cor):
    s = io.BytesIO()
    im = Image.new("RGB", (40, 30), "white")
    im.paste(cor, (10, 5, 30, 25))
    im.save(s, "PNG")
    return s.getvalue()


def som(f):
    s = io.BytesIO()
    with wave.open(s, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.sin(2 * np.pi * f * np.arange(16000) / 16000) * 20000).astype("<i2").tobytes())
    return s.getvalue()


def test_imagem_vai_e_volta():
    desc, seq = md.importar([(f"{n}_{i}.png", png(c)) for i in range(12) for n, c in (("verde", "#00aa00"), ("azul", "#0000cc"))])
    assert desc["tipo"] == "imagem" and desc["rotulos"] == ["azul", "verde"] and seq.shape == (24, 145)
    q = md.mostrar(desc, seq[0, 1:].tolist())["quadros"][0]
    assert q[6 * 12 + 6].lower() == "#00aa00" and q[0] == "#ffffff"
    assert md.vocabulario(desc)[seq[0, 0]] == "verde"


def test_som_mantem_a_nota():
    desc, seq = md.importar([(f"s{i}.wav", som(300 + 40 * (i % 10))) for i in range(24)])
    m = md.mostrar(desc, seq[5, 1:].tolist())
    import base64

    with wave.open(io.BytesIO(base64.b64decode(m["wav"].split(",")[1]))) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)
    f = np.fft.rfftfreq(len(x), 1 / md.TAXA)[np.abs(np.fft.rfft(x)).argmax()]
    assert abs(f - 500) < 40


def test_video():
    def gif(i):
        s = io.BytesIO()
        qs = []
        for k in range(8):
            im = Image.new("RGB", (16, 16), "white")
            im.paste("#cc0000", ((k * 2 + i) % 14, 6, (k * 2 + i) % 14 + 3, 9))
            qs.append(im)
        qs[0].save(s, "GIF", save_all=True, append_images=qs[1:])
        return s.getvalue()

    desc, seq = md.importar([(f"bola_{i}.gif", gif(i)) for i in range(20)])
    assert desc["tipo"] == "video" and seq.shape == (20, 513) and len(md.mostrar(desc, seq[0, 1:].tolist())["quadros"]) == 8


def test_recusa_pouco_e_estragado():
    with pytest.raises(ErroArqueia, match="20"):
        md.importar([("a.png", png("red"))])
    with pytest.raises(ErroArqueia, match="lida"):
        md.importar([(f"{i}.png", b"nada") for i in range(30)])


@pytest.mark.parametrize("tipo", ["imagem", "som"])
def test_amostras_do_treino_chegam_prontas_para_a_tela(tipo):
    desc = {"tipo": tipo, "lado": 2, "tamanho": 4, "livro": [[0, 0, 0], [255, 255, 255]] if tipo == "imagem" else np.zeros((2, 129)).tolist()}
    [[passo, s]] = md.mostrar_escritos(desc, [[5, [0, 1, 1, 0]]])
    assert passo == 5 and ("quadros" in s if tipo == "imagem" else s["wav"].startswith("data:audio/wav"))
    assert md.mostrar_escritos(None, [[5, "oi"]]) == [[5, "oi"]]


@pytest.mark.parametrize(("acerto", "titulo"), [(93, "Supera o básico por pouco"), (97, "Supera bem o básico")])
def test_um_ponto_a_mais_nao_e_superar_bem(acerto, titulo):
    med = {"acerto": acerto, "basico": 92, "erro": 0.2, "erro_basico": 0.3, "final": acerto, "melhor_passo": 30, "passos": 30}
    assert titulo in str(leitura.ler("texto", med, []))
