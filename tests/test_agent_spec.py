"""Agent Spec, o formato aberto: o que sai segue as regras dele e volta igual (RF-1117 e RF-1131)."""

import json

import pytest

from arqueia.equipe import contrato
from arqueia.erros import ErroArqueia
from arqueia.frameworks import agent_spec, desenho
from arqueia.frameworks.importar import agent_spec as leitor
from arqueia.frameworks.importar.desenhar import desenhar
from arqueia.frameworks.importar.isolado import entender
from test_equipe_contrato import equipe
from test_importar import EQUIPES


def escrever(lab, g, cap="e"):
    d = desenho.ler("x", g, cap, lab.fluxo)
    corpo, notas = agent_spec.escrever(d)
    return d, json.loads(json.dumps(corpo)), notas


def refs(x):
    if isinstance(x, dict):
        if "$component_ref" in x:
            yield x["$component_ref"]
        for v in x.values():
            yield from refs(v)
    elif isinstance(x, list):
        for v in x:
            yield from refs(v)


@pytest.mark.parametrize("qual", list(EQUIPES))
def test_sai_e_volta(lab, qual):
    d, corpo, _ = escrever(lab, EQUIPES[qual])
    assert set(refs(corpo)) <= set(corpo["$referenced_components"])
    assert corpo["component_type"] == {"supervisor": "ManagerWorkers", "passagem": "Swarm"}.get(qual, "Flow")
    g, _ = desenhar(entender({"a.json": json.dumps(corpo)}, ""))
    k = contrato.ler(g, next(n.id for n in g.nos if n.tipo == "cap_equipe"))
    n, m = {a.id: a.nome for a in d.agentes}, {q.id: q.nome for q in k.membros}
    ver = lambda rs, nomes: {(nomes.get(r.de, r.de), nomes.get(r.para, r.para), r.tipo, str(r.se), r.voltas) for r in rs}  # noqa: E731
    assert k.forma == d.forma and sorted(m.values()) == sorted(n.values())
    assert ver(k.relacoes, m) >= ver(d.relacoes, n)
    assert {str(g.no(q.no).params["instrucoes"]) for q in k.membros} == {a.instrucoes for a in d.agentes}


def test_fluxo_segue_as_regras_do_formato(lab):
    """As mesmas que a biblioteca oficial confere: um começo, um fim que recebe caminho e um ramo para cada valor."""
    _, c, notas = escrever(lab, EQUIPES["voltas"])
    partes = c["$referenced_components"]
    tipo = lambda r: partes[r["$component_ref"]]["component_type"]  # noqa: E731
    fios = c["control_flow_connections"]
    assert [tipo(n) for n in c["nodes"]].count("StartNode") == 1 and sum(tipo(f["from_node"]) == "StartNode" for f in fios) == 1
    assert any(tipo(f["to_node"]) == "EndNode" for f in fios) and not any(tipo(f["to_node"]) == "StartNode" or tipo(f["from_node"]) == "EndNode" for f in fios)
    nos = {n["$component_ref"] for n in c["nodes"]}
    assert all(f[k]["$component_ref"] in nos for f in fios for k in ("from_node", "to_node"))
    for r in (partes[i] for i in nos if partes[i]["component_type"] == "BranchingNode"):
        assert set(r["branches"]) == {*r["mapping"].values(), "default"} == {f["from_branch"] for f in fios if f["from_node"]["$component_ref"] == r["id"]}
    for f in c["data_flow_connections"]:
        assert f["source_output"] in {q["title"] for q in partes[f["source_node"]["$component_ref"]]["outputs"]}
        assert f["destination_input"] in {q["title"] for q in partes[f["destination_node"]["$component_ref"]]["inputs"]}
    assert {"Condições", "Limite de voltas"} <= {n.assunto for n in notas}


def test_caminho_mudado_fora_vale_mais_que_a_anotacao(lab):
    _, c, _ = escrever(lab, EQUIPES["sequencia"])
    a, b = (f for f in c["control_flow_connections"] if f["from_node"] != c["start_node"])
    fim = b["to_node"]
    um, dois = a["from_node"], b["from_node"]
    c["control_flow_connections"] = [{**a, "from_node": c["start_node"], "to_node": dois}, {**a, "from_node": dois, "to_node": um}, {**b, "from_node": um, "to_node": fim}]
    l = leitor.ler({"a.json": json.dumps(c)})
    nomes = {q.chave: q.nome for q in l.agentes}
    assert [(nomes.get(q.de, q.de), nomes.get(q.para, q.para)) for q in l.equipes[0].caminhos] == [("inicio", "B1"), ("B1", "A1"), ("A1", "fim")]


def test_diz_quando_o_formato_nao_da_conta(lab):
    g = equipe("grafo", ["A1", "B1", "C1", "D1"], [("<", 0), (0, 1), (0, 2), (1, 3, {"se": {"op": "contem", "valor": "x"}}), (2, 3), (3, ">")])
    with pytest.raises(ErroArqueia, match="um caminho de cada vez"):
        escrever(lab, g)


def test_chaves_no_prompt_nao_viram_campo(lab):
    g = equipe("sequencia", ["A1", "B1"], [("<", 0), (0, 1), (1, ">")])
    g.no("a0").params["instrucoes"] = "Use {{nome}} na resposta."
    _, c, _ = escrever(lab, g)
    p = next(q for q in c["$referenced_components"].values() if q.get("name") == "A1" and q["component_type"] == "Agent")
    assert "{{nome}}" not in p["system_prompt"] and "{{pedido}}" in p["system_prompt"]


def test_le_yaml_sem_codigo():
    l = entender({"a.yaml": "component_type: Agent\nid: x\nname: ajudante\nsystem_prompt: Ajude.\nllm_config: {component_type: OllamaConfig, id: l, name: l, model_id: granite4, url: 'http://localhost:11434'}\ntools: [{component_type: ServerTool, id: t, name: somar, description: Soma}]\n"}, "")
    assert (l.framework, l.agentes[0].modelo, l.agentes[0].prompt) == ("Agent Spec", "granite4", "Ajude.")
    assert l.agentes[0].trechos[0].nome == "somar" and not l.agentes[0].trechos[0].funcao
