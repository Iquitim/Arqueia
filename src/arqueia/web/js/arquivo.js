/* Salvar e abrir arquivos .arqueia. O projeto já se guarda sozinho na Arqueia; o arquivo é a cópia que é sua, para guardar e levar. */
import { api, avisar, baixar, confirmar, escolherArquivos, ouvir, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, abrirProjeto, garantir } from "./estado.js";

export const F = { arquivo: null, ocupado: false };
let espera = null;
/* Pergunta ao motor se o arquivo está em dia. Várias mudanças seguidas viram uma pergunta só. */
export function conferir(ja = false) {
  clearTimeout(espera);
  espera = setTimeout(async () => {
    const pid = P.id;
    if (!pid) return;
    try { const r = await api(`/projetos/${pid}/arquivo`); if (pid === P.id) { F.arquivo = r.arquivo; avisar("arquivo"); } } catch { /* sem resposta, o topo fica como está */ }
  }, ja ? 0 : 500);
}
export async function salvar(como = false, substituir = false) {
  if (F.ocupado || !P.id) return false;
  F.ocupado = true;
  let r;
  try { r = await tentar(async () => { await garantir(); return api(`/projetos/${P.id}/salvar`, { corpo: { como, substituir } }); }); } finally { F.ocupado = false; }
  if (!r || r.cancelado) return false;
  if (r.baixar) { baixar(`/projetos/${P.id}/pacote`); recado("O arquivo .arqueia foi para os seus downloads."); return true; }
  if (r.mudou_fora) return (await confirmar("O arquivo mudou", `${r.mudou_fora} Substituir pelo que está aqui? Para manter os dois, cancele e use Salvar como.`, "Substituir")) ? salvar(false, true) : false;
  F.arquivo = r.arquivo; avisar("arquivo");
  recado(`Salvo em ${r.arquivo.nome}.`);
  return true;
}
export async function enviarProjeto(arquivo) { const f = new FormData(); f.append("arquivo", arquivo); return (await api("/projetos/importar", { corpo: f })).id; }
/* Devolve o projeto do arquivo escolhido, ou nada se a pessoa desistiu. */
export async function escolherProjeto() {
  const r = await api("/arquivos/abrir", { method: "POST" });
  if (!r.enviar) return r.id;
  const [a] = await escolherArquivos(".arqueia,.zip", false);
  return a && enviarProjeto(a);
}
export const abrirArquivo = () => tentar(async () => { const id = await escolherProjeto(); if (id) { await abrirProjeto(id); recado(`${P.nome} aberto.`); } });
/* O arquivo dos dois cliques no Windows. */
export const pedido = async () => (await api("/arquivos/pedido", { method: "POST" })).id;
document.addEventListener("arqueia-abrir", () => tentar(async () => { const id = await pedido(); if (id) { document.querySelector("#dialogo").close(); avisar("trocar"); await abrirProjeto(id); recado(`${P.nome} aberto.`); } }));

/* Em uma palavra, onde o trabalho está. */
export function situacao() {
  if (S.salvando === "erro") return ["não consegui salvar", "A última mudança não foi gravada. Confira se há espaço no disco.", true];
  if (S.salvando) return ["salvando…", ""];
  const a = F.arquivo;
  if (!a) return ["guardado na Arqueia", "Tudo é guardado sozinho neste computador. Use Salvar (Ctrl+S) para ter um arquivo .arqueia seu."];
  if (!a.existe) return [`${a.nome} não está no lugar`, `Salvar grava de novo em ${a.caminho}`, true];
  return a.salvo ? [`salvo em ${a.nome}`, a.caminho] : [`falta salvar em ${a.nome}`, `As mudanças estão guardadas na Arqueia, mas ainda não em ${a.caminho}`, true];
}
for (const n of ["situacao", "versoes", "conversou"]) ouvir(n, () => { if (F.arquivo) conferir(); });
ouvir("grafo", () => { if (F.arquivo?.salvo) { F.arquivo.salvo = false; avisar("arquivo"); } });
ouvir("projeto", () => { F.arquivo = null; avisar("arquivo"); conferir(true); });
