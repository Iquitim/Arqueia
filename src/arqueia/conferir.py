"""Prova do pacote montado: abre exemplos, executa, treina em outro processo e exporta, sem janela. Uso: Arqueia.exe --conferir saida.json"""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any


def _motor_aberto() -> bool:
    """O motor dos modelos abertos abre daqui, e as receitas do fine-tuning vieram junto."""
    from arqueia.abertos import complemento, motor

    r = subprocess.run([str(motor.servidor()), "--version"], env=motor.ambiente(), capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)  # noqa: S603 (é o motor que vem com a Arqueia)
    return r.returncode == 0 and all(p.is_file() for p in (complemento.RECEITAS / "treinar.py", complemento.RECEITAS / "placa.txt", motor.pasta_do_motor() / "conversor/convert_lora_to_gguf.py"))


def _provar(pasta: Path) -> dict[str, Any]:
    from arqueia.config import Pastas
    from arqueia.exemplos.galeria import EXEMPLOS
    from arqueia.janela import Motor

    t0 = time.perf_counter()
    motor = Motor(Pastas(pasta))
    url = motor.subir()
    out: dict[str, Any] = {"subir_s": round(time.perf_counter() - t0, 2)}
    import httpx

    base = url.split("/entrar")[0]
    with httpx.Client(base_url=base, headers={"origin": base}, timeout=60, follow_redirects=True) as c:
        pagina = c.get(url)
        out["pagina"] = pagina.status_code == 200 and "<title>" in pagina.text
        out["sem_chave_recusa"] = httpx.get(base + "/api/projetos").status_code == 403
        out["motor_aberto"] = _motor_aberto()
        out["catalogos"] = [len(c.get("/api/abertos/modelos").raise_for_status().json()["modelos"]), len(c.get("/api/abertos/dados").raise_for_status().json()["bases"])]
        out["exemplos"] = {}
        for e in EXEMPLOS:
            pid = c.post("/api/projetos", json={"exemplo": e}).raise_for_status().json()["id"]
            linhas = [json.loads(q) for q in c.post(f"/api/projetos/{pid}/executar").raise_for_status().text.splitlines() if q]
            out["exemplos"][e] = not any("erro" in q or "falta" in q for q in linhas)
            if e == "licao":
                licao = pid
        g = c.get(f"/api/projetos/{licao}").json()
        cap = next(n for n in g["nos"] if n["tipo"] == "cap_texto")
        cap["params"]["passos"] = 60
        c.put(f"/api/projetos/{licao}/grafo", json={k: g[k] for k in ("nos", "fios")}).raise_for_status()
        c.post(f"/api/projetos/{licao}/modelos/{cap['id']}/treinar").raise_for_status()
        for _ in range(600):
            v = c.get(f"/api/projetos/{licao}/modelos/{cap['id']}/andamento").json()
            if v["estado"] in ("concluído", "falhou", "interrompido"):
                break
            time.sleep(0.1)
        out["treino"] = [v["estado"], v.get("mensagem", ""), round(v["segundos"], 1)]
        out["exportar_bytes"] = len(c.get(f"/api/projetos/{licao}/modelos/{cap['id']}/versoes/1/exportar").raise_for_status().content)
    motor.descer()
    out["ok"] = out["pagina"] and out["sem_chave_recusa"] and out["motor_aberto"] and min(out["catalogos"]) > 10 and all(out["exemplos"].values()) and out["treino"][0] == "concluído" and out["exportar_bytes"] > 1000
    return out


def conferir(saida: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="arqueia-ç-", ignore_cleanup_errors=True) as p:
        try:
            r = _provar(Path(p))
        except Exception:
            r = {"ok": False, "erro": traceback.format_exc()}
    saida.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if r["ok"] else 1
