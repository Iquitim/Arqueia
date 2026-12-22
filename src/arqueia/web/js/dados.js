/* Dados: trazer arquivos, prévia e as colunas que cada bloco tem à disposição. */
import { api, avisar, esc, escolherArquivos, ic, num, plural, recado, tentar, valor } from "./base.js";
import { P } from "./projeto.js";
import { S, mudou } from "./estado.js";

const previas = {}, pedindo = {};
export const ACEITA = { tabela: ".csv,.tsv,.txt,.xlsx,.xlsm", serie: ".csv,.tsv,.txt,.xlsx,.xlsm", decisoes: ".csv,.tsv,.txt,.xlsx,.xlsm", textos: ".txt,.md", midia: ".png,.jpg,.jpeg,.bmp,.webp,.wav,.gif,.zip" };
const AJUDA = { tabela: "CSV ou Excel. A primeira linha traz os títulos.", serie: "CSV ou Excel, com um valor por período.", textos: "Arquivos .txt ou .md. Quanto mais texto, melhor.", decisoes: "CSV ou Excel com duas colunas: o pedido e o bloco que atende.", midia: "O nome da pasta, ou o começo do nome do arquivo, vira o tipo." };
const QUER = { imagem: [".png,.jpg,.jpeg,.bmp,.webp,.zip", "Muitos PNG ou JPG, ou um zip."], som: [".wav,.zip", "Muitos WAV curtos, ou um zip."], video: [".gif,.zip", "Muitos GIF curtos, ou um zip."] };
const aceita = (n) => (n.tipo === "midia" ? QUER[n.params.quer][0] : ACEITA[n.tipo]), ajudaDe = (n) => (n.tipo === "midia" ? `${QUER[n.params.quer][1]} ${AJUDA.midia}` : AJUDA[n.tipo]);
/* O que os arquivos são vale mais que o que estava marcado. */
const acertar = (n, p) => { if (n?.tipo === "midia" && QUER[p?.desc?.tipo]) n.params.quer = p.desc.tipo; };
export const guardarPrevia = (n, p) => { previas[chave(n)] = p; };
const chave = (n) => `${P.id}/${n.params.arquivo}/${n.tipo}`;
export const previaDe = (n) => (n.params.arquivo ? previas[chave(n)] : null);
export function pedirPrevia(n) {
  const k = chave(n);
  if (!n.params.arquivo || previas[k] || pedindo[k]) return;
  pedindo[k] = api(`/projetos/${P.id}/dados/${n.params.arquivo}?tipo=${n.tipo}`).then((r) => { previas[k] = r; acertar(P.no(n.id), r); avisar("previa"); }).catch((e) => { previas[k] = { erro: e.message }; avisar("previa"); }).finally(() => { delete pedindo[k]; });
}
/* As colunas que chegam a um bloco: [{nome, tipo}], ou null se ainda não dá para saber. */
export function colunasPara(n) {
  if (n.tipo === "serie" || n.tipo === "tabela") { const p = previaDe(n); if (!p) pedirPrevia(n); return p?.nomes ? p.nomes.map((c) => ({ nome: c, tipo: p.tipos[c] })) : null; }
  const cap = n.pai || n.id;
  const f = P.familia(P.no(cap)) ? P.fonteDe(cap) : P.ligados(n.id).find((q) => P.bloco(q).sai === "tabela");
  if (!f) return null;
  if (f.tipo === "tabela" || f.tipo === "serie") return colunasPara(f);
  /* Estes blocos só somam colunas às que recebem, então dá para saber antes de executar. */
  const soma = { filtrar: () => [], escolher: () => [], pares: () => [], rota: () => [["ordem", "numero"]], regras: (p) => [[p.nome, "tipo"]], calcular: (p) => [[p.nome, "numero"]], distribuir: (p) => [[String(p.quem).toLowerCase(), "tipo"]] }[f.tipo], base = soma && colunasPara(f);
  if (base) { const mais = soma(f.params); return [...base.filter((c) => !mais.some(([m]) => m === c.nome)), ...mais.map(([nome, tipo]) => ({ nome, tipo }))]; }
  const t = S.saidas[f.id]?.tabela;
  return t ? t.nomes.map((c) => ({ nome: c, tipo: t.tipos[c] })) : null;
}
export async function trazer(n, arquivos) {
  if (!arquivos.length) return;
  const f = new FormData();
  arquivos.forEach((a) => f.append("arquivos", a, a.webkitRelativePath || a.name));
  recado(arquivos.length > 1 ? `Lendo ${arquivos.length} arquivos…` : `Lendo ${arquivos[0].name}…`);
  const r = await tentar(() => api(`/projetos/${P.id}/dados?tipo=${n.tipo}`, { corpo: f }));
  if (!r || !P.no(n.id)) return;
  P.guardar();
  n = P.no(n.id);
  n.params.arquivo = r.arquivo;
  if (n.tipo === "serie") Object.assign(n.params, { valor: null, data: null });
  if (!n.nome) n.nome = arquivos[0].name.replace(/\.[^.]+$/, "").slice(0, 40);
  previas[chave(n)] = r.previa; acertar(n, r.previa);
  mudou(); avisar("selecao");
  const p = r.previa;
  recado(n.tipo === "decisoes" ? `${plural(p.resumo.linhas, "exemplo de decisão pronto", "exemplos de decisão prontos")} para uso.` : p.tipo === "tabela" ? `${plural(p.resumo.linhas, "linha", "linhas")} e ${plural(p.nomes.length, "coluna", "colunas")} prontas para uso.` : p.tipo === "midia" ? `${p.desc.exemplos} exemplos, de ${plural(p.desc.rotulos.length, "tipo", "tipos")}.` : `${num(p.palavras, 0)} palavras prontas para uso.`);
}
export const escolher = async (n) => trazer(n, await escolherArquivos(aceita(n), ["midia", "textos"].includes(n.tipo)));
/* Dados que acompanham o programa, para experimentar antes de ter os seus. */
export async function usarExemplo(id) {
  const n = P.no(id), qual = n.tipo === "textos" ? "texto" : n.params.quer, r = await tentar(() => api(`/projetos/${P.id}/dados/exemplo?qual=${qual}`, { method: "POST" }));
  if (!r || !P.no(id)) return;
  P.guardar();
  Object.assign(P.no(id).params, { arquivo: r.arquivo }); P.no(id).nome = r.nome;
  previas[chave(P.no(id))] = r.previa;
  mudou(); avisar("selecao");
  recado(`Exemplo “${r.nome}” pronto para uso.`);
}
/* Um arquivo solto no canvas vira o bloco certo. */
export function tipoDoArquivo(nome) { const e = `.${nome.split(".").pop().toLowerCase()}`; return [".csv", ".tsv", ".xlsx", ".xlsm"].includes(e) ? "tabela" : [".txt", ".md"].includes(e) ? "textos" : ACEITA.midia.split(",").includes(e) ? "midia" : e === ".arqueia" ? "projeto" : null; }

