"""Treina os modelos de texto, imagem, som e vídeo dos exemplos e guarda junto do programa.

    uv run python ferramentas/treinar_exemplos.py [nomes]
"""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from arqueia.agente import exemplos
from arqueia.config import Pastas
from arqueia.exemplos import galeria
from arqueia.servico.laboratorio import Laboratorio

DESTINO = Path(galeria.__file__).parent / "treinados"


DE = {"avisos": "central", "historias": "licao"} | {f"decisor-{q}": q for q in ("central", "clientes", "oficina")} | {f"decisor-equipe-{q}": "equipe" for q in ("chefe", "entregas", "pessoas")}


def _exemplos_de_decisao(lab: Laboratorio, ex: str, nome: str) -> None:
    """Monta o projeto, executa e cria os exemplos a partir do que está ligado ao agente, como a tela faz."""
    destino = DESTINO / f"{nome.replace('decisor', 'decisoes', 1)}.npz"
    destino.unlink(missing_ok=True)
    pid, m = galeria.montar(lab, ex)
    g = lab.grafo(pid)
    slm = next(c for c, treinado in m.prontos if treinado == nome)
    cap = next(f.para for f in g.fios if f.de == slm)
    t, avisos = exemplos.para_agente(pid, g, cap, lab.fluxo)
    assert not avisos, avisos
    with destino.open("wb") as f:
        t.gravar(f)
    print(nome, t.n, "exemplos de decisão")


def main(quais: list[str]) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        lab = Laboratorio(Pastas(Path(tmp)))
        for nome in quais:
            if nome in galeria.FAZ_MIDIA:
                f = DESTINO / f"{nome}-dados.npz"
                f.unlink(missing_ok=True)
                desc, seq = galeria.midia_pronta(nome)
                np.savez_compressed(f, desc=np.array(json.dumps(desc)), seq=seq)
            ex = DE.get(nome, nome)
            if nome.startswith("decisor-"):
                _exemplos_de_decisao(lab, ex, nome)
            pid = lab.dep.criar(ex)
            m = galeria.Mesa(lab, pid)
            galeria.EXEMPLOS[ex][4](m)
            lab.dep.gravar_grafo(pid, m.g)
            g = lab.grafo(pid)
            cap = next(c for c, treinado in m.prontos if treinado == nome)
            lab.modelos.treinar(pid, g, cap)
            while (e := lab.modelos.andamento(pid, cap, g.assinatura(cap), 10**9))["estado"] not in ("concluído", "falhou"):
                time.sleep(0.5)
            if e["estado"] == "falhou":
                raise SystemExit(f"{nome}: {e['mensagem']} {e['detalhe']}")
            v = lab.dep.versao(pid, cap, e["versao"])
            pesos = {k: q.astype(np.float16) if k.startswith("w") else q.astype(np.float32) for k, q in lab.dep.pesos(pid, cap, e["versao"]).items()}
            ficha = {"assinatura": v["assinatura"], "modelo": v["modelo"], "medidas": v["medidas"]}
            np.savez_compressed(DESTINO / f"{nome}.npz", ficha=np.array(json.dumps(ficha)), **pesos)
            print(nome, v["leitura"]["placar"], v["leitura"]["titulo"], f"{v['medidas']['segundos']:.0f}s", v["medidas"]["pratica"] and v["medidas"]["pratica"]["casos"][:2], e["escritos"][-1:] if not v["modelo"]["midia"] else "", flush=True)
        lab.fechar()


if __name__ == "__main__":
    main(sys.argv[1:] or ["avisos", "historias", "estilos", "desenhos", "sons", "videos", "decisor-central", "decisor-clientes", "decisor-oficina", "decisor-equipe-entregas", "decisor-equipe-pessoas", "decisor-equipe-chefe"])
