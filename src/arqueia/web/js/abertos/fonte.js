/* De onde vieram os dados de um bloco, e o atalho para o catálogo de dados abertos. */
import { $$, esc, ic, num } from "../base.js";
import { A } from "../canvas.js";
import { elo } from "./casca.js";

/* A fonte de um bloco, em Detalhes. O texto pode ter vindo no arquivo de outra pessoa: nada dele é tratado como HTML. */
export function fonteHtml(n) {
  const f = n.params.fonte;
  if (!f || typeof f !== "object" || !n.params.arquivo) return "";
  return `<details class="fonte-dado"><summary>${ic("globo")}<span><b>${esc(f.nome)}</b><small>${esc(f.licenca)}${f.total > f.usou ? `, ${num(f.usou, 0)} de ${num(f.total, 0)}` : ""}</small></span></summary><p>${esc(f.citar)}</p><p class="sec">${esc(f.mudou || "")}</p><div class="linha">${elo(f.pagina, "Página oficial")}${elo(f.texto, "Texto da licença")}</div></details>`;
}
export const botaoDados = (n) => `<button class="botao" data-dados-abertos="${esc(n.id)}">${ic("globo")}Dados abertos</button>`;
export const ligarDados = (c) => $$("[data-dados-abertos]", c).forEach((b) => { b.onclick = () => A.catalogo("dados", { no: b.dataset.dadosAbertos }); });
