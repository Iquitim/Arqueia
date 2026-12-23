"""Dados dos exemplos. Todos são inventados aqui, por sorteio com semente fixa. Nenhum vem de terceiros."""

from __future__ import annotations

import io
import wave
from datetime import date, timedelta
from typing import Any

import numpy as np

from arqueia.dominio import relogio
from arqueia.dominio.tabela import Tabela

REGIOES = {"Centro": (0, 0), "Norte": (0, 14), "Sul": (2, -13), "Leste": (15, 1), "Oeste": (-14, 2)}
NOMES = ["Ana", "Bruno", "Carla", "Davi", "Elisa", "Fábio", "Gabi", "Hugo", "Iara", "João", "Kátia", "Lucas", "Marina", "Nuno", "Olívia", "Paulo", "Rita", "Sara", "Tiago", "Vera"]
MAIS = ["Alice", "Beto", "Célia", "Diego", "Eva", "Flávio", "Gil", "Helena", "Ivo", "Júlia", "Leo", "Mara", "Nina", "Otávio", "Pedro", "Raul", "Sônia", "Tomás", "Úrsula", "Yara"]


def _tab(**cols: tuple[str, Any]) -> Tabela:
    nomes = [k.replace("_", " ") for k in cols]
    return Tabela(nomes, {n: t for n, (t, _) in zip(nomes, cols.values(), strict=True)}, {n: np.asarray(v, float) if t == "numero" else np.asarray(v, str) for n, (t, v) in zip(nomes, cols.values(), strict=True)})


def _entregas(n: int, r: np.random.Generator) -> dict[str, Any]:
    reg = r.choice(list(REGIOES), n, p=[0.32, 0.18, 0.18, 0.16, 0.16])
    x = np.array([REGIOES[q][0] for q in reg]) + r.normal(0, 3.2, n)
    y = np.array([REGIOES[q][1] for q in reg]) + r.normal(0, 3.2, n)
    dist = np.round(1 + np.hypot(x, y) * r.uniform(1.0, 1.35, n), 1)
    itens = 1 + r.poisson(3.2, n)
    clima = r.choice(["sol", "nublado", "chuva"], n, p=[0.5, 0.28, 0.22])
    periodo = r.choice(["manhã", "tarde", "noite"], n, p=[0.4, 0.4, 0.2])
    z = -3.5 + 0.13 * dist + 0.24 * itens + 1.7 * (clima == "chuva") + 0.8 * (periodo == "tarde") + 1.3 * ((clima == "chuva") & (dist > 13))
    return {"reg": reg, "x": np.round(x, 1), "y": np.round(y, 1), "dist": dist, "itens": itens, "clima": clima, "periodo": periodo, "p": 1 / (1 + np.exp(-z)), "min": np.round(9 + 1.5 * dist + 1.8 * itens + r.normal(0, 3, n))}


def entregas_passadas(n: int = 1200) -> Tabela:
    r = np.random.default_rng(11)
    e = _entregas(n, r)
    return _tab(região=("tipo", e["reg"]), distância=("numero", e["dist"]), itens=("numero", e["itens"]), clima=("tipo", e["clima"]), período=("tipo", e["periodo"]), atrasou=("tipo", np.where(r.random(n) < e["p"], "sim", "não")))


def pedidos_de_hoje(n: int = 24) -> Tabela:
    r = np.random.default_rng(29)
    e = _entregas(n, r)
    valor = np.round(30 + 22 * e["itens"] * r.uniform(0.6, 1.5, n))
    return _tab(pedido=("numero", 401 + np.arange(n)), cliente=("tipo", (NOMES + MAIS)[:n]), região=("tipo", e["reg"]), distância=("numero", e["dist"]), itens=("numero", e["itens"]), clima=("tipo", ["chuva" if q in ("Leste", "Sul") else "nublado" for q in e["reg"]]), período=("tipo", e["periodo"]), minutos=("numero", e["min"]), valor=("numero", valor), x=("numero", e["x"]), y=("numero", e["y"]))


