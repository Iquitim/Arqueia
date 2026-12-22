"""Monta a Arqueia para distribuir: zip portátil, instalador, somas SHA-256 e o portátil já aberto, para testar, em dist/. O que é só do caminho fica em build/.

uv run --group build python empacotar/montar.py
"""

from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
AQUI, DIST, BUILD = RAIZ / "empacotar", RAIZ / "dist", RAIZ / "build"
TERCEIROS = RAIZ / "terceiros"
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(AQUI))

import imagens  # noqa: E402

from arqueia import __version__  # noqa: E402

ISCC = [Path(os.environ.get(v, "")) / resto / "Inno Setup 6/ISCC.exe" for v, resto in (("LOCALAPPDATA", "Programs"), ("PROGRAMFILES(X86)", ""), ("PROGRAMFILES", ""))]
LEIA_PORTATIL = """Este arquivo faz a Arqueia guardar tudo na pasta "dados", ao lado do programa.
Leve a pasta inteira para onde quiser, como um pendrive. Se apagar este arquivo,
a Arqueia passa a usar a pasta do usuário deste computador.
"""


def fase(t: str) -> None:
    print(f"\n== {t}", flush=True)


def versao_do_exe() -> None:
    n = ", ".join([*__version__.split("."), "0", "0", "0"][:4])
    (imagens.DESTINO / "versao.txt").write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers=({n}), prodvers=({n})),
  kids=[StringFileInfo([StringTable('041604B0', [StringStruct('CompanyName', 'Projeto Arqueia'), StringStruct('FileDescription', 'Arqueia'),
    StringStruct('FileVersion', '{__version__}'), StringStruct('ProductName', 'Arqueia'), StringStruct('ProductVersion', '{__version__}'),
    StringStruct('LegalCopyright', 'Licença Apache 2.0')])]), VarFileInfo([VarStruct('Translation', [1046, 1200])])])
