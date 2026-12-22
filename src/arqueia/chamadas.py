"""O que o Windows pede à Arqueia e o que ela pede a ele: abrir um arquivo, escolher onde salvar, mudar o tamanho."""

from __future__ import annotations

import ctypes
import hashlib
import logging
import sys
import threading
import uuid
from collections.abc import Callable
from ctypes import wintypes as wt
from pathlib import Path
from typing import Any

from arqueia.armazenamento.arquivo import EXTENSAO
from arqueia.config import Pastas

registro = logging.getLogger("arqueia")
TIPO = f"Projeto da Arqueia (*{EXTENSAO})"
ESPERA_SEMPRE = 0xFFFFFFFF


def nome_unico(pastas: Pastas, fim: str = "") -> str:
    """Um nome por pasta de dados, para o trinco e o sinal entre duas aberturas."""
    return "Arqueia-" + hashlib.sha256(str(pastas.raiz.resolve()).lower().encode()).hexdigest()[:24] + fim


def arquivo_pedido(args: list[str]) -> Path | None:
    """O Windows passa o arquivo dos dois cliques como argumento."""
    return next((Path(a).absolute() for a in args if a.lower().endswith(EXTENSAO)), None)


def documentos() -> str:
    """A pasta Documentos de verdade, que pode estar no OneDrive."""
    if sys.platform != "win32":
        return str(Path.home())
    b = ctypes.create_unicode_buffer(260)
    return b.value if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 else str(Path.home())


# ---------------------------------------------------------------- recado de uma abertura para a outra
def _kernel() -> Any:
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateEventW.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    k.SetEvent.argtypes = (ctypes.c_void_p,)
    return k


def deixar_pedido(pastas: Pastas, arquivo: Path) -> None:
    """A segunda abertura anota o arquivo na pasta de dados e toca o sinal. A janela que já existe faz o resto."""
    d = pastas.raiz / "abrir"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{uuid.uuid4().hex}.txt").write_text(str(arquivo), encoding="utf-8")
    k = _kernel()
    k.SetEvent(k.CreateEventW(None, False, False, nome_unico(pastas, "-abrir")))


def recolher(pastas: Pastas) -> list[Path]:
    out = []
    for f in sorted((pastas.raiz / "abrir").glob("*.txt"), key=lambda q: q.stat().st_mtime_ns):
        texto = f.read_text(encoding="utf-8").strip()
        f.unlink(missing_ok=True)
        if p := arquivo_pedido([texto]):
            out.append(p)
    return out


def escutar(pastas: Pastas, ao_chegar: Callable[[list[Path]], None]) -> None:
    """Dorme até o sinal tocar: não gasta processador enquanto espera."""
    if sys.platform != "win32":
        return
    k = _kernel()
    sinal = k.CreateEventW(None, False, False, nome_unico(pastas, "-abrir"))

    def laco() -> None:
        while k.WaitForSingleObject(sinal, ESPERA_SEMPRE) == 0:
            try:
                if fs := recolher(pastas):
                    ao_chegar(fs)
            except Exception:
                registro.exception("não consegui atender o pedido de abrir")

    threading.Thread(target=laco, daemon=True, name="pedidos").start()


# ---------------------------------------------------------------- caixas do Windows
class CaixasDaJanela:
    """Implementa ``Janela``, do Laboratório, com a janela do pywebview. Tudo roda na linha da própria janela."""

    def __init__(self, janela: Any) -> None:
        self.w, self.pasta, self.trava = janela, "", threading.Lock()

    def _na_janela(self, f: Callable[[], Any]) -> Any:
        from System import Action  # type: ignore[import-not-found]  (vem do pythonnet)

        saida: list[Any] = []
        self.w.native.Invoke(Action(lambda: saida.append(f())))
        return saida[0] if saida else None

    def _perguntar(self, tipo: Any, tipos: tuple[str, ...] = (TIPO,), **x: Any) -> Path | None:
        if not self.trava.acquire(blocking=False):  # já há uma caixa aberta
            return None
        try:
            r = self._na_janela(lambda: self.w.create_file_dialog(tipo, file_types=tipos, **x))
        finally:
            self.trava.release()
        if not r:
            return None
        f = Path(r if isinstance(r, str) else r[0])
        self.pasta = str(f.parent)
        return f

    def onde_salvar(self, nome: str, pasta: str) -> Path | None:
        import webview

        limpo = "".join(c if c.isalnum() or c in " .-_()," else "_" for c in nome).strip(" .") or "projeto"
        return self._perguntar(webview.FileDialog.SAVE, directory=pasta or self.pasta or documentos(), save_filename=limpo + EXTENSAO)

    def qual_abrir(self) -> Path | None:
        import webview

        return self._perguntar(webview.FileDialog.OPEN, directory=self.pasta or documentos())

    def qual_gguf(self) -> Path | None:
        import webview

        return self._perguntar(webview.FileDialog.OPEN, ("Modelo aberto (*.gguf)",), directory=self.pasta or documentos())

    def qual_pasta(self) -> Path | None:
        import webview

        return self._perguntar(webview.FileDialog.FOLDER, (), directory=self.pasta or documentos())

    def zoom(self, fator: float) -> None:
        def muda() -> None:
            self.w.native.webview.ZoomFactor = float(fator)

        self._na_janela(muda)

    def chamar(self) -> None:
        """Pisca na barra de tarefas até a pessoa voltar. Não rouba o foco nem faz barulho."""

        class Pisca(ctypes.Structure):
            _fields_ = (("tamanho", wt.UINT), ("janela", wt.HWND), ("como", wt.DWORD), ("vezes", wt.UINT), ("ritmo", wt.DWORD))

        TUDO, ATE_VOLTAR = 3, 12
        x = Pisca(ctypes.sizeof(Pisca), int(self._na_janela(lambda: self.w.native.Handle.ToInt64())), TUDO | ATE_VOLTAR, 0, 0)
        ctypes.windll.user32.FlashWindowEx(ctypes.byref(x))
