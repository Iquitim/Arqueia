/* O que o painel Resultados mostra de um bloco só: os dados, o desempenho de um modelo e a geração de um SLM. */
import { $, $$, api, esc, ic, lembrar, num, plural, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, atual, doModelo, treinando } from "./estado.js";
import { exemploMidia, pedirPrevia, previaDe, tabelaHtml } from "./dados.js";
import { controles, ligarControles, padrao } from "./explorar/amostragem.js";
import { chancesHtml, foraDoVocabulario } from "./nucleo.js";
import { fraseDe } from "./explorar/texto.js";
import { provaHtml as provaTabela } from "./explorar/tabela.js";
import { provaHtml as provaSerie } from "./explorar/serie.js";
import { A } from "./canvas.js";
import { comPrompt, promptDe } from "./prompt.js";

const cache = {};
/* A ficha completa de uma versão ou do rascunho. Muda junto com o desenho do modelo. */
export async function fichaDe(cap, qual) { const k = `${P.id}/${cap}/${qual}/${S.sit[cap]?.assinatura}`; return (cache[k] ||= await api(`${doModelo(cap)}/ver`, { corpo: { qual, o: "ficha" } })); }
export const vazio = (texto, botao = "") => `<div class="d-vazio"><p>${texto}</p>${botao}</div>`;
const semTreino = (c, n) => { c.innerHTML = vazio(treinando(n.id) ? `<b>${esc(P.nomeDe(n))}</b> está aprendendo. Assim que terminar, dá para usar aqui.` : `<b>${esc(P.nomeDe(n))}</b> ainda não aprendeu nada.`, treinando(n.id) ? "" : `<button class="botao principal" data-treinar>${ic("tocar")}Treinar</button>`); const b = $("[data-treinar]", c); if (b) b.onclick = () => A.treinar(n.id); };

/* ---------------------------------------------------------------- dados */
export function dados(c, n) {
  const p = previaDe(n);
  if (!n.params.arquivo) { c.innerHTML = vazio("Este bloco ainda não tem dados. Escolha um arquivo em Detalhes, ou solte um em cima dele."); return; }
  if (!p) { pedirPrevia(n); c.innerHTML = vazio("Abrindo os dados…"); return; }
  if (p.erro) { c.innerHTML = `<p class="problema">${esc(p.erro)}</p>`; return; }
  const [topo, corpo] = {
    tabela: () => [`${plural(p.resumo.linhas, "linha", "linhas")}, ${plural(p.nomes.length, "coluna", "colunas")}`, tabelaHtml(p.nomes, p.tipos, p.linhas)],
    texto: () => [`${num(p.palavras, 0)} palavras em ${num(p.linhas, 0)} linhas`, `<div class="escrito db-texto">${esc(p.comeco)}</div>`],
    midia: () => [`${num(p.desc.exemplos, 0)} exemplos, ${plural(p.desc.rotulos.length, "tipo", "tipos")}`, `<div class="amostras db-midia">${p.exemplos.map((e) => `<figure>${exemploMidia(e)}<figcaption>${esc(e.rotulo)}</figcaption></figure>`).join("")}</div>`],
  }[p.tipo]();
  const parte = p.tipo === "tabela" && p.resumo.linhas > p.linhas.length ? `Aqui, as primeiras ${p.linhas.length}.` : p.tipo === "texto" ? "Aqui, só o começo." : p.tipo === "midia" ? "Aqui, uma amostra." : "";
  c.innerHTML = `<div class="db"><div class="linha entre"><span><b>${topo}</b> <span class="sec">${parte}</span></span><button class="botao mini-b" data-ver-dados>${ic("planilha")}Abrir e editar tudo</button></div>${corpo}</div>`;
  $("[data-ver-dados]", c).onclick = () => A.abrirDados(n.id);
}

/* ---------------------------------------------------------------- desempenho de um modelo de tabela ou série */
export function desempenho(c, n, vale) {
  const a = atual(n.id), s = S.sit[n.id];
  if (!a) { c.innerHTML = s?.problemas[0] ? `<p class="problema">${esc(s.problemas[0].texto)}</p>` : vazio("Este modelo ainda não aprendeu. Ligue os dados a ele."); return; }
  tentar(async () => {
    const f = await fichaDe(n.id, a.qual);
    if (!vale()) return;
    c.innerHTML = `<div class="db">${a.antiga ? `<p class="sec">Do desenho anterior, versão ${s.uso}:</p>` : ""}${(f.familia === "serie" ? provaSerie : provaTabela)(f)}<div class="linha"><button class="botao" data-explorar>${ic("dentro")}Ver como ele chega à resposta</button></div></div>`;
    $("[data-explorar]", c).onclick = () => A.explorar(n.id);
  });
}

