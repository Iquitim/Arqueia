/* A vista Código: o desenho de um lado e o projeto do outro, em um framework ou em dois lado a lado. */
import { $, $$, api, avisar, dialogo, esc, ic, lembrar, ouvir, tentar } from "../base.js";
import { P } from "../projeto.js";
import { garantir } from "../estado.js";
import { A, C } from "../canvas.js";
import * as paineis from "../paineis.js";
import * as servico from "../usar-fora/servico.js";
import { copiar } from "../usar-fora/trechos.js";
import { blocoDaLinha, blocosDe, colorir, linhasDe, mapeados } from "./linhas.js";
import { mudaHtml, resumo } from "./comparar.js";
import * as rodar from "./rodar.js";

const MUDA = "*muda";
let el, lista = [], V = null, espera;
export const aberta = () => !!V;
const tradutor = (id) => lista.find((t) => t.id === id);
const caminho = (fw) => `/projetos/${P.id}/codigo/${V.cap}/${fw}`;

export function montar(onde) {
  el = onde;
  ouvir("projeto", fechar); ouvir("saindo", fechar);
  ouvir("grafo", () => { if (!V) return; if (!P.no(V.cap)) { fechar(); return; } clearTimeout(espera); espera = setTimeout(() => tentar(reler), 160); });
  for (const n of ["executado", "trazido"]) ouvir(n, () => { if (V) tentar(reler); });
  ouvir("baixas", async (mudou) => { if (!V) return; if (mudou) { lista = await api("/frameworks"); rodar.pintar(); } else rodar.andar(); });
}
export async function lerLista() { lista = await api("/frameworks"); return lista; }

/* ---------------------------------------------------------------- abrir e fechar */
export async function abrir(cap) {
  await garantir(); await lerLista();
  const antes = lembrar("codigo") || {}, a = tradutor(antes.a) ? antes.a : lista[0].id;
  V = { cap, lados: [a], arquivo: "equipe.py", junto: true, dados: {}, vez: 0, volta: document.activeElement };
  document.addEventListener("keydown", esc_);
  el.classList.remove("oculto");
  largura(); C.enquadrar([cap]);
  await reler();
  if (V) { rodar.comecar(estado()); destacar(true); }
}
export function fechar() {
  if (!V) return;
  const volta = V.volta; V = null; clearTimeout(espera);
  rodar.terminar(); document.removeEventListener("keydown", esc_);
  el.classList.add("oculto"); el.innerHTML = "";
  paineis.comCodigo(null); avisar("selecao");
  if (volta?.isConnected) volta.focus({ preventScroll: true });
}
const esc_ = (e) => { if (e.key === "Escape" && !e.defaultPrevented && !$("dialog[open]") && el.contains(document.activeElement)) { e.preventDefault(); e.stopPropagation(); fechar(); } };
/* Em dois frameworks, o código precisa de mais espaço que o desenho. */
function largura() { paineis.comCodigo({ largura: V.lados.length > 1 ? 2.3 : 1.35, fechar }); }
const estado = () => ({ cap: V.cap, lados: V.lados, dados: V.dados, tradutor, caminho, el: $(".cd-rodar", el), pintarLinhas: destacar, relista: async () => { await lerLista(); } });

/* ---------------------------------------------------------------- ler do motor */
async function reler() {
  if (!V) return;
  const eu = V, vez = ++V.vez, antes = V.dados;
  await garantir();
  const novos = await Promise.all(V.lados.map((fw) => api(`${caminho(fw)}?junto=${V.junto}`)));
  if (V !== eu || vez !== V.vez) return;
  V.dados = Object.fromEntries(V.lados.map((fw, i) => [fw, novos[i]]));
  if (V.junto) V.modelos = Object.values(novos[0].modelos || V.modelos || {});
  pintar(antes);
}
function trocar(i, fw) {
  if (V.lados[i] === fw) return;
  if (V.lados.includes(fw)) V.lados.reverse(); else V.lados[i] = fw;
  lembrar("codigo", { a: V.lados[0], b: V.lados[1] || lembrar("codigo")?.b });
  tentar(async () => { await reler(); rodar.comecar(estado()); destacar(true, false); });
}
function comparar(liga) {
  if (liga) { const b = lembrar("codigo")?.b; V.lados = [V.lados[0], tradutor(b) && b !== V.lados[0] ? b : lista.find((t) => t.id !== V.lados[0]).id]; } else V.lados = [V.lados[0]];
  largura(); tentar(async () => { await reler(); rodar.comecar(estado()); C.enquadrar([V.cap]); destacar(true, false); });
}

