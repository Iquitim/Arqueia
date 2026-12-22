"""O guia dos dados: os números da tela são os do motor, os modelos para baixar funcionam e a conferência acha os problemas."""

import io
import zipfile

import pytest

from arqueia.dominio import entradas as en
from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.exemplos import dados, galeria
from arqueia.servico import conferencia, entrada
from arqueia.servico import dados as janela
from test_midia import png, som


def montar(lab, tipo, arquivos, contexto=32):
    pid = lab.dep.criar("x")
    arq = entrada.receber(lab.dep, pid, tipo, arquivos)
    m = galeria.Mesa(lab, pid)
    d = m.no(tipo, 0, 0, arquivo=arq)
    c = m.cap("texto", 0, 0, "S", [("tokenizador", {"contexto": contexto}), ("embedding", {"d": 16}), "atencao", "densa", "norma", "proxima"], passos=50, lote=4)
    m.liga(c, d)
    lab.dep.gravar_grafo(pid, m.g)
    return pid, lab.grafo(pid), c, arq


def itens(lab, tipo, arquivos, **k):
    pid, g, c, _ = montar(lab, tipo, arquivos, **k)
    return conferencia.conferir(lab.modelos, pid, g, c)


def treinar(lab, pid, g, c):
    import time

    lab.modelos.treinar(pid, g, c)
    fim = time.monotonic() + 60
    while time.monotonic() < fim:
        e = lab.modelos.andamento(pid, c, g.assinatura(c))
        if e["estado"] in ("concluído", "falhou"):
            return e
        time.sleep(0.1)
    raise AssertionError("não terminou")


def planilha(qual, linhas):
    """O modelo baixado, com as linhas da pessoa no lugar das de exemplo."""
    nome, b = conferencia.modelo(qual)
    return [(nome, (b.decode("utf-8-sig").splitlines()[0] + "\n" + "\n".join(";".join(l) for l in linhas)).encode())]


def pasta(qual, fazer, ext):
    nome, b = conferencia.modelo(qual)
    s = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(b)) as velho, zipfile.ZipFile(s, "w") as z:
        for i in velho.infolist():
            z.writestr(i, velho.read(i))
            if i.is_dir():
                for k in range(15):
                    z.writestr(f"{i.filename}{k:02}{ext}", fazer(k))
    return [(nome, s.getvalue())]


def gif(k):
    return dict(dados.videos(40))[list(dict(dados.videos(40)))[k]]


PREENCHIDOS = {
    "texto": lambda: [(conferencia.modelo("texto")[0], conferencia.modelo("texto")[1] + dados.avisos(300).encode())],
    "instrucao": lambda: planilha("instrucao", [list(l.values()) for l in dados.estilos(300)]),
    "decisao": lambda: planilha("decisao", [[f"{a} {b}", u] for u, bs in (("Risco", ["atrasa", "vai atrasar", "tem risco", "demora"]), ("Rota", ["qual o caminho", "por onde ir", "mostre a rota", "ordem"])) for a in ("oi", "ei", "bom dia", "então", "me diga", "olá", "por favor") for b in bs]),
    "imagem": lambda: pasta("imagem", lambda k: png(f"#{k * 16:02x}4080"), ".png"),
    "som": lambda: pasta("som", lambda k: som(300 + 20 * k), ".wav"),
    "video": lambda: pasta("video", gif, ".gif"),
}


@pytest.mark.parametrize("qual", PREENCHIDOS)
def test_modelo_baixado_e_preenchido_treina(lab, qual):
    """CA-77"""
    pid, g, c, _ = montar(lab, en.POR_CHAVE[qual].tipo, PREENCHIDOS[qual]())
    r = conferencia.conferir(lab.modelos, pid, g, c)
    assert r["entrada"] == qual and len(r["amostras"]) == 3 and all(a["tokens"] for a in r["amostras"])
    assert not [i for i in r["itens"] if i["nivel"] == "impede"]
    e = treinar(lab, pid, g, c)
    assert e["estado"] == "concluído", e


def test_toda_entrada_tem_exemplo_e_modelo():
    for e in en.ENTRADAS:
        nome, b = conferencia.modelo(e.k)
        assert nome == e.modelo and b and e.bom and e.ruim and e.tipo in BLOCOS
    with pytest.raises(ErroArqueia):
        conferencia.modelo("nada")