def _ate_agora(inicio: date, n: int) -> list[str]:
    """Os mesmos dias, levados para perto de hoje em semanas inteiras: a segunda continua segunda, e “amanhã” cai sempre nos 7 dias previstos."""
    fim = inicio + timedelta(n - 1)
    inicio += timedelta(weeks=(relogio.hoje() - fim).days // 7)
    return [(inicio + timedelta(q)).isoformat() for q in range(n)]


def movimento(n: int = 210) -> Tabela:
    """Pedidos por dia: semana forte na sexta, crescimento leve e uma mudança de patamar."""
    r = np.random.default_rng(5)
    i = np.arange(n)
    semana = np.array([-22, -12, -2, 8, 34, 18, -26])[(i + 3) % 7]
    y = 168 + 0.16 * i + 26 * (i >= 128) + semana + r.normal(0, 7, n)
    dias = _ate_agora(date(2026, 5, 25), n)
    return _tab(dia=("data", dias), pedidos=("numero", np.round(y)))


def loja(n: int = 2200) -> Tabela:
    """Seis anos de uma loja. A procura de ontem puxa as vendas de hoje, os anúncios só passam a importar no meio, e o dólar não importa nunca."""
    r = np.random.default_rng(2)

    def onda(memoria: float) -> np.ndarray:
        v = np.zeros(n)
        for i in range(1, n):
            v[i] = memoria * v[i - 1] + r.normal(0, np.sqrt(1 - memoria**2))
        return v

    procura, anuncios, dolar = onda(0.5), onda(0.3), onda(0.99)
    i = np.arange(n)
    ontem = np.maximum(0, i - 1)
    semana = np.array([-9, -5, -2, 1, 9, 14, -8])[(i + 1) % 7]
    y = 120 + semana + 6 * procura[ontem] + 6 * anuncios[ontem] * (i >= n // 2) + r.normal(0, 4, n)
    dias = _ate_agora(date(2020, 6, 1), n)
    return _tab(dia=("data", dias), procura=("numero", np.round(400 + 60 * procura)), anúncios=("numero", np.round(200 + 40 * anuncios)), dólar=("numero", np.round(5.2 + 0.35 * dolar, 2)), vendas=("numero", np.round(y)))


def avisos(n: int = 4000) -> str:
    """Pares de pedido e mensagem. O nome, a região e o horário da mensagem têm de ser copiados do começo."""
    r = np.random.default_rng(17)
    nomes = NOMES + MAIS
    moldes = {
        "alto": ["Olá, {n}! Seu pedido para a região {r} pode atrasar. A nova previsão é {h}.", "Oi, {n}. Há risco de atraso na região {r}. Devemos chegar até {h}."],
        "baixo": ["Olá, {n}! Seu pedido para a região {r} está no horário. Chegamos até {h}.", "Oi, {n}. Tudo certo na região {r}. A entrega chega até {h}."],
    }
    out = []
    for _ in range(n):
        n_, g, h, k = r.choice(nomes), r.choice(list(REGIOES)), f"{r.integers(8, 21)}h", r.choice(["alto", "baixo"])
        out.append(f"Cliente: {n_}. Região: {g}. Horário: {h}. Risco: {k}. Mensagem: " + str(r.choice(moldes[k])).format(n=n_, r=g, h=h))
    return "\n".join(out) + "\n"


def historias(n: int = 3200) -> str:
    """Histórias mínimas, em que o fim depende do começo: quem procurava o quê, onde e com quem."""
    r = np.random.default_rng(23)
    bichos = {"o gato": "ele", "a coruja": "ela", "o sapo": "ele", "a raposa": "ela", "o urso": "ele", "a formiga": "ela", "o coelho": "ele", "a tartaruga": "ela"}
    coisas = ["a chave", "o chapéu", "a bola", "o livro", "a flor", "o mapa"]
    lugares = ["no jardim", "na ponte", "no celeiro", "na praia", "na floresta", "no sótão"]
    modos = ["feliz", "cansado", "curioso", "com pressa"]
    out = []
    for _ in range(n):
        a, b = r.choice(list(bichos), 2, replace=False)
        c, l1, l2 = r.choice(coisas), *r.choice(lugares, 2, replace=False)
        ea = bichos[a]
        fim = r.integers(3)
        t = f"Era uma vez {a}, que perdeu {c} {l1}. "
        if fim == 0:
            t += f"{ea.capitalize()} procurou {l1}, mas {c} não estava lá. {b.capitalize()} achou {c} {l2} e devolveu para {a}."
        elif fim == 1:
            t += f"{b.capitalize()} quis ajudar. Os dois procuraram {l1} até achar {c}. {a.capitalize()} agradeceu e abraçou {b}."
        else:
            m = r.choice(modos[-2:]) if r.random() < 0.4 else "com pressa"
            t += f"{b.capitalize()} passou {m} e viu {c}. Então chamou {a}, e {ea} foi buscar {c} {l1}."
        out.append(t)
    return "\n".join(out) + "\n"


def imoveis(n: int = 900) -> Tabela:
    r = np.random.default_rng(41)
    bairro = r.choice(["Centro", "Jardins", "Vila Nova", "Beira-rio"], n, p=[0.3, 0.2, 0.35, 0.15])
    area = np.round(np.clip(r.gamma(7, 13, n), 28, 260))
    quartos = np.clip(np.round(area / 38 + r.normal(0, 0.6, n)), 1, 5)
    idade = np.round(r.uniform(0, 45, n))
    vaga = r.choice(["sim", "não"], n, p=[0.6, 0.4])
    base = np.array([{"Centro": 6.1, "Jardins": 8.4, "Vila Nova": 4.6, "Beira-rio": 7.2}[b] for b in bairro])
    preco = area * base * (1 - 0.007 * idade) * np.where(area > 140, 1.12, 1) + 14 * quartos + 28 * (vaga == "sim") + r.normal(0, 22, n)
    return _tab(bairro=("tipo", bairro), área=("numero", area), quartos=("numero", quartos), idade=("numero", idade), vaga=("tipo", vaga), preço=("numero", np.round(np.maximum(60, preco))))


def tarefas(n: int = 26) -> Tabela:
    r = np.random.default_rng(3)
    nomes = ["Revisar freios", "Trocar óleo", "Montar pedido", "Embalar vidro", "Conferir notas", "Limpar baú", "Carregar van", "Trocar pneu", "Etiquetar caixas", "Separar devolução", "Atender balcão", "Contar estoque", "Lavar van"]
    return _tab(tarefa=("tipo", [f"{nomes[i % len(nomes)]}{'' if i < len(nomes) else ' 2'}" for i in range(n)]), minutos=("numero", np.round(r.uniform(10, 95, n) / 5) * 5), importância=("numero", r.integers(1, 11, n)), x=("numero", np.round(r.uniform(0, 30, n), 1)), y=("numero", np.round(r.uniform(0, 20, n), 1)))


def _assinantes(n: int, r: np.random.Generator) -> dict[str, Any]:
    plano = r.choice(["básico", "completo", "família"], n, p=[0.45, 0.35, 0.2])
    meses, uso = np.round(1 + r.gamma(1.6, 11, n)), np.round(np.clip(r.normal(11, 6, n), 0, 31))
    chamados = r.poisson(1.1, n)
    atraso = r.choice(["sim", "não"], n, p=[0.2, 0.8])
    valor = np.array([{"básico": 39, "completo": 79, "família": 119}[p] for p in plano]) + r.integers(0, 4, n) * 5
    z = 0.9 - 0.045 * meses - 0.14 * uso + 0.62 * chamados + 1.1 * (atraso == "sim") - 0.4 * (plano == "família")
    return {"plano": plano, "meses": meses, "uso": uso, "chamados": chamados, "atraso": atraso, "valor": valor, "p": 1 / (1 + np.exp(-z))}


def clientes_passados(n: int = 1100) -> Tabela:
    r = np.random.default_rng(61)
    e = _assinantes(n, r)
    return _tab(plano=("tipo", e["plano"]), meses_de_casa=("numero", e["meses"]), dias_de_uso=("numero", e["uso"]), reclamações=("numero", e["chamados"]), pagou_atrasado=("tipo", e["atraso"]), saiu=("tipo", np.where(r.random(n) < e["p"], "sim", "não")))


def clientes_de_agora(n: int = 32) -> Tabela:
    r = np.random.default_rng(67)
    e = _assinantes(n, r)
    return _tab(cliente=("tipo", (NOMES + MAIS)[:n]), plano=("tipo", e["plano"]), mensalidade=("numero", e["valor"]), meses_de_casa=("numero", e["meses"]), dias_de_uso=("numero", e["uso"]), reclamações=("numero", e["chamados"]), pagou_atrasado=("tipo", e["atraso"]), custo_da_oferta=("numero", np.round(e["valor"] * r.uniform(0.6, 1.8, n))))


def ofertas(n: int = 18) -> Tabela:
    r = np.random.default_rng(71)
    casas = ["Aurora", "Boa Safra", "Campo Bom", "Dois Rios", "Estrela", "Fonte"]
    kg = r.integers(4, 17, n) * 10
    return _tab(fornecedor=("tipo", [casas[i % len(casas)] for i in range(n)]), lote=("tipo", [f"lote {i + 1}" for i in range(n)]), quilos=("numero", kg), preço=("numero", np.round(kg * r.uniform(6, 11, n))), prazo=("numero", r.integers(2, 12, n)))


def afinidades() -> Tabela:
    r = np.random.default_rng(73)
    pessoas, projetos = NOMES[:7], ["Horta", "Teatro", "Robótica", "Jornal", "Música", "Xadrez", "Fotografia"]
    linhas = [(p, q) for p in pessoas for q in projetos]
    return _tab(pessoa=("tipo", [p for p, _ in linhas]), projeto=("tipo", [q for _, q in linhas]), interesse=("numero", r.integers(1, 11, len(linhas))))


# ---------------------------------------------------------------- mídia
CORES = [(109, 40, 217), (14, 143, 98), (214, 51, 108), (42, 120, 214), (199, 122, 27)]


def _png(a: np.ndarray, modo: str = "PNG", quadros: list[np.ndarray] | None = None) -> bytes:
    from PIL import Image

    s = io.BytesIO()
    im = Image.fromarray(a.astype(np.uint8))
    if quadros:
        im.save(s, "GIF", save_all=True, append_images=[Image.fromarray(q.astype(np.uint8)) for q in quadros], duration=120, loop=0)
    else:
        im.save(s, modo)
    return s.getvalue()


def _forma(tipo: str, cx: float, cy: float, t: float, lado: int) -> np.ndarray:
    y, x = np.mgrid[0:lado, 0:lado] + 0.5
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    if tipo == "círculo":
        return np.hypot(dx, dy) <= t
    if tipo == "quadrado":
        return np.maximum(dx, dy) <= t * 0.88
    if tipo == "cruz":
        return ((dx <= t * 0.36) & (dy <= t)) | ((dy <= t * 0.36) & (dx <= t))
    return (y >= cy - t) & (y <= cy + t * 0.8) & (dx <= (y - cy + t) * 0.56)


ESTILOS = {
    "": ["{n}, seu pedido da região {r} chega às {h}."],
    "formal": ["Prezado(a) {n}, informamos que a entrega na região {r} está prevista para {h}. Atenciosamente, a central.", "Prezado(a) {n}, comunicamos que o pedido da região {r} será entregue até {h}. Atenciosamente, a central."],
    "informal": ["E aí, {n}! Seu pedido da região {r} chega lá pelas {h}. Valeu!", "Fala, {n}! A entrega na região {r} rola até {h}. Valeu!"],
    "curto": ["{n}: {r}, {h}.", "{n}, {r}, até {h}."],
    "animado": ["Oba, {n}! Boas notícias! Seu pedido está a caminho da região {r} e chega até {h}!", "Oba, {n}! Que alegria! A região {r} recebe a entrega até {h}!"],
}


def estilos(n: int = 4000) -> list[dict[str, str]]:
    """O mesmo aviso escrito de quatro jeitos, e de um jeito neutro quando não há instrução."""
    r, quais, out = np.random.default_rng(29), list(ESTILOS), []
    for _ in range(n):
        i = str(r.choice(quais, p=[0.12, 0.22, 0.22, 0.22, 0.22]))
        v = {"n": str(r.choice(NOMES + MAIS)), "r": str(r.choice(list(REGIOES))), "h": f"{r.integers(8, 21)}h"}
        out.append({"instrução": i, "entrada": f"Cliente: {v['n']}. Região: {v['r']}. Horário: {v['h']}. Mensagem:", "resposta": str(r.choice(ESTILOS[i])).format(**v)})
    return out


def desenhos(n: int = 1600) -> list[tuple[str, bytes]]:
    r = np.random.default_rng(7)
    out = []
    for i in range(n):
        tipo = ["círculo", "quadrado", "triângulo", "cruz"][i % 4]
        a = np.full((12, 12, 3), 255)
        t = r.uniform(3.2, 4.8)
        a[_forma(tipo, r.uniform(5.2, 6.8), r.uniform(5.2, 6.8), t, 12)] = CORES[r.integers(len(CORES))]
        out.append((f"{tipo}/{i:04d}.png", _png(a)))
    return out


def sons(n: int = 500) -> list[tuple[str, bytes]]:
    r = np.random.default_rng(9)
    out = []
    for i in range(n):
        tipo = ["subida", "descida", "sirene", "bipes"][i % 4]
        t = np.arange(int(8000 * 0.8)) / 8000
        base = r.uniform(300, 520)
        q = t / t[-1]
        f = {"subida": base * (1 + 1.8 * q), "descida": base * (2.8 - 1.8 * q), "sirene": base * (1.7 + 0.7 * np.sin(2 * np.pi * 3 * q)), "bipes": np.full_like(t, base * 2)}[tipo]
        x = np.sin(2 * np.pi * np.cumsum(f) / 8000) * np.minimum(1, np.minimum(q, 1 - q) * 14)
        if tipo == "bipes":
            x *= (q * 5 % 1) < 0.5
        s = io.BytesIO()
        with wave.open(s, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes((x * 26000).astype("<i2").tobytes())
        out.append((f"{tipo}/{i:04d}.wav", s.getvalue()))
    return out


def videos(n: int = 700) -> list[tuple[str, bytes]]:
    """Uma bola que anda sempre para o mesmo lado, em oito quadros."""
    r = np.random.default_rng(13)
    rumos = {"direita": (1, 0), "esquerda": (-1, 0), "sobe": (0, -1), "desce": (0, 1)}
    out = []
    for i in range(n):
        nome = list(rumos)[i % 4]
        dx, dy = rumos[nome]
        cor, fixo = CORES[r.integers(3)], r.uniform(2, 6)
        qs = []
        for k in range(8):
            a = np.full((8, 8, 3), 255)
            anda = 1 + 6 * k / 7
            cx = fixo if not dx else anda if dx > 0 else 8 - anda
            cy = fixo if not dy else anda if dy > 0 else 8 - anda
            a[_forma("círculo", cx, cy, 1.4, 8)] = cor
            qs.append(np.kron(a, np.ones((4, 4, 1))))
        out.append((f"{nome}/{i:04d}.gif", _png(qs[0], quadros=qs[1:])))
    return out
