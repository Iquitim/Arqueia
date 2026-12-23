/* Importar um projeto de agentes: primeiro a conferência do que foi lido, e só depois, se a pessoa quiser, o projeto. E a ficha do código que veio junto. */
import { $, $$, aoFechar, api, avisar, dialogo, esc, escolherArquivos, ic, plural, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { abrirProjeto, garantir } from "../estado.js";
import { A } from "../canvas.js";
import { FORMAS } from "../equipe/forma.js";
import { colorir } from "./linhas.js";

/* ---------------------------------------------------------------- escolher */
const PULA = /(^|\/)(\.git|\.venv|venv|env|node_modules|__pycache__|site-packages|dist|build)\//i, LE = /\.(py|ipynb|ya?ml|json|toml|txt|md|csv|npz|cfg)$/i, MAX_UM = 2 << 20, MAX_ARQUIVOS = 1500;
const escolherPasta = () => new Promise((r) => { const i = document.createElement("input"); i.type = "file"; i.webkitdirectory = true; i.onchange = () => r([...i.files]); i.addEventListener("cancel", () => r([])); i.click(); });
async function enviar(arquivos, nome) {
  const f = new FormData(); f.append("nome", nome);
  for (const a of arquivos) { f.append("arquivos", a); f.append("caminhos", a.webkitRelativePath || a.name); }
  return api("/frameworks/importar", { corpo: f });
}
async function daPasta() {
  const r = await api("/frameworks/importar/pasta", { method: "POST" });
  if (r.cancelado) return null;
  if (!r.enviar) return r;
  const todos = await escolherPasta(), l = todos.filter((a) => a.size <= MAX_UM && LE.test(a.name) && !PULA.test(a.webkitRelativePath)).slice(0, MAX_ARQUIVOS);
  if (!todos.length) return null;
  if (!l.length) { recado("Não achei código em Python nem arquivos de agentes nesta pasta."); return null; }
  return enviar(l, l[0].webkitRelativePath.split("/")[0]);
}
async function doArquivo() { const [a] = await escolherArquivos(".zip,.py,.ipynb,.json,.yaml,.yml", false); return a ? enviar([a], a.name.replace(/\.[^.]+$/, "")) : null; }

export function importar() {
  dialogo("Importar projeto de agentes", `<p>Abra no canvas um projeto feito em LangGraph, CrewAI, OpenAI Agents, Google ADK ou outro dos doze frameworks, ou um arquivo no formato Agent Spec.</p>
    <div class="im-origens"><button data-de="pasta"><span class="chapa">${ic("pasta")}</span><span><b>Escolher a pasta</b><small>A pasta do projeto, com os arquivos .py</small></span></button><button data-de="arquivo"><span class="chapa">${ic("codigo")}</span><span><b>Escolher um arquivo</b><small>.zip, .py, .ipynb, .yaml ou .json</small></span></button></div>
    <ul class="im-promessas"><li>${ic("certo")}O código é lido, e nada dele é executado.</li><li>${ic("certo")}Tudo acontece neste computador, e o seu projeto original não muda.</li><li>${ic("certo")}Você confere o que foi entendido antes de criar.</li></ul>`, (d) => {
    $$("[data-de]", d).forEach((b) => { b.onclick = async () => {
      const m = $(".d-miolo", d), t = $("#dialogo-titulo", d); m.inert = true; t.textContent = "Lendo o projeto…";
      const c = await tentar(b.dataset.de === "pasta" ? daPasta : doArquivo);
      if (!d.open) { if (c) esquecer(c.id); return; }
      m.inert = false; t.textContent = "Importar projeto de agentes";
      if (c) conferir(c);
    }; });
  }, "medio");
}
const esquecer = (id) => api(`/frameworks/importar/${id}`, { method: "DELETE" }).catch(() => {});

/* ---------------------------------------------------------------- conferência */
const lista = (l) => `<ul>${l.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`;
const onde = (x) => (x.arquivo ? `${esc(x.arquivo)}${x.linha ? `, linha ${x.linha}` : ""}` : "");
const linhas = (codigo) => `<div class="cd-linhas im-codigo" tabindex="0" aria-label="Código">${colorir(codigo.replace(/\n$/, ""), "a.py").map((l, i) => `<div><s>${i + 1}</s><code>${l || " "}</code></div>`).join("")}</div>`;
const secao = (nome, n, html, diz = "", tom = "") => (n ? `<section class="im-secao"><h3>${nome}<span class="selo ${tom}">${n}</span></h3>${diz ? `<p class="sec">${diz}</p>` : ""}${html}</section>` : "");
/* O mesmo trecho pode servir a vários agentes: aparece uma vez, com todos. */
function juntos(fora) {
  const m = new Map();
  for (const t of fora) { const k = `${t.nome}|${t.arquivo}|${t.linha}`; if (m.has(k)) { const q = m.get(k); if (!q.agentes.includes(t.agente)) q.agentes.push(t.agente); } else m.set(k, { ...t, agentes: [t.agente] }); }
  return [...m.values()];
}
const trecho = (t) => `<details class="im-trecho"><summary><b>${esc(t.nome)}</b><small>${onde(t)}${t.agentes[0] ? ` · ${esc(t.agentes.join(", "))}` : ""}</small></summary>${t.motivo ? `<p>${esc(t.motivo)}</p>` : ""}${linhas(t.codigo)}</details>`;

function conferir(c) {
  const f = juntos(c.fora), sim = f.filter((t) => t.roda), nao = f.filter((t) => !t.roda), feito = { v: false };
  const d = dialogo("Confira antes de criar", `<div class="im-topo"><label class="campo"><span>Nome do projeto</span><input id="im-nome" type="text" maxlength="80" value="${esc(c.nome)}"></label><p class="sec">${c.framework ? `Feito em <b>${esc(c.framework)}</b>. ` : ""}Li ${plural(c.arquivos, "arquivo", "arquivos")}, e nada foi executado.</p></div>
    ${c.avisos.map((a) => `<div class="nota-aviso">${esc(a)}</div>`).join("")}
    <div class="im-colunas"><div>
      ${secao("Virou desenho", c.agentes.length, `<ul class="im-agentes">${c.agentes.map((a) => `<li><b>${esc(a.nome)}</b><small>${[a.modelo && esc(a.modelo), onde(a)].filter(Boolean).join(" · ")}</small></li>`).join("")}</ul>${c.equipes.map((e) => `<div class="im-equipe">${ic("pessoa")}<span><b>${esc(e.nome)}</b><small>${esc(FORMAS[e.forma] || e.forma)}: ${esc(e.agentes.join(", "))}</small></span></div>`).join("")}`, "", "bom")}
      ${secao("Mudou de jeito", c.mudou.length, lista(c.mudou))}
    </div><div>
      ${secao("Falta você fazer", c.falta.length, lista(c.falta), "", "aviso")}
      ${secao("Ferramentas em Python", sim.length, sim.map(trecho).join(""), "Vêm no desenho, desligadas. Depois de criar, você lê cada uma e decide se liga.")}
      ${secao("Ficou de fora", nao.length, nao.map(trecho).join(""), "Vem no desenho só para consulta. Depende do resto do projeto original.", "aviso")}
      ${secao("Chaves removidas", c.segredos.length, `<ul>${c.segredos.map((s) => `<li>${esc(s.que)}<small>${onde(s)}</small></li>`).join("")}</ul>`, "Não vão para o projeto novo. As do projeto original continuam lá: se ele já foi compartilhado, troque estas chaves.", "erro")}
    </div></div>
    <div class="linha fim im-fim"><button class="botao" data-outro>Escolher outro</button><button class="botao principal" data-criar>${ic("certo")}Criar projeto</button></div>`, (q) => {
    $("[data-outro]", q).onclick = () => { esquecer(c.id); feito.v = true; importar(); };
    $("[data-criar]", q).onclick = () => tentar(async () => {
      const m = $(".d-miolo", q); m.inert = true;
      try {
        await garantir();
        const { id } = await api(`/frameworks/importar/${c.id}`, { corpo: { nome: $("#im-nome", q).value.trim() } });
        feito.v = true; q.close(); await abrirProjeto(id);
        recado(c.falta.length ? `${P.nome} criado. ${plural(c.falta.length, "item espera", "itens esperam")} por você.` : `${P.nome} criado.`);
      } finally { m.inert = false; }
    });
    $("[data-criar]", q).focus({ preventScroll: true });
  }, "largo");
  aoFechar(d, () => { if (!feito.v) { feito.v = true; esquecer(c.id); } });
}

/* ---------------------------------------------------------------- a ficha do bloco Código não traduzido */
const T = {}; /* o que o motor disse de cada bloco: ligado, marca, ambiente */
const chave = (n) => `${P.id}/${n.id}`;
export function trazidoHtml(n) {
  const p = n.params, t = T[chave(n)], ve = `<div class="im-ficha">${linhas(p.codigo)}</div>`, de = onde({ arquivo: p.origem, linha: p.linha });
  if (!p.funcao) return `<div class="nota-aviso"><b>Só para consulta.</b> ${esc(p.motivo)}</div>${de ? `<p class="sec">${de}</p>` : ""}${ve}`;
  const usa = t?.usa?.length ? ` Usa ${t.usa.map((x) => `<code>${esc(x)}</code>`).join(", ")}.` : "";
  return `${de ? `<p class="sec">Veio de ${de}.${usa}</p>` : ""}${ve}<div class="p-secao" aria-live="polite">${!t ? '<p class="sec">Conferindo…</p>' : t.ligado
    ? `<div class="linha entre"><span class="selo bom">Ligada neste computador</span><button class="botao mini-b" data-liga="">Desligar</button></div>${t.pronto ? '<p class="sec">O agente já pode usar. Ela roda em um ambiente separado, com até 60 segundos por vez.</p>' : `<div class="nota-aviso">Para o agente usar aqui, falta preparar o ambiente ${t.framework ? `do ${esc(t.framework)}` : "de um framework"}. Fica em Código, no botão Rodar aqui.</div><div class="linha"><button class="botao" data-prepara>${ic("codigo")}Abrir Código</button></div>`}`
    : `<p><b>Desligada.</b> Leia o código acima. Ligada, ela roda com a sua conta do Windows: pode ler e mudar arquivos seus e usar a internet.</p><div class="linha"><button class="botao principal" data-liga="1">${ic("certo")}Li o código, ligar</button></div>`}</div>`;
}
export function ligarTrazido(c, n, pintar) {
  if (n.tipo !== "codigo" || !n.params.funcao) return;
  const k = chave(n), rota = `/projetos/${P.id}/trazido/${n.id}`, pode = () => k === `${P.id}/${P.sel}`;
  if (!T[k]) tentar(async () => { await garantir(); T[k] = await api(rota); if (pode()) pintar(); });
  $$("[data-liga]", c).forEach((b) => { b.onclick = () => tentar(async () => {
    b.disabled = true;
    try { await garantir(); T[k] = await api(rota, { corpo: { marca: T[k].marca, sim: !!b.dataset.liga } }); avisar("trazido"); } catch (e) { delete T[k]; throw e; } finally { if (pode()) pintar(); }
  }); });
  const p = $("[data-prepara]", c); if (p) p.onclick = () => { delete T[k]; A.codigo(n.pai); };
}
