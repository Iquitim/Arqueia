/* A receita do treino, com os nomes usados na área. O que tem alternativa se muda aqui mesmo, e o que saiu do recomendado fica marcado. */
import { $, $$, esc, ic, lembrar, num } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, mudou } from "./estado.js";
import { A, C } from "./canvas.js";

export const TREINO = { texto: { passos: 1500, lote: 16, taxa: 5 }, imagem: { passos: 900, lote: 16, taxa: 5 }, som: { passos: 700, lote: 16, taxa: 5 }, video: { passos: 700, lote: 16, taxa: 5 }, decisoes: { passos: 300, lote: 32, taxa: 3 } };
/* A taxa vai de 0,5 a 1000 por mil. Em passos iguais, tudo o que presta caberia em um milímetro da barra. */
const TAXAS = [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 250, 300, 400, 500, 650, 800, 1000];
const abertas = new Set();

const tecnicas = (n) => { const f = P.fonteDe(n.id)?.tipo; return cat.receita.tecnicas.filter((t) => !f || t.fontes.includes(f)); };
export function recomendado(n, k) {
  const r = cat.receita, cria = TREINO[P.cria(n.id)] || TREINO.texto;
  if (k === "lote") return cria.lote;
  if (k === "taxa") { const t = n.params.otimizador === "adamw" ? cria.taxa : r.taxa_de[n.params.otimizador]; return n.params.partida === "ajuste" ? Math.max(1, Math.round(t / 3)) : t; }
  return r.tecnicas.find((t) => t.k === k).padrao;
}
/* Omissão vazia quer dizer “o recomendado para este tipo de dado”. */
const conta = (n, k, v) => (k === "omite" && v === null ? (P.decide(n) ? cat.receita.omite_decisoes : 0) : v);
const agora = (n, t) => conta(n, t.k, n.params[t.k] ?? t.padrao), certo = (n, t) => conta(n, t.k, recomendado(n, t.k));
const saiu = (n, t) => agora(n, t) !== certo(n, t);
/* No fine-tuning, a taxa e o lote seguem o modelo de partida, e não há um número só que sirva a todos. */
const marca = (n, t) => saiu(n, t) && !(n.params.partida === "ajuste" && ["taxa", "lote"].includes(t.k));
export const mudadas = (n) => tecnicas(n).filter((t) => marca(n, t));
const mostra = (t, v) => (t.tipo === "escolha" ? t.opcoes.find(([o]) => o === v)?.[1] ?? v : t.zero && v === 0 ? t.zero : `${num(v)}${t.un}`);
/* Um valor da receita por extenso, para as tabelas que comparam versões. */
export function mostraTec(k, v) { const t = cat.receita.tecnicas.find((q) => q.k === k); return !t ? num(v) : v === null || v === undefined ? "recomendada" : mostra(t, v); }
function efeito(n, t) {
  const v = agora(n, t), r = certo(n, t);
  if (t.tipo === "escolha") return t.efeitos.find(([o]) => o === v)?.[1] || "";
  if (t.k === "semente") return t.mais;
  return v > r ? t.mais : v < r ? t.menos : "";
}
function perigo(n, t) {
  const v = agora(n, t), acima = t.k === "taxa" ? cat.receita.acima_de[n.params.otimizador] : t.acima;
  if (acima !== null && v >= acima) return t.aviso;
  return t.abaixo !== null && v <= t.abaixo && !(t.k === "paciencia" && v === 0) ? t.aviso : "";
}
const taxas = (v) => (TAXAS.includes(v) ? TAXAS : [...TAXAS, v].sort((a, b) => a - b));

function controle(n, t) {
  const v = agora(n, t);
  if (t.tipo === "escolha") return `<div class="segmento" role="group" aria-label="${esc(t.nome)}">${t.opcoes.map(([o, nome]) => `<button data-tec-op="${t.k}" data-valor="${o}" aria-pressed="${o === v}">${esc(nome)}</button>`).join("")}</div>`;
  const [min, max, passo, val] = t.k === "taxa" ? [0, taxas(v).length - 1, 1, taxas(v).indexOf(v)] : [t.min, t.max, t.passo, v];
  return `<input type="range" id="r-${t.k}" data-tec-faixa="${t.k}" min="${min}" max="${max}" step="${passo}" value="${val}" aria-label="${esc(t.nome)}" aria-valuetext="${esc(mostra(t, v))}">`;
}
function dizeres(n, t) {
  const e = efeito(n, t), a = perigo(n, t);
  return `${e ? `<small>${esc(e)}</small>` : ""}${a ? `<small class="aviso-texto">${ic("aviso")}${esc(a)}</small>` : ""}${marca(n, t) ? `<button class="elo" data-tec-volta="${t.k}">Voltar ao recomendado: ${esc(mostra(t, certo(n, t)))}</button>` : ""}`;
}
const uma = (n, t) => `<details class="tec${marca(n, t) ? " mudou" : ""}" data-tec="${t.k}" ${abertas.has(t.k) ? "open" : ""}><summary><b>${esc(t.nome)}</b><em>${esc(mostra(t, agora(n, t)))}</em></summary><div class="tec-corpo"><small>${esc(t.ajuda)}</small>${controle(n, t)}<div class="tec-diz">${dizeres(n, t)}</div></div></details>`;

