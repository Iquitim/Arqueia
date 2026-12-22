"""Projetos e versões da 0.2.1 abrem e funcionam sem mudança. O arquivo foi salvo pela própria 0.2.1."""

from pathlib import Path

from test_agente import falar

ARQ = Path(__file__).with_name("referencia") / "projeto-0.2.1.arqueia"


def test_projeto_da_versao_anterior(lab):
    pid = lab.dep.importar(ARQ.read_bytes())
    g = lab.grafo(pid)
    slm, ag = (next(n.id for n in g.nos if n.tipo == t) for t in ("cap_texto", "cap_agente"))
    s = lab.modelos.situacao(pid, g)
    assert not s[slm]["problemas"] and s[slm]["salva"] == s[slm]["uso"] == 1  # a versão treinada continua valendo
    assert g.no(slm).params["otimizador"] == "adamw" and g.no(slm).params["omite"] is None and g.no(ag).params["exemplos"] is False
    itens, _ = falar(lab, pid, ag, "qual a ordem das visitas?")
    assert itens[-1]["fonte"] == "Por onde passar" and itens[-1]["tokens"]["leu"] == 5
    v = lab.modelos.versoes(pid, slm)
    assert v[0]["leitura"]["placar"].startswith("decide certo") and lab.modelos.custo(pid, g, slm)["parametros"] == v[0]["medidas"]["parametros"]
    assert lab.agente.ver_avaliacoes(pid, g, ag)["itens"] == []