/* ---------------------------------------------------------------- gerar com um SLM */
const feitos = {};
export function gerar(c, n, vale) {
  const a = atual(n.id);
  if (!a) { delete c.dataset.modelo; semTreino(c, n); return; }
  const k = `${P.id}/${n.id}/${a.qual}/${S.sit[n.id].assinatura}`;
  /* Já está na tela: o que a pessoa escreveu e o que o modelo gerou continuam lá. */
  if (c.dataset.modelo === k && $(".gerar", c)) { const q = $("[data-com-prompt]", c); if (q) q.innerHTML = comPrompt(n.id); return; }
  c.dataset.modelo = k; c.innerHTML = vazio("Abrindo o modelo…");
  tentar(async () => {
    const f = await fichaDe(n.id, a.qual), m = f.modelo.midia, dec = f.modelo.decisoes, g = (feitos[k] ||= { am: padrao(), l: [], rotulo: 0 }), chave = `frase.${P.id}.${n.id}`;
    g.frase ??= m ? "" : lembrar(chave) || (await fraseDe(n.id, f));
    if (!vale() || c.dataset.modelo !== k) return;
    const nome = esc(P.nomeDe(n));
    c.innerHTML = `<form class="gerar"><div class="linha">${m ? `<label class="linha junta">Criar <select class="curta" data-rot>${m.rotulos.map((r, i) => `<option value="${i}" ${i === g.rotulo ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>` : `<input type="text" data-comeco aria-label="${dec ? "Pedido" : "Começo do texto"}" maxlength="4000" autocomplete="off" value="${esc(g.frase)}">`}<button class="botao principal">${ic("tocar")}${m ? "Criar" : dec ? "Decidir" : "Gerar"}</button></div>${dec ? "" : controles(g.am, f.modelo.vocab - (m ? m.rotulos.length : 0), true)}${m || dec ? "" : `<p class="sec" data-com-prompt>${comPrompt(n.id)}</p>`}<div class="${m ? "ex-criados" : "gerados"}" aria-live="polite"></div><p class="sec">${m ? `<b>${nome}</b> cria um exemplo novo, um token de cada vez.` : dec ? `<b>${nome}</b> lê o pedido e dá uma chance a cada opção. Ele não escreve textos. Quem cumpre a decisão é o agente ligado a ele.` : `<b>${nome}</b> continua o que você escrever, um token de cada vez, no estilo do que estudou. Ele não responde perguntas: para conversar sobre o fluxo, use um agente.`}${a.antiga ? " Esta é a versão do desenho anterior." : ""}</p></form>`;
    const lista = () => { $(m ? ".ex-criados" : ".gerados", c).innerHTML = g.l.map((r) => (dec ? `<div class="escrito"><p>${esc(r.pedido)}</p>${chancesHtml(r.opcoes.slice(0, 5))}${foraDoVocabulario(r.desconhecidas)}</div>` : m ? `<figure>${exemploMidia(r)}<figcaption>${esc(r.rotulo)}</figcaption></figure>` : `<div class="escrito"><p><span class="sec">${esc(r.comeco)}</span><b>${esc(r.texto || " (terminou aqui)")}</b></p>${r.desconhecidas?.length ? `<p class="aviso-texto">Fora do vocabulário dele: ${esc(r.desconhecidas.join(", "))}.</p>` : ""}</div>`)).join(""); };
    if (!dec) ligarControles(c, g.am);
    const i = $("[data-comeco]", c); if (i) i.oninput = () => { g.frase = i.value; lembrar(chave, g.frase); };
    const r = $("[data-rot]", c); if (r) r.onchange = () => { g.rotulo = Number(r.value); };
    $("form", c).onsubmit = async (e) => {
      e.preventDefault();
      const b = $(".botao.principal", c); if (b.disabled) return;
      b.disabled = true;
      const x = await tentar(() => api(`${doModelo(n.id)}/ver`, { corpo: { qual: a.qual, ...(m ? { o: "gerar", rotulo: g.rotulo } : dec ? { o: "decidir", texto: g.frase } : { o: "escrever", texto: g.frase, quantos: 80, prompt: promptDe(n.id) }), ...(dec ? {} : g.am) } }));
      if (x && dec) x.pedido = g.frase;
      b.disabled = false;
      if (x) { g.l.unshift(x); g.l.length = Math.min(g.l.length, 24); if (vale() && c.dataset.modelo === k) lista(); }
    };
    lista();
  });
}
/* Só um modelo por vez no modo geral: a lista troca qual. */
export const escolhaDeModelo = (n, todos) => (todos.length > 1 ? `<select class="curta" data-qual-modelo aria-label="Modelo">${todos.map((q) => `<option value="${q.id}" ${q.id === n.id ? "selected" : ""}>${esc(P.nomeDe(q))}</option>`).join("")}</select>` : `<b>${esc(P.nomeDe(n))}</b>`);
export const ligarEscolha = (c, f) => $$("[data-qual-modelo]", c).forEach((s) => { s.onchange = () => f(s.value); });
