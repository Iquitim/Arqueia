/* A linha do tempo: cada passo da equipe, com o que recebeu, o que devolveu e o que custou. */
import { $, $$, esc, ic, num, plural, tentar } from "../base.js";
import { P } from "../projeto.js";
import { A } from "../canvas.js";
import { avaliarHtml, comFoco, ligarAvaliar } from "../avaliacoes.js";
import { decisaoHtml } from "../nucleo.js";
import { corridas, de, ler } from "./vivo.js";

const ESTADO = { fazendo: ["ciclo", "trabalhando"], pronto: ["certo", ""], nao_soube: ["ajuda", "não soube"], falhou: ["aviso", "falhou"], parou: ["parar", "parou"], interrompido: ["aviso", "interrompido"] };
const COMO = { inicio: () => "recebeu o pedido", depois: (p) => (p.recebeu?.length ? `depois de ${p.recebeu.map(([n]) => n).join(" e ")}` : "em seguida"), consulta: (p) => `a pedido de ${p.quem}`, passa: (p) => `assumiu a conversa de ${p.quem}`, "de novo": () => "tentou de novo" };
const tempo = (ms) => (ms === undefined || ms === null ? "" : ms < 1000 ? `${num(ms, 0)} ms` : `${num(ms / 1000, 1)} s`);
const curto = (t, n) => (t.length > n ? `${t.slice(0, n - 1)}…` : t);
const fundo = (p, por) => { let n = 0, q = p; while (q && q.pai !== null && q.pai !== undefined && n < 6) { q = por.get(q.pai); n++; } return n; };
const cabeca = (p) => { const [icone, diz] = ESTADO[p.estado] || ESTADO.pronto; return `<span class="lt-estado ${p.estado}">${ic(icone)}</span><b>${esc(p.nome)}</b><span class="sec">${esc((COMO[p.como] || COMO.depois)(p))}${p.reusado ? ", resposta aproveitada" : ""}${diz ? `, ${diz}` : ""}</span>`; };

/* Na conversa: quem trabalhou neste pedido, em uma linha cada. */
export function resumoHtml(cap, i) {
  const ps = corridas(cap).find(([r]) => r === i.r)?.[1] || [], por = de(cap).passos;
  if (!ps.length) return "";
  const anda = ps.some((p) => p.estado === "fazendo");
  return `<details class="passo-agente lt-resumo" ${anda || ps.length < 6 ? "open" : ""}><summary>${ic("pessoa")}<b>${plural(ps.length, "passo", "passos")} da equipe</b>${i.de !== undefined ? "<span>rodou de novo a partir de um passo</span>" : ""}</summary><ol>${ps.map((p) => `<li style="--fundo:${fundo(p, por)}"><button data-passo="${p.i}">${cabeca(p)}<small>${tempo(p.ms)}</small></button></li>`).join("")}</ol></details>`;
}
export function ligarResumo(onde, cap) { $$("[data-passo]", onde).forEach((b) => { b.onclick = () => { st.abre = Number(b.dataset.passo); A.aba("linha", cap); }; }); }

