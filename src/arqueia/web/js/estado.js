/* Liga a tela ao motor: salva sozinho, recalcula os modelos rápidos, acompanha treinos e executa o fluxo. */
import { api, avisar, duracao, dialogo, esc, $, lembrar, plural, recado, tentar } from "./base.js";
import { P, carregar } from "./projeto.js";
import { sincronizar } from "./equipe/forma.js";

export const S = { sit: {}, saidas: {}, velho: false, executando: null, treinos: {}, salvando: false, custo: {} };
const base = () => `/projetos/${P.id}`;
export const doModelo = (cap) => `${base()}/modelos/${cap}`;
const RAPIDAS = ["tabela", "serie"];
export const rapido = (cap) => RAPIDAS.includes(P.familia(P.no(cap)));

/* ---------------------------------------------------------------- salvar sozinho */
let espera = null, emVoo = null, sujo = false, volta = 0;
function gravar() {
  clearTimeout(espera); espera = null;
  if (emVoo) return emVoo.then(() => (sujo ? gravar() : null));
  if (!sujo || !P.id) return Promise.resolve();
  sujo = false;
  const pid = P.id;
  emVoo = api(`/projetos/${pid}/grafo`, { method: "PUT", corpo: { nos: P.nos, fios: P.fios } }).then((sit) => { if (pid === P.id) { S.sit = sit; S.salvando = sujo; avisar("situacao"); } }).catch((e) => { sujo = true; S.salvando = "erro"; avisar("situacao"); throw e; }).finally(() => { emVoo = null; });
  return emVoo;
}
/* Garante que o motor já conhece o que está na tela. */
export const garantir = () => (sujo || emVoo ? gravar() : Promise.resolve());
/* ``so``: só lugar ou nome mudou, e nada precisa ser recalculado. */
export function mudou(so = false) {
  sincronizar();
  sujo = true; S.salvando = true;
  if (!so) { S.velho = Object.keys(S.saidas).length > 0; S.custo = {}; }
  clearTimeout(espera);
  const v = ++volta;
  espera = setTimeout(() => tentar(async () => { await gravar(); if (!so && v === volta) await acompanhar(); }), so ? 500 : 220);
  avisar("grafo");
}
const lentos = {};
/* Modelos rápidos aprendem de novo a cada mudança, como rascunho. Os que demoram esperam um clique. */
async function acompanhar() {
  for (const c of P.capsulas()) {
    const s = S.sit[c.id];
    if (!s || !rapido(c.id) || s.problemas.length || s.salva || s.rascunho || lentos[c.id]) continue;
    try { const r = await api(`${doModelo(c.id)}/calcular`, { method: "POST" }); if (r.ms > 1500) lentos[c.id] = true; delete s.erro; if (S.sit[c.id]?.assinatura === r.assinatura) S.sit[c.id].rascunho = r; } catch (e) { if (S.sit[c.id]) S.sit[c.id].erro = e.message; }
    avisar("situacao");
  }
}
export async function atualizar() { const pid = P.id, s = await api(`${base()}/modelos`); if (pid === P.id) { S.sit = s; avisar("situacao"); } }

/* ---------------------------------------------------------------- projeto */
let abrindo = 0;
export async function abrirProjeto(id, executar = true) {
  /* Mudanças não salvas em uma janela de dados pertencem ao projeto que vai sair. */
  if (P.id && S.perguntar && !(await S.perguntar())) throw new DOMException("A pessoa desistiu", "AbortError");
  await garantir().catch(() => {});
  const vez = ++abrindo, p = await api(`/projetos/${id}`);
  if (vez !== abrindo) return; /* outro projeto foi pedido enquanto este vinha */
  if (P.id && P.id !== id) avisar("saindo");
  carregar(p);
  Object.assign(S, { sit: {}, saidas: {}, velho: false, treinos: {}, custo: {}, salvando: false, executando: null });
  sujo = false; for (const k of Object.keys(lentos)) delete lentos[k];
  lembrar("projeto", id);
  avisar("projeto");
  await atualizar();
  if (P.id !== id) return;
  for (const c of P.capsulas()) if (S.sit[c.id]?.treino && !["concluído", "falhou", "cancelado"].includes(S.sit[c.id].treino.estado)) seguir(c.id);
  await acompanhar();
  if (P.id === id && executar && P.nos.length && P.capsulas().every((c) => S.sit[c.id].uso || P.conversa(c))) await correr(true);
}

