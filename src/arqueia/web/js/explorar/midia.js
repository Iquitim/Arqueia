/* Criar desenhos, sons e vídeos com um modelo treinado. */
import { $, $$, esc, ic } from "../base.js";
import { exemploMidia } from "../dados.js";
import { controles, ligarControles, padrao } from "./amostragem.js";

export function criar(s) {
  s.feitos ||= []; s.am3 ||= padrao();
  const t = { som: "som", imagem: "desenho", video: "vídeo" }[s.midia.tipo] || "resultado";
  s.el.innerHTML = `<div class="ex-escrever"><section class="pilha"><p class="ex-guia">Escolha o tipo, e o modelo cria um ${t} novo, um token de cada vez, do primeiro ao último.</p><div class="campo"><span class="rotulo">Tipo</span><div class="fichas grandes">${s.midia.rotulos.map((r, i) => `<button data-r="${i}" aria-pressed="${i === s.rotulo}">${esc(r)}</button>`).join("")}</div></div>${controles(s.am3, s.m.vocab - s.midia.rotulos.length)}<button class="botao principal" data-vai>${ic("tocar")}Criar 4</button><p class="sec">O tamanho é pequeno de propósito: é o que um computador comum aprende em minutos. O processo é o mesmo dos modelos grandes que geram token a token.</p></section><section class="ex-criados" aria-live="polite"></section></div>`;
  const lista = () => { $(".ex-criados", s.el).innerHTML = s.feitos.map((f) => `<figure>${f ? exemploMidia(f) : '<div class="pixels espera"></div>'}<figcaption>${f ? esc(f.rotulo) : "criando…"}</figcaption></figure>`).join("") || '<p class="sec">O que ele criar aparece aqui.</p>'; };
  $$("[data-r]", s.el).forEach((b) => { b.onclick = () => { s.rotulo = Number(b.dataset.r); $$("[data-r]", s.el).forEach((q) => q.setAttribute("aria-pressed", q === b)); }; });
  ligarControles(s.el, s.am3);
  $("[data-vai]", s.el).onclick = async (e) => {
    const b = e.currentTarget; b.disabled = true;
    s.feitos = [null, null, null, null, ...s.feitos].slice(0, 24); lista();
    for (let i = 3; i >= 0 && s.vivo && s.aba === "criar"; i--) { const r = await s.pede("gerar", { rotulo: s.rotulo, ...s.am3 }); s.feitos[i] = r || undefined; if (!s.vivo) return; if (!r) { s.feitos = s.feitos.filter(Boolean); break; } if (s.aba === "criar") lista(); }
    s.feitos = s.feitos.filter(Boolean); b.disabled = false; if (s.aba === "criar") lista();
  };
  lista();
  if (!s.feitos.length) $("[data-vai]", s.el).click();
}
