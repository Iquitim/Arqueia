/* Importar um projeto de agentes: conferência, chaves, ferramentas desligadas, criar, ler e ligar (CA-110 e CA-111). */
import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light", servidor: "servir_codigo.py" }), { js, ok, clica, ate, foto, espera, texto } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js"),{importar}=await import("/js/codigo/importar.js");${corpo}})()`);
/* Executar uma linha que seja deste projeto deixa um arquivo no disco. */
const rastro = join(tmpdir(), `arqueia-rodou-${process.pid}.txt`), CHAVE = `sk-proj-${"Ab3dE6gH9jK2mN5pQ8sT".repeat(2)}`;
const PROJETO = {
  "atendimento/equipe.py": `import os
open(${JSON.stringify(rastro)}, "w").write("rodou")
from crewai import Agent, Crew, LLM, Process, Task
from ferramentas import juros, prazo, ultimo_pedido
os.environ["OPENAI_API_KEY"] = "${CHAVE}"
llm = LLM(model="gpt-4o-mini")
cobranca = Agent(role="Cobrança", goal="Explicar juros e prazos", backstory="Você é direto e gentil.", tools=[juros, prazo], llm=llm)
revisor = Agent(role="Revisor", goal="Revisar o texto", backstory="Você corta o que sobra. <img src=x onerror=window.furou=1>", tools=[ultimo_pedido], llm=llm)
explicar = Task(description="Explique a cobrança: {pedido}", expected_output="Um texto curto", agent=cobranca)
revisar = Task(description="Revise o texto", expected_output="O texto final", agent=revisor)
equipe = Crew(agents=[cobranca, revisor], tasks=[explicar, revisar], process=Process.sequential)
print(equipe.kickoff(inputs={"pedido": "oi"}))
`,
  "atendimento/ferramentas.py": `from datetime import date, timedelta
from crewai.tools import BaseTool, tool
TAXA = 0.02

@tool("Calcular juros")
def juros(valor: float, meses: int = 1) -> str:
    """Juros simples de uma cobrança atrasada."""
    return f"{valor * TAXA * meses:.2f}"

@tool("Prazo")
def prazo(dias: int) -> str:
    """Data limite para pagar."""
    return (date.today() + timedelta(days=dias)).isoformat()

class UltimoPedido(BaseTool):
    name: str = "Último pedido"
    description: str = "O último pedido do cliente."
    banco: object = None

    def _run(self, cliente: str) -> str:
        return str(self.banco.execute("select * from pedidos where cliente = ?", [cliente]).fetchone())