/* ---------------------------------------------------------------- estado de cada modelo em uma palavra */
const vivo = (t) => t && ["na fila", "preparando", "executando", "pausando", "guardando"].includes(t.estado);
export const treinando = (cap) => vivo(S.treinos[cap] || S.sit[cap]?.treino);
export function selo(cap) {
  const s = S.sit[cap], t = S.treinos[cap] || s?.treino;
  if (!s) return ["", "…"];
  if (P.familia(P.no(cap)) === "equipe") { const l = s.equipe?.avisos || []; return l.some((a) => a.grave) ? ["erro", "! Ajustar"] : l.length ? ["aviso", l.length === 1 ? "1 aviso" : `${l.length} avisos`] : ["bom", "✓ Pronta"]; }
  if (P.familia(P.no(cap)) === "agente") { const q = s.nucleo; return s.problemas.length ? ["erro", "! Ajustar"] : !q ? ["", "Só regras"] : !q.pronto ? ["aviso", "Falta treinar"] : q.faltam.length ? ["aviso", "Falta ensinar"] : ["bom", "✓ Pronto"]; }
  if (vivo(t)) return ["", { "na fila": "Na fila", preparando: "Preparando", pausando: "Pausando" }[t.estado] || "Aprendendo"];
  if (s.problemas.length || s.erro) return ["erro", "! Ajustar"];
  if (t && ["pausado", "interrompido"].includes(t.estado)) return ["aviso", "Pausado"];
  const l = (s.salva && s.salva === s.uso ? s.em_uso : s.rascunho)?.leitura;
  if (l && l.nivel === 0) return ["erro", "Fraco"];
  if (s.salva) return ["bom", s.salva === s.uso ? "✓ Pronto" : `✓ v${s.salva}`];
  if (s.rascunho) return ["aviso", "Não salvo"];
  return ["aviso", s.versoes ? "Mudou" : "Sem treino"];
}
/* O que mostrar do modelo: o desenho atual ou, se ele ainda não aprendeu, a versão em uso. */
export function atual(cap) {
  const s = S.sit[cap];
  if (!s) return null;
  if (s.salva) return { qual: String(s.salva), n: s.salva, ...(s.salva === s.uso ? s.em_uso : s.da_salva) };
  if (s.rascunho) return { qual: "rascunho", ...s.rascunho };
  return s.em_uso ? { qual: String(s.uso), ...s.em_uso, antiga: true } : null;
}

/* ---------------------------------------------------------------- treinar e salvar */
export async function custoDe(cap) {
  const a = S.sit[cap]?.assinatura;
  if (!a) return null;
  if (S.custo[cap]?.a !== a) S.custo[cap] = { a, ...(await api(`${doModelo(cap)}/custo`)) };
  return S.custo[cap];
}
export async function treinar(cap) {
  await garantir();
  const s = S.sit[cap], c = P.no(cap);
  if (s.problemas.length) { P.sel = s.problemas[0].no; P.selFio = null; avisar("selecao"); recado(s.problemas[0].texto); return false; }
  if (rapido(cap)) {
    const usava = s.uso, { n } = await api(`${doModelo(cap)}/salvar`, { method: "POST" });
    delete lentos[cap];
    await atualizar();
    if (!usava || usava === n) recado(`${P.nomeDe(c)}: versão ${n} salva.`); else recado(`${P.nomeDe(c)}: versão ${n} salva. O fluxo ainda usa a ${usava}.`, { nome: "Usar a nova", faz: () => tentar(() => usar(cap, n)) });
    return true;
  }
  await api(`${doModelo(cap)}/treinar`, { method: "POST" });
  S.treinos[cap] = { estado: "na fila", passo: 0, total: c.params.passos, curva_estudo: [], curva_prova: [], escritos: [] };
  avisar("treino", cap, true);
  return seguir(cap);
}
const seguindo = {};
/* Pergunta o andamento até o treino acabar. Só pede o pedaço novo da curva. */
export function seguir(cap) {
  if (seguindo[cap]) return seguindo[cap];
  const pid = P.id;
  seguindo[cap] = (async () => {
    let falhas = 0;
    for (;;) {
      await new Promise((r) => setTimeout(r, 220));
      if (P.id !== pid || !P.no(cap)) return false;
      let t;
      const tem = S.treinos[cap]?.curva_estudo || [], desde = tem.length ? tem.at(-1)[0] : 0;
      try { t = await api(`/projetos/${pid}/modelos/${cap}/andamento?desde=${desde}`); falhas = 0; } catch (e) { if (++falhas > 5) throw e; continue; }
      if (P.id !== pid) return false;
      if (!t) return false;
      const recomecou = t.passo < desde;
      t.curva_estudo = recomecou ? t.curva_estudo : [...tem, ...t.curva_estudo];
      S.treinos[cap] = t;
      if (vivo(t)) { avisar("treino", cap); continue; }
      await atualizar();
      if (["concluído", "cancelado"].includes(t.estado)) { if (t.estado === "concluído") S.treinos[cap] = { ...t, acabou: true }; else delete S.treinos[cap]; }
      avisar("treino", cap, false, t);
      return t.estado === "concluído";
    }
  })().finally(() => { delete seguindo[cap]; });
  return seguindo[cap];
}
export async function parar(cap, descartar) { await api(`${doModelo(cap)}/parar`, { corpo: { descartar } }); if (descartar && !seguindo[cap]) { delete S.treinos[cap]; await atualizar(); avisar("treino", cap); } }
export async function usar(cap, n) { await api(`${doModelo(cap)}/usar`, { corpo: { n } }); await atualizar(); recado(`O fluxo agora usa a versão ${n} de ${P.nomeDe(P.no(cap))}.`); if (Object.keys(S.saidas).length) await correr(true); avisar("versoes", cap); }

