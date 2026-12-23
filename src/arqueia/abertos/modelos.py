"""Os modelos abertos deste computador: catálogo, downloads, arquivos da pessoa e a conversa com qualquer um deles."""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from arqueia.abertos import fichas, maquina
from arqueia.abertos.baixar import ATIVOS, Arquivo, Baixa, Baixas, gb
from arqueia.abertos.motor import CONTEXTO, Motor, Pedido, ambiente, servidor
from arqueia.armazenamento import arquivos as aq
from arqueia.config import Pastas
from arqueia.erros import ErroArqueia

CASA = "https://huggingface.co"
ABERTO, PROPRIO = "aberto:", "gguf:"
MOVER = "mudar-pasta"
PROCESSADOR = "processador"
PEQUENO = 10**9  # até este tamanho, abrir duas vezes é rápido, e o processador pode ganhar da placa
MEDIDA = [{"role": "user", "content": "Conte de um até trinta, por extenso."}]
MINIMO_MEDIDO = 24  # com menos tokens que isto, a velocidade medida engana


def e_aberto(ref: str) -> bool:
    """O que roda no motor da Arqueia. O resto é nome de modelo do Ollama, como sempre foi."""
    return ref.startswith((ABERTO, PROPRIO))


class Preferencias:
    """Escolhas deste computador: pasta, favoritos, velocidades medidas e arquivos próprios. Não viajam no projeto."""

    def __init__(self, arquivo: Path) -> None:
        self.arquivo, self.trava = arquivo, threading.RLock()
        vazio = {"pasta": None, "favoritos": [], "medidos": {}, "onde": {}, "proprios": {}}
        try:
            lido = aq.ler_json(arquivo) if arquivo.is_file() else {}
        except ErroArqueia:
            lido = {}
        self.d: dict[str, Any] = {k: lido.get(k, v) if isinstance(lido, dict) and isinstance(lido.get(k, v), type(v) if v is not None else (str, type(None))) else v for k, v in vazio.items()}

    def gravar(self) -> None:
        with self.trava:
            aq.gravar_json(self.arquivo, self.d)

    def favorito(self, k: str) -> bool:
        with self.trava:
            fs = self.d["favoritos"]
            fs.remove(k) if k in fs else fs.append(k)
            self.gravar()
            return k in fs


