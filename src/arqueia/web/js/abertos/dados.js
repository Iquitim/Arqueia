/* Catálogo de dados abertos: prévia de verdade, licença em palavras simples e um clique para virar bloco. */
import { $, api, avisar, esc, ic, num, recado, tentar } from "../base.js";
import { cat, P } from "../projeto.js";
import { mudou } from "../estado.js";
import { A, C } from "../canvas.js";
import { exemploMidia, guardarPrevia, tabelaHtml } from "../dados.js";
import { T, cabeca, cartao, detalhe, elo, fatos, favoritos, fechar, pintar, secao, vista } from "./casca.js";

let D = null;
const previas = {}, quantos = {};
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const grupo = (i) => D.grupos.find((g) => g[0] === i.grupo);
const bloco = (i) => cat.blocos[i.bloco]?.nome || i.bloco;
/* O bloco de onde a pessoa veio, se ele puder receber esta base. */
const destino = () => (T.op.no ? P.no(T.op.no) : null);
const serve = (i) => { const n = destino(); return !!n && n.tipo === i.bloco; };
const passa = (i, f) => (f === "todos" ? true : f === "aqui" ? serve(i) : f === "favoritos" ? favoritos.has(i.id) : f === "portugues" ? i.idioma.includes("português") : i.grupo === f);
function menu() {
  const n = (k) => D.bases.filter((i) => passa(i, k)).length, um = (k, nome, icone) => ({ k, nome, ic: icone, n: n(k) }), d = destino();
  return [...(d ? [um("aqui", `Servem para ${P.nomeDe(d)}`, "certo")] : []), um("todos", "Todos", "lista"), um("favoritos", "Favoritos", "estrela"), um("portugues", "Em português", "texto"), { secao: "Assunto" }, ...D.grupos.map(([k, nome, i]) => um(k, nome, i))];
}
const tamanho = (i) => (i.total ? `${num(i.total, 0)} ${i.un}` : "Tamanho na prévia");
const cartaoDe = (i) => cartao({ id: i.id, icone: grupo(i)[2], nome: i.nome, meta: `${i.publica}, ${i.idioma}`, resumo: i.frase, pe: `<span class="selo">${esc(bloco(i))}</span><small class="sec">${tamanho(i)}, ${esc(i.licenca.nome)}</small>` });

/* ---------------------------------------------------------------- a página da base */
function previaHtml(i) {
  const p = previas[i.id];
  if (!p) return `<p>Alguns exemplos de verdade, direto da origem.</p>${botao("data-previa", "dentro", "Ver exemplos")}<small class="sec">Busca em ${esc(i.vem_de)}.</small>`;
  if (p.espera) return `<p class="sec">Buscando em ${esc(i.vem_de)}…</p>`;
  if (p.erro) return `<div class="problema">${esc(p.erro)}</div>${botao("data-previa", "refazer", "Tentar de novo")}`;
  if (p.tipo === "tabela") return tabelaHtml(p.nomes, p.tipos, p.linhas);
  if (p.tipo === "midia") return `<div class="amostras">${p.exemplos.slice(0, 8).map((e) => `<figure>${exemploMidia(e)}<figcaption>${esc(e.rotulo)}</figcaption></figure>`).join("")}</div>`;
  return `<div class="cat-linhas">${p.linhas.map((l) => `<p>${esc(l)}</p>`).join("")}</div>`;
}
const limite = (i) => Math.min(i.maximo, i.total || i.maximo);
function detalheDe(i) {
  const mais = limite(i), q = quantos[i.id] ?? Math.min(i.amostra, mais), faixa = i.amostra > 0 && mais > 500, l = i.licenca, n = destino(), cabe = serve(i);
  return `${cabeca(grupo(i)[2], i.nome, i.publica)}<p>${esc(i.frase)}</p>${i.cuidado ? `<div class="nota-aviso">${esc(i.cuidado)}</div>` : ""}
    ${fatos([["O que dá para treinar", esc(i.treina)], ["Vira o bloco", esc(bloco(i))], ["Tamanho", tamanho(i)], ["Idioma", esc(i.idioma)], ["Licença", `<b>${esc(l.nome)}</b>. ${esc(l.simples)} ${l.comercial ? "" : '<span class="selo aviso">Sem uso comercial</span>'}`]])}
    ${secao("previa", "Prévia", previaHtml(i), true)}
    ${i.colunas.length ? secao("colunas", `Colunas (${i.colunas.length})`, `<dl class="cat-colunas-dic">${i.colunas.map((c) => `<dt><b>${esc(c.nome)}</b>${c.origem !== c.nome ? `<small>${esc(c.origem)}</small>` : ""}</dt><dd>${esc(c.diz)}${c.nome === i.alvo ? ' <span class="selo bom">resposta</span>' : ""}</dd>`).join("")}</dl>`) : ""}
    ${secao("citar", "Como citar", `<p class="cat-citar">${esc(i.citar)}</p><div class="linha">${botao("data-copia", "copiar", "Copiar", "mini-b")}${elo(i.pagina, "Página oficial")}${elo(l.texto, "Texto da licença")}</div><small class="sec">A citação e a licença acompanham os dados no projeto e no arquivo salvo. Conferido em ${D.conferido.split("-").reverse().join("/")}.</small>`)}
    <div class="cat-acoes">${faixa ? `<div class="campo"><label for="cat-n"><span>Quantos trazer</span><output>${num(q, 0)}</output></label><input type="range" id="cat-n" min="100" max="${mais}" step="100" value="${q}"></div>` : ""}
      <div class="linha">${botao("data-usar", "certo", cabe ? `Usar em ${esc(P.nomeDe(n))}` : "Usar no projeto", "principal")}</div><small>Busca em ${esc(i.vem_de)}. ${i.casa === "uci" ? "Esta origem é lenta e pode levar mais de um minuto." : "Costuma levar alguns segundos."}</small></div>`;
}
function ligar(el, i) {
  const r = $("#cat-n", el); if (r) r.oninput = () => { quantos[i.id] = Number(r.value); $("output", r.parentElement).textContent = num(r.value, 0); };
  const p = $("[data-previa]", el); if (p) p.onclick = async () => { previas[i.id] = { espera: true }; detalhe(); try { previas[i.id] = await api(`/abertos/dados/${i.id}/previa`, { method: "POST" }); if (!i.total) i.total = previas[i.id].total; } catch (e) { previas[i.id] = { erro: e.message }; } if (T.qual === "dados") pintar(); };
  $("[data-copia]", el).onclick = () => navigator.clipboard.writeText(`${i.citar} Licença ${i.licenca.nome}. ${i.pagina}`).then(() => recado("Citação copiada."), () => recado("Não consegui copiar. Selecione o texto e use Ctrl+C."));
  const u = $("[data-usar]", el); u.onclick = () => { u.disabled = true; u.lastChild.textContent = "Trazendo os dados…"; tentar(() => usar(i, r ? Number(r.value) : 0)).finally(() => { if (u.isConnected) { u.disabled = false; u.lastChild.textContent = "Usar no projeto"; } }); };
}

