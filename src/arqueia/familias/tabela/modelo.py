"""Do canvas ao modelo de tabela: divide os casos, prepara as colunas, ensina e mede."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import numpy as np

from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.tabela import prever as pv
from arqueia.familias.tabela.metodos import ENSINAR, PRECISA_ESCALA

MAX_ESTUDO, MAX_PROVA, MAX_VALORES = 50_000, 10_000, 12
_CODIGO = re.compile(r"^(id|c[óo]d(igo)?|n[ºo°]|matr[íi]cula|cpf|cnpj|pedido)\b", re.I)


@dataclass
class Partes:
    estudo: np.ndarray
    ajuste: np.ndarray
    final: np.ndarray


@dataclass
class Resultado:
    modelo: dict[str, Any]
    estados: dict[str, dict[str, np.ndarray]]
    medidas: dict[str, Any]
    erros: np.ndarray  # um por caso da prova de ajuste, para comparar versões caso a caso


def tarefa_de(t: Tabela, alvo: str, pedida: str) -> str:
    if t.tipos[alvo] != "numero":
        if pedida == "estimar":
            raise ErroArqueia(f"A coluna {alvo} não é de números, então o modelo só pode responder um tipo.")
        return "classificar"
    if pedida != "auto":
        return pedida
    v = t.col[alvo][~np.isnan(t.col[alvo])]
    us = np.unique(v)
    return "classificar" if len(us) <= 10 and np.all(us == np.round(us)) and len(us) < len(v) / 5 else "estimar"


def _dividir(n: int) -> Partes:
    """60% estudo, 20% ajuste e 20% prova final, sempre com o mesmo sorteio para a mesma quantidade de linhas."""
    o = np.random.default_rng(20261221).permutation(n)
    a, b = int(n * 0.6), int(n * 0.8)
    return Partes(o[:a][:MAX_ESTUDO], o[a:b][:MAX_PROVA], o[b:][:MAX_PROVA])


def montar_preparo(t: Tabela, alvo: str, fora: list[str], quais: np.ndarray) -> tuple[list[dict[str, Any]], list[str]]:
    """Escolhe e descreve as colunas. Códigos e textos livres ficam de fora, com aviso."""
    preparo, avisos = [], []
    for c in t.nomes:
        if c == alvo or c in fora:
            continue
        v = t.col[c][quais]
        if t.tipos[c] == "data":
            avisos.append(f"{c} é uma data e ficou de fora.")
        elif t.tipos[c] == "numero":
            ok = v[~np.isnan(v)]
            if len(ok) == 0 or ok.min() == ok.max():
                avisos.append(f"{c} tem sempre o mesmo valor e ficou de fora.")
            elif _CODIGO.match(c) and len(np.unique(ok)) > 0.9 * len(ok):
                avisos.append(f"{c} parece um código e ficou de fora.")
            else:
                preparo.append({"coluna": c, "tipo": "numero", "meio": float(np.median(ok)), "min": float(ok.min()), "max": float(ok.max())})
        else:
            us, ns = np.unique(v[v != ""], return_counts=True)
            if len(us) > max(30, 0.4 * len(v)):
                avisos.append(f"{c} tem um valor diferente em quase toda linha e ficou de fora.")
            elif len(us) > 1:
                o = np.argsort(-ns, kind="stable")[:MAX_VALORES]
                preparo.append({"coluna": c, "tipo": "tipo", "valores": [str(us[i]) for i in o]})
    return preparo, avisos


def nomes_entradas(preparo: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Cada número que entra no modelo: a coluna e, para tipos, o valor que ele marca."""
    out = []
    for p in preparo:
        out += [{"coluna": p["coluna"], "valor": None}] if p["tipo"] == "numero" else [{"coluna": p["coluna"], "valor": q} for q in p["valores"]]
    return out