/* ---------------------------------------------------------------- desenhar */
const escolha = (i) => `<select data-fw="${i}" aria-label="Framework${V.lados.length > 1 ? ` ${i + 1}` : ""}">${lista.map((t) => `<option value="${t.id}" ${t.id === V.lados[i] ? "selected" : ""}>${esc(t.nome)}</option>`).join("")}</select>`;
function abasHtml() {
  const nomes = [...new Set(V.lados.flatMap((fw) => Object.keys(V.dados[fw].arquivos || {})))];
  if (V.arquivo !== MUDA && nomes.length && !nomes.includes(V.arquivo)) V.arquivo = nomes[0];
  return `<div class="abas" role="tablist" aria-label="Arquivos">${[[MUDA, "O que muda"], ...nomes.map((n) => [n, n])].map(([k, n]) => `<button role="tab" data-arquivo="${esc(k)}" aria-selected="${k === V.arquivo}">${esc(n)}</button>`).join("")}</div>`;
}
function ladoHtml(fw, i, antes) {
  const c = V.dados[fw], t = tradutor(fw), topo = `<div class="cd-lado-topo">${escolha(i)}${c.erro ? "" : `<button class="cd-resumo" data-arquivo="${MUDA}" data-dica="O que fica igual, parecido ou de fora">${resumo(c.notas)}</button>`}<span class="vao"></span>${i ? `<button class="icone mini-i" data-tira aria-label="Parar de comparar" data-dica="Parar de comparar">${ic("fechar")}</button>` : ""}</div>`;
  if (c.erro) return `<article class="cd-lado" data-lado="${fw}">${topo}<div class="cd-vazio"><div class="problema"><span>${esc(c.erro)}</span>${!V.junto && V.modelos?.length ? `<button class="botao mini-b" data-serve>${ic("fora")}Ligar o serviço local com os modelos desta equipe</button>` : ""}</div></div></article>`;
  if (V.arquivo === MUDA) return `<article class="cd-lado" data-lado="${fw}">${topo}<div class="cd-rola">${mudaHtml(t, c, V.lados.map(tradutor))}</div></article>`;
  const texto = c.arquivos[V.arquivo];
  if (texto === undefined) return `<article class="cd-lado" data-lado="${fw}">${topo}<div class="cd-vazio"><p class="sec">O ${esc(t.nome)} não precisa deste arquivo.</p></div></article>`;
  const velhas = antes?.[fw]?.arquivos?.[V.arquivo], tinha = velhas !== undefined && velhas !== texto ? new Set(velhas.split("\n")) : null, cruas = texto.split("\n"), mapa = c.mapa[V.arquivo] || [];
  return `<article class="cd-lado" data-lado="${fw}">${topo}<div class="cd-rola cd-linhas" tabindex="0" aria-label="${esc(V.arquivo)} em ${esc(t.nome)}">${colorir(texto.replace(/\n$/, ""), V.arquivo).map((l, n) => `<div data-l="${n}" class="${mapa[n]?.length ? "tem" : ""}${tinha && cruas[n].trim() && !tinha.has(cruas[n]) ? " nova" : ""}"><s>${n + 1}</s><code>${l || " "}</code></div>`).join("")}</div></article>`;
}
function pintar(antes) {
  const rolo = Object.fromEntries($$(".cd-lado", el).map((a) => [a.dataset.lado, $(".cd-rola", a)?.scrollTop || 0])), foco = document.activeElement?.dataset?.fw, dois = V.lados.length > 1;
  if (!$(".cd-lados", el)) el.innerHTML = '<header class="cd-topo"></header><div class="cd-arquivos"></div><div class="cd-lados"></div><section class="cd-rodar" aria-label="Rodar aqui"></section>';
  $(".cd-topo", el).innerHTML = `<b>${ic("codigo")}Código de ${esc(P.nomeDe(P.no(V.cap)))}</b><span class="vao"></span>${V.modelos?.length ? `<label class="cd-onde"><span>Modelos treinados</span><select data-junto><option value="1" ${V.junto ? "selected" : ""}>vão junto no projeto</option><option value="" ${V.junto ? "" : "selected"}>ficam na Arqueia aberta</option></select></label>` : ""}${dois ? "" : `<button class="botao mini-b" data-compara>${ic("comparar")}Comparar</button>`}<button class="botao mini-b" data-leva aria-haspopup="menu">${ic("baixar")}Levar</button><button class="icone" data-fecha aria-label="Fechar o código" data-dica="Fechar (Esc)">${ic("fechar")}</button>`;
  $(".cd-arquivos", el).innerHTML = `${abasHtml()}<button class="botao mini-b leve" data-copia ${V.arquivo === MUDA ? "disabled" : ""}>${ic("copiar")}Copiar</button>`;
  $(".cd-lados", el).innerHTML = V.lados.map((fw, i) => ladoHtml(fw, i, antes)).join("");
  el.classList.toggle("dois", dois);
  for (const a of $$(".cd-lado", el)) { const r = $(".cd-rola", a); if (r) r.scrollTop = rolo[a.dataset.lado] || 0; }
  ligar(); destacar(false);
  if (foco !== undefined) $(`[data-fw="${foco}"]`, el)?.focus();
}
function ligar() {
  const q = (s, f) => $$(s, el).forEach((b) => { b.onclick = () => f(b); });
  q("[data-fecha]", fechar); q("[data-compara]", () => comparar(true)); q("[data-tira]", () => comparar(false)); q("[data-leva]", levar);
  q("[data-arquivo]", (b) => { V.arquivo = b.dataset.arquivo; pintar(); destacar(true, false); });
  q("[data-ir]", (b) => A.ir(b.dataset.ir));
  q("[data-copia]", () => copiar(V.dados[V.lados[0]].arquivos?.[V.arquivo] || "", `${V.arquivo} copiado${V.lados.length > 1 ? `, do ${tradutor(V.lados[0]).nome}` : ""}.`));
  q("[data-serve]", (b) => tentar(async () => { b.disabled = true; try { for (const no of V.modelos) await servico.ligarCom(P.id, no); } finally { await reler(); } }));
  $$("[data-fw]", el).forEach((s) => { s.onchange = () => trocar(Number(s.dataset.fw), s.value); });
  const j = $("[data-junto]", el); if (j) j.onchange = () => { V.junto = !!j.value; tentar(reler); };
  $$(".cd-linhas", el).forEach((r) => { r.onclick = (e) => {
    const l = e.target.closest("[data-l]");
    if (!l || String(getSelection())) return; /* quem está selecionando texto para copiar não quer mudar de bloco */
    const b = blocoDaLinha(V.dados[r.closest("[data-lado]").dataset.lado].mapa[V.arquivo]?.[l.dataset.l]);
    if (b) { V.parado = r; A.ir(b); V.parado = null; }
  }; });
}