/* ---------------------------------------------------------------- executar o fluxo */
export async function correr(quieto = false) {
  if (S.executando) return;
  await garantir();
  const pid = P.id, vez = S.executando = new Set();
  avisar("executando", quieto);
  try {
    const r = await api(`${base()}/executar`, { method: "POST", bruto: true }), leitor = r.body.getReader(), dec = new TextDecoder();
    const velhas = S.saidas; S.saidas = {};
    let resto = "";
    for (;;) {
      const { done, value } = await leitor.read();
      if (P.id !== pid) return;
      resto += dec.decode(value || new Uint8Array(), { stream: !done });
      const ls = resto.split("\n"); resto = ls.pop();
      for (const l of ls.filter(Boolean)) {
        const e = JSON.parse(l);
        if (e.erro) { recado(e.erro); continue; }
        if (e.comecou) { vez.add(e.no); avisar("executou", e.no); if (!quieto && P.no(e.no) && !P.familia(P.no(e.no))) await new Promise((q) => setTimeout(q, 90)); continue; }
        if (P.id !== pid) return;
        vez.delete(e.no); S.saidas[e.no] = e; avisar("executou", e.no);
      }
      if (done) break;
    }
    if (quieto) for (const [k, e] of Object.entries(S.saidas)) if (e.falta && !velhas[k]) delete S.saidas[k];
    S.velho = false;
  } finally { if (S.executando === vez) { S.executando = null; avisar("executado", quieto); } }
}
export async function executar() {
  if (S.executando) return;
  if (!P.nos.length) { recado("O canvas está vazio. Acrescente um bloco para começar."); return; }
  await garantir();
  const falta = P.capsulas().filter((c) => P.familia(c) === "texto" && !S.sit[c.id].uso && !S.sit[c.id].problemas.length);
  if (falta.length) {
    const custos = await Promise.all(falta.map((c) => custoDe(c.id).catch(() => null))), t = custos.reduce((a, c) => a + (c?.segundos || 0), 0);
    dialogo("Falta treinar", `<p>${falta.map((c) => `<b>${esc(P.nomeDe(c))}</b>`).join(" e ")} ainda não aprendeu. Deve levar cerca de ${duracao(t)} neste computador.</p><div class="linha fim"><button class="botao" data-nao>Executar sem ele</button><button class="botao principal" data-sim>Treinar e executar</button></div>`, (d) => {
      $("[data-sim]", d).onclick = () => { d.close(); tentar(async () => { for (const c of falta) if (!await treinar(c.id)) return; await correr(); }); };
      $("[data-nao]", d).onclick = () => { d.close(); tentar(correr); };
    }, "pequeno");
    return;
  }
  await correr();
  await atualizar();
  const n = Object.values(S.saidas).filter((e) => e.falta).length, pend = P.capsulas().filter((c) => { const s = S.sit[c.id]; return s?.uso && s.salva !== s.uso && !P.conversa(c); });
  if (n) recado(`${plural(n, "bloco não terminou", "blocos não terminaram")}. O motivo está em cada um.`);
  else if (pend.length) recado(`${P.nomeDe(pend[0])} mudou, mas o fluxo usou a versão ${S.sit[pend[0].id].uso}, que você escolheu.`);
}
