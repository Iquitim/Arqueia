# PyInstaller: programa em pasta, sem console. Uso: uv run --group build python empacotar/montar.py
# ruff: noqa
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

AQUI = Path(SPECPATH)  # noqa: F821
FONTE, RECURSOS = AQUI.parent / "src/arqueia", AQUI.parent / "build/recursos"
# O que é lido do disco, e não importado: a interface, os exemplos já treinados e os fontes que vão no modelo exportado.
dados = [(str(FONTE / "web"), "arqueia/web"), (str(FONTE / "exemplos/treinados"), "arqueia/exemplos/treinados")]
dados += [(str(f), str(Path("arqueia") / f.relative_to(FONTE).parent)) for f in [*FONTE.glob("exportar/*.py"), FONTE / "familias/tabela/prever.py", FONTE / "familias/serie/metodos.py", FONTE / "familias/serie/adaptativa.py"]]
dados += [(str(FONTE / "abertos/*.json"), "arqueia/abertos"), (str(FONTE / "abertos/treino/*.*"), "arqueia/abertos/treino")]
dados += [(str(FONTE / "frameworks/textos/*.py"), "arqueia/frameworks/textos"), (str(FONTE / "frameworks/travas/*.txt"), "arqueia/frameworks/travas")]
dados += [(str(AQUI.parent / "terceiros"), "arqueia/terceiros")]  # o motor dos modelos abertos, trazido por ferramentas/buscar_motor.py
dados += copy_metadata("lebre")  # a versão dela vai no modelo exportado
dados += collect_data_files("webview")

a = Analysis(  # noqa: F821
    [str(AQUI / "entrada.py")],
    pathex=[str(AQUI.parent / "src")],
    datas=dados,
    hiddenimports=collect_submodules("arqueia") + collect_submodules("uvicorn") + collect_submodules("lebre") + ["webview.platforms.edgechromium", "webview.platforms.winforms"],
    excludes=["matplotlib", "IPython", "pytest", "ruff", "PyInstaller", "tkinter", "pandas", "onnx.backend", "onnx.reference", "webview.platforms.gtk", "webview.platforms.qt", "webview.platforms.cef", "PyQt5", "PyQt6", "PySide6"],
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Arqueia", console=False, icon=str(RECURSOS / "arqueia.ico"), version=str(RECURSOS / "versao.txt"), upx=False)  # noqa: F821
COLLECT(exe, a.binaries, a.datas, name="Arqueia", upx=False)  # noqa: F821
