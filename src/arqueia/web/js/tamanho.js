/* Tamanho da interface. Quem muda é a própria janela, como a escala de um monitor, então nada sai do lugar. */
import { api, lembrar, recado } from "./base.js";

const PASSOS = [0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5];
/* Só em telas muito grandes, usadas sem a escala do Windows, tudo começaria miúdo. */
const sozinho = () => (screen.availWidth >= 3600 && screen.availHeight >= 1900 ? 1.5 : screen.availWidth >= 3000 && screen.availHeight >= 1600 ? 1.25 : 1);
let atual = null, naJanela = true;
export const fator = () => lembrar("tamanho") || sozinho();
async function por(f) { if (f === atual || !naJanela) return naJanela; naJanela = (await api("/janela/zoom", { corpo: { fator: f } }).catch(() => ({ ok: false }))).ok; if (naJanela) atual = f; return naJanela; }
export async function mudar(d) {
  const perto = PASSOS.reduce((m, p, i) => (Math.abs(p - fator()) < Math.abs(PASSOS[m] - fator()) ? i : m), 0), f = d ? PASSOS[Math.max(0, Math.min(PASSOS.length - 1, perto + d))] : sozinho();
  if (await por(f)) { lembrar("tamanho", d ? f : null); recado(`Tamanho da interface: ${Math.round(f * 100)}%.`); } else recado("Fora do programa, o tamanho é o do navegador.");
}
/* A janela pode ir para outro monitor no meio do uso. */
export function comecar() { por(fator()); let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => por(fator()), 300); }); }
/* Ctrl com +, − ou 0. Devolve se a tecla era dela; em um navegador, quem cuida é ele. */
export function tecla(e) { const d = { "+": 1, "=": 1, "-": -1, _: -1, 0: 0 }[e.key]; if (!naJanela || !e.ctrlKey || e.altKey || d === undefined) return false; e.preventDefault(); mudar(d); return true; }
