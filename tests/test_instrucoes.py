"""O prompt de sistema do SLM: entra no treino e no uso do mesmo jeito, muda o estilo e avisa quando não vai funcionar."""

import io
import json
import re
import subprocess
import sys
import zipfile

import pytest

from arqueia.agente.ferramentas import montar
from arqueia.dominio.grafo import Fio, No
from arqueia.erros import ErroArqueia
from arqueia.exemplos import dados, galeria
from arqueia.exportar import pacote
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto.pedacos import Dicionario
from arqueia.servico.fluxo import continuar

DO_ESTILO = {"formal": lambda t: "Prezado" in t, "informal": lambda t: "Valeu" in t, "animado": lambda t: "Oba" in t, "curto": lambda t: len(re.findall(r"\w+", t)) <= 6 and "Oba" not in t}


@pytest.fixture
def redator(lab):
    pid = galeria.abrir(lab, "estilos")
    cap = next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_texto")
    return pid, cap, lab.modelos.no_fluxo(pid, cap)


def test_trocar_a_instrucao_muda_o_estilo(redator):
    """CA-76: ao menos 8 de 10 textos no estilo pedido, com clientes e horários copiados do começo."""
    m = redator[2]
    pedidos = [(dados.NOMES[2 * k], list(dados.REGIOES)[k % 5], f"{8 + k}h") for k in range(10)]
    for estilo, vale in DO_ESTILO.items():
        saiu = [continuar(m.com_prompt(estilo), f"Cliente: {n}. Região: {r}. Horário: {h}. Mensagem:", 45) for n, r, h in pedidos]
        assert sum(map(vale, saiu)) >= 8, (estilo, saiu)
        assert sum(n in t and h in t for t, (n, _, h) in zip(saiu, pedidos, strict=True)) >= 8, (estilo, saiu)


def test_versao_guarda_as_instrucoes_e_a_nota(lab, redator):
    f = redator[2].ficha
    assert {i for i, _ in f["modelo"]["instrucoes"]["lista"]} == set(DO_ESTILO) and f["modelo"]["instrucoes"]["sem"] > 100
    q = f["medidas"]["instrucao"]
    assert q["certos"] >= 0.9 * q["total"] >= 9 and "segue a instrução" in f["leitura"]["placar"]


def test_avisos_do_prompt(redator):
    m = redator[2]

    def ver(p, texto=""):
        return it.analisar(p, m.modelo["instrucoes"], m.dic, m.rede.contexto, texto)

    assert ver("formal")["avisos"] == [] and ver("Formal.")["conhecida"] and ver("")["tokens"] == 0
    assert any("nunca viu" in a for a in ver("sarcástico")["avisos"])
    assert any("duas instruções" in a for a in ver("formal e curto")["avisos"])
    assert any("negação" in a for a in ver("não seja formal")["avisos"])
    assert not any("duas" in a for a in ver("informal demais")["avisos"])
    longo = ver("formal", "Cliente " * 80)
    assert longo["sobram"] == 0 and any("fica de fora" in a for a in longo["avisos"])
    assert ver("formal")["sobram"] == m.rede.contexto - len(m.dic.codificar("Instrução: formal. "))
    assert "não estudou" in it.analisar("formal", None, Dicionario.aprender("a b", "palavra", 9), 32)["avisos"][0]


def test_bloco_escrever_e_agente_usam_o_prompt_do_bloco(lab, redator):
    pid, cap, _ = redator
    g = lab.grafo(pid)
    g.nos += [No(id="ag", tipo="cap_agente"), *(No(id=i, tipo=t, pai="ag") for i, t in (("p", "pedido"), ("c", "condutor"), ("r", "resposta")))]
    g.fios += [Fio(de=a, para=b) for a, b in ((cap, "ag"), ("p", "c"), ("c", "r"))]
    comeco = "Cliente: Ana. Região: Sul. Horário: 9h. Mensagem:"
    for estilo in ("formal", "animado"):
        g.no(cap).params["prompt"] = estilo
        g.conferir_forma()
        lab.dep.gravar_grafo(pid, g)
        f = next(f for f in montar(pid, g, "ag", lab.fluxo, lambda *_: None)[0] if f.tipo == "texto")
        r = f.usar({"comeco": comeco})
        assert DO_ESTILO[estilo](r) and "Instrução" not in r, r
        assert lab.modelos.salva(pid, cap, g.assinatura(cap)) == 1  # trocar o prompt não pede treino


def test_programa_exportado_segue_a_instrucao(lab, redator, tmp_path):
    pid, cap, m = redator
    z = zipfile.ZipFile(io.BytesIO(pacote.montar(m.ficha, lab.dep.pesos(pid, cap, 1), "formal")))
    z.extractall(tmp_path)
    assert json.loads((tmp_path / "modelo.json").read_text(encoding="utf-8"))["prompt"] == "formal" and '"formal"' not in z.read("escrever.py").decode()
    comeco = "Cliente: Ana. Região: Sul. Horário: 9h. Mensagem:"
    for extra, estilo in (([], "formal"), (["animado"], "animado")):
        r = subprocess.run([sys.executable, "-X", "utf8", str(tmp_path / "escrever.py"), comeco, *extra], capture_output=True, encoding="utf-8", check=True)
        assert DO_ESTILO[estilo](r.stdout) and r.stdout.startswith("Cliente: Ana") and "Instrução" not in r.stdout, r.stdout


def test_modelo_sem_instrucoes_continua_igual(lab):
    pid = galeria.abrir(lab, "licao")
    cap = next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_texto")
    m = lab.modelos.no_fluxo(pid, cap)
    assert m.modelo.get("instrucoes") is None and m.entrada("Era uma vez") == "Era uma vez"


def test_decisor_e_midia_ignoram_o_prompt(lab):
    for ex in ("oficina", "desenhos"):
        pid = galeria.abrir(lab, ex)
        cap = next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_texto")
        assert lab.modelos.no_fluxo(pid, cap).com_prompt("formal").prompt == ""


def test_colunas_que_faltam():
    from arqueia.dominio.tabela import Tabela

    with pytest.raises(ErroArqueia, match="Falta resposta"):
        it.linhas(Tabela.de_dicts([{"instrução": "a", "entrada": "b"}], 100))