def matriz(preparo: list[dict[str, Any]], t: Tabela, quais: np.ndarray) -> np.ndarray:
    """O mesmo que ``prever.preparar``, direto das colunas, para muitas linhas."""
    cols = []
    for p in preparo:
        v = t.col[p["coluna"]][quais]
        if p["tipo"] == "numero":
            cols.append(np.where(np.isnan(v), p["meio"], v))
        else:
            cols += [(v == q).astype(float) for q in p["valores"]]
    return np.column_stack(cols)


def _percorrer_matriz(modelo: dict[str, Any], estados: dict[str, Any], x: np.ndarray) -> np.ndarray:
    v: dict[str, np.ndarray] = {}
    for p in modelo["pecas"]:
        de = [v[q] for q in p["de"]]
        if p["tipo"] == "colunas":
            v[p["id"]] = x
        elif p["tipo"] == "escala":
            v[p["id"]] = (de[0] - estados[p["id"]]["media"]) / estados[p["id"]]["desvio"]
        elif p["tipo"] == "votacao":
            v[p["id"]] = np.mean(de, 0)
        elif p["tipo"] == "decisao":
            v[p["id"]] = de[0]
        else:
            v[p["id"]] = pv.metodo(p["tipo"], estados[p["id"]], de[0], modelo["tarefa"], len(modelo["classes"]))
    return v[modelo["pecas"][-1]["id"]]


def _alvo(t: Tabela, alvo: str, tarefa: str) -> tuple[np.ndarray, list[str]]:
    v = t.col[alvo]
    if tarefa == "estimar":
        return v, []
    txt = np.array(["" if np.isnan(q) else str(int(q)) for q in v]) if t.tipos[alvo] == "numero" else v
    classes, y = np.unique(txt, return_inverse=True)
    return y, [str(c) for c in classes]


def _conferir_classes(alvo: str, classes: list[str], estudo: np.ndarray) -> None:
    if len(classes) < 2:
        raise ErroArqueia(f"Todas as linhas têm o mesmo valor em {alvo}. Não há o que aprender.")
    if len(classes) > 30:
        raise ErroArqueia(f"{alvo} tem {len(classes)} respostas diferentes. O limite é 30. Escolha outra coluna.")
    vistos = set(estudo.tolist())
    faltam = [c for i, c in enumerate(classes) if i not in vistos]
    if faltam:
        raise ErroArqueia(f"Há poucos casos de “{faltam[0]}” em {alvo} para ensinar e conferir. Junte respostas raras ou traga mais linhas.")


def treinar(t: Tabela, pecas: list[dict[str, Any]], params: dict[str, Any]) -> Resultado:
    """``pecas``: lista ordenada de {id, tipo, params, de}."""
    alvo = params.get("alvo") or t.nomes[-1]
    if alvo not in t.nomes:
        raise ErroArqueia(f"A tabela não tem mais a coluna {alvo}. Escolha outra em O que prever.")
    cheias = ~np.isnan(t.col[alvo]) if t.tipos[alvo] == "numero" else t.col[alvo] != ""
    if not cheias.all():
        t = t.pegar(np.nonzero(cheias)[0])
    if t.n < 20:
        raise ErroArqueia(f"Há só {t.n} linhas com {alvo} preenchido. São precisas ao menos 20 para ensinar e conferir.")
    tarefa = tarefa_de(t, alvo, params.get("tarefa", "auto"))
    y, classes = _alvo(t, alvo, tarefa)
    pt = _dividir(t.n)
    if tarefa == "classificar":
        _conferir_classes(alvo, classes, y[pt.estudo])
    fora = next((p["params"].get("fora", []) for p in pecas if p["tipo"] == "colunas"), [])
    preparo, avisos = montar_preparo(t, alvo, fora, pt.estudo)
    if not preparo:
        raise ErroArqueia("Não sobrou nenhuma coluna para o modelo olhar. Confira a peça Colunas.")
    if t.n * 0.6 > MAX_ESTUDO:
        avisos.append("A tabela é grande: o modelo estudou 50 mil linhas sorteadas.")
    x = matriz(preparo, t, pt.estudo)
    estados: dict[str, dict[str, np.ndarray]] = {}
    v: dict[str, np.ndarray] = {}
    com_escala: set[str] = set()
    for p in pecas:
        i, tipo = p["id"], p["tipo"]
        if tipo == "colunas":
            v[i] = x
        elif tipo == "escala":
            m, d = v[p["de"][0]].mean(0), v[p["de"][0]].std(0)
            estados[i] = {"media": m, "desvio": np.where(d < 1e-12, 1, d)}
            v[i] = (v[p["de"][0]] - m) / estados[i]["desvio"]
            com_escala.add(i)
        elif tipo in ENSINAR:
            if tipo in PRECISA_ESCALA and p["de"][0] not in com_escala and x.shape[1] > 1:
                avisos.append("Ponha a peça Mesma escala antes deste método. Sem ela, colunas de números grandes mandam mais.")
            estados[i] = ENSINAR[tipo](p["params"], v[p["de"][0]], y[pt.estudo], tarefa == "classificar")
    conta = np.bincount(y[pt.estudo], minlength=len(classes)) if classes else np.zeros(0)
    modelo = {
        "tarefa": tarefa, "alvo": alvo, "classes": classes, "preparo": preparo, "corte": 0.5, "foco": int(conta.argmin()) if len(classes) == 2 else 0,
        "pecas": [{k: p[k] for k in ("id", "tipo", "params", "de")} for p in pecas],
    }
    if len(classes) == 2:
        modelo["corte"] = pecas[-1]["params"]["corte"] / 100
    medidas, erros = _medir(modelo, estados, t, y, pt, preparo)
    medidas |= {"avisos": avisos, "linhas": t.n, "estudo": len(pt.estudo), "ajuste": len(pt.ajuste)}
    return Resultado(modelo, estados, medidas, erros)


