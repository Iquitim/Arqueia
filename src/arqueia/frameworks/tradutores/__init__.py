"""Os frameworks que a Arqueia conhece. Esta lista é o único lugar fora do arquivo de cada um em que eles são citados."""

from arqueia.frameworks.contrato import Tradutor
from arqueia.frameworks.tradutores.adk import Adk
from arqueia.frameworks.tradutores.ag2 import AG2
from arqueia.frameworks.tradutores.agno import Agno
from arqueia.frameworks.tradutores.crewai import CrewAI
from arqueia.frameworks.tradutores.haystack import Haystack
from arqueia.frameworks.tradutores.langgraph import LangGraph
from arqueia.frameworks.tradutores.llamaindex import LlamaIndex
from arqueia.frameworks.tradutores.microsoft import Microsoft
from arqueia.frameworks.tradutores.openai_agents import OpenAIAgents
from arqueia.frameworks.tradutores.pydantic_ai import PydanticAI
from arqueia.frameworks.tradutores.smolagents import Smolagents
from arqueia.frameworks.tradutores.strands import Strands

TODOS: dict[str, Tradutor] = {t.id: t for t in (LangGraph(), Strands(), CrewAI(), OpenAIAgents(), Adk(), Microsoft(), PydanticAI(), LlamaIndex(), AG2(), Agno(), Haystack(), Smolagents())}
