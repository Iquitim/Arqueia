/* As figuras dos catálogos e do fine-tuning, com modelo, dados e treino de verdade. Baixa vários GB na primeira vez e pede uma placa NVIDIA.
   Uso: node docs/guia/abertos.mjs <pasta para os modelos> [tabela|catalogo|conversa|ajuste]. As cenas "tabela" e "catalogo" só pedem internet. Depois, node docs/guia/gerar.mjs refaz o PDF. */
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { abrir } from "../../tests/tela/nav.mjs";

const AQUI = import.meta.dirname, RAIZ = resolve(AQUI, "../.."), [pasta, so] = process.argv.slice(2), quer = (q) => !so || so === q;
if (!pasta) { console.log("Diga em que pasta guardar os modelos."); process.exit(1); }
async function cena(dados, w, h, faz) {
  const srv = spawn(join(RAIZ, ".venv/Scripts/python.exe"), [join(AQUI, "servir_abertos.py"), dados], { cwd: RAIZ }); srv.stderr.on("data", (d) => process.stderr.write(d));
  const url = await new Promise((r) => { let b = ""; srv.stdout.on("data", (d) => { b += d; const m = /http:\S+/.exec(b); if (m) r(m[0]); }); });
  const t = await abrir({ w, h, url, fotos: join(AQUI, "img") }), { js } = t;
  await t.cdp("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1.5, mobile: false });
  t.com = (c) => js(`(async()=>{const {P,cat}=await import("/js/projeto.js"),{S,mudou,garantir,trocarAba}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${c}})()`);
  t.limpa = async (n) => { await js(`document.activeElement.blur()`); await t.espera(300); await t.foto(n); };
  await js(`document.querySelector("#dialogo").close()`); await t.exemplo("central"); await t.com(`A.acrescentar("llm")`); await t.espera(300);
  try { await faz(t); } finally { srv.kill(); }
  return t;
}
const baixa = async (t, id) => { await t.clica('[data-filtro="todos"]'); await t.clica(`[data-item="${id}"]`); await t.espera(300); if (await t.js(`!!document.querySelector(".cat-acoes [data-baixa-ja]")`)) await t.clica(".cat-acoes [data-baixa-ja]"); t.ok(`${id} está aqui`, await t.ate(`document.querySelector(".cat-acoes [data-usar]")`, 600000)); };
let ult;
if (quer("catalogo")) ult = await cena(mkdtempSync(join(tmpdir(), "arqueia-guia-")), 1360, 800, async (t) => {
  await t.clica("[data-escolhe-llm]"); await t.ate(`document.querySelector(".cat-cartao")`); await t.clica('[data-filtro="todos"]'); await t.clica('[data-item="granite42-3b"]'); await t.limpa("abertos-modelos");
  await t.js(`document.querySelector("#catalogo").close()`); await t.clica("[data-acao=catalogo]"); await t.ate(`document.querySelector(".cat-cartao")`); await t.clica('[data-qual="dados"]'); await t.ate(`document.querySelector('[data-item="vinho"]')`);
  await t.clica('[data-item="vinho"]'); await t.clica("[data-previa]"); t.ok("prévia da origem", await t.ate(`document.querySelector(".cat-detalhe table")`, 90000)); await t.limpa("abertos-dados");
});
if (quer("tabela")) ult = await cena(mkdtempSync(join(tmpdir(), "arqueia-guia-")), 1360, 800, async (t) => {
  await t.js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Flores"}})).id)})()`); await t.espera(400);
  await t.clica("[data-acao=catalogo]"); await t.ate(`document.querySelector(".cat-cartao")`); await t.clica('[data-qual="dados"]'); await t.ate(`document.querySelector('[data-item="iris"]')`); await t.clica('[data-item="iris"]'); await t.espera(200); await t.clica(".cat-acoes [data-usar]"); t.ok("a base Íris chegou", await t.ate(`!document.querySelector("#catalogo").open`, 60000)); await t.espera(700);
  await t.js(`[...document.querySelectorAll("[data-painel=blocos] button,[data-painel=blocos] [role=button]")].find(b=>/Modelo de tabela/.test(b.textContent)).click()`); await t.espera(2500); await t.limpa("tabela-resultado");
  await t.clica('[data-metodo="arvore"]'); await t.espera(1800); await t.js(`localStorage.setItem("arqueia.explorar",'"ver"')`); await t.explorar(await t.cap("tabela")); await t.ate(`!document.querySelector(".ex-espera")`); await t.espera(600); await t.limpa("tabela-arvore");
});
if (quer("conversa")) ult = await cena(pasta, 1360, 960, async (t) => {
  await t.clica("[data-escolhe-llm]"); await t.ate(`document.querySelector(".cat-cartao")`); await baixa(t, "granite42-3b"); await t.clica(".cat-acoes [data-usar]"); await t.ate(`!document.querySelector("#catalogo").open`);
  await t.com(`const l=P.nos.find(n=>n.tipo==="llm"),a=P.capsulas().find(c=>P.familia(c)==="agente");P.ligar(l.id,a.id);mudou();await garantir();A.ir(a.id);A.aba("conversa")`); await t.espera(600);
  for (const q of ["Qual a ordem das visitas de hoje?", "Quantos entregadores preciso amanhã?"]) {
    const n = await t.js(`document.querySelectorAll("#falas .fala.ele").length`); await t.poe("#fala", q); await t.js(`document.querySelector("#fala-form").requestSubmit()`);
    t.ok(q, await t.ate(`document.querySelectorAll("#falas .fala.ele").length>${n}`, 90000)); await t.espera(600);
  }
  console.log(await t.js(`document.querySelector("#falas").innerText`)); await t.limpa("abertos-conversa");
});
if (quer("ajuste")) ult = await cena(pasta, 1360, 800, async (t) => {
  const T = { "[ENTREGA] Vou localizar o pedido # e aviso o novo prazo hoje.": ["Meu pedido # ainda não chegou", "Onde está a encomenda #?", "O pacote # está atrasado há dias", "Quando chega o pedido #?", "O entregador não apareceu com o pedido #"], "[PAGAMENTO] Vou conferir a cobrança do pedido # e respondo hoje.": ["Fui cobrado duas vezes no pedido #", "O boleto do pedido # venceu, e agora?", "Meu cartão foi recusado na compra #", "Quero o estorno do pedido #", "O valor cobrado em # está errado"], "[TROCA] Vou abrir a troca do pedido # e envio a etiqueta hoje.": ["O produto do pedido # veio quebrado", "Quero trocar o tamanho do pedido #", "Recebi o item errado no pedido #", "Como devolvo a compra #?", "A cor do produto # não é a que pedi"] };
  let k = 1234; const pares = Object.entries(T).flatMap(([r, ps]) => ps.flatMap((p) => Array.from({ length: 8 }, () => { k = (k * 4177 + 1031) % 8999; return `${p} ; ${r}`.replaceAll("#", 1000 + k); })));
  await t.com(`A.ajustar("granite42-3b",P.nos.find(n=>n.tipo==="llm").id)`); await t.ate(`document.querySelectorAll(".aj-passo").length===3`);
  await t.clica("[data-cola]"); await t.poe("#aj-cola", pares.join("\n")); await t.clica("[data-usa-cola]"); await t.ate(`document.querySelector(".aj-pronto")`); await t.poe("#aj-nome", "Atendente da loja");
  if (await t.js(`document.querySelector("[data-treina]").disabled`)) await t.clica("[data-prepara]");
  t.ok("peças prontas", await t.ate(`document.querySelector("[data-treina]:not(:disabled)")`, 1800000)); await t.clica("[data-treina]");
  t.ok("treinou", await t.ate(`document.querySelector(".aj-fim .aj-respostas .depois")`, 900000)); await t.limpa("ajuste-fim");
});
ult?.fim();