/* ---------------------------------------------------------------- bloco ↔ linhas */
/* ``rola``: leva até a primeira linha que é só dele, e não uma que os agentes partilham, como a do LLM. ``muda``: troca de arquivo se este não fala do bloco. */
export function destacar(rola = false, muda = true) {
  if (!V) return;
  const primeiro = V.dados[V.lados[0]];
  if (!primeiro || primeiro.erro) return;
  const bs = blocosDe(mapeados(primeiro)), tem = (n) => V.lados.some((fw) => linhasDe(V.dados[fw].mapa?.[n] || [], bs).length);
  if (rola && muda && bs.length && V.arquivo !== MUDA && !tem(V.arquivo)) { const outro = Object.keys(primeiro.arquivos).find(tem); if (outro) { V.arquivo = outro; pintar(); } }
  const agem = rodar.agindo();
  for (const a of $$(".cd-lado", el)) {
    const mapa = V.dados[a.dataset.lado].mapa?.[V.arquivo], r = $(".cd-linhas", a);
    if (!mapa || !r) continue;
    const ls = new Set(linhasDe(mapa, bs)), vivas = new Set(agem.length ? mapa.flatMap((l, i) => (l.some((b) => agem.includes(b)) ? [i] : [])) : []);
    [...r.children].forEach((d, i) => { d.classList.toggle("sel", ls.has(i)); d.classList.toggle("age", vivas.has(i)); });
    if (rola && ls.size && r !== V.parado) { const so = Math.min(...[...ls].map((i) => mapa[i].length)), d = r.children[[...ls].find((i) => mapa[i].length === so)], fora = d.offsetTop < r.scrollTop || d.offsetTop > r.scrollTop + r.clientHeight - 60; if (fora) r.scrollTop = d.offsetTop - r.clientHeight * 0.25; }
  }
}