""", encoding="utf-8")


def dependencias() -> list[md.Distribution]:
    """Tudo o que vai junto, seguindo o que cada pacote pede."""
    achados, fila = {}, ["arqueia"]
    while fila:
        k = re.sub(r"[-_.]+", "-", fila.pop()).lower()
        if k in achados:
            continue
        try:
            achados[k] = md.distribution(k)
        except md.PackageNotFoundError:  # só existe em outro sistema
            continue
        fila += [re.split(r"[ ;<>=!~\[(]", r, maxsplit=1)[0] for r in achados[k].requires or [] if "extra ==" not in r]
    return [d for k, d in sorted(achados.items()) if k != "arqueia"]


def licencas(destino: Path) -> None:
    partes = ["Programas de terceiros que acompanham a Arqueia, com as licenças de cada um.\n"]
    for d in dependencias():
        lic = d.metadata.get("License-Expression") or next((c.split("::")[-1].strip() for c in d.metadata.get_all("Classifier") or [] if c.startswith("License ::")), "") or (d.metadata.get("License") or "ver texto").splitlines()[0]
        partes.append(f"\n{'=' * 78}\n{d.metadata['Name']} {d.version}: {lic}\n{'=' * 78}\n")
        textos = [f for f in d.files or [] if re.search(r"(licen[sc]e|copying|notice)", f.name, re.I) and f.suffix.lower() not in (".py", ".pyc")]
        partes += [f"\n[{f.name}]\n" + f.locate().read_text(encoding="utf-8", errors="replace") for f in textos if f.locate().is_file()] or ["\n(o pacote não traz o texto; a licença é a indicada acima)\n"]
    py = Path(sys.base_prefix) / "LICENSE.txt"
    if py.is_file():
        partes.append(f"\n{'=' * 78}\nPython {sys.version.split()[0]}\n{'=' * 78}\n" + py.read_text(encoding="utf-8", errors="replace"))
    for nome, f in (("llama.cpp, o motor dos modelos abertos: MIT", "motor/LICENSE-llama.cpp"), ("LLVM OpenMP: Apache 2.0 com exceção LLVM", "motor/LICENSE-LLVM-OpenMP")):
        partes.append(f"\n{'=' * 78}\n{nome}\n{'=' * 78}\n" + (TERCEIROS / f).read_text(encoding="utf-8", errors="replace"))
    destino.write_text("\n".join(partes), encoding="utf-8")


def motor() -> None:
    """O motor dos modelos abertos não fica no repositório. Vem da origem, com a soma conferida."""
    if not all((TERCEIROS / f).is_file() for f in ("motor/llama-server.exe", "conversor/convert_lora_to_gguf.py")):
        fase("Motor dos modelos abertos")
        subprocess.run([sys.executable, str(RAIZ / "ferramentas/buscar_motor.py")], check=True)
    for lixo in TERCEIROS.rglob("__pycache__"):
        shutil.rmtree(lixo)


def programa() -> Path:
    fase("Programa")
    subprocess.run([sys.executable, "-m", "PyInstaller", str(AQUI / "arqueia.spec"), "--noconfirm", "--clean", "--log-level", "WARN", "--distpath", str(BUILD / "programa"), "--workpath", str(BUILD / "pyinstaller")], check=True)
    app = BUILD / "programa/Arqueia"
    shutil.copy2(RAIZ / "LICENSE", app / "LICENÇA.txt")
    licencas(app / "LICENÇAS DE TERCEIROS.txt")
    if (guia := RAIZ / "docs/guia/Guia da Arqueia.pdf").is_file():
        shutil.copy2(guia, app)
    else:
        print("AVISO: sem o guia em PDF. Rode docs/guia/gerar.mjs antes.")
    return app


def conferir(app: Path) -> None:
    fase("Prova do pacote")
    saida = BUILD / "conferencia.json"
    subprocess.run([str(app / "Arqueia.exe"), "--conferir", str(saida)], timeout=300, check=False)
    print(saida.read_text(encoding="utf-8"))
    if not json.loads(saida.read_text(encoding="utf-8"))["ok"]:
        sys.exit("O pacote não passou na prova.")


def portatil(app: Path) -> Path:
    fase("Portátil")
    z = DIST / f"Arqueia-{__version__}-portatil.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
        for p in sorted(app.rglob("*")):
            if p.is_file():
                f.write(p, Path("Arqueia") / p.relative_to(app))
        f.writestr("Arqueia/arqueia-portatil.txt", LEIA_PORTATIL)
    return z


def instalador() -> Path | None:
    fase("Instalador")
    iscc = next((p for p in ISCC if p.is_file()), None)
    if not iscc:
        print("Inno Setup 6 não encontrado. O instalador não foi montado.")
        return None
    subprocess.run([str(iscc), "/Qp", f"/DVersao={__version__}", str(AQUI / "instalador.iss")], check=True)
    return DIST / f"Arqueia-{__version__}-instalador.exe"


def aberta(z: Path, destino: Path) -> bool:
    """Deixa o portátil já aberto, para testar. Troca só o que vem no zip: a pasta dados, com os projetos, fica."""
    app = destino / "Arqueia"
    try:
        if (exe := app / "Arqueia.exe").exists():
            exe.open("r+b").close()  # Falha se o programa estiver aberto, antes de apagar qualquer coisa.
    except PermissionError:
        print(f"AVISO: a Arqueia de {app} está aberta e ficou na versão anterior. Feche-a e monte de novo.")
        return False
    with zipfile.ZipFile(z) as f:
        for nome in {n.split("/")[1] for n in f.namelist()} - {"dados"}:
            velho = app / nome
            if velho.is_dir():
                shutil.rmtree(velho)
            else:
                velho.unlink(missing_ok=True)
        f.extractall(destino)
    return True


def main() -> None:
    DIST.mkdir(exist_ok=True)
    imagens.gerar()
    versao_do_exe()
    motor()
    app = programa()
    conferir(app)
    zipado = portatil(app)
    feitos = [f for f in (zipado, instalador()) if f]
    (DIST / "SHA256.txt").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in feitos), encoding="utf-8", newline="\n")
    fase("Portátil aberto")
    if aberta(zipado, DIST):
        print(DIST / "Arqueia")
    fase("Pronto")
    for f in feitos:
        print(f"{f.name}: {f.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
