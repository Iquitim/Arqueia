/* Projetos e exemplos: abrir, criar, duplicar, levar para outro computador. */
import { $, $$, api, avisar, confirmar, dialogo, esc, ic, plural, quando, recado, tentar } from "./base.js";
import { cat, P } from "./projeto.js";
import { abrirProjeto, garantir } from "./estado.js";
import { escolherProjeto, salvar } from "./arquivo.js";
import { menu } from "./paineis.js";
import { importar } from "./codigo/importar.js";
import { depoisDe, tirar } from "./abas.js";

const ocupa = (d, texto) => { $(".d-miolo", d).inert = true; $("#dialogo-titulo", d).textContent = texto; };
async function abrir(d, texto, f) { const antes = $("#dialogo-titulo", d).textContent; ocupa(d, texto); await tentar(async () => { const id = await f(); if (id) { await abrirProjeto(id); d.close(); } }); if (d.open) { $(".d-miolo", d).inert = false; $("#dialogo-titulo", d).textContent = antes; } }
export async function galeria() {
  await garantir().catch(() => {});
  const ps = await tentar(() => api("/projetos"));
  if (!ps) return;
  const projeto = (p) => `<div class="projeto${p.id === P.id ? " eu" : ""}"><button data-abre="${p.id}" ${p.estragado ? "disabled" : ""}><b>${esc(p.nome)}</b><small>${p.estragado ? "O arquivo do projeto não pôde ser lido." : `${quando(p.alterado)} · ${plural(p.blocos, "bloco", "blocos")}${p.modelos ? `, ${plural(p.modelos, "modelo", "modelos")}` : ""}`}</small></button><button class="icone mini-i" data-mais="${p.id}" aria-label="Opções de ${esc(p.nome)}" aria-haspopup="menu">${ic("lista")}</button></div>`;
  dialogo("Projetos", `<div class="galeria"><section><div class="linha entre"><h3>Seus projetos</h3><span class="linha junta"><button class="botao mini-b" data-novo>${ic("novo")}Novo</button><button class="botao mini-b" data-importa data-dica="Abrir um arquivo .arqueia (Ctrl+Shift+O)">${ic("pasta")}Abrir arquivo</button></span></div><button class="im-atalho" data-de-codigo>${ic("codigo")}<span><b>Importar projeto de agentes</b><small>De LangGraph, CrewAI, OpenAI Agents e outros</small></span></button><div class="projetos">${ps.map(projeto).join("") || '<p class="sec">Nenhum ainda. Comece por um exemplo.</p>'}</div></section>
    <section><h3>Exemplos prontos para mexer</h3><div class="comecos">${cat.exemplos.map((e) => `<button data-exemplo="${e.id}" style="--cor:var(--acao)"><span class="chapa">${ic(e.icone)}</span><span><b>${esc(e.nome)}</b><small>${esc(e.como)}</small></span></button>`).join("")}</div><p class="sec">Cada exemplo abre como um projeto novo, já treinado. Todos os dados são inventados.</p></section></div>`, (d) => {
    $$("[data-abre]", d).forEach((b) => { b.onclick = () => abrir(d, "Abrindo…", async () => b.dataset.abre); });
    $$("[data-exemplo]", d).forEach((b) => { b.onclick = () => abrir(d, "Montando o exemplo…", async () => (await api("/projetos", { corpo: { exemplo: b.dataset.exemplo } })).id); });
    $("[data-novo]", d).onclick = () => abrir(d, "Criando…", async () => (await api("/projetos", { corpo: { nome: "Novo projeto" } })).id);
    $("[data-importa]", d).onclick = () => abrir(d, "Abrindo…", escolherProjeto);
    $("[data-de-codigo]", d).onclick = importar;
    $$("[data-mais]", d).forEach((b) => { b.onclick = () => {
      const p = ps.find((q) => q.id === b.dataset.mais);
      menu(b, [...(p.estragado ? [] : [{ nome: "Duplicar", ic: "copiar", faz: () => tentar(async () => { await api(`/projetos/${p.id}/duplicar`, { method: "POST" }); galeria(); }) }, { nome: "Salvar como arquivo…", ic: "salvar", faz: () => tentar(async () => { if (p.id !== P.id) await abrirProjeto(p.id); d.close(); await salvar(true); }) }]), { nome: "Excluir", ic: "lixo", perigo: true, faz: () => excluir(p) }], d);
    }; });
  }, "largo");
}
async function excluir(p) {
  if (await confirmar(`Excluir ${p.nome}?`, "O projeto, os dados e todas as versões dos modelos dele serão apagados deste computador.", "Excluir", true)) {
    const era = p.id === P.id, vizinha = depoisDe(p.id);
    if (!await tentar(() => api(`/projetos/${p.id}`, { method: "DELETE" }))) return;
    if (era) { const ps = await api("/projetos"), q = ps.find((r) => r.id === vizinha) || ps[0]; Object.assign(P, { id: null, nos: [], fios: [] }); await abrirProjeto(q ? q.id : (await api("/projetos", { corpo: { nome: "Novo projeto" } })).id); }
    tirar(p.id);
    recado(`${p.nome} foi excluído.`);
  }
  galeria();
}
export async function renomear(nome) { nome = nome.trim() || "Projeto sem nome"; if (nome === P.nome) return; const ok = await tentar(() => api(`/projetos/${P.id}`, { method: "PATCH", corpo: { nome } })); if (ok) P.nome = nome; avisar("situacao"); }
