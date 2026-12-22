/* Downloads em andamento. Um só relógio pergunta ao motor, e só enquanto houver o que acompanhar. */
import { api, avisar, duracao, esc, ic, recado, tentar } from "../base.js";

const ATIVOS = ["na fila", "baixando", "conferindo", "preparando"];
let lista = [], rodando = null;
export const gb = (n) => (n >= 2 ** 30 ? `${(n / 2 ** 30).toFixed(1).replace(".", ",")} GB` : `${Math.max(1, Math.round(n / 2 ** 20))} MB`);
export const viva = (b) => !!b && ATIVOS.includes(b.estado);
export const baixaDe = (id) => lista.find((b) => b.id === id);
export const vivas = () => lista.filter(viva);

async function ler() {
  const antes = Object.fromEntries(lista.map((b) => [b.id, b])), nova = await api("/abertos/baixas");
  lista = nova;
  const mudaram = nova.filter((b) => antes[b.id]?.estado !== b.estado), acabou = mudaram.filter((b) => viva(antes[b.id]) && !viva(b));
  for (const b of acabou) if (b.estado === "concluído") recado(b.id === "mudar-pasta" ? "Os modelos agora ficam na pasta nova." : `${b.nome}: pronto para usar.`); else if (b.estado === "falhou") recado(`${b.nome}: ${b.motivo}`);
  avisar("baixas", acabou.length > 0 || mudaram.length > 0);
}
/* Segue até não haver mais nenhum download vivo. */
export function acompanhar() {
  rodando ||= (async () => {
    try {
      await ler();
      while (vivas().length) { await new Promise((r) => setTimeout(r, 700)); await ler().catch(() => {}); }
    } finally { rodando = null; }
  })();
  return rodando.catch(() => {});
}
export async function baixar(ref) { await api("/abertos/modelos/baixar", { corpo: { ref } }); acompanhar(); }
export const pausar = (ref) => tentar(async () => { await api("/abertos/baixas/pausar", { corpo: { ref } }); });
export const esquecer = (ref) => tentar(async () => { await api("/abertos/baixas/esquecer", { corpo: { ref } }); lista = lista.filter((b) => b.id !== ref); avisar("baixas", true); });

const DIZ = { "na fila": "Na fila", conferindo: "Conferindo se chegou inteiro", preparando: "Preparando", pausado: "Pausado", falhou: "Parou" };
export function situacao(b) {
  const feito = `${gb(b.feito)} de ${gb(b.total)}`;
  if (b.estado === "baixando") return `${feito}${b.velocidade ? `, ${gb(b.velocidade)} por segundo` : ""}${b.falta ? `, faltam ${duracao(b.falta)}` : ""}`;
  return `${DIZ[b.estado] || b.estado}${b.estado === "preparando" && b.passo ? `: ${b.passo}` : ""}${b.estado === "pausado" ? ` em ${feito}` : ""}`;
}
/* A barra se atualiza sozinha: quem a mostra só precisa chamar ``andar`` a cada aviso. */
export const barra = (b) => `<div class="baixa" data-baixa="${esc(b.id)}">${miolo(b)}</div>`;
const miolo = (b) => `<div class="progresso${b.estado === "preparando" ? " indo" : ""}"><i style="width:${b.total ? (100 * b.feito) / b.total : 100}%"></i></div><small>${esc(situacao(b))}</small>${b.motivo ? `<small class="aviso-texto">${esc(b.motivo)}</small>` : ""}`;
export function andar(el) { el.querySelectorAll("[data-baixa]").forEach((z) => { const b = baixaDe(z.dataset.baixa); if (b) z.innerHTML = miolo(b); }); }
export const controles = (b, nome = "Continuar") => (viva(b) ? (["baixando", "na fila"].includes(b.estado) ? `<button class="botao" data-pausa="${esc(b.id)}">${ic("pausa")}Pausar</button>` : "") : `<button class="botao principal" data-baixa-ja="${esc(b.id)}">${ic("baixar")}${nome}</button><button class="botao" data-desiste="${esc(b.id)}">${ic("lixo")}Descartar</button>`);
