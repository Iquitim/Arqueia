"""Um agente A2A feito com a biblioteca oficial. Uso: servidor_a2a.py <porta> <1|0.3>."""

import asyncio
import sys

import uvicorn
from a2a.helpers.proto_helpers import new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers.default_request_handler_v2 import DefaultRequestHandlerV2
from a2a.server.routes.agent_card_routes import create_agent_card_routes
from a2a.server.routes.jsonrpc_routes import create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, Task, TaskState, TaskStatus
from starlette.applications import Starlette


class Transportadora(AgentExecutor):
    """“rápido” responde com uma mensagem. O resto vira uma tarefa que demora um pouco."""

    async def execute(self, contexto, fila):
        t = contexto.get_user_input()
        if "rápido" in t:
            await fila.enqueue_event(new_text_message(f"Já respondi: {t}", context_id=contexto.context_id))
            return
        await fila.enqueue_event(Task(id=contexto.task_id, context_id=contexto.context_id, status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED)))
        u = TaskUpdater(fila, contexto.task_id, contexto.context_id)
        await u.start_work()
        await asyncio.sleep(1.5)
        if "falhe" in t:
            await u.failed(new_text_message("Não deu."))
            return
        a = new_text_artifact("resposta", f"O frete custa 32 reais. Você pediu: {t}")
        await u.add_artifact(list(a.parts), name=a.name)
        await u.complete()

    async def cancel(self, contexto, fila):
        raise NotImplementedError


porta, versao = int(sys.argv[1]), sys.argv[2]
cartao = AgentCard(
    name="Transportadora", description="Responde sobre fretes.", version="1", capabilities=AgentCapabilities(streaming=False), default_input_modes=["text/plain"], default_output_modes=["text/plain"],
    supported_interfaces=[AgentInterface(url=f"http://127.0.0.1:{porta}/a2a", protocol_binding="JSONRPC", protocol_version="1.0" if versao == "1" else "0.3")],
    skills=[AgentSkill(id="frete", name="Frete", description="Preço do frete", tags=["frete"])],
)
h = DefaultRequestHandlerV2(agent_executor=Transportadora(), task_store=InMemoryTaskStore(), agent_card=cartao)
app = Starlette(routes=[*create_agent_card_routes(cartao), *create_jsonrpc_routes(h, "/a2a", enable_v0_3_compat=versao != "1")])
uvicorn.run(app, host="127.0.0.1", port=porta, log_level="warning")