/* ---------------------------------------------------------------- mostrar */
export const tabelaHtml = (nomes, tipos, linhas, classe = "") => `<div class="rolavel"><table class="compacta dados ${classe}"><thead><tr>${nomes.map((c) => `<th class="${tipos[c] === "numero" ? "num" : ""}">${esc(c)}</th>`).join("")}</tr></thead><tbody>${linhas.map((l) => `<tr>${l.map((v, i) => `<td class="${tipos[nomes[i]] === "numero" ? "num" : ""}">${v === null ? '<span class="sec">vazio</span>' : esc(valor(v))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const barrinhas = (bs) => { const m = Math.max(1, ...bs); return `<svg class="mini-barras" viewBox="0 0 ${bs.length * 6} 24" preserveAspectRatio="none" aria-hidden="true">${bs.map((b, i) => `<rect x="${i * 6 + 0.5}" width="5" y="${24 - (22 * b) / m}" height="${(22 * b) / m}"/>`).join("")}</svg>`; };
function coluna(c, n) {
  const vazio = c.vazios ? `<small class="aviso-texto">${plural(c.vazios, "vazio", "vazios")}</small>` : "";
  if (c.tipo === "numero") return `<div class="col-resumo"><b>${esc(c.nome)}</b>${barrinhas(c.barras)}<small>de ${num(c.min)} a ${num(c.max)}, média ${num(c.media)}</small>${vazio}</div>`;
  return `<div class="col-resumo"><b>${esc(c.nome)}</b><small>${c.tipo === "data" ? "datas" : plural(c.diferentes, "valor", "valores")}</small><div class="col-valores">${c.valores.slice(0, c.tipo === "data" ? 0 : 4).map(([v, q]) => `<span>${esc(v)}<em>${num((100 * q) / n, 0)}%</em></span>`).join("")}</div>${vazio}</div>`;
}
export const quadros = (e, classe = "") => `<div class="quadros ${classe}" data-quadros='${JSON.stringify(e.quadros)}'><div class="pixels" style="grid-template-columns:repeat(${e.lado},1fr)">${e.quadros[0].map((c) => `<i style="background:${c}"></i>`).join("")}</div></div>`;
export const ondaHtml = (e) => `<button class="onda" data-wav="${e.wav}" aria-label="Ouvir"><svg viewBox="0 0 120 40" preserveAspectRatio="none">${e.forma.map((v, i) => `<rect x="${i}" y="${20 - 19 * v}" width=".8" height="${Math.max(0.6, 38 * v)}"/>`).join("")}</svg>${ic("tocar")}</button>`;
export const exemploMidia = (e, classe) => (e.tipo === "som" ? ondaHtml(e) : quadros(e, classe));
let tocando;
addEventListener("click", (e) => { const b = e.target.closest?.("[data-wav]"); if (!b) return; tocando?.pause(); tocando = new Audio(b.dataset.wav); tocando.play().catch(() => recado("Não consegui tocar o som neste computador.")); });
/* Vídeos: um relógio só troca os quadros de todos os que estão na tela. */
setInterval(() => { if (document.hidden) return; document.querySelectorAll("[data-quadros]").forEach((q) => { q.qs ||= JSON.parse(q.dataset.quadros); if (q.qs.length < 2) return; q.i = ((q.i ?? 0) + 1) % (q.qs.length + 2); const k = q.qs[Math.min(q.i, q.qs.length - 1)]; [...q.firstElementChild.children].forEach((c, i) => { c.style.background = k[i]; }); }); }, 170);

export function secaoDados(n) {
  const p = previaDe(n), solta = `<button class="solta-aqui" data-trazer>${ic("subir")}<b>${n.params.arquivo ? "Trocar arquivo" : "Escolher arquivo"}</b><small>${ajudaDe(n)}</small></button>`;
  if (!n.params.arquivo) return n.tipo === "decisoes" ? `${solta}<p class="sec">Ou deixe a Arqueia criar: escolha o agente e clique em <b>Criar um SLM que decide</b>.</p>` : ["textos", "midia"].includes(n.tipo) ? `${solta}<button class="botao" data-exemplo-pronto="${n.id}">${ic("novo")}Usar um exemplo pronto</button>` : solta;
  if (!p) { pedirPrevia(n); return `<p class="sec">Abrindo os dados…</p>`; }
  if (p.erro) return `<div class="problema">${esc(p.erro)}</div>${solta}`;
  if (n.tipo === "decisoes") return `<div class="linha entre"><b>${plural(p.resumo.linhas, "exemplo", "exemplos")}</b><span class="linha junta"><button class="botao mini-b principal" data-ver-dados>${ic("planilha")}Abrir dados</button><button class="botao mini-b" data-trazer>Trocar</button></span></div><p class="sec">Cada linha tem um pedido e o bloco que o atende. Corrija, acrescente do seu jeito de falar e treine de novo.</p><div class="cols-resumo">${p.resumo.colunas.filter((c) => c.nome === "usar").map((c) => coluna(c, p.resumo.linhas)).join("")}</div>`;
  const topo = p.tipo === "tabela" ? `<b>${plural(p.resumo.linhas, "linha", "linhas")}, ${plural(p.nomes.length, "coluna", "colunas")}</b>` : p.tipo === "midia" ? `<b>${p.desc.exemplos} exemplos</b>` : `<b>${num(p.palavras, 0)} palavras em ${num(p.linhas, 0)} linhas</b>`;
  const corpo = p.tipo === "tabela" ? `${p.resumo.avisos.map((a) => `<p class="aviso-texto">${esc(a)}</p>`).join("")}<div class="cols-resumo">${p.resumo.colunas.slice(0, 6).map((c) => coluna(c, p.resumo.linhas)).join("")}</div>` : p.tipo === "midia" ? `${p.desc.ruins ? `<p class="aviso-texto">${p.desc.ruins} arquivos não puderam ser lidos.</p>` : ""}<div class="amostras">${p.exemplos.slice(0, 6).map((e) => `<figure>${exemploMidia(e)}<figcaption>${esc(e.rotulo)}</figcaption></figure>`).join("")}</div><p class="sec">Cada exemplo virou ${p.desc.tamanho} tokens, escolhidos entre ${p.pedacos}. O tamanho é pequeno de propósito: é o que um computador comum aprende em minutos.</p>` : `<div class="escrito trecho">${esc(p.comeco.slice(0, 260))}…</div>`;
  return `<div class="linha entre">${topo}<span class="linha junta"><button class="botao mini-b principal" data-ver-dados>${ic("planilha")}Abrir dados</button><button class="botao mini-b" data-trazer>Trocar</button></span></div>${corpo}`;
}
