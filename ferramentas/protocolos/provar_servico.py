"""Liga o serviço da Arqueia em uma pasta descartável e o usa com os clientes oficiais de MCP, A2A e OpenAI.

    uv pip install --python build/protocolos/Scripts/python.exe mcp "a2a-sdk[http-server]" openai
    uv run python ferramentas/protocolos/provar_servico.py build/protocolos/Scripts/python.exe
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from arqueia.config import Pastas
from arqueia.exemplos import galeria
from arqueia.servico.laboratorio import Laboratorio
from arqueia.servir.porta import Servico


def main(py: str) -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        lab = Laboratorio(Pastas(Path(d)))
        s = Servico(lab, Path(d))
        nomes = []
        for exemplo, tipo in (("metodos", "tabela"), ("equipe", "equipe"), ("licao", "slm")):
            pid = galeria.abrir(lab, exemplo)
            o = next(o for o in s.ofertas.do_projeto(pid) if o.tipo == tipo)
            s.escolher([*s.chaves.escolhas, {"pid": pid, "no": o.no}])
            if tipo == "equipe":
                falas = ["Quantos pedidos estão atrasados?", "E quais são eles?"]
            nomes.append((o.pid, o.no))
        s.ligar()
        achados = {(o.pid, o.no): o.nome for o in s.oferece()}
        try:
            r = subprocess.run([py, "-X", "utf8", str(Path(__file__).parent / "clientes.py"), s.base, s.chaves.chave, *(achados[n] for n in nomes), *falas], capture_output=True, text=True, encoding="utf-8", timeout=240)  # noqa: S603 (script desta pasta)
        finally:
            s.desligar()
            lab.fechar()
        linhas = [x for x in r.stdout.splitlines() if x]
        print(*linhas, sep="\n")
        ruins = [x for x in linhas if not x.endswith("True")]
        if r.returncode or ruins or not linhas:
            print(r.stderr[-3000:])
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
