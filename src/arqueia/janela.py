"""O programa em si: uma janela do Windows com a interface dentro e o motor ao lado, só neste computador."""

from __future__ import annotations

import ctypes
import logging
import multiprocessing
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from arqueia import __version__, chamadas
from arqueia.config import Pastas, descobrir, tema_guardado
from arqueia.erros import ErroArqueia

# Sempre a mesma porta quando dá: a posição dos painéis e o tema ficam guardados por endereço.
PORTAS = range(47831, 47841)
MINIMO = (760, 520)
WEBVIEW2 = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
registro = logging.getLogger("arqueia")
AVISO, PERGUNTA, SALVAR, ERRO = 0x40, 0x24, 0x33, 0x10
SIM, NAO = 6, 7

ABRINDO = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Arqueia</title><style>
html{height:100%%;background:%(fundo)s;color:%(texto)s;font:15px "Segoe UI",sans-serif}body{height:100%%;margin:0;display:grid;place-content:center;justify-items:center;gap:22px}
svg{width:112px;height:auto}i{display:block;width:190px;height:3px;border-radius:3px;background:linear-gradient(90deg,transparent,#8B3DFF,transparent) 0/45%% 100%% no-repeat;animation:a 1.1s infinite alternate ease-in-out}
@keyframes a{to{background-position:100%% 0}}@media(prefers-reduced-motion:reduce){i{animation:none}}</style><body>%(simbolo)s<i></i><span>Abrindo a Arqueia</span></body></html>"""


def caixa(texto: str, tipo: int = ERRO) -> int:
    """Aviso do próprio Windows, para quando a janela ainda não existe ou já está fechando."""
    if sys.platform != "win32":
        print(texto, file=sys.stderr)
        return SIM
    return int(ctypes.windll.user32.MessageBoxW(None, texto, "Arqueia", tipo | 0x10000))


def titulo(pastas: Pastas) -> str:
    return f"Arqueia {__version__}{' portátil' if pastas.portatil else ''}"


def anotar(pastas: Pastas) -> Path:
    pastas.registros.mkdir(parents=True, exist_ok=True)
    arquivo = pastas.registros / "arqueia.log"
    h = RotatingFileHandler(arquivo, maxBytes=2_000_000, backupCount=2, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    raiz = logging.getLogger()
    raiz.addHandler(h)
    raiz.setLevel(logging.INFO)
    # Os pedidos trazem a chave da sessão no endereço e não interessam a ninguém.
    for nome in ("uvicorn.access", "httpx", "httpcore"):
        logging.getLogger(nome).setLevel(logging.WARNING)
    return arquivo


# ---------------------------------------------------------------- uma janela por pasta de dados
def ja_aberta(pastas: Pastas, espera: float = 12) -> bool:
    """Duas janelas gravando nos mesmos projetos se atrapalhariam. A segunda só chama a primeira.

    Se a primeira existe mas não tem janela, ela está abrindo ou terminando de fechar: vale esperar para saber qual dos dois.
    """
    if sys.platform != "win32":
        return False
    kernel, user = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32")
    kernel.CreateMutexW.restype = user.FindWindowW.restype = ctypes.c_void_p
    fim = time.monotonic() + espera
    while True:
        trinco = kernel.CreateMutexW(None, False, chamadas.nome_unico(pastas))
        if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS
            ja_aberta.trinco = trinco  # type: ignore[attr-defined]  (vive até o programa acabar)
            return False
        kernel.CloseHandle(ctypes.c_void_p(trinco))
        if j := user.FindWindowW(None, titulo(pastas)):
            user.ShowWindow(ctypes.c_void_p(j), 9)  # SW_RESTORE
            user.SetForegroundWindow(ctypes.c_void_p(j))
            return True
        if time.monotonic() > fim:
            return True
        time.sleep(0.1)


def _pedido_de_ultima_hora(pastas: Pastas) -> None:
    """Um arquivo pedido enquanto a janela fechava abre em uma nova, que espera esta terminar."""
    if (fs := chamadas.recolher(pastas)) and getattr(sys, "frozen", False):
        subprocess.Popen([sys.executable, str(fs[-1])])  # noqa: S603 (é o próprio programa, e o arquivo já passou pela conferência da extensão)


def tem_webview2() -> bool:
    if sys.platform != "win32":
        return True
    import winreg

    for raiz, base in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node"), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE"), (winreg.HKEY_CURRENT_USER, "Software")):
        try:
            with winreg.OpenKey(raiz, rf"{base}\{WEBVIEW2}") as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):  # noqa: S104 (é uma versão, não um endereço)
                    return True
        except OSError:
            continue
    return False


def escuro() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except (ImportError, OSError):
        return False


# ---------------------------------------------------------------- motor
def porta() -> socket.socket:
    for p in PORTAS:
        s = socket.socket()
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # no Windows, impede outro programa de escutar junto
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            s.bind(("127.0.0.1", p))
            s.listen(128)
            return s
        except OSError:
            s.close()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(128)
    return s


class Motor:
    """O servidor local, numa linha à parte. ``subir`` demora: é aqui que NumPy e companhia são carregados."""

    def __init__(self, pastas: Pastas) -> None:
        self.pastas, self.lab, self.servidor, self.linha = pastas, None, None, None  # type: ignore[assignment]
        self.lab: Any
        self.servidor: Any

    def subir(self) -> str:
        import uvicorn

        from arqueia.api.app import criar

        chave = secrets.token_urlsafe(32)
        app = criar(self.pastas, chave)
        self.lab = app.state.lab
        s = porta()
        self.servidor = uvicorn.Server(uvicorn.Config(app, log_config=None, access_log=False, server_header=False, timeout_graceful_shutdown=1))
        self.linha = threading.Thread(target=self.servidor.run, kwargs={"sockets": [s]}, daemon=True, name="servidor")
        self.linha.start()
        for _ in range(400):
            if self.servidor.started:
                return f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c={chave}"
            time.sleep(0.025)
        raise ErroArqueia("O motor da Arqueia não respondeu a tempo. Feche e abra o programa.")

    def treinando(self) -> bool:
        return bool(self.lab and self.lab.modelos.fila.algum())

    def descer(self) -> None:
        if self.lab:
            self.lab.fechar()
        if self.servidor and self.linha:
            self.servidor.should_exit = True
            self.linha.join(3)


def medida() -> tuple[int, int]:
    """Tamanho da janela quando não está maximizada: cabe na tela, seja qual for o monitor."""
    if sys.platform != "win32":
        return 1440, 900
    u = ctypes.windll.user32
    escala = max(1.0, (u.GetDpiForSystem() or 96) / 96)
    return max(MINIMO[0], min(1440, int(u.GetSystemMetrics(0) / escala * 0.92))), max(MINIMO[1], min(900, int(u.GetSystemMetrics(1) / escala * 0.86)))


def _salvar_antes(motor: Motor) -> bool:
    """Pergunta por cada aba que tem um arquivo e mudou, começando pela que está à vista. Devolve se pode fechar."""
    lab = motor.lab
    if not lab or not lab.aberto:
        return True
    return all(_salvar_um(lab, pid) for pid in dict.fromkeys([lab.aberto, *lab.abas]))


def _salvar_um(lab: Any, pid: str) -> bool:
    from arqueia.armazenamento import arquivo as ar

    try:
        e = ar.estado(lab.dep, pid)
    except ErroArqueia:  # o projeto foi excluído
        return True
    if not e or e["salvo"]:
        return True
    r = caixa(f"Salvar as mudanças em {e['nome']}?\n\nSe escolher Não, elas continuam guardadas na Arqueia, mas o arquivo fica como estava.", SALVAR)
    if r != SIM:
        return r == NAO
    try:
        ar.salvar(lab.dep, pid)
        return True
    except ar.MudouFora as x:
        if caixa(f"{x.mensagem}\n\nSubstituir pelo que está aqui?", PERGUNTA) != SIM:
            return False
        ar.salvar(lab.dep, pid, substituir=True)
        return True
    except ErroArqueia as x:
        caixa(x.mensagem)
        return False


def abrir(pastas: Pastas, pedido: Path | None = None) -> None:
    import webview

    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.settings["ALLOW_FILE_URLS"] = False
    motor, noite, estado = Motor(pastas), tema == "escuro" if (tema := tema_guardado(pastas)) else escuro(), {"pode": False, "saindo": False, "erro": None}
    simbolo = (Path(__file__).parent / "web/img/Arqueia-simbolo.svg").read_text(encoding="utf-8")
    simbolo = simbolo[simbolo.index("<svg") :]
    fundo = "#17101F" if noite else "#FAF7FE"
    largura, altura = medida()
    w = webview.create_window(titulo(pastas), html=ABRINDO % {"fundo": fundo, "texto": "#EDE6F5" if noite else "#24003C", "simbolo": simbolo}, width=largura, height=altura, min_size=MINIMO, background_color=fundo, text_select=True, zoomable=False, maximized=True)

    def chegou(fs: list[Path]) -> None:
        motor.lab.pedidos += fs
        w.run_js("document.dispatchEvent(new Event('arqueia-abrir'))")

    def comecar() -> None:
        try:
            t = time.perf_counter()
            url = motor.subir()
            motor.lab.janela, motor.lab.pedidos = chamadas.CaixasDaJanela(w), [*chamadas.recolher(pastas), *([pedido] if pedido else [])]
            chamadas.escutar(pastas, chegou)
            w.load_url(url)
            registro.info("motor pronto em %.2f s", time.perf_counter() - t)
        except Exception as e:
            registro.exception("não abriu")
            estado["erro"], estado["pode"] = e, True
            w.destroy()

    def sair() -> None:
        # Dá à tela a chance de gravar o que ainda estava no ar.
        try:
            w.run_js("document.dispatchEvent(new Event('arqueia-fechar'))")
            time.sleep(0.4)
        except Exception:
            registro.exception("a tela não respondeu ao fechar")
        try:
            if w.evaluate_js("document.body.dataset.pendente || ''") and caixa("Há dados mudados e ainda não salvos em uma janela de dados.\n\nSair e perder essas mudanças?", PERGUNTA) != SIM:
                return
            if not _salvar_antes(motor):
                return
        except Exception:  # um defeito aqui não pode prender a pessoa no programa
            registro.exception("não consegui conferir o arquivo ao fechar")
        finally:
            estado["saindo"] = False
        estado["pode"] = True
        w.destroy()

    def fechando() -> bool:
        if estado["pode"]:
            return True
        if estado["saindo"]:
            return False
        if motor.treinando() and caixa("Há um treino em andamento.\n\nAo sair, ele para no ponto em que está, e dá para continuar depois.\n\nSair agora?", PERGUNTA) != SIM:
            return False
        estado["saindo"] = True
        threading.Thread(target=sair, daemon=True).start()
        return False

    w.events.closing += fechando
    webview.start(comecar, gui="edgechromium", private_mode=False, storage_path=str(pastas.raiz / "navegador"))
    motor.descer()
    if estado["erro"]:
        raise estado["erro"]


def main() -> None:
    multiprocessing.freeze_support()
    # A biblioteca de contas reserva memória por núcleo. Quatro bastam aqui, e o treino cuida dos seus próprios.
    os.environ.setdefault("OPENBLAS_NUM_THREADS", str(min(4, os.cpu_count() or 1)))
    # Num programa sem console, estas saídas não existem, e algumas bibliotecas escrevem nelas.
    for nome in ("stdout", "stderr"):
        if getattr(sys, nome) is None:
            setattr(sys, nome, open(os.devnull, "w", encoding="utf-8"))  # noqa: SIM115, PTH123 (vive até o fim)
    if len(sys.argv) == 3 and sys.argv[1] == "--conferir":
        from arqueia.conferir import conferir

        sys.exit(conferir(Path(sys.argv[2])))
    arquivo = None
    try:
        pastas = descobrir()
        pedido = chamadas.arquivo_pedido(sys.argv[1:])
        if ja_aberta(pastas):
            if pedido:
                chamadas.deixar_pedido(pastas, pedido)
            return
        arquivo = anotar(pastas)
        registro.info("Arqueia %s em %s", __version__, pastas.raiz)
        if not tem_webview2():
            raise ErroArqueia("A Arqueia usa o WebView2, da Microsoft, para desenhar a janela, e ele não está neste computador. Instale o “WebView2 Runtime” pelo site da Microsoft e abra a Arqueia de novo.")
        abrir(pastas, pedido)
        _pedido_de_ultima_hora(pastas)
    except Exception as e:
        registro.exception("a Arqueia não abriu")
        caixa((e.mensagem if isinstance(e, ErroArqueia) else f"A Arqueia não conseguiu abrir.\n\n{e}") + (f"\n\nRegistro: {arquivo}" if arquivo else ""))
        sys.exit(1)
    registro.info("encerrada")
    logging.shutdown()
    os._exit(0)  # Tudo já foi gravado. A saída normal esperaria à toa por bibliotecas de fora.


if __name__ == "__main__":
    main()