/* ---------------------------------------------------------------- levar */
function levar() {
  const b = $("[data-leva]", el), um = (fw) => ({ nome: `Projeto em ${esc(tradutor(fw).nome)} (.zip)`, ic: "baixar", faz: () => baixar(`${caminho(fw)}/zip?junto=${V.junto}`, fw) });
  paineis.menu(b, [...V.lados.map(um), null, { nome: "Agent Spec, o formato aberto (.json)", ic: "codigo", faz: () => tentar(baixarSpec) }]);
}
const guardar = (blob, nome) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = nome; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
async function baixarSpec() {
  await garantir();
  const r = await api(`/projetos/${P.id}/agent-spec/${V.cap}`);
  guardar(new Blob([r.texto], { type: "application/json" }), r.nome);
  dialogo("Equipe em Agent Spec", `<p>O arquivo descreve os agentes, os caminhos e as ferramentas em um formato aberto, que não depende de framework. A Arqueia também o abre, em <b>Importar projeto de agentes</b>.</p>${r.notas.length ? `<div class="cd-muda im-notas">${r.notas.map((n) => `<div class="cd-nota"><span class="selo ${n.nivel === "nao" ? "erro" : "aviso"}">${n.nivel === "nao" ? "fica de fora" : "parecido"}</span><span><b>${esc(n.assunto)}</b><br>${esc(n.texto)}</span></div>`).join("")}</div>` : ""}`, null, "medio");
}
async function baixar(rota, fw) {
  await tentar(async () => {
    await garantir();
    const r = await api(rota, { bruto: true }), nome = /filename\*=UTF-8''([^;]+)/i.exec(r.headers.get("content-disposition") || "");
    guardar(await r.blob(), nome ? decodeURIComponent(nome[1]) : "projeto.zip");
    const t = tradutor(fw), leva = V.dados[fw].vai_junto || [];
    dialogo(`Projeto em ${t.nome}`, `<p>O zip tem o código, as versões travadas, as licenças, um teste e o arquivo <b>.env.example</b>, sem nenhuma chave.</p>${leva.length ? `<div class="nota-aviso"><b>Leva dados seus:</b> ${leva.map((x) => `<code>${esc(x)}</code>`).join(", ")}</div>` : ""}<ol class="uf-passos"><li>Extraia o zip e abra o terminal na pasta.</li><li>Siga o <b>LEIA-ME.md</b>: são os comandos para instalar e o que escrever no .env.</li><li>Rode <code>python testar.py</code>. Ele confere o projeto sem gastar com LLM.</li></ol>`, null, "medio");
  });
}
