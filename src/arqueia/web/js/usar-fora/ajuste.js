/* Um fine-tuning fora daqui: unido ao original, para o Ollama, ou só o adaptador, para o llama.cpp. */
import { $, api, baixar, esc, ic, num, tentar } from "../base.js";

let anda = null, relogio;
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const indo = () => ["unindo", "conferindo"].includes(anda?.estado);
function situacao(i) {
  if (anda?.id !== i.id) return `<div class="linha">${botao(`data-unir ${indo() ? "disabled" : ""}`, "fora", "Unir para o Ollama")}${botao("data-adaptador", "baixar", "Baixar só o adaptador")}</div>`;
  if (indo()) return `<div class="progresso"><i style="width:${100 * anda.parte}%"></i></div><p class="sec">${anda.estado === "unindo" ? `Unindo ao original, ${num(100 * anda.parte, 0)}%` : "Conferindo: os mesmos pedidos ao modelo com o ajuste e ao arquivo novo…"}</p>`;
  if (anda.estado === "falhou") return `<div class="problema">${esc(anda.mensagem)}</div><div class="linha">${botao("data-unir", "refazer", "Tentar de novo")}${botao("data-adaptador", "baixar", "Baixar só o adaptador")}</div>`;
  return `<p><span class="selo bom">✓ Unido e conferido</span></p><p class="cat-caminho">${esc(anda.pasta)}</p><p class="sec">Abra o terminal nessa pasta e rode:</p><pre class="uf-dado">ollama create ${esc(anda.nome)} -f Modelfile\nollama run ${esc(anda.nome)}</pre><div class="linha">${botao("data-abre-pasta", "pasta", "Abrir a pasta")}${botao("data-unir", "refazer", "Unir de novo")}${botao("data-adaptador", "baixar", "Baixar só o adaptador")}</div>`;
}
export const foraHtml = (i) => `<details class="cat-sec" data-fora-ajuste ${anda?.id === i.id ? "open" : ""}><summary>Usar fora da Arqueia</summary><div><p class="sec">Unido, ele vira um modelo inteiro, do tamanho do original, que o Ollama e o LM Studio abrem. O adaptador é pequeno, mas só o llama.cpp aceita, junto com o original.</p><div data-fora-situacao>${situacao(i)}</div></div></details>`;
export function ligarFora(el, i) {
  const onde = $("[data-fora-situacao]", el), q = (s, f) => { const b = $(s, onde); if (b) b.onclick = () => tentar(f); };
  const refaz = () => { if (onde.isConnected) { onde.innerHTML = situacao(i); ligarFora(el, i); } };
  q("[data-unir]", async () => { if ((await api(`/abertos/ajustes/${i.id}/unir`, { method: "POST" })).cancelou) return; await ver(); refaz(); });
  q("[data-adaptador]", () => baixar(`/abertos/ajustes/${i.id}/adaptador`)); q("[data-abre-pasta]", () => api("/abertos/unindo/abrir", { method: "POST" }));
  clearTimeout(relogio);
  if (indo()) relogio = setTimeout(async () => { await ver().catch(() => {}); refaz(); }, 500);
}
async function ver() { anda = (await api("/abertos/unindo")).anda; }
