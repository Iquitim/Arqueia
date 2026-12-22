/* O que a pessoa quer ver na tela. Fica neste computador, e não no projeto. O padrão deixa a tela limpa. */
import { avisar, lembrar } from "./base.js";

const PADRAO = { fios: "retos", minimapa: "auto", grade: true, tempos: false, parametros: false, tokens: false, avisar: true };
const VALE = { fios: ["retos", "curvos"], minimapa: ["auto", "sempre", "nunca"] };
const guardado = lembrar("exibir") || {};
export const E = Object.fromEntries(Object.entries(PADRAO).map(([k, v]) => [k, (VALE[k] ? VALE[k].includes(guardado[k]) : typeof guardado[k] === "boolean") ? guardado[k] : v]));
export function preferir(k, v) { E[k] = v; lembrar("exibir", E); avisar("exibir", k); }
