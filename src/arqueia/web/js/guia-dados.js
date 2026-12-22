/* O guia dos dados de um SLM: antes do arquivo, o que serve e como deve ser. Depois, a conferência e como ele vai ler. Os números vêm do motor. */
import { $, $$, api, avisar, baixar, dialogo, esc, ic, lembrar, num, recado } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, doModelo, garantir, mudou } from "./estado.js";
import { escolher, exemploMidia, trazer, usarExemplo } from "./dados.js";
import { A } from "./canvas.js";
import { botaoDados } from "./abertos/fonte.js";

const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const slmDe = (f) => P.fios.filter((q) => q.de === f.id).map((q) => P.no(q.para)).find((q) => P.familia(q) === "texto");
const agenteDe = (f) => { const s = slmDe(f); return s && P.fios.filter((q) => q.de === s.id).map((q) => P.no(q.para)).find((q) => P.familia(q) === "agente"); };
/* Textos têm dois formatos. Os outros blocos têm um só. */
const comInstrucao = {};
const entradaDe = (f) => cat.entradas.find((e) => e.k === (f.tipo === "decisoes" ? "decisao" : f.tipo === "midia" ? f.params.quer : comInstrucao[`${P.id}/${f.id}`] ? "instrucao" : "texto"));
export const temGuia = (n) => ["textos", "midia", "decisoes"].includes(n.tipo) && !n.params.arquivo;

