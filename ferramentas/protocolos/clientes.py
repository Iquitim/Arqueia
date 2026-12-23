"""Usa o serviço da Arqueia com os clientes oficiais. Uso: clientes.py <base> <chave> <tabela> <equipe> <slm>. Quem chama é o provar_servico.py."""

import asyncio
import sys

import httpx2
import openai
from a2a.client import ClientConfig, create_client
from a2a.helpers.proto_helpers import get_stream_response_text, new_text_message
from a2a.types import Role, SendMessageRequest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

base, chave, tabela, equipe, slm = sys.argv[1:6]
CABECA = {"authorization": f"Bearer {chave}"}


def web():
    return httpx2.AsyncClient(headers=CABECA, timeout=60, trust_env=False)


async def mcp():
    async with web() as h, Client(streamable_http_client(f"{base}/mcp", http_client=h)) as c:
        nomes = [t.name for t in (await c.list_tools()).tools]
        r = await c.call_tool(tabela, {})
        ruim = await c.call_tool(tabela, {"inventada": 1})
        print("MCP lista", tabela in nomes and equipe in nomes)
        print(f"MCP chama: {r.content[0].text[:80]!r}", not r.is_error and "resposta" in r.content[0].text)
        print("MCP erro chega como erro", bool(ruim.is_error))


async def a2a():
    async with web() as h:
        c = await create_client(f"{base}/a2a/{equipe}", ClientConfig(streaming=False, httpx_client=h))
        ctx, n = "", 0
        for pergunta in sys.argv[6:]:
            m = new_text_message(pergunta, role=Role.ROLE_USER, **({"context_id": ctx} if ctx else {}))
            texto = ""
            async for e in c.send_message(SendMessageRequest(message=m)):
                texto += get_stream_response_text(e) or "".join(p.text for a in e.task.artifacts for p in a.parts)
                novo = e.task.context_id or e.message.context_id
                n += bool(ctx) and novo == ctx
                ctx = novo
            print(f"A2A responde: {texto[:80]!r}", bool(texto.strip()))
        print("A2A mantém a conversa", n >= 1)


def oai():
    c = openai.OpenAI(base_url=f"{base}/v1", api_key=chave)
    ms = [{"role": "user", "content": "Era uma vez"}]
    r = c.chat.completions.create(model=slm, messages=ms, temperature=0, max_tokens=20).choices[0].message.content
    s = "".join(p.choices[0].delta.content or "" for p in c.chat.completions.create(model=slm, messages=ms, temperature=0, max_tokens=20, stream=True) if p.choices)
    print(f"OpenAI responde: {r[:60]!r}", bool(r))
    print("OpenAI em pedaços dá o mesmo", r == s)
    print("OpenAI lista", slm in [m.id for m in c.models.list().data])
    try:
        openai.OpenAI(base_url=f"{base}/v1", api_key="errada", max_retries=0).models.list()
        print("OpenAI com chave errada é recusada", False)
    except openai.AuthenticationError:
        print("OpenAI com chave errada é recusada", True)


asyncio.run(mcp())
asyncio.run(a2a())
oai()
