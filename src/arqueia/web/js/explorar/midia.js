/* Criar desenhos, sons e vídeos com um modelo treinado. */
import { $, $$, esc, ic, num } from "../base.js";
import { exemploMidia } from "../dados.js";

export function criar(s) {
  s.feitos ||= []; s.ousadia3 ??= 0.7;
  const t = { som: "som", imagem: "desenho", video: "vídeo" }[s.midia.tipo] || "resultado";
  s.el.innerHTML = `<div class="ex-escrever"><section class="pilha"><p class="ex-guia">Escolha o tipo, e o modelo cria um ${t} novo, um pedaço de cada vez, do primeiro ao último.</p><div class="campo"><span class="rotulo">Tipo</span><div class="fichas grandes">${s.midia.rotulos.map((r, i) => `<button data-r="${i}" aria-pressed="${i === s.rotulo}">${esc(r)}</button>`).join("")}</div></div><div class="campo"><label for="cr-o"><span>Ousadia</span><output>${num(s.ousadia3, 1)}</output></label><input type="range" id="cr-o" min="0.1" max="1.6" step="0.1" value="${s.ousadia3}"><small>Baixa: mais certinho e repetido. Alta: mais variado e com mais erros.</small></div><button class="botao principal" data-vai>${ic("tocar")}Criar 4</button><p class="sec">O tamanho é pequeno de propósito: é o que um computador comum aprende em minutos. O processo é o mesmo dos modelos grandes que geram pedaço a pedaço.</p></section><section class="ex-criados" aria-live="polite"></section></div>`;
  const lista = () => { $(".ex-criados", s.el).innerHTML = s.feitos.map((f) => `<figure>${f ? exemploMidia(f) : '<div class="pixels espera"></div>'}<figcaption>${f ? esc(f.rotulo) : "criando…"}</figcaption></figure>`).join("") || '<p class="sec">O que ele criar aparece aqui.</p>'; };
  $$("[data-r]", s.el).forEach((b) => { b.onclick = () => { s.rotulo = Number(b.dataset.r); $$("[data-r]", s.el).forEach((q) => q.setAttribute("aria-pressed", q === b)); }; });
  $("#cr-o", s.el).oninput = (e) => { s.ousadia3 = Number(e.target.value); $("output", s.el).textContent = num(s.ousadia3, 1); };
  $("[data-vai]", s.el).onclick = async (e) => {
    const b = e.currentTarget; b.disabled = true;
    s.feitos = [null, null, null, null, ...s.feitos].slice(0, 24); lista();
    for (let i = 3; i >= 0 && s.vivo && s.aba === "criar"; i--) { const r = await s.pede("gerar", { rotulo: s.rotulo, ousadia: s.ousadia3 }); s.feitos[i] = r || undefined; if (!s.vivo) return; if (!r) { s.feitos = s.feitos.filter(Boolean); break; } if (s.aba === "criar") lista(); }
    s.feitos = s.feitos.filter(Boolean); b.disabled = false; if (s.aba === "criar") lista();
  };
  lista();
  if (!s.feitos.length) $("[data-vai]", s.el).click();
}
