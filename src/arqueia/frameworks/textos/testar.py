"""Confere se o projeto está inteiro, sem precisar de um LLM: python testar.py

Um servidor de mentira faz o papel do LLM. Ele chama cada ferramenta uma vez e depois responde. O teste passa se todos os
agentes trabalharem e nenhuma ferramenta der erro. Ele não mede a qualidade das respostas.
"""

import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AGENTES = json.loads("""@AGENTES@""")
FERRAMENTAS = json.loads("""@FERRAMENTAS@""")
FALAS = json.loads("""@FALAS@""")  # cada rodada responde com uma, para passar por todos os caminhos
rodada = [0]
vistos, feitas, trava = set(), set(), threading.Lock()


def valor(p):
    p = next((q for q in p.get("anyOf", []) if q.get("type") != "null"), p)
    if "enum" in p:
        return p["enum"][0]
    if p.get("type") == "object":
        return {k: valor(p["properties"][k]) for k in p.get("required", []) if k in p.get("properties", {})}
    if p.get("type") == "array" and p.get("minItems"):
        return [valor(p["items"])]
    return {"number": 1, "integer": 1, "boolean": False, "array": []}.get(p.get("type"), "teste")


def texto_de(m):
    c = m.get("content") or ""
    return c if isinstance(c, str) else " ".join(str(p.get("text", "")) for p in c if isinstance(p, dict))


def alvos(eu, f):
    """O nome do argumento que diz a qual colega falar, e os colegas que ainda não trabalharam."""
    ps = (f.get("parameters") or {}).get("properties", {})
    k = next((k for k, p in ps.items() if re.search("agent|member|to_", k) and "enum" not in p), None)
    return k, [c for c, a in NOMES.items() if a != eu and a not in vistos] if k else []


def responder(corpo):
    falas = corpo["messages"]
    ordens = " ".join(texto_de(m) for m in falas if m["role"] in ("system", "developer")) or texto_de(falas[0])
    eu, fala = next((a for a in AGENTES if f"Você é {a}." in ordens), ""), FALAS[rodada[0] % len(FALAS)]
    chamou = [t["function"]["name"] for m in falas for t in m.get("tool_calls") or []]
    chamou += re.findall("passar_para_[a-z0-9_]+", " ".join(texto_de(m) for m in falas if m["role"] not in ("system", "developer")))
    com_agente = {c for c in NOMES if c in ordens + json.dumps(corpo.get("tools") or [])}
    with trava:
        vistos.add(eu)
        fs = [t["function"] for t in corpo.get("tools") or []]
        fim = next((f for f in fs if f["name"] == "final_answer"), None)
        novas = [f for f in fs if f is not fim and ((eu, f["name"]) not in feitas or com_agente.intersection(alvos(eu, f)[1]))]
        # Passar a conversa fica por último, e depois disso o agente se cala.
        f = next(iter(sorted(novas, key=lambda f: bool(PASSA.search(f["name"])))), None)
        # Poucas ferramentas por conversa, para caber no limite de passos: o resto fica para a próxima.
        if len(chamou) >= 3 or any(PASSA.search(n) for n in chamou):
            f = None
        f = f or fim
        if f:
            feitas.add((eu, f["name"]))
        if not f:
            return {"role": "assistant", "content": fala}, "stop"
        args = {k: fala if f is fim else v for k, v in valor({"type": "object", **(f.get("parameters") or {})}).items()}
        k, quem = alvos(eu, f)
        if k in args:
            args[k] = next(iter([c for c in quem if c in com_agente] or quem), next(iter(NOMES)))
        n = f"c{len(feitas)}{len(falas)}"
    return {"role": "assistant", "content": None, "tool_calls": [{"id": n, "type": "function", "function": {"name": f["name"], "arguments": json.dumps(args)}}]}, "tool_calls"


PASSA = re.compile("transfer|hand_?off|passar_para")
NOMES = {q: a for a, q in AGENTES.items()}  # nome no código → nome de quem é


class Servidor(BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["content-length"])))
        m, fim = responder(corpo)
        base = {"id": "teste", "created": 0, "model": corpo["model"]}
        uso = {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
        if corpo.get("stream"):
            delta = {**m, **({"tool_calls": [{"index": 0, **m["tool_calls"][0]}]} if m.get("tool_calls") else {})}
            partes = [{**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": d, "finish_reason": q}]} for d, q in ((delta, None), ({}, fim))]
            partes.append({**base, "object": "chat.completion.chunk", "choices": [], "usage": uso})
            dado, tipo = "".join(f"data: {json.dumps(p)}\n\n" for p in partes) + "data: [DONE]\n\n", "text/event-stream"
        else:
            dado, tipo = json.dumps({**base, "object": "chat.completion", "choices": [{"index": 0, "message": m, "finish_reason": fim}], "usage": uso}), "application/json"
        dado = dado.encode()
        self.send_response(200)
        self.send_header("content-type", tipo)
        self.send_header("content-length", str(len(dado)))
        self.end_headers()
        self.wfile.write(dado)

    def log_message(self, *_):
        pass


def main():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.environ.update(LLM_URL=f"http://127.0.0.1:{s.server_port}/v1", LLM_CHAVE="teste", LLM_MODELO="teste", OPENAI_API_KEY="teste")
    import ferramentas

    erros, usadas = [], set()

    def vigiar(nome):
        import functools

        f = getattr(ferramentas, nome)

        @functools.wraps(f)
        def g(*a, **k):
            usadas.add(nome)
            try:
                return f(*a, **k)
            except Exception as e:
                erros.append(f"{nome}: {e!r}")
                raise

        setattr(ferramentas, nome, g)

    for nome in FERRAMENTAS:
        vigiar(nome)
    import equipe

    r = "vazio"
    for rodada[0] in range(2 * len(FALAS) + len(AGENTES) + len(FERRAMENTAS)):
        r = equipe.conversar("Pedido de teste")
        if not str(r).strip() or (vistos.issuperset(AGENTES) and usadas.issuperset(FERRAMENTAS)):
            break
    faltou = [a for a in AGENTES if a not in vistos]
    sem_uso = [f for f in FERRAMENTAS if f not in usadas]
    for titulo, l in (("Agentes que não trabalharam", faltou), ("Ferramentas que não foram chamadas", sem_uso), ("Ferramentas com erro", erros)):
        if l:
            print(f"{titulo}: {', '.join(l)}")
    certo = bool(str(r).strip()) and not (faltou or sem_uso or erros)
    print("Tudo certo." if certo else "Algo não funcionou.")
    return 0 if certo else 1


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)  # alguns frameworks deixam linhas abertas ao terminar
