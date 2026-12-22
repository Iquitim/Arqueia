/* Fine-tuning de um modelo aberto, em três passos: o que ele deve aprender, com quais dados, e o treino. */
import { $, $$, api, confirmar, duracao, esc, escolherArquivos, ic, num, ouvir, plural, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { curvaTreino } from "../graficos.js";
import * as B from "./baixas.js";
import { T, abrir, abrirPagina, ligarBaixas, pagina, pintar, trocar } from "./casca.js";
import { carregar, catalogo, nomeDe, selo, usar } from "./modelos.js";
import { RECEITA, pares, resultadoHtml } from "./resultado-ajuste.js";

/* O objetivo só muda a explicação e os exemplos: o treino é o mesmo. */
const OBJETIVOS = {
  jeito: ["fala", "Responder do meu jeito", "Tom, tamanho e estilo das respostas.", [["O pedido 812 atrasou", "Oi! Sinto muito pelo atraso. Já estou vendo o 812 e te aviso ainda hoje. 💜"], ["Vocês abrem no sábado?", "Oi! Abrimos sim, das 9h às 13h. Te esperamos!"]]],
  formato: ["planilha", "Seguir um formato", "Sempre os mesmos campos, na mesma ordem.", [["Maria comprou 3 canecas azuis", "produto: caneca; cor: azul; quantidade: 3"], ["Quero duas camisetas pretas", "produto: camiseta; cor: preta; quantidade: 2"]]],
  classe: ["caminhos", "Classificar", "Ler um texto e dizer de que tipo ele é.", [["Fui cobrado duas vezes", "pagamento"], ["O pacote chegou aberto", "entrega"]]],
};
const E = { objetivo: "jeito", preparo: null, pares: null, receita: {}, treino: null, colar: "", modo: null, erro: "", nome: "", feito: null, testou: null };
let seguindo = null;
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const passo = (i, titulo, html, feito) => `<section class="aj-passo"><h2><span class="${feito ? "feito" : ""}">${feito ? "✓" : i}</span>${titulo}</h2>${html}</section>`;
const vivo = () => E.treino && !["concluído", "falhou", "parado"].includes(E.treino.estado);
const ler = async (k) => { E.preparo = await api(`/projetos/${P.id}/abertos/ajuste/${k}`); E.treino = E.preparo.treino; E.de = k; };

/* ---------------------------------------------------------------- passos 1 e 2 */
function objetivoHtml(k) {
  const ms = catalogo().modelos.filter((m) => m.ajusta), [, , , ex] = OBJETIVOS[E.objetivo];
  return `<div class="aj-objetivos">${Object.entries(OBJETIVOS).map(([c, [i, nome, diz]]) => `<button data-objetivo="${c}" aria-pressed="${c === E.objetivo}">${ic(i)}<b>${nome}</b><small>${diz}</small></button>`).join("")}</div>
    <div class="aj-exemplo"><b>Os seus pares devem ficar assim</b><table class="compacta"><thead><tr><th>pedido</th><th>resposta</th></tr></thead><tbody>${ex.map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join("")}</tbody></table></div>
    <p class="sec">Um fine-tuning ensina <b>como</b> responder. Para ensinar fatos, como preços e prazos, ligue uma tabela ou um grafo de conhecimento ao agente: fatos mudam, e o modelo pode decorá-los errado.</p>
    <div class="campo aj-modelo"><label for="aj-m">Modelo de partida</label><select id="aj-m">${ms.map((m) => `<option value="${m.id}" ${m.id === k ? "selected" : ""}>${esc(m.nome)}</option>`).join("")}</select></div>`;
}
function dadosHtml() {
  const p = E.pares, os = E.preparo.origens;
  if (p && !E.modo) return `<div class="aj-pronto"><b>${plural(p.total, "par", "pares")}</b><span class="sec">${p.estudo} para estudar e ${p.prova} para a prova, que ele não vê no treino</span>${botao("data-troca-dados", "refazer", "Trocar", "mini-b")}</div>${p.avisos.map((a) => `<p class="aviso-texto">${esc(a[0].toUpperCase() + a.slice(1))}</p>`).join("")}<div class="rolavel"><table class="compacta"><thead><tr><th>pedido</th><th>resposta</th></tr></thead><tbody>${p.amostra.slice(0, 3).map(([a, b]) => `<tr><td>${esc(a.slice(0, 220))}</td><td>${esc(b.slice(0, 220))}</td></tr>`).join("")}</tbody></table></div>`;
  const cola = E.modo === "colar" ? `<div class="campo"><label for="aj-cola">Escreva ou cole os pares</label><textarea id="aj-cola" rows="9" spellcheck="false" placeholder="${esc(OBJETIVOS[E.objetivo][3].map((l) => l.join(" ; ")).join("\n"))}">${esc(E.colar)}</textarea><small>Um par por linha: o pedido, ponto e vírgula, e a resposta. Também dá para copiar duas colunas de uma planilha e colar aqui.</small><div class="linha">${botao("data-usa-cola", "certo", "Usar estes pares", "principal")}${botao("data-sem-cola", "fechar", "Cancelar", "leve")}</div></div>` : "";
  return `<p class="sec">Pares de pedido e resposta. São precisos ao menos ${E.preparo.minimo}. A partir de ${E.preparo.bom}, ele costuma acertar pedidos novos.</p>${E.erro ? `<div class="problema">${esc(E.erro)}</div>` : ""}
    ${os.length ? `<div class="aj-origens">${os.map((o, i) => `<button data-origem="${i}">${ic(o.de === "bloco" ? "texto" : "gostei")}<span><b>${esc(o.nome)}</b><small>${plural(o.pares, "par", "pares")}, deste projeto</small></span></button>`).join("")}</div>` : ""}
    <div class="linha">${botao("data-arquivo", "subir", "Trazer uma planilha", os.length ? "" : "principal")}${botao("data-cola", "pincel", "Escrever ou colar")}${botao("data-abertos", "globo", "Dados abertos")}</div>${cola}`;
}

/* ---------------------------------------------------------------- passo 3 */
function receitaHtml() {
  const p = E.pares, base = { passos: p?.passos || 60, taxa: 20, r: 16, lote: 4, ferramentas: 20 }, fx = E.preparo.faixas, um = (k) => { const [nome, un, diz] = RECEITA[k], v = E.receita[k] ?? base[k], [a, z] = fx[k]; return `<div class="campo"><label for="aj-${k}"><span>${nome}</span><output>${num(v, 0)}${un}</output></label><input type="range" id="aj-${k}" data-receita="${k}" min="${a}" max="${k === "passos" ? Math.max(600, base.passos * 2) : z}" step="${{ passos: 10, r: 4, ferramentas: 5 }[k] || 1}" value="${v}"><small>${diz}</small></div>`; };
  return `<details class="cat-sec" ${E.abriuReceita ? "open" : ""} data-abre-receita><summary>Receita do treino${Object.keys(E.receita).length ? " (mudada por você)" : ""}</summary><div class="aj-receita">${Object.keys(RECEITA).map(um).join("")}</div>${Object.keys(E.receita).length ? botao("data-receita-padrao", "desfazer", "Voltar à recomendada", "mini-b") : ""}</details>`;
}
function treinoHtml() {
  const q = E.preparo, s = q.selo, falta = q.itens.filter((i) => !i.tem), indo = falta.map((i) => B.baixaDe(i.id)).filter(Boolean), total = falta.reduce((a, i) => a + i.tamanho, 0), tec = s.tecnica === "qlora" ? "QLoRA: o modelo entra em 4 bits, para caber na placa." : "LoRA: o original fica parado, e só um pequeno adaptador aprende.";
  const topo = `<div class="cat-selo ${s.nivel}">${selo(s)}<p>${esc(s.motivo)} ${s.nivel === "nao" ? "" : tec}</p></div>`;
  if (s.nivel === "nao") return `${topo}<p>Escolha um modelo menor no primeiro passo.</p>`;
  const baixar = !falta.length ? "" : `<div class="aj-falta"><b>Falta baixar uma vez</b><ul>${q.itens.map((i) => { const b = B.baixaDe(i.id), mostra = !i.tem && b; return `<li class="${i.tem ? "tem" : ""}">${ic(i.tem ? "certo" : "baixar")}<div><b>${esc(i.nome)}</b><span>${B.gb(i.tamanho)}</span><small>${esc(i.para)} ${i.tem ? "" : `Vem de ${esc(i.de)}.`}</small>${mostra ? `${B.barra(b)}${B.viva(b) ? (b.estado === "baixando" ? `<div class="linha">${B.controles(b)}</div>` : "") : ""}` : ""}</div></li>`; }).join("")}</ul>${indo.some(B.viva) ? "" : botao("data-prepara", "baixar", `${indo.length ? "Continuar" : "Baixar"}, ${B.gb(total)}`, "principal")}</div>`;
  return `${topo}${baixar}${receitaHtml()}<div class="campo"><label for="aj-nome">Nome</label><input type="text" id="aj-nome" maxlength="80" value="${esc(E.nome)}" placeholder="${esc(nomeDe(E.de))} ajustado"></div>
    <div class="linha">${botao(`data-treina ${falta.length || !E.pares ? "disabled" : ""}`, "tocar", "Treinar", "principal")}<span class="sec">${!E.pares ? "Escolha os dados no segundo passo." : falta.length ? "Falta terminar os downloads." : "O tempo é medido nos primeiros passos. Dá para parar quando quiser."}</span></div>`;
}

/* ---------------------------------------------------------------- treinando */
const FASES = [["abrindo", "Abrindo o modelo"], ["lembrando", "Guardando como ele usa ferramentas"], ["medindo", "Medindo a velocidade"], ["treinando", "Treinando"], ["convertendo", "Preparando para conversar"], ["comparando", "Comparando antes e depois"]];
function andamentoHtml() {
  const t = E.treino, f = FASES.findIndex(([k]) => k === t.estado), pode = ["medindo", "treinando"].includes(t.estado) && t.passo > 0;
  return `<div class="aj-andando"><h2>${esc(t.nome)}</h2><p class="sec">Fine-tuning de ${esc(nomeDe(t.modelo))}, com ${plural(t.pares, "par", "pares")}</p><ol class="aj-fases">${FASES.map(([, n], i) => `<li class="${i < f ? "feito" : i === f ? "eu" : ""}">${i < f ? "✓ " : ""}${n}</li>`).join("")}</ol>
    <div class="progresso"><i style="width:${(100 * t.passo) / Math.max(1, t.receita.passos)}%"></i></div><p role="status">${t.passo ? `<b>${num(t.passo, 0)} de ${num(t.receita.passos, 0)} passos</b>${t.falta && t.estado === "treinando" ? `, faltam cerca de ${duracao(t.falta)}` : ""}` : "Carregar o modelo leva de alguns segundos a um minuto."}</p>
    ${t.curva.length > 1 ? `${curvaTreino({ estudo: t.curva, prova: t.na_prova, total: t.receita.passos }, 760, 230)}<p class="sec">O erro deve cair nas duas linhas. Se a da prova voltar a subir, ele começou a decorar, e a Arqueia guarda o melhor ponto.</p>` : ""}
    ${t.longos ? `<p class="aviso-texto">${plural(t.longos, "par ficou de fora por ser longo demais", "pares ficaram de fora por serem longos demais")}.</p>` : ""}
    <div class="linha">${botao(`id="aj-guarda" data-para-guarda ${pode ? "" : "disabled"}`, "certo", "Parar e guardar")}${botao('id="aj-para" data-para', "lixo", "Descartar", "leve")}</div><p class="sec">Pode fechar esta janela: o treino continua. Até terminar, os modelos abertos ficam sem conversar, porque ele usa a memória toda.</p></div>`;
}
function fimHtml() {
  const a = E.feito, t = E.testou;
  return `<div class="aj-fim"><h2>${ic("certo")}${esc(a.nome)} está pronto</h2>${resultadoHtml(a)}<section class="aj-teste"><h3>Experimente com um pedido seu</h3><form class="linha junta" data-testa><input type="text" maxlength="2000" placeholder="Escreva um pedido" aria-label="Pedido" value="${esc(t?.pedido || "")}"><button class="botao" ${t?.espera ? "disabled" : ""}>${t?.espera ? "Respondendo…" : "Comparar"}</button></form>${t?.antes !== undefined ? pares([t]) : ""}</section><div class="linha">${botao("data-usa", "certo", "Usar no projeto", "principal")}${botao("data-outro", "refazer", "Fazer outro")}</div></div>`;
}

/* ---------------------------------------------------------------- pintar e ligar */
function mostrar(el, p) {
  const ativo = document.activeElement, foco = el.contains(ativo) && ativo.id, onde = foco && ativo.selectionStart;
  if (!catalogo() || !E.preparo || E.de !== p.modelo) {
    if (!p.lendo) { p.lendo = true; el.innerHTML = '<p class="sec aj-lendo">Conferindo o modelo e o computador…</p>'; tentar(async () => { if (!catalogo()) await carregar(); await ler(p.modelo); if (vivo()) seguir(); }).finally(() => { p.lendo = false; if (T.pagina === p && E.de === p.modelo) pintar(); }); }
    return;
  }
  el.innerHTML = `<div class="aj">${vivo() ? andamentoHtml() : E.feito?.modelo === p.modelo ? fimHtml() : `${E.treino?.estado === "falhou" ? `<div class="problema">${esc(E.treino.mensagem)}</div>` : ""}${passo(1, "O que ele deve aprender?", objetivoHtml(p.modelo), true)}${passo(2, "Com quais dados?", dadosHtml(), !!E.pares)}${passo(3, "Treinar", treinoHtml(), false)}`}</div>`;
  ligar(el, p);
  if (foco) { const i = document.getElementById(foco); i?.focus({ preventScroll: true }); if (onde !== null && i?.setSelectionRange && i.type !== "range") i.setSelectionRange(onde, onde); }
}
async function comPares(f) { E.erro = ""; try { E.pares = await f(); E.modo = null; E.receita = {}; } catch (e) { E.pares = null; E.erro = e.message; } pintar(); }
function doTexto(t) { return t.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => { const i = l.includes("\t") ? l.indexOf("\t") : l.indexOf(";"); return i < 0 ? [l, ""] : [l.slice(0, i).trim().replace(/^"|"$/g, ""), l.slice(i + 1).trim().replace(/^"|"$/g, "")]; }).filter(([a]) => a.toLowerCase() !== "pedido"); }
function ligar(el, p) {
  const q = (s, f) => { const b = $(s, el); if (b) b.onclick = () => tentar(() => f(b)); }, rota = (de, x) => api(`/projetos/${P.id}/abertos/pares`, { corpo: { de, ...x } });
  $$("[data-objetivo]", el).forEach((b) => { b.onclick = () => { E.objetivo = b.dataset.objetivo; pintar(); }; });
  const m = $("#aj-m", el); if (m) m.onchange = () => { abrirPagina("ajuste", `Fine-tuning de ${nomeDe(m.value)}`, { modelo: m.value }); };
  $$("[data-origem]", el).forEach((b) => { const o = E.preparo.origens[b.dataset.origem]; b.onclick = () => comPares(() => rota(o.de, { no: o.no })); });
  q("[data-arquivo]", async () => { const [a] = await escolherArquivos(".csv,.tsv,.xlsx", false); if (!a) return; const f = new FormData(); f.append("arquivo", a); await comPares(() => api("/abertos/pares/arquivo", { corpo: f })); });
  q("[data-cola]", () => { E.modo = "colar"; pintar(); $("#aj-cola", el)?.focus(); }); q("[data-sem-cola]", () => { E.modo = null; pintar(); });
  const t = $("#aj-cola", el); if (t) t.oninput = () => { E.colar = t.value; };
  q("[data-usa-cola]", () => comPares(() => rota("linhas", { linhas: doTexto(E.colar) })));
  /* Vai ao catálogo de dados e volta com a base já virada em pares. */
  q("[data-abertos]", () => trocar("dados", { filtro: "conversas", volta: async (no) => { await trocar("modelos", { no: p.no }); abrirPagina("ajuste", `Fine-tuning de ${nomeDe(p.modelo)}`, { modelo: p.modelo, no: p.no }); await tentar(async () => { const { garantir } = await import("../estado.js"); await garantir(); await ler(p.modelo); await comPares(() => rota("bloco", { no })); }); } }));
  q("[data-troca-dados]", () => { E.pares = null; pintar(); });
  q("[data-prepara]", async () => { await api(`/abertos/ajuste/${p.modelo}/preparar`, { method: "POST" }); B.acompanhar(); });
  $$("[data-receita]", el).forEach((r) => { r.oninput = () => { E.receita[r.dataset.receita] = Number(r.value); $("output", r.parentElement).textContent = `${num(r.value, 0)}${RECEITA[r.dataset.receita][1]}`; }; });
  const ar = $("[data-abre-receita]", el); if (ar) ar.ontoggle = () => { E.abriuReceita = ar.open; };
  q("[data-receita-padrao]", () => { E.receita = {}; pintar(); });
  const n = $("#aj-nome", el); if (n) n.oninput = () => { E.nome = n.value; };
  q("[data-treina]", async () => { await api("/abertos/ajuste/treinar", { corpo: { modelo: p.modelo, nome: E.nome, receita: E.receita } }); E.feito = E.testou = null; E.treino = (await api("/abertos/treino")).treino; pintar(); $(".cat-pagina").scrollTop = 0; seguir(); });
  q("[data-para-guarda]", async (b) => { b.disabled = true; await api("/abertos/treino/parar?guardar=true", { method: "POST" }); recado("Terminando este passo e guardando o melhor ponto."); });
  q("[data-para]", async () => { if (await confirmar("Descartar este treino?", "O que ele aprendeu até aqui se perde. Os seus dados continuam.", "Descartar", true)) await api("/abertos/treino/parar", { method: "POST" }); });
  q("[data-outro]", () => { E.feito = E.testou = null; pintar(); });
  q("[data-usa]", () => { T.op = { ...T.op, no: p.no || T.op.no }; usar(E.feito.ref || E.preparo.ref, E.feito.id); });
  const f = $("[data-testa]", el); if (f) f.onsubmit = (e) => { e.preventDefault(); const texto = $("input", f).value.trim(); if (!texto) return; E.testou = { pedido: texto, espera: true }; pintar(); tentar(async () => { E.testou = { pedido: texto, ...(await api("/abertos/comparar", { corpo: { ref: E.preparo.ref, ajuste: E.feito.id, texto } })) }; }).finally(() => { if (E.testou?.espera) E.testou = { pedido: texto }; pintar(); }); };
  ligarBaixas(el); $$("[data-baixa-ja]", el).forEach((b) => { b.onclick = () => $("[data-prepara]", el)?.click(); });
}
/* Acompanha o treino mesmo com o catálogo fechado, para avisar quando terminar. */
function seguir() {
  seguindo ||= (async () => {
    try {
      while (vivo()) {
        await new Promise((r) => setTimeout(r, 800));
        const t = await api("/abertos/treino").catch(() => null); if (!t) continue;
        E.treino = t.treino;
        /* Refazer a tela com o botão do mouse apertado perderia o clique. */
        if (T.pagina?.k === "ajuste" && vivo() && !$(".cat-pagina").matches(":active")) pintar();
      }
      const t = E.treino; if (!t) return;
      if (t.estado === "concluído") {
        await carregar(); E.feito = { ...catalogo().ajustes.find((a) => a.id === t.id), ref: t.ref };
        if (!$("#catalogo").open) recado(`${t.nome}: o fine-tuning terminou.`, { nome: "Ver", faz: () => ajustar(t.modelo) });
      } else recado(t.mensagem);
      E.treino = t.estado === "falhou" ? t : null; pintar();
    } finally { seguindo = null; }
  })();
  return seguindo;
}
pagina("ajuste", mostrar);
ouvir("baixas", (mudou) => { const p = T.pagina; if (mudou && p?.k === "ajuste" && E.de === p.modelo && !vivo()) tentar(async () => { await ler(p.modelo); pintar(); }); });
export async function ajustar(modelo, no = null) {
  await abrir("modelos", { no, item: modelo });
  E.de = null; /* o que falta baixar e os dados do projeto podem ter mudado */
  abrirPagina("ajuste", `Fine-tuning de ${nomeDe(modelo)}`, { modelo, no });
}