/* ---------------------------------------------------------------- virar bloco */
async function usar(i, n) {
  const pid = P.id, volta = T.op.volta, no = serve(i) ? T.op.no : null, r = await api(`/projetos/${pid}/abertos/dados/${i.id}`, { corpo: { quantos: n } });
  if (P.id !== pid) { recado("O projeto mudou enquanto os dados chegavam. Use de novo neste projeto."); return; }
  const b = (no && P.no(no)) || A.acrescentar(r.tipo, volta ? C.lugarLivre() : undefined);
  P.guardar(`dados-abertos-${b.id}`);
  Object.assign(b.params, r.params); b.nome = r.nome;
  guardarPrevia(b, r.previa);
  /* A coluna que se quer prever já vem escolhida no modelo ligado. */
  if (r.alvo) for (const m of P.fios.filter((f) => f.de === b.id).map((f) => P.no(f.para))) if ("alvo" in m.params) m.params.alvo = r.alvo;
  mudou(); C.desenhar(); avisar("selecao");
  if (volta) { volta(b.id); return; }
  if (!$("#catalogo").open) { recado(`${r.nome} já está no projeto.`); return; }
  fechar(); A.ir(b.id);
  recado(`${r.nome}: ${num(r.usou, 0)}${r.total > r.usou ? ` de ${num(r.total, 0)}` : ""} ${r.un}, sob a licença ${i.licenca.nome}.`);
}
vista("dados", {
  nome: "Dados", titulo: "Dados abertos", icone: "tabela", busca: "Buscar por assunto, origem ou coluna", un: ["base", "bases"], lendo: "Abrindo o catálogo…", convite: ["Escolha uma base", "Aqui aparecem exemplos de verdade, o que dá para treinar, a licença e como citar."],
  pronto: () => !!D, itens: () => D?.bases || [], passa, menu, cartao: cartaoDe, detalhe: detalheDe, ligar,
  carregar: async () => { D ||= await api("/abertos/dados"); D.favoritos.forEach((f) => favoritos.add(f)); D.favoritos = []; },
  texto: (i) => [i.nome, i.publica, i.frase, i.treina, i.idioma, i.licenca.nome, bloco(i), grupo(i)[1], ...i.colunas.map((c) => c.nome)].join(" "),
  comeco: () => (destino() && D.bases.some(serve) ? "aqui" : "todos"),
  aviso: () => "Só bases com licença declarada pela origem. Nada é baixado antes do seu clique.",
  vazio: (f) => (f === "favoritos" ? "Marque a estrela de uma base para ela aparecer aqui." : "Nenhuma base nesta lista."),
});
