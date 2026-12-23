/* Usar fora: a pergunta é onde o modelo vai ser usado, e não o formato do arquivo. */
import { $, $$, api, dialogo, esc, ic, lembrar, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { S, doModelo, garantir } from "../estado.js";
import { A } from "../canvas.js";
import * as servico from "./servico.js";
import { doAgente, doServico, ligarTrechos, trechosHtml } from "./trechos.js";

const ONDE = [
  ["programa", "codigo", "Em um programa", "Seu sistema, um script, uma automação"],
  ["ollama", "copo", "No Ollama", "Também no LM Studio e no llama.cpp"],
  ["agente", "agente", "Em outro agente", "Claude, um editor de código, outra equipe"],
  ["site", "globo", "Em um site", "Dentro da página, no navegador"],
  ["python", "conta", "Em Python", "Uma função para importar"],
];
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const passos = (l) => `<ol class="uf-passos">${l.map((p) => `<li>${p}</li>`).join("")}</ol>`;
let E = null;

/* Agentes, equipes e LLMs não viram um arquivo: só o serviço os leva. */
function semArquivo(n) {
  const que = { agente: "Um agente", equipe: "Uma equipe" }[P.familia(n)] || "Este bloco", nao = (t) => ({ serve: false, porque: [t], trechos: {} });
  const pelo = `${que} usa peças que ficam na Arqueia. Escolha <b>Em um programa</b> ou <b>Em outro agente</b> para chamar pelo serviço local.`;
  return { nome: P.nomeDe(n), n: null, aviso: "", programa: nao(""), ollama: nao(n.tipo === "llm" ? "Este modelo já existe pronto. Se for um fine-tuning seu, abra o Catálogo, em Meus fine-tunings, e use Unir para o Ollama." : pelo), site: nao("Uma página publicada não alcança este computador. O seu servidor pode chamar o serviço local, se rodar aqui."), python: { ...nao(pelo), codigo: P.conversa(n) } };
}

/* ---------------------------------------------------------------- cada destino */
function caixaServico(trechos, explica) {
  const v = servico.V.ver, o = v.ligado && v.oferece.find((q) => q.pid === P.id && q.no === E.id);
  const outra = E.d.n && E.d.uso !== E.d.n ? `<p class="nota-aviso">O serviço usa a versão ${E.d.uso ?? "em uso"}, que está no fluxo. Você abriu a ${E.d.n}.</p>` : "";
  return `<section class="uf-parte"><h3>Com a Arqueia aberta</h3><p class="sec">${explica}</p>${outra}${o?.impede ? `<div class="problema">${esc(o.impede)}</div>` : o ? `<div class="linha"><span class="selo bom">✓ Serviço ligado</span><code>${esc(v.base)}</code>${botao("data-servico", "ajustar", "Ver serviço", "mini-b")}</div>${trechosHtml(trechos(v.base, o), "servico")}<small class="sec">A cópia leva a sua chave no lugar de SUA_CHAVE.</small>` : `<div class="linha">${botao("data-liga-com", "tocar", `Ligar serviço com ${esc(E.d.nome)}`, E.d.programa.serve && E.qual === "programa" ? "" : "principal")}<small class="sec">Só atende este computador, e exige uma chave.</small></div>`}</section>`;
}
const arquivo = (formato, nome) => `<div class="linha">${botao(`data-baixa="${formato}"`, "baixar", nome, "principal")}<small class="sec" data-espera role="status"></small></div>`;
const PAINEL = {
  programa: (d) => `${d.programa.serve ? `<section class="uf-parte"><h3>Levar o arquivo</h3><p class="sec">Um arquivo ONNX, o formato que C#, Java, JavaScript, C++, Python e outras linguagens abrem. ${d.familia === "tabela" ? "O preparo das colunas vai dentro: mande os valores como estão na sua tabela." : "O programa em Python que corta o texto vai junto."}</p>${arquivo("onnx", "Baixar em ONNX")}${trechosHtml(d.programa.trechos, "onnx")}</section>` : d.programa.porque[0] ? `<p class="sec">${esc(d.programa.porque[0])}</p>` : ""}${caixaServico(doServico, "O programa manda o pedido por HTTP e recebe a resposta em JSON. A descrição de tudo está em /openapi.json.")}`,
  ollama: (d) => (d.ollama.serve ? `<section class="uf-parte"><p class="sec">Um arquivo GGUF com o modelo e o tokenizador, mais o Modelfile que o Ollama lê.</p>${arquivo("ollama", "Baixar para o Ollama")}${passos(["Extraia o zip e abra o terminal na pasta.", "Rode os dois comandos:"])}${trechosHtml({ Terminal: `ollama create ${d.ollama.comando} -f Modelfile\nollama run ${d.ollama.comando}` }, "ollama")}<small class="sec">Ele continua o texto que você começar, como na aba Escrever. Não é um modelo de conversa.</small></section>` : naoServe(d.ollama.porque, d.ollama.conserto ? `<p class="sec">Para um SLM abrir no Ollama, o desenho precisa ser da mesma família dos modelos de lá. Em Personalizar, o ponto de partida <b>Compatível com Ollama</b> já vem pronto. Depois, treine de novo.</p><div>${botao("data-personaliza", "pincel", "Abrir Personalizar")}</div>` : "")),
  agente: () => caixaServico(doAgente, `O outro agente encontra ${P.conversa(P.no(E.id)) ? "este agente por <b>A2A</b>, o protocolo entre agentes, ou como ferramenta por <b>MCP</b>" : "este modelo como uma ferramenta, pelo <b>MCP</b>, o protocolo que os agentes usam para chamar programas"}. Cole a configuração no programa onde ele vive.`),
  site: (d) => (d.site.serve ? `<section class="uf-parte"><p class="sec">O modelo roda no navegador de quem visita. Nenhum dado sai da página, mas qualquer visitante pode baixar o arquivo.</p>${arquivo("onnx", "Baixar em ONNX")}${trechosHtml(d.site.trechos, "site")}</section>` : naoServe(d.site.porque, d.python.serve ? `<div>${botao("data-vai=python", "seta", "Ver em Python")}</div>` : "")),
  python: (d) => (d.python.serve ? `<section class="uf-parte"><p class="sec">Só precisa do Python e do NumPy. Extraia o zip e importe a função, ou rode pelo terminal.</p>${arquivo("python", "Baixar para Python")}${trechosHtml(d.python.trechos, "python")}</section>` : d.python.codigo ? `<section class="uf-parte"><h3>Um projeto em um framework de agentes</h3><p class="sec">O desenho vira código em LangGraph, CrewAI, Strands e mais nove frameworks. Você vê cada linha ao lado do bloco dela, roda aqui e leva o projeto inteiro.</p><div>${botao("data-ver-codigo", "codigo", "Ver o código", "principal")}</div></section>` : naoServe(d.python.porque)),
};
const naoServe = (l, mais = "") => `<div class="uf-nao"><b>${ic("aviso")}Não serve para este ${E.d.familia ? "modelo" : "bloco"}</b>${l.map((t) => `<p>${E.d.familia ? esc(t) : t}</p>`).join("")}${mais}</div>`;
const serve = (d, k) => k === "agente" || (k === "programa" ? true : d[k].serve || d[k].codigo);

/* ---------------------------------------------------------------- a caixa */
export async function usarFora(id, v) {
  await garantir();
  const n = P.no(id), cheio = !P.conversa(n) && n.tipo !== "llm", versao = v || S.sit[id]?.uso;
  if (cheio && !versao) { recado("Salve uma versão primeiro. É ela que vai para fora."); return; }
  const [d] = await Promise.all([cheio ? api(`${doModelo(id)}/versoes/${versao}/destinos`) : semArquivo(n), servico.ler()]);
  const antes = lembrar("usar-fora");
  E = { id, d, qual: ONDE.some(([k]) => k === antes) && serve(d, antes) ? antes : "programa" };
  pintar();
}
function pintar() {
  const { d, qual } = E;
  dialogo(`Usar ${d.nome} fora da Arqueia`, `<div class="uf"><nav aria-label="Onde você vai usar?"><h3>Onde você vai usar?</h3>${ONDE.map(([k, i, nome, diz]) => `<button data-onde="${k}" aria-pressed="${k === qual}" class="${serve(d, k) ? "" : "nao"}"><span class="chapa">${ic(i)}</span><span><b>${nome}</b><small>${serve(d, k) ? diz : "Não serve aqui. Veja por quê"}</small></span></button>`).join("")}</nav><div class="uf-painel">${d.aviso ? `<div class="nota-aviso"><b>Leva dados seus.</b> ${esc(d.aviso)}</div>` : ""}${PAINEL[qual](d)}${d.n && qual !== "agente" && serve(d, qual) ? `<small class="sec">Versão ${d.n}. O pacote leva uma ficha com o que ele faz, como foi medido, os limites e as licenças.</small>` : ""}</div></div>`, ligar, "largo");
  $(`[data-onde="${qual}"]`)?.focus({ preventScroll: true });
}
function ligar(el) {
  const q = (s, f) => { const b = $(s, el); if (b) b.onclick = () => tentar(() => f(b)); }, vai = (k) => { E.qual = k; lembrar("usar-fora", k); pintar(); };
  $$("[data-onde]", el).forEach((b) => { b.onclick = () => vai(b.dataset.onde); });
  ligarTrechos(el, servico.V.ver?.chave);
  q("[data-vai]", (b) => vai(b.dataset.vai)); q("[data-servico]", servico.abrir);
  q("[data-personaliza]", () => { el.close(); A.personalizar(E.id); });
  q("[data-ver-codigo]", () => { el.close(); A.codigo(E.id); });
  q("[data-liga-com]", async (b) => { b.disabled = true; try { await servico.ligarCom(P.id, E.id); } finally { pintar(); } });
  q("[data-baixa]", (b) => baixar(b, el));
}
/* O arquivo é montado e conferido antes de vir. Um erro aparece aqui, e não em uma página em branco. */
async function baixar(b, el) {
  const diz = $("[data-espera]", el), { id, d } = E;
  b.disabled = true; diz.textContent = b.dataset.baixa === "python" ? "Montando o pacote…" : "Montando e comparando as respostas com as do modelo original…";
  try {
    const r = await api(`${doModelo(id)}/versoes/${d.n}/levar/${b.dataset.baixa}`, { bruto: true }), nome = /filename\*=UTF-8''([^;]+)/i.exec(r.headers.get("content-disposition") || "");
    const a = document.createElement("a"); a.href = URL.createObjectURL(await r.blob()); a.download = nome ? decodeURIComponent(nome[1]) : `${d.nome}.zip`; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    diz.textContent = b.dataset.baixa === "python" ? "✓ Pacote pronto." : "✓ Conferido. As respostas são as do modelo original.";
  } catch (e) { diz.textContent = ""; throw e; } finally { b.disabled = false; }
}