class Abertos:
    def __init__(self, pastas: Pastas, ler_placas: Callable[[], list[maquina.Placa]] | None = None) -> None:
        self.pastas, self.pref = pastas, Preferencias(pastas.raiz / "abertos.json")
        self.motor, self.baixas = Motor(pastas.registros), Baixas()
        self._ler_placas = ler_placas or (lambda: maquina.placas(servidor(), ambiente))
        self._placas: list[maquina.Placa] | None = None
        self._trava = threading.Lock()
        # O fine-tuning põe aqui as suas respostas: se está treinando, e onde está o arquivo de um ajuste.
        self.ocupado: Callable[[], bool] = lambda: False
        self.adaptador: Callable[[str, str], Path | None] = lambda _a, _r: None

    def fechar(self) -> None:
        self.baixas.fechar()
        self.motor.fechar()

    e_aberto = staticmethod(e_aberto)

    # ------------------------------------------------------------ computador
    def maquina(self, de_novo: bool = False) -> maquina.Maquina:
        with self._trava:
            if self._placas is None or de_novo:
                self._placas = self._ler_placas()
        return maquina.ler(self.pasta, self._placas)

    # ------------------------------------------------------------ pasta
    @property
    def pasta(self) -> Path:
        return Path(p) if (p := self.pref.d["pasta"]) else self.pastas.raiz / "modelos-abertos"

    def ocupa(self) -> int:
        return sum(f.stat().st_size for f in self.pasta.rglob("*") if f.is_file()) if self.pasta.is_dir() else 0

    def mudar_pasta(self, nova: Path) -> None:
        """Leva junto o que já foi baixado. A escolha só vale depois que tudo chegou."""
        velha, nova = self.pasta, nova / "Modelos da Arqueia"
        if nova.resolve() == velha.resolve():
            return
        if velha.resolve() in nova.resolve().parents:
            raise ErroArqueia("Escolha uma pasta fora da pasta atual dos modelos.")
        if any(b.estado in ATIVOS for b in self.baixas.todas.values()):
            raise ErroArqueia("Há um download em andamento. Pause ou espere terminar antes de mudar a pasta.")
        try:
            nova.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise ErroArqueia("Não consigo gravar nesta pasta. Escolha outra.") from e
        if shutil.disk_usage(nova).free < self.ocupa() and nova.drive != velha.drive:
            raise ErroArqueia(f"Faltaria espaço em {nova.drive}. Os modelos ocupam {gb(self.ocupa())}.")
        self.motor.parar()

        def mover(_: Baixa) -> None:
            for d in [q for q in velha.iterdir() if q.is_dir()] if velha.is_dir() else []:
                if not (nova / d.name).exists():
                    shutil.move(str(d), str(nova / d.name))
            self.pref.d["pasta"] = str(nova)
            self.pref.gravar()

        self.baixas.comecar(Baixa(MOVER, "Mudar a pasta dos modelos", [], mover))

    # ------------------------------------------------------------ catálogo
    def _arquivo(self, ref: str) -> tuple[str, dict[str, Any], Path]:
        k, _, nome = ref.removeprefix(ABERTO).partition("/")
        q = fichas.arquivos().get(k)
        a = next((a for a in q["arquivos"] if a["nome"] == nome), None) if q and ref.startswith(ABERTO) else None
        if a is None:
            raise ErroArqueia("Este modelo não está no catálogo desta versão da Arqueia. Escolha outro.")
        return k, a, self.pasta / k / nome

    def caminho(self, ref: str) -> Path:
        if ref.startswith(PROPRIO):
            p = self.pref.d["proprios"].get(ref.removeprefix(PROPRIO))
            if not p or not Path(p["caminho"]).is_file():
                raise ErroArqueia("Este modelo é um arquivo GGUF que não está neste computador. Traga o arquivo de novo ou escolha outro no catálogo.")
            return Path(p["caminho"])
        _, _, p = self._arquivo(ref)
        if not p.is_file():
            raise ErroArqueia(f"{self.nome(ref)} ainda não foi baixado neste computador. Abra o catálogo de modelos e baixe.")
        return p

    def nome(self, ref: str) -> str:
        if ref.startswith(PROPRIO):
            return self.pref.d["proprios"].get(ref.removeprefix(PROPRIO), {}).get("nome", "Arquivo GGUF de outro computador")
        k = ref.removeprefix(ABERTO).partition("/")[0]
        return fichas.FICHAS[k].nome if ref.startswith(ABERTO) and k in fichas.FICHAS else ref

    def familia(self, ref: str) -> str:
        """O modelo, sem importar a versão do arquivo. Um ajuste vale para todas as versões."""
        return ref.removeprefix(ABERTO).partition("/")[0] if ref.startswith(ABERTO) else ""

    def _selo(self, m: maquina.Maquina, ref: str, tamanho: int, extra_mb: int, ativo: float) -> dict[str, Any]:
        return maquina.selo(m, tamanho, max(0, extra_mb * 2**20 - maquina.MOTOR), ativo, self.pref.d["medidos"].get(ref))

    def _um(self, m: maquina.Maquina, k: str) -> dict[str, Any]:
        f, q, med = fichas.FICHAS[k], fichas.arquivos()[k], fichas.medidas().get(k, {})
        arqs = []
        for a in q["arquivos"]:
            ref, (bits, explica) = f"{ABERTO}{k}/{a['nome']}", fichas.quant(a["nome"])
            p = self.pasta / k / a["nome"]
            parte = p.with_name(p.name + ".parte")
            arqs.append({"ref": ref, "nome": a["nome"], "bits": bits, "explica": explica, "tamanho": a["tamanho"], "sha256": a["sha256"], "tem": p.is_file(), "parte": parte.stat().st_size if parte.is_file() else 0, "selo": self._selo(m, ref, a["tamanho"], med.get("extra_mb", 1024), f.ativo)})
        return {
            "id": k, "nome": f.nome, "criador": f.criador, "frase": f.frase, "serve": f.serve, "limites": f.limites, "categorias": fichas.categorias(k),
            "licenca": fichas.LICENCAS[q["licenca"]], "contexto": q["contexto"], "usa_contexto": min(CONTEXTO, q["contexto"]), "parametros": q["parametros"], "repo": q["repo"], "origem": f"{CASA}/{q['repo']}",
            "ferramentas": [med.get("ferramentas"), fichas.FERRAMENTAS], "portugues": [med.get("portugues"), fichas.PORTUGUES],
            "pensa": f.pensa, "sempre_pensa": f.sempre_pensa, "ajusta": "original" in q, "arquivos": arqs,
        }

    def ver(self, de_novo: bool = False) -> dict[str, Any]:
        m = self.maquina(de_novo)
        ms = [self._um(m, k) for k in fichas.FICHAS]
        bons = [q for q in ms if q["arquivos"][0]["selo"]["nivel"] == "bem" and {"agente", "portugues"} <= set(q["categorias"])]
        for q in ms:
            q["recomendado"] = q in bons[-4:]  # a lista vai do menor ao maior: ficam os mais capazes que rodam bem
        proprios = [{"ref": PROPRIO + i, "nome": p["nome"], "caminho": p["caminho"], "tem": (e := Path(p["caminho"]).is_file()), "tamanho": (t := Path(p["caminho"]).stat().st_size if e else 0), "selo": self._selo(m, PROPRIO + i, t, 1024, 1.0)} for i, p in self.pref.d["proprios"].items()]
        return {"maquina": m.ver(), "pasta": str(self.pasta), "ocupa": self.ocupa(), "modelos": ms, "proprios": proprios, "favoritos": self.pref.d["favoritos"], "categorias": fichas.CATEGORIAS, "conferido": fichas.CONFERIDO, "motor": servidor().is_file()}

    def refs(self, k: str) -> list[dict[str, Any]]:
        """As versões do arquivo de um modelo, e quais já estão aqui."""
        return [{"ref": f"{ABERTO}{k}/{a['nome']}", "tamanho": a["tamanho"], "tem": (self.pasta / k / a["nome"]).is_file()} for a in fichas.arquivos()[k]["arquivos"]]

    # ------------------------------------------------------------ baixar e apagar
    def baixar(self, ref: str) -> None:
        k, a, p = self._arquivo(ref)
        if self.baixas.ativa(MOVER):
            raise ErroArqueia("A pasta dos modelos está mudando de lugar. Espere terminar.")
        q = fichas.arquivos()[k]
        self.baixas.comecar(Baixa(ref, fichas.FICHAS[k].nome, [Arquivo(f"{CASA}/{q['repo']}/resolve/{q['rev']}/{a['nome']}", p, a["tamanho"], a["sha256"])]))

    def apagar(self, ref: str) -> None:
        if ref.startswith(PROPRIO):  # o arquivo é da pessoa: só sai da lista
            self.pref.d["proprios"].pop(ref.removeprefix(PROPRIO), None)
            self.pref.gravar()
            return
        _, _, p = self._arquivo(ref)
        self.baixas.esquecer(ref)
        if self.motor.carregado == p:
            self.motor.parar()
        try:
            for f in (p, p.with_name(p.name + ".parte")):
                f.unlink(missing_ok=True)
            if p.parent.is_dir() and not any(p.parent.iterdir()):
                p.parent.rmdir()
        except OSError as e:
            raise ErroArqueia("O arquivo está em uso por outro programa. Feche-o e tente de novo.") from e

    def trazer(self, p: Path) -> str:
        """Um GGUF que a pessoa já tem. Fica onde está."""
        try:
            with p.open("rb") as f:
                marca = f.read(4)
        except OSError as e:
            raise ErroArqueia("Não consegui ler este arquivo.") from e
        if marca != b"GGUF":
            raise ErroArqueia("Este arquivo não é um modelo GGUF. Procure a versão GGUF do modelo.")
        i = hashlib.sha256(str(p.resolve()).lower().encode()).hexdigest()[:12]
        self.pref.d["proprios"][i] = {"nome": p.stem[:80], "caminho": str(p)}
        self.pref.gravar()
        return PROPRIO + i

    # ------------------------------------------------------------ usar
    def pedido(self, ref: str, adaptador: Path | None = None) -> Pedido:
        caminho, m = self.caminho(ref), self.maquina()
        onde = self.pref.d["onde"].get(ref)
        if onde == PROCESSADOR:
            return Pedido(caminho, adaptador, None)
        # A escolha guarda o nome da placa: se ela foi trocada, a medida antiga não vale.
        placa = next((p for p in m.placas if p.nome == onde), m.placa)
        return Pedido(caminho, adaptador, placa.id if placa else None)

    def _medir_onde(self, ref: str, cancelou: Callable[[], bool] = lambda: False) -> None:
        """Pede a mesma frase à placa e ao processador, e guarda o mais rápido. Sem placa dedicada, a integrada também disputa."""
        m, caminho, ritmos = self.maquina(), self.caminho(ref), {}
        placa = m.placa or max(m.placas, key=lambda p: p.memoria, default=None)
        if placa is None:
            return
        for nome, onde in ((placa.nome, placa.id), (PROCESSADOR, None)):
            with contextlib.suppress(ErroArqueia):  # se um dos dois não abre o modelo, vale o outro
                r = self.motor.conversar(Pedido(caminho, None, onde), MEDIDA, maximo=48, temperatura=0.0, cancelou=cancelou)
                if r["cancelado"]:
                    return
                if r["ritmo"] and (r["uso"].get("completion_tokens") or 0) >= MINIMO_MEDIDO and not (onde and caminho in self.motor.sem_placa):
                    ritmos[nome] = float(r["ritmo"])
        if ritmos:
            self.pref.d["onde"][ref] = max(ritmos, key=lambda k: ritmos[k])
            self.pref.gravar()

    def _falta_medir(self, ref: str) -> bool:
        return ref not in self.pref.d["onde"] and self.maquina().placa is not None and self.caminho(ref).stat().st_size <= PEQUENO

    def conversar(self, ref: str, falas: list[dict[str, Any]], ferramentas: list[dict[str, Any]] | None = None, *, adaptador: Path | None = None, no_treino: bool = False, medir: bool = False, **x: Any) -> dict[str, Any]:
        if self.ocupado() and not no_treino:
            raise ErroArqueia("Há um fine-tuning em andamento, e ele precisa da memória toda. Espere terminar para conversar com um modelo aberto.")
        if not adaptador and not no_treino and self._falta_medir(ref):
            self._medir_onde(ref, x.get("cancelou", lambda: False))
        r = self.motor.conversar(self.pedido(ref, adaptador), falas, ferramentas, **x)
        if r["ritmo"] and (r["uso"].get("completion_tokens") or 0) >= MINIMO_MEDIDO:
            # Na conversa, vale a melhor: outro programa ocupando a placa não rebaixa o selo. O botão Testar mede de novo.
            antes = 0.0 if medir else self.pref.d["medidos"].get(ref, 0.0)
            self.pref.d["medidos"][ref] = max(antes, round(float(r["ritmo"]), 1))
            self.pref.gravar()
        r["avisos"], self.motor.avisos = self.motor.avisos, []
        return r

    def testar(self, ref: str) -> dict[str, Any]:
        """Uma resposta de verdade, para medir a velocidade neste computador."""
        self._medir_onde(ref)
        t, onde = time.monotonic(), self.pref.d["onde"].get(ref)
        r = self.conversar(ref, [{"role": "user", "content": "Explique em duas frases, em português, o que é um modelo de linguagem."}], maximo=400, medir=True)
        return {"texto": r["texto"] or "Ele usou todo o espaço raciocinando e não chegou a responder.", "ritmo": r["ritmo"], "segundos": time.monotonic() - t, "avisos": r["avisos"], "onde": onde}