ultimo_pedido = UltimoPedido()
`,
  "atendimento/.venv/lib/lixo.py": "raise SystemExit",
};
await js(`document.querySelector("#dialogo[open]")?.close();window.projeto=${JSON.stringify(PROJETO)};window.leva=Object.keys(window.projeto);
  HTMLInputElement.prototype.click=function(){const d=new DataTransfer();for(const n of window.leva)d.items.add(new File([window.projeto[n]],n.split("/").pop()));const l=[...d.files];l.forEach((f,i)=>{if(this.webkitdirectory)Object.defineProperty(f,"webkitRelativePath",{value:window.leva[i]})});Object.defineProperty(this,"files",{value:l});this.dispatchEvent(new Event("change"))}`);

await clica("[data-acao=galeria]"); await ate(`document.querySelector("[data-de-codigo]")`); await foto("i0-galeria"); await clica("[data-de-codigo]");
ok("a galeria leva a importar", /nada dele é executado/.test(await texto("#dialogo"))); await foto("i1-escolher");
const antes = await com(`return (await api("/projetos")).length`);
await clica("[data-de=pasta]"); ok("mostra a conferência antes de criar", await ate(`document.querySelector("[data-criar]")`), await texto("#recado")); await espera(150); await foto("i2-conferir");
const conf = await texto("#dialogo");
ok("diz o framework, os agentes e a forma", /CrewAI/.test(conf) && /Cobrança/.test(conf) && /Revisor/.test(conf) && /Sequência/.test(conf));
ok("separa a ferramenta que roda sozinha da que depende do resto", /Ferramentas em Python\s*2/.test(conf) && /Ficou de fora\s*1/.test(conf));
ok("diz qual modelo falta", /gpt-4o-mini/.test(conf)); ok("avisa da chave, com arquivo e linha", /Chaves removidas/.test(conf) && /equipe\.py, linha 5/.test(conf));
ok("a chave não aparece em lugar nenhum", !(await js("document.documentElement.outerHTML")).includes(CHAVE));
ok("nada do projeto foi executado", !existsSync(rastro)); ok("e nada foi criado ainda", (await com(`return (await api("/projetos")).length`)) === antes);
await js(`document.querySelector("#dialogo").close()`); await espera(200); ok("desistir não deixa rastro", (await com(`return (await api("/projetos")).length`)) === antes);

await com("importar()"); await clica("[data-de=pasta]"); await ate(`document.querySelector("[data-criar]")`); await t.poe("#im-nome", "Cobrança importada"); await clica("[data-criar]");
ok("cria com o nome escolhido", await ate(`!document.querySelector("#dialogo[open]")&&document.querySelector("#projeto-nome").value==="Cobrança importada"`)); await espera(400); await foto("i3-criado");
ok("dois agentes, uma equipe em sequência e o LLM", await com(`const n=(q)=>P.nos.filter((x)=>x.tipo===q).length;return n("cap_agente")===2&&n("cap_equipe")===1&&n("llm")===1&&P.nos.find((x)=>x.tipo==="cap_equipe").params.forma==="sequencia"`));
ok("o prompt veio inteiro", await com(`return P.nos.some((n)=>n.tipo==="cap_agente"&&/direto e gentil/.test(n.params.instrucoes))`));
ok("a chave não foi para o projeto", !(await com(`return JSON.stringify(P.nos)`)).includes(CHAVE)); ok("texto do projeto não vira página", !(await js("window.furou")));

const um = (nome) => com(`const n=P.nos.find((q)=>q.tipo==="codigo"&&P.nomeDe(q)===${JSON.stringify(nome)});if(n)A.ir(n.id);return n?.id||""`);
const nomes = await com(`return P.nos.filter((q)=>q.tipo==="codigo").map((q)=>P.nomeDe(q)).join("|")`), juros = nomes.split("|").find((n) => /juros/i.test(n)), pedido = nomes.split("|").find((n) => /pedido/i.test(n));
const id = await um(juros); ok("a ferramenta vem desligada e mostra o código", await ate(`document.querySelector("[data-liga='1']")`) && /valor \* TAXA/.test(await texto(".im-ficha")), nomes); await espera(200); await foto("i4-desligada");
const cap = await com(`return P.capsulas().find((c)=>c.tipo==="cap_equipe").id`), gera = () => com(`return JSON.stringify((await api("/projetos/"+P.id+"/codigo/${cap}/crewai")).arquivos)`);
ok("desligada, o código gerado não a usa", !/TAXA/.test(await gera()));
ok("ligar exige a marca do código lido", await com(`try{await api("/projetos/"+P.id+"/trazido/${id}",{corpo:{marca:"0".repeat(64),sim:true}});return false}catch(e){return /mudou/.test(e.message)}`));
await clica("[data-liga='1']"); ok("ler e ligar", await ate(`/Ligada neste computador/.test(document.querySelector('[data-painel="detalhes"]').textContent)`)); await foto("i5-ligada");
ok("ligada, vai para o código gerado", /TAXA/.test(await gera()));
await com(`const n=P.no("${id}");n.params.codigo+="\\n# outra linha";const {mudou}=await import("/js/estado.js");mudou()`); await espera(500);
ok("se o código muda, precisa ler de novo", !(await com(`return (await api("/projetos/"+P.id+"/trazido/${id}")).ligado`)));
await um(pedido); await espera(200); ok("a que depende do resto não tem como ligar", /Só para consulta/.test(await texto('[data-painel="detalhes"]')) && !(await js(`document.querySelector("[data-liga]")`))); await foto("i6-consulta");
ok("o bloco não aparece na lista de acrescentar", !(await js(`!!document.querySelector('#blocos [data-tipo="codigo"]')`)));

/* Um arquivo que não é projeto, e tela pequena */
await js(`window.projeto={"nada.py":"x = 1"};window.leva=["nada.py"]`); await com("importar()"); await clica("[data-de=arquivo]"); ok("sem agentes, diz e deixa escolher outro", await ate(`/agente/i.test(document.querySelector("#recado").textContent)&&document.querySelector("[data-de=pasta]")`), await texto("#recado")); await js(`document.querySelector("#dialogo").close()`);
await t.tela(1100, 640); await js(`window.projeto=${JSON.stringify(PROJETO)};window.leva=Object.keys(window.projeto)`); await com("importar()"); await clica("[data-de=pasta]"); await ate(`document.querySelector("[data-criar]")`); await espera(200); await foto("i7-pequena");
ok("em tela pequena, Criar continua à vista", await js(`(()=>{const r=document.querySelector("[data-criar]").getBoundingClientRect();return r.bottom<=innerHeight&&r.top>0&&document.querySelector(".d-miolo").scrollWidth<=document.querySelector(".d-miolo").clientWidth+1})()`));
ok("nada do projeto foi executado, do começo ao fim", !existsSync(rastro));
/* As duas recusas acima são de propósito, e o navegador as anota. */
for (let i = t.erros.length - 1; i >= 0; i--) if (/422 .*\/(importar|trazido\/\w+)$/.test(t.erros[i])) t.erros.splice(i, 1);
t.fim();
