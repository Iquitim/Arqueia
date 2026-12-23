/* As figuras de equipes, Código, Importar e Usar fora, com os exemplos do programa. Não baixa nada.
   Uso: node docs/guia/equipes.mjs. Depois, node docs/guia/gerar.mjs pdf refaz o PDF. */
import { join } from "node:path";
import { abrir } from "../../tests/tela/nav.mjs";

const t = await abrir({ w: 1360, h: 800, fotos: join(import.meta.dirname, "img") }), { js, clica, espera, ate, ok, poe } = t;
const com = (c) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{A,C}=await import("/js/canvas.js"),{importar}=await import("/js/codigo/importar.js");${c}})()`);
const tela = (width, height) => t.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1.5, mobile: false });
const limpa = async (n) => { await js(`document.activeElement.blur()`); await espera(300); await t.foto(n); };
await tela(1360, 800); await js(`document.querySelector("#dialogo[open]")?.close()`);

/* Uma equipe com condição, aberta, e depois a linha do tempo de um pedido de verdade. */
await t.exemplo("retencao"); await clica("[data-acao=executar]"); await espera(3000);
const cap = await com(`return P.capsulas().find((c)=>c.tipo==="cap_equipe").id`);
await tela(1360, 900); await com(`A.ir("${cap}");A.alternar("${cap}")`); await espera(600);
await clica(".p-corpo [data-aba=conversa]"); await ate(`document.querySelector("#fala")`);
await poe("#fala", "Plano básico, 5 reclamações, 3 meses de casa"); await js(`document.querySelector("#fala-form").requestSubmit()`);
ok("a equipe respondeu", await ate(`document.querySelector(".fala.ele")`, 30000)); await espera(500);
console.log(await js(`document.querySelector("#falas").innerText`));
await com(`C.enquadrar(["${cap}"],false)`); await espera(500); await limpa("equipe");
await clica(".lt-resumo [data-passo='1']"); await espera(600); await limpa("equipe-linha");

/* O mesmo desenho em código, e em dois frameworks. */
await com(`P.sel="${cap}";A.selecionou()`); await espera(200); await clica("[data-codigo]"); await ate(`document.querySelectorAll(".cd-linhas [data-l]").length>30`);
await com(`A.ir(P.nos.find((n)=>P.nomeDe(n)==="Oferta"&&n.tipo==="cap_agente").id)`); await espera(400); await limpa("codigo");
await clica("[data-compara]"); await ate(`document.querySelectorAll(".cd-linhas").length===2`); await poe('[data-fw="0"]', "langgraph"); await espera(400); await poe('[data-fw="1"]', "crewai"); await espera(500);
await com(`A.ir(P.nos.find((n)=>P.nomeDe(n)==="Oferta"&&n.tipo==="cap_agente").id)`); await espera(400); await limpa("codigo-comparar");

/* Importar: a conferência de um projeto pequeno em CrewAI. */
await tela(1360, 800);
const PROJETO = { "cobranca/equipe.py": `from crewai import Agent, Crew, LLM, Process, Task
from ferramentas import juros, prazo, ultimo_pedido
llm = LLM(model="ollama/granite4.2:3b")
cobranca = Agent(role="Cobrança", goal="Explicar juros e prazos", backstory="Você é direto e gentil.", tools=[juros, prazo], llm=llm)
revisor = Agent(role="Revisor", goal="Revisar o texto", backstory="Você corta o que sobra.", tools=[ultimo_pedido], llm=llm)
explicar = Task(description="Explique a cobrança: {pedido}", expected_output="Um texto curto", agent=cobranca)
revisar = Task(description="Revise o texto", expected_output="O texto final", agent=revisor)
equipe = Crew(agents=[cobranca, revisor], tasks=[explicar, revisar], process=Process.sequential)
`, "cobranca/ferramentas.py": `import sqlite3
from datetime import date, timedelta
from crewai.tools import tool
TAXA = 0.02
banco = sqlite3.connect("pedidos.db")

@tool("Calcular juros")
def juros(valor: float, meses: int = 1) -> str:
    """Juros simples de uma cobrança atrasada."""
    return f"{valor * TAXA * meses:.2f}"

@tool("Prazo de pagamento")
def prazo(dias: int = 5) -> str:
    """Data limite para pagar."""
    return (date.today() + timedelta(days=dias)).isoformat()

@tool("Último pedido")
def ultimo_pedido(cliente: str) -> str:
    """O último pedido do cliente."""
    return str(banco.execute("select * from pedidos where cliente = ?", [cliente]).fetchone())
` };
await js(`window.projeto=${JSON.stringify(PROJETO)};HTMLInputElement.prototype.click=function(){const d=new DataTransfer(),l=Object.keys(window.projeto);for(const n of l)d.items.add(new File([window.projeto[n]],n.split("/").pop()));const f=[...d.files];f.forEach((x,i)=>Object.defineProperty(x,"webkitRelativePath",{value:l[i]}));Object.defineProperty(this,"files",{value:f});this.dispatchEvent(new Event("change"))}`);
await com("importar()"); await clica("[data-de=pasta]"); ok("leu o projeto", await ate(`document.querySelector("[data-criar]")`)); await limpa("importar"); await js(`document.querySelector("#dialogo").close()`);

/* Usar fora: um modelo de tabela, e o serviço local ligado. */
await t.exemplo("metodos"); await com(`A.usarFora(P.capsulas()[0].id)`); await ate(`document.querySelectorAll("[data-onde]").length===5`); await limpa("usar-fora");
await clica("[data-liga-com]"); await ate(`document.querySelector("[data-trechos=servico]")`); await clica("#servico-topo"); await ate(`document.querySelector("[data-registro]")`); await limpa("servico");
t.fim();