function fixas(n) {
  const p = n.params, decide = P.decide(n), ajuste = p.partida === "ajuste", base = ajuste && p.base && P.no(p.base.cap);
  return [
    [ajuste ? "Fine-tuning" : "Treino do zero", ajuste ? (base ? `de ${esc(P.nomeDe(base))}` : "") : "pesos sorteados", `${ajuste ? "Começa com os pesos de um SLM pronto e continua com os seus dados." : "Começa sem saber nada. Tudo o que ele aprende vem dos seus dados."} Muda em Técnica, acima.`],
    decide ? ["Aprendizado supervisionado", "a opção certa", "Cada exemplo traz a resposta, e só o erro na escolha conta. É o que os seus dados permitem."] : ["Aprendizado autossupervisionado", "próximo token", "O próprio dado é a resposta: ele tenta adivinhar cada token e confere. Assim, ninguém precisa marcar nada."],
    ["Entropia cruzada", "a medida do erro", "Pune mais quando ele dá pouca chance ao que era certo. É a medida própria para escolher um token entre vários."],
    ["Retropropagação", "gradientes", "Volta do erro até cada peso, para saber para que lado corrigir. É como se treinam redes neurais, e todos os otimizadores acima dependem dela."],
    ["Melhor ponto da prova", "80 / 10 / 10", `Estuda com 80%, escolhe o melhor ponto com 10% e tira a nota nos 10% finais. Com outra divisão, não daria para comparar as notas de duas versões.${decide ? " Depois da nota, treina de novo com tudo." : ""}`],
  ];
}
export function receita(n) {
  const l = tecnicas(n), m = mudadas(n), vs = S.sit[n.id]?.versoes || 0;
  return `<details class="p-secao receita" ${lembrar("receita") === false ? "" : "open"}><summary>Receita do treino${m.length ? ` <span class="selo aviso">${m.length === 1 ? "1 mudança" : `${m.length} mudanças`}</span>` : ""}</summary><p class="sec">As técnicas que este treino usa. Clique em uma para entender e mudar.</p>
    <div class="tecs">${l.map((t) => uma(n, t)).join("")}</div><div class="linha">${m.length ? `<button class="botao mini-b" data-tec-tudo>${ic("desfazer")}Voltar tudo ao recomendado</button>` : ""}${vs > 1 ? `<button class="botao mini-b" data-comparar-versoes>${ic("comparar")}Comparar receitas</button>` : ""}</div>
    <h4>O que não muda, e por quê</h4><dl>${fixas(n).map(([a, b, c]) => `<div><dt>${a}<em>${b}</em></dt><dd>${c}</dd></div>`).join("")}</dl><p class="sec">Não usa LoRA, destilação nem RLHF: são técnicas que partem de modelos grandes já prontos.</p></details>`;
}
export function ligarReceita(c, n) {
  const r = $(".receita", c);
  if (!r) return;
  const tec = (k) => cat.receita.tecnicas.find((t) => t.k === k), refaz = () => { A.pintarDetalhes(); };
  const por = (k, v) => {
    P.guardar(`${n.id}.${k}`);
    /* A taxa boa de um otimizador estraga o outro, então ela muda junto. */
    n.params[k] = v;
    if (k === "otimizador") n.params.taxa = recomendado(n, "taxa");
    mudou(); C.desenhar();
  };
  const volta = (ks) => { P.guardar(); for (const k of ks) n.params[k] = recomendado(n, k); mudou(); C.desenhar(); refaz(); };
  const voltas = (onde) => $$("[data-tec-volta]", onde).forEach((b) => { b.onclick = () => volta(b.dataset.tecVolta === "otimizador" ? ["otimizador", "taxa"] : [b.dataset.tecVolta]); });
  r.ontoggle = () => lembrar("receita", r.open);
  $$("[data-tec]", r).forEach((d) => { d.ontoggle = () => { if (d.open) abertas.add(d.dataset.tec); else abertas.delete(d.dataset.tec); }; });
  $$("[data-tec-op]", r).forEach((b) => { b.onclick = () => { if (b.getAttribute("aria-pressed") === "true") return; por(b.dataset.tecOp, b.dataset.valor); refaz(); }; });
  $$("[data-tec-faixa]", r).forEach((i) => {
    const t = tec(i.dataset.tecFaixa), d = i.closest("[data-tec]"), lista = t.k === "taxa" && taxas(agora(n, t));
    i.oninput = () => {
      const v = lista ? lista[i.value] : Number(i.value), diz = mostra(t, v);
      por(t.k, v);
      $("summary em", d).textContent = diz; i.setAttribute("aria-valuetext", diz);
      d.classList.toggle("mudou", marca(n, t)); $(".tec-diz", d).innerHTML = dizeres(n, t); voltas(d);
    };
  });
  voltas(r);
  const tudo = $("[data-tec-tudo]", r), cmp = $("[data-comparar-versoes]", r);
  if (tudo) tudo.onclick = () => volta(["otimizador", ...mudadas(n).map((t) => t.k)]);
  if (cmp) cmp.onclick = () => A.comparar(n.id);
}