def _medir(modelo: dict[str, Any], estados: dict[str, Any], t: Tabela, y: np.ndarray, pt: Partes, preparo: list[dict[str, Any]]) -> tuple[dict[str, Any], np.ndarray]:
    s = {k: _percorrer_matriz(modelo, estados, matriz(preparo, t, getattr(pt, k)[:MAX_PROVA])) for k in ("estudo", "ajuste", "final")}
    ys = {k: y[getattr(pt, k)[:MAX_PROVA]] for k in s}
    if modelo["tarefa"] == "classificar":
        cl = {c: i for i, c in enumerate(modelo["classes"])}
        r = {k: np.array([cl[q] for q in pv.responder(modelo, s[k])]) for k in s}
        erra = {k: (r[k] != ys[k]).astype(float) for k in s}
        comum = int(np.bincount(ys["estudo"]).argmax())
        n = len(cl)
        mat = np.zeros((n, n), int)
        np.add.at(mat, (ys["ajuste"], r["ajuste"]), 1)
        med = {"acerto": 100 * (1 - erra["ajuste"].mean()), "acerto_estudo": 100 * (1 - erra["estudo"].mean()), "final": 100 * (1 - erra["final"].mean()), "basico": 100 * float((ys["ajuste"] == comum).mean()), "comum": modelo["classes"][comum], "matriz": mat.tolist()}
        return {k: round(q, 4) if isinstance(q, float) else q for k, q in med.items()}, erra["ajuste"]
    erra = {k: np.abs(s[k] - ys[k]) for k in s}
    meio = float(np.median(ys["estudo"]))
    var = float(((ys["ajuste"] - ys["ajuste"].mean()) ** 2).sum()) or 1.0
    quais = np.linspace(0, len(ys["ajuste"]) - 1, min(300, len(ys["ajuste"]))).astype(int)
    med = {"erro": float(erra["ajuste"].mean()), "erro_estudo": float(erra["estudo"].mean()), "final": float(erra["final"].mean()), "basico": float(np.abs(ys["ajuste"] - meio).mean()), "meio": meio, "r2": 1 - float(((s["ajuste"] - ys["ajuste"]) ** 2).sum()) / var, "pares": [[round(float(ys["ajuste"][i]), 4), round(float(s["ajuste"][i]), 4)] for i in quais]}
    return med, erra["ajuste"]