const st = { abre: null };
const caixa = (t, corpo) => (corpo ? `<section><h4>${t}</h4>${corpo}</section>` : "");
const bloco = (t) => `<pre>${esc(t)}</pre>`;
const dentroHtml = (l) => (l || []).map((i) => (i.quem === "decisao" ? decisaoHtml(i) : `<details class="passo-agente${i.erro ? " ruim" : ""}"><summary>${ic("ferramenta")}<b>${esc(i.no && P.no(i.no) ? P.nomeDe(P.no(i.no)) : i.ferramenta || "Passo")}</b><span>${esc(i.texto || "")}</span></summary>${i.voltou ? bloco(`Voltou: ${i.voltou}`) : ""}</details>`)).join("");
function passoHtml(cap, p, por, livre) {
  const pode = ["pronto", "nao_soube"].includes(p.estado) && P.no(p.no)?.tipo === "cap_agente", ts = p.tokens || [0, 0], item = { i: p.i, da_linha: true, pedido: p.pedido, agente: p.no, avaliou: p.avaliou };
  const pe = [p.modelo && `Modelo: ${p.modelo}`, ts[0] + ts[1] ? `${num(ts[0], 0)} tokens lidos, ${num(ts[1], 0)} escritos` : "", p.ms !== undefined && tempo(p.ms)].filter(Boolean).join(" · ");
  return `<details class="lt-passo" style="--fundo:${fundo(p, por)}" data-i="${p.i}"><summary>${cabeca(p)}<span class="lt-disse">${esc(curto((p.devolveu || p.erro || "").replace(/\s+/g, " "), 110))}</span><small>${tempo(p.ms)}</small></summary><div class="lt-corpo">
    ${caixa(p.como === "consulta" ? `O que ${esc(p.quem)} perguntou` : p.como === "passa" ? "Por que recebeu a conversa" : "A parte dele", p.pergunta && bloco(p.pergunta))}${caixa("O que recebeu", (p.recebeu || []).map(([n, t]) => `<small class="sec">De ${esc(n)}</small>${bloco(t)}`).join(""))}${caixa("O que fez", dentroHtml(p.dentro))}${caixa("O que devolveu", p.devolveu && bloco(p.devolveu))}${p.erro ? `<p class="problema">${esc(p.erro)}</p>` : ""}${semFonteHtml(p.sem_fonte)}
    <div class="linha entre"><small class="sec">${esc(pe)}</small>${pode ? avaliarHtml(cap, item) : ""}</div><div class="linha"><button class="botao mini-b" data-refaz="${p.i}" ${livre ? "" : "disabled"} data-dica="O que veio antes é aproveitado. Este passo e os seguintes rodam de novo.">${ic("refazer")}Rodar de novo daqui</button>${P.no(p.no) ? `<button class="botao mini-b leve" data-ir="${p.no}">Ver ${esc(p.nome)} no canvas</button>` : ""}</div></div></details>`;
}
/* Números que ninguém trouxe: o modelo pode ter inventado. */
export const semFonteHtml = (l) => (l?.length ? `<small class="aviso-texto">${ic("aviso")}Sem fonte: ${esc(l.join(", "))}. ${l.length === 1 ? "Este número não veio" : "Estes números não vieram"} de nenhum bloco nem do seu pedido.</small>` : "");

/* ``refazer(passo)`` e ``livre`` vêm da conversa, que é quem fala com o motor. */
export function painel(c, cap, { refazer, livre }) {
  if (!$(".lt", c)) c.innerHTML = '<div class="lt"></div>';
  const el = $(".lt", c), por = de(cap).passos;
  const pintar = () => {
    if (!el.isConnected) return;
    const abertos = new Set($$("details.lt-passo", el).filter((d) => d.open).map((d) => Number(d.dataset.i)));
    if (st.abre !== null) abertos.add(st.abre);
    comFoco(el, () => { el.innerHTML = corridas(cap).slice(0, 30).map(([r, ps]) => `<section class="lt-pedido"><header><b>${esc(curto(ps[0].pedido, 160))}</b><small class="sec">${plural(ps.length, "passo", "passos")}</small></header>${ps.map((p) => passoHtml(cap, p, por, livre())).join("")}</section>`).join("") || `<div class="d-vazio"><p>${de(cap).lida ? "Ainda não há passos. Converse com a equipe, e cada agente que trabalhar aparece aqui, com o que recebeu e o que devolveu." : "Abrindo…"}</p></div>`; });
    $$("details.lt-passo", el).forEach((d) => { d.open = abertos.has(Number(d.dataset.i)); });
    if (st.abre !== null && de(cap).lida) { $(`[data-i="${st.abre}"]`, el)?.scrollIntoView({ block: "nearest" }); st.abre = null; }
    $$("[data-refaz]", el).forEach((b) => { b.onclick = () => refazer(Number(b.dataset.refaz)); });
    $$("[data-ir]", el).forEach((b) => { b.onclick = () => A.ir(b.dataset.ir); });
    ligarAvaliar(el, cap, [...por.values()].map((p) => ({ i: p.i, da_linha: true, pedido: p.pedido, agente: p.no, avaliou: p.avaliou })), () => tentar(async () => { await ler(cap); pintar(); }));
  };
  pintar();
  if (!de(cap).lida) tentar(async () => { await ler(cap); pintar(); });
}
