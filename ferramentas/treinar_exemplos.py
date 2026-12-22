"""Treina os modelos de texto, imagem, som e vídeo dos exemplos e guarda junto do programa.

    uv run python ferramentas/treinar_exemplos.py [nomes]
"""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from arqueia.config import Pastas
from arqueia.exemplos import galeria
from arqueia.servico.laboratorio import Laboratorio

DESTINO = Path(galeria.__file__).parent / "treinados"


def main(quais: list[str]) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        lab = Laboratorio(Pastas(Path(tmp)))
        for nome in quais:
            if nome in galeria.FAZ_MIDIA:
                f = DESTINO / f"{nome}-dados.npz"
                f.unlink(missing_ok=True)
                desc, seq = galeria.midia_pronta(nome)
                np.savez_compressed(f, desc=np.array(json.dumps(desc)), seq=seq)
            ex = "central" if nome == "avisos" else "licao" if nome == "historias" else nome
            pid = lab.dep.criar(ex)
            m = galeria.Mesa(lab, pid)
            galeria.EXEMPLOS[ex][4](m)
            lab.dep.gravar_grafo(pid, m.g)
            g = lab.grafo(pid)
            cap = m.prontos[0][0]
            lab.modelos.treinar(pid, g, cap)
            while (e := lab.modelos.andamento(pid, cap, g.assinatura(cap), 10**9))["estado"] not in ("concluído", "falhou"):
                time.sleep(0.5)
            if e["estado"] == "falhou":
                raise SystemExit(f"{nome}: {e['mensagem']} {e['detalhe']}")
            v = lab.dep.versao(pid, cap, e["versao"])
            pesos = {k: q.astype(np.float16) if k.startswith("w/") else q.astype(np.float32) for k, q in lab.dep.pesos(pid, cap, e["versao"]).items()}
            ficha = {"assinatura": v["assinatura"], "modelo": v["modelo"], "medidas": v["medidas"]}
            np.savez_compressed(DESTINO / f"{nome}.npz", ficha=np.array(json.dumps(ficha)), **pesos)
            print(nome, v["leitura"]["placar"], v["leitura"]["titulo"], f"{v['medidas']['segundos']:.0f}s", v["medidas"]["pratica"] and v["medidas"]["pratica"]["casos"][:2], e["escritos"][-1:] if not v["modelo"]["midia"] else "", flush=True)
        lab.fechar()


if __name__ == "__main__":
    main(sys.argv[1:] or ["avisos", "historias", "desenhos", "sons", "videos"])