def test_textos_curtos_repetidos_e_longos(lab):
    longa = "palavra " * 50
    r = itens(lab, "textos", [("a.txt", ("oi\n" * 60 + "\n".join(f"uma frase comum de número {i}" for i in range(60)) + "\n" + "\n".join(longa + str(i) for i in range(30))).encode())])
    t = {i["texto"].split(".")[0]: i for i in r["itens"]}
    assert any("repetidas" in k for k in t) and any("menos de três" in k for k in t)
    caber = next(i for k, i in t.items() if "não cabem" in k)
    assert caber["ir"]["ajuste"]["contexto"] >= 51 and next(i for k, i in t.items() if "repetidas" in k)["ir"]["busca"] == "oi"
    assert [i["nivel"] for i in r["itens"]] == sorted((i["nivel"] for i in r["itens"]), key=["impede", "atrapalha", "bom"].index)


def test_ajustar_o_contexto_resolve(lab):
    pid, g, c, _ = montar(lab, "textos", PREENCHIDOS["instrucao"](), contexto=16)
    ir = next(i for i in conferencia.conferir(lab.modelos, pid, g, c)["itens"] if i.get("ir", {}).get("ajuste"))["ir"]["ajuste"]
    next(n for n in g.nos if n.tipo == "tokenizador").params.update(ir)
    assert not any("não cabem" in i["texto"] and "contexto" in i.get("ir", {}).get("ajuste", {}) for i in conferencia.conferir(lab.modelos, pid, g, c)["itens"])


def test_instrucoes_com_problema(lab):
    l = [["não seja formal" if i % 9 == 0 else "formal", f"Cliente {i}", f"Prezado {i}, segue o seu pedido"] for i in range(90)]
    t = " ".join(i["texto"] for i in itens(lab, "textos", planilha("instrucao", l))["itens"])
    assert "negação" in t and "Todas as linhas têm instrução" in t and "poucas linhas" in t


def test_decisoes_com_problema(lab):
    l = [[f"pedido número {i} da lista", "Risco"] for i in range(40)] + [["qual a rota", "Rota"], ["qual a rota", "rota"], ["me leve", "Rota"]]
    r = itens(lab, "decisoes", planilha("decisao", l))
    t = " ".join(i["texto"] for i in r["itens"])
    assert "duas opções diferentes" in t and "mesma opção" in t and "preferir a que mais viu" in t and "jeito" in t
    r = itens(lab, "decisoes", planilha("decisao", [["a", "X"], ["b", "X"]]))
    assert sum(i["nivel"] == "impede" for i in r["itens"]) >= 2


def test_midia_desequilibrada(lab):
    r = itens(lab, "midia", [(f"azul_{i}.png", png(f"#0000{i * 4:02x}")) for i in range(40)] + [("verde_1.png", png("#00ff00")), ("ruim_1.png", b"nada")])
    t = " ".join(i["texto"] for i in r["itens"])
    assert "não abriu" in t and "muito mais que verde" in t and any(i.get("ir", {}).get("rotulo") == "verde" for i in r["itens"])


def test_planilha_de_instrucoes_abre_e_edita(lab):
    pid, _, _, arq = montar(lab, "textos", PREENCHIDOS["instrucao"]())
    assert arq.endswith(".npz") and entrada.previa(lab.dep, pid, "textos", arq)["nomes"] == list(en.COLUNAS_INSTRUCAO)
    longa = "x" * 900
    novo = janela.salvar(lab.dep, pid, "textos", arq, {"celulas": [[0, 2, longa]]})
    assert Tabela.ler(lab.dep.dado(pid, novo)).col["resposta"][0] == longa
    with pytest.raises(ErroArqueia, match="letras"):
        janela.salvar(lab.dep, pid, "textos", arq, {"apagar": list(range(2, 300))})


def test_planilha_sem_instrucao_e_csv_comum(lab):
    pid = lab.dep.criar("x")
    with pytest.raises(ErroArqueia, match="falta a coluna resposta"):
        entrada.receber(lab.dep, pid, "textos", [("a.csv", b"instrucao;x\nformal;y")])
    assert entrada.receber(lab.dep, pid, "textos", [("a.csv", b"um texto qualquer, com virgulas\n" * 40)]).endswith(".txt")


def test_numeros_continuam_como_foram_escritos(lab):
    pid = lab.dep.criar("x")
    arq = entrada.receber(lab.dep, pid, "decisoes", [("a.csv", b"pedido;usar\n5;1,50\n10/12/2026;-")])
    assert Tabela.ler(lab.dep.dado(pid, arq)).linhas() == [{"pedido": "5", "usar": "1,50", "origem": ""}, {"pedido": "10/12/2026", "usar": "-", "origem": ""}]


def test_sem_dados_a_conferencia_explica(lab):
    g = Grafo(nos=[No(id="c", tipo="cap_texto"), No(id="d", tipo="textos")], fios=[Fio(de="d", para="c")]).conferir_forma()
    with pytest.raises(ErroArqueia, match="sem dados"):
        conferencia.conferir(lab.modelos, lab.dep.criar("x"), g, "c")