/* ---------------------------------------------------------------- antes do arquivo */
const separa = (l) => l.split(";").map((c) => c.trim());
function amostra(e, linhas, titulos) {
  if (e.colar.length < 2) return `<div class="guia-arq">${linhas.map((l) => `<span>${esc(l)}</span>`).join("")}</div>`;
  return `<div class="rolavel"><table class="compacta">${titulos ? `<thead><tr>${e.colar.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>` : ""}<tbody>${linhas.map((l) => `<tr>${separa(l).map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
export function guia(f) {
  const e = entradaDe(f), ag = agenteDe(f), dec = f.tipo === "decisoes";
  const pronto = dec ? (ag ? botao(`data-exemplos-do-agente="${ag.id}"`, "novo", "Criar os exemplos", "principal") : "") : botao(`data-exemplo-pronto="${f.id}" data-qual="${e.k}"`, "novo", "Usar um exemplo pronto");
  return `<div class="guia" data-guia="${f.id}">${f.tipo === "textos" ? `<div class="segmento" role="group" aria-label="Formato"><button data-formato="" aria-pressed="${e.k === "texto"}">Só textos</button><button data-formato="1" aria-pressed="${e.k === "instrucao"}">Com instrução</button></div>` : ""}
    <p>${esc(e.serve)}</p>${dec ? `<p class="sec">${ag ? `A Arqueia pode escrever pedidos para cada bloco ligado a <b>${esc(P.nomeDe(ag))}</b>. Depois, você corrige e acrescenta os seus.` : "Ligue este SLM a um agente, e a Arqueia cria os exemplos com o que ele pode usar."}</p>` : ""}
    <div class="guia-entradas">${pronto}${botao(`data-trazer-de="${f.id}"`, "subir", "Trazer um arquivo", dec && ag ? "" : "principal")}${e.colar.length ? botao(`data-colar="${f.id}"`, "pincel", "Escrever ou colar") : ""}${dec && ag ? "" : botaoDados(f)}${botao(`data-baixar-modelo="${e.k}"`, "baixar", "Baixar um modelo")}</div>
    <dl><div><dt>Por dentro</dt><dd>${esc(e.dentro)}</dd></div><div><dt>Mínimo</dt><dd>${esc(e.minimo)}</dd></div><div><dt>Recomendado</dt><dd>${esc(e.recomendado)}</dd></div><div><dt>Aceita</dt><dd>${e.aceita.map((x) => x.slice(1).toUpperCase()).join(", ")}</dd></div></dl>
    <div class="guia-ex bom"><b>${ic("certo")}Assim funciona</b>${amostra(e, e.bom, true)}<small>${esc(e.porque_bom)}</small></div><div class="guia-ex ruim"><b>${ic("fechar")}Assim atrapalha</b>${amostra(e, e.ruim, true)}<small>${esc(e.porque_ruim)}</small></div></div>`;
}
export function ligarGuia(c) {
  $$("[data-guia]", c).forEach((g) => {
    const f = P.no(g.dataset.guia);
    $$("[data-formato]", g).forEach((b) => { b.onclick = () => { comInstrucao[`${P.id}/${f.id}`] = !!b.dataset.formato; A.pintarDetalhes(); }; });
    g.ondragover = (e) => { if (!e.dataTransfer?.types.includes("Files")) return; e.preventDefault(); g.classList.add("alvo"); };
    g.ondragleave = (e) => { if (!g.contains(e.relatedTarget)) g.classList.remove("alvo"); };
    g.ondrop = (e) => { e.preventDefault(); g.classList.remove("alvo"); trazer(f, [...e.dataTransfer.files]); };
  });
  $$("[data-exemplo-pronto]", c).forEach((b) => { b.onclick = () => { b.disabled = true; usarExemplo(b.dataset.exemploPronto, b.dataset.qual).finally(() => { b.disabled = false; }); }; });
  $$("[data-trazer-de]", c).forEach((b) => { b.onclick = () => escolher(P.no(b.dataset.trazerDe)); });
  $$("[data-baixar-modelo]", c).forEach((b) => { b.onclick = () => { baixar(`/modelos-de-dados/${b.dataset.baixarModelo}`); recado("O modelo foi para os seus downloads. Preencha e traga de volta."); }; });
  $$("[data-colar]", c).forEach((b) => { b.onclick = () => colar(P.no(b.dataset.colar)); });
}

/* ---------------------------------------------------------------- escrever ou colar */
const aspas = (t) => `"${String(t).replaceAll('"', '""')}"`;
function colar(f) {
  const e = entradaDe(f), cs = e.colar, unica = cs.length === 1, guardado = (rascunhos[`${P.id}/${f.id}/${e.k}`] ||= { texto: "", linhas: Array.from({ length: 6 }, () => cs.map(() => "")) });
  const miolo = unica ? `<textarea id="colar-t" rows="14" placeholder="${esc(e.bom.join("\n"))}" aria-label="Textos, um por linha" spellcheck="false"></textarea>` : `<div class="rolavel colar-tabela"><table class="compacta"><thead><tr>${cs.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody></tbody></table></div><button class="botao mini-b" data-mais-linhas>${ic("mais")}Mais linhas</button>`;
  dialogo(`${e.nome}: escrever ou colar`, `<p class="sec">${unica ? "Um exemplo por linha." : "Escreva nas células, ou copie as colunas de uma planilha e cole na primeira célula."} Mínimo: ${esc(e.minimo)}. Recomendado: ${esc(e.recomendado)}.</p>${miolo}<div class="linha entre"><small class="sec" data-conta role="status"></small><span class="linha junta"><button class="botao" data-nao>Cancelar</button><button class="botao principal" data-sim>Usar estes dados</button></span></div>`, (d) => {
    const cheias = () => (unica ? guardado.texto.split("\n").filter((l) => l.trim()) : guardado.linhas.filter((l) => l.some((v) => v.trim())));
    const contar = () => { const n = cheias().length; $("[data-conta]", d).textContent = n === 1 ? "1 linha" : `${num(n, 0)} linhas`; $("[data-sim]", d).disabled = !n; };
    if (unica) { const t = $("#colar-t", d); t.value = guardado.texto; t.oninput = () => { guardado.texto = t.value; contar(); }; t.focus(); }
    else {
      const corpo = $("tbody", d);
      const pintar = (foco) => {
        corpo.innerHTML = guardado.linhas.map((l, i) => `<tr>${l.map((v, j) => `<td><input type="text" data-l="${i}" data-c="${j}" value="${esc(v)}" placeholder="${i < e.bom.length ? esc(separa(e.bom[i])[j] || "") : ""}" aria-label="${esc(cs[j])}, linha ${i + 1}" spellcheck="false"></td>`).join("")}</tr>`).join("");
        if (foco) $(`[data-l="${foco[0]}"][data-c="${foco[1]}"]`, corpo)?.focus();
      };
      corpo.oninput = (ev) => { const i = ev.target; guardado.linhas[i.dataset.l][i.dataset.c] = i.value; contar(); };
      corpo.onpaste = (ev) => {
        const t = ev.clipboardData.getData("text/plain"), l0 = Number(ev.target.dataset.l), c0 = Number(ev.target.dataset.c);
        if (!/[\t\n]/.test(t.trim())) return;
        ev.preventDefault();
        const ls = t.replace(/\r/g, "").split("\n").filter((l) => l.trim()).map((l) => l.split("\t"));
        /* A linha de títulos da planilha não é um exemplo. */
        if (l0 === 0 && ls[0].map((v) => v.trim().toLowerCase()).join() === cs.slice(c0, c0 + ls[0].length).join()) ls.shift();
        ls.forEach((l, i) => { guardado.linhas[l0 + i] ||= cs.map(() => ""); l.slice(0, cs.length - c0).forEach((v, j) => { guardado.linhas[l0 + i][c0 + j] = v.trim(); }); });
        pintar([l0, c0]); contar();
      };
      corpo.onkeydown = (ev) => { if (ev.key !== "Enter" || !ev.target.dataset.l) return; ev.preventDefault(); const i = Number(ev.target.dataset.l) + 1; if (i === guardado.linhas.length) guardado.linhas.push(cs.map(() => "")); pintar([i, 0]); };
      $("[data-mais-linhas]", d).onclick = () => { const i = guardado.linhas.length; for (let k = 0; k < 5; k++) guardado.linhas.push(cs.map(() => "")); pintar([i, 0]); };
      pintar([0, 0]);
    }
    contar();
    $("[data-nao]", d).onclick = () => d.close();
    $("[data-sim]", d).onclick = async (ev) => {
      const b = ev.currentTarget, ls = cheias();
      b.disabled = true;
      const arq = unica ? new File([ls.join("\n")], "Escritos aqui.txt", { type: "text/plain" }) : new File([[cs, ...ls].map((l) => l.map(aspas).join(";")).join("\n")], "Escritos aqui.csv", { type: "text/csv" });
      if (await trazer(f, [arq])) { delete rascunhos[`${P.id}/${f.id}/${e.k}`]; d.close(); } else b.disabled = false;
    };
  }, unica ? "" : "medio");
}
const rascunhos = {};

/* ---------------------------------------------------------------- depois do arquivo: conferência */
const feitas = {}, pedindo = {};
const chave = (cap) => { const f = P.fonteDe(cap), t = P.filhos(cap).find((q) => q.tipo === "tokenizador"); return `${P.id}/${cap}/${f?.params.arquivo}/${JSON.stringify(t?.params)}`; };
function pedir(cap) {
  const k = chave(cap);
  if (feitas[k] || pedindo[k]) return;
  pedindo[k] = garantir().then(() => api(`${doModelo(cap)}/conferencia`)).then((r) => { feitas[k] = r; }).catch((e) => { feitas[k] = { erro: e.message }; }).finally(() => { delete pedindo[k]; avisar("previa"); });
}
const NIVEL = { bom: ["certo", "Bom"], atrapalha: ["aviso", "Atrapalha"], impede: ["fechar", "Impede o treino"] };
export function conferencia(cap) {
  const r = feitas[chave(cap)];
  if (!r) { pedir(cap); return '<p class="sec">Conferindo os dados…</p>'; }
  if (r.erro) return S.sit[cap]?.problemas.length ? "" : `<div class="problema">${esc(r.erro)}</div>`;
  const ruins = r.itens.filter((i) => i.nivel !== "bom").length, aberta = lembrar("conferencia") ?? ruins > 0;
  const tokens = (a) => `<div class="tokens">${a.tokens.map(([t, sabe]) => `<span class="${sabe ? "" : "fora"}" ${sabe ? "" : 'data-dica="Fora do vocabulário: ele lê como desconhecida"'}>${t === " " ? "␣" : esc(t)}</span>`).join("")}${a.total > a.tokens.length ? `<small class="sec">e mais ${num(a.total - a.tokens.length, 0)}</small>` : ""}</div>`;
  return `<details class="conferencia" ${aberta ? "open" : ""}><summary>Conferência dos dados <span class="selo ${ruins ? "aviso" : "bom"}">${ruins ? `${ruins} ${ruins === 1 ? "ponto a ver" : "pontos a ver"}` : "✓ Tudo certo"}</span></summary><ul>${r.itens.map((i, k) => `<li class="${i.nivel}"><span aria-label="${NIVEL[i.nivel][1]}">${ic(NIVEL[i.nivel][0])}</span><div>${esc(i.texto)}${i.ir ? `<button class="botao mini-b" data-conf="${k}">${esc(i.ir.nome)}</button>` : ""}</div></li>`).join("")}</ul></details>
    <details class="como-le" ${lembrar("comoLe") ? "open" : ""}><summary>Como ele vai ler</summary><p class="sec">Três exemplos seus, já em tokens.</p>${r.amostras.map((a) => `<div class="amostra-tok">${a.mostra ? `<figure>${exemploMidia(a.mostra, "pequeno")}<figcaption>${esc(a.rotulo)}</figcaption></figure>` : `<p>${esc(a.texto)}</p>`}${tokens(a)}</div>`).join("")}</details>`;
}
export function ligarConferencia(c, cap) {
  const f = P.fonteDe(cap), r = f && feitas[chave(cap)], q = $(".conferencia", c), l = $(".como-le", c);
  if (q) q.ontoggle = () => lembrar("conferencia", q.open);
  if (l) l.ontoggle = () => lembrar("comoLe", l.open);
  $$("[data-conf]", c).forEach((b) => { b.onclick = () => {
    const { ir } = r.itens[b.dataset.conf];
    if (!ir.ajuste) { A.abrirDados(f.id, ir); return; }
    const t = P.filhos(cap).find((n) => n.tipo === "tokenizador");
    P.guardar(); Object.assign(t.params, ir.ajuste); mudou(); avisar("selecao");
    recado("Mudei a peça Tokens deste SLM. Ctrl+Z volta.");
  }; });
}
export { slmDe };
