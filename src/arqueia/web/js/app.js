/* Junta tudo: topo, painéis, atalhos e as ações que as outras partes pedem. */
import { $, $$, api, avisar, esc, ic, lembrar, ligarDicas, ouvir, recado, semMovimento, tentar } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, abrirProjeto, atual, executar, garantir, mudou, parar, rapido, treinar, treinando, usar } from "./estado.js";
import { A, C } from "./canvas.js";
import * as paineis from "./paineis.js";
import * as exibir from "./exibir.js";
import { organizar } from "./organizar.js";
import * as lista from "./lista.js";
import * as detalhes from "./detalhes.js";
import * as doca from "./doca.js";
import { tipoDoArquivo, trazer } from "./dados.js";
import { galeria, renomear } from "./galeria.js";
import * as arquivo from "./arquivo.js";
import * as tamanho from "./tamanho.js";
import { buscar } from "./busca.js";
import { manual } from "./manual.js";
import * as explorar from "./explorar/explorar.js";
import * as janelas from "./janelas/janela.js";
import * as abas from "./abas.js";
import { comparar } from "./explorar/comparar.js";
import { usarFora } from "./usar-fora/tela.js";
import * as servico from "./usar-fora/servico.js";
import * as codigo from "./codigo/vista.js";
import { importar } from "./codigo/importar.js";
import * as catalogo from "./abertos/casca.js";
import "./abertos/modelos.js";
import "./abertos/dados.js";
import { ajustar } from "./abertos/ajuste.js";

/* ---------------------------------------------------------------- o que muda na tela */
function salvo() { const [t, dica, alerta] = arquivo.situacao(), el = $("#salvo"); el.textContent = t; el.dataset.dica = dica; el.classList.toggle("aviso-texto", !!alerta); $("[data-acao=salvar]").classList.toggle("falta", !!alerta); }
ouvir("arquivo", salvo);
ouvir("exibir", (k) => { if (k === "tokens") doca.pintar(); else if (k !== "avisar") C.desenhar(); });
ouvir("trocar", () => explorar.fechar());
function topo() {
  const c = lista.capDoFoco(), p = P.pode(), campo = $("#projeto-nome");
  $("#trilha").innerHTML = c ? `${ic("seta")}<b>${esc(P.nomeDe(c))}</b>` : "";
  $("[data-acao=desfazer]").disabled = !p.desfazer; $("[data-acao=refazer]").disabled = !p.refazer; $("[data-acao=executar]").disabled = !!S.executando;
  if (document.activeElement !== campo) { campo.value = P.nome; campo.style.width = `${Math.max(9, P.nome.length + 2)}ch`; }
  salvo();
}
function selecionou() { C.desenhar(); topo(); lista.pintar(); detalhes.pintar(); doca.focar(); codigo.destacar(true); }
ouvir("selecao", (clique) => { if (clique) doca.focar(true); selecionou(); });
ouvir("grafo", () => { C.desenhar(); topo(); doca.envelhecer(); if (doca.aba() === "resultado") doca.pintar(); });
ouvir("situacao", () => { C.desenhar(); topo(); detalhes.pintar(); if (doca.aba() !== "versoes") doca.pintar(); });
ouvir("projeto", () => { $("#recado").classList.add("oculto"); doca.esquecer(); $("#centro").classList.remove("espera"); selecionou(); doca.pintar(); C.enquadrar(null, false); });
ouvir("previa", () => { detalhes.pintar(); if (doca.aba() === "dados") doca.pintar(); });
ouvir("versoes", () => { C.desenhar(); detalhes.pintar(); if (doca.aba() !== "resultado") doca.pintar(); });
ouvir("executando", (quieto) => { topo(); if (!quieto) A.aba("resultado"); });
ouvir("executou", () => { C.desenhar(); if (doca.aba() === "resultado") doca.pintar(); });
ouvir("executado", () => { C.desenhar(); topo(); detalhes.pintar(); doca.envelhecer(); if (doca.aba() === "resultado") doca.pintar(); });
ouvir("treino", (cap, comecou, fim) => {
  if (comecou) { C.desenhar(); detalhes.pintar(); if (doca.aba() === "gerar") doca.pintar(); return; }
  C.atualizarEstado(cap); detalhes.passo(cap);
  if (doca.aba() === "treino") doca.pintar();
  if (!fim) return;
  C.desenhar(); detalhes.pintar(); if (["versoes", "gerar"].includes(doca.aba())) doca.pintar();
  const nome = P.nomeDe(P.no(cap));
  if (fim.estado === "falhou") recado(fim.mensagem);
  else if (fim.estado === "concluído") { const s = S.sit[cap]; if (s.uso === fim.versao) recado(`${nome} aprendeu: ${s.em_uso.leitura.placar}.`); else recado(`${nome}: versão ${fim.versao} pronta. O fluxo ainda usa a ${s.uso}.`, { nome: "Usar a nova", faz: () => tentar(() => usar(cap, fim.versao)) }); }
});

/* ---------------------------------------------------------------- ações */
const DESFAZ = { nome: "Desfazer", faz: () => voltar(P.desfazer) };
const voltar = (f) => { if (f()) { mudou(); selecionou(); } };
const antes = {};
Object.assign(A, {
  selecionou, manual, galeria: () => tentar(galeria), mudou, pintarDetalhes: detalhes.pintar, reler: doca.reler,
  ir(id) { const n = P.no(id); if (!n) return; if (n.pai && !P.no(n.pai).aberta) { P.abrir(n.pai, true); mudou(true); } P.sel = id; P.selFio = null; paineis.abrir("detalhes"); selecionou(); C.mostrar(n.pai || id); },
  abrirDados: (id, ir) => tentar(() => janelas.abrir(id, ir)),
  aba(qual, so) { paineis.abrir("doca"); doca.mostrar(qual, so); },
  acrescentar(tipo, op) {
    const b = cat.blocos[tipo], fora = P.fios.length;
    if (!op) {
      const c = b.em && [lista.capDoFoco(), ...P.capsulas().filter((q) => q.aberta), ...P.capsulas()].find((q) => q && P.familia(q) === b.em);
      if (c) { if (!c.aberta) P.abrir(c.id, true); op = { pai: c.id, depois: P.sel }; } else op = { ...C.lugarLivre(), sel: P.sel };
    }
    const n = P.no(P.acrescentar(tipo, op));
    mudou(); selecionou(); C.mostrar(n.pai || n.id);
    if (b.familia || (!n.pai && P.fios.length > fora)) recado(`${P.nomeDe(n)}: criado e já ligado.`);
    else if (n.pai && !op.pai) recado("Criei um modelo completo em volta desta peça.");
    return n;
  },
  ligar(de, para) {
    if (P.no(de).pai === para || P.fios.some((f) => f.de === de && f.para === para)) { C.desenhar(); return; }
    if (!P.combina(de, para)) { C.desenhar(); recado(P.porqueNao(de, para)); return; }
    P.guardar(); P.ligar(de, para); mudou(); selecionou();
  },
  /* Abrir move a câmera o mínimo, e fechar volta para onde ela estava. */
  alternar(id) {
    const n = P.no(id);
    if (!n.aberta) antes[id] = C.visao();
    P.abrir(id, !n.aberta); P.sel = id; P.selFio = null; mudou(true); selecionou();
    if (n.aberta) { C.mostrar(id); antes[id].depois = C.visao(); } else if (antes[id]) { const { depois, ...q } = antes[id], a = C.visao(); if (depois && Math.abs(depois.x - a.x) + Math.abs(depois.y - a.y) < 4 && depois.z === a.z) C.voltarA(q); delete antes[id]; }
  },
  /* Sem ``id``, remove o que está escolhido. A lixeira do bloco diz qual, e a escolha de antes continua. */
  remover(id) {
    if (typeof id !== "string") id = null;
    if (!id && P.selFio !== null) { P.guardar(); P.fios.splice(P.selFio, 1); P.selFio = null; mudou(); selecionou(); recado("Ligação removida.", DESFAZ); return; }
    const n = P.no(id || P.sel), sel = P.sel;
    if (!n) return;
    const nome = P.nomeDe(n);
    if (treinando(n.id)) tentar(() => parar(n.id, false));
    P.remover(n.id); P.selFio = null; if (sel && P.no(sel)) P.sel = sel; mudou(); selecionou(); recado(`Removido: ${nome}.`, DESFAZ);
  },
  treinar(cap) { if (!rapido(cap)) A.aba("treino", cap); return tentar(() => treinar(cap)); },
  personalizar: (cap) => tentar(async () => { await garantir(); P.sel = cap; P.selFio = null; selecionou(); await explorar.personalizar(cap); }),
  catalogo: (qual, op) => tentar(() => catalogo.abrir(qual, op)),
  usarFora: (id, v) => tentar(() => usarFora(id, v)),
  codigo: (id) => tentar(() => codigo.abrir(id)),
  ajustar: (modelo, no) => tentar(() => ajustar(modelo, no)),
  comparar: (cap, a, b) => tentar(() => comparar(cap, a, b)),
  explorar(cap, peca, qual) {
    tentar(async () => {
      await garantir();
      const a = atual(cap);
      if (!qual && !a) { recado(rapido(cap) ? "Este modelo ainda não aprendeu. Veja o que falta em Detalhes." : "Treine este modelo primeiro. Depois dá para ver cada conta por dentro."); P.sel = cap; selecionou(); return; }
      await explorar.abrir(cap, qual || a.qual, peca, !qual && a.antiga);
    });
  },
  async soltarArquivos(arquivos, m, sobre) {
    const tipo = tipoDoArquivo(arquivos[0].name), n = sobre && P.no(sobre);
    if (!tipo) { recado("Não reconheço este tipo de arquivo. Traga CSV, Excel, texto, imagens, WAV, GIF ou um zip."); return; }
    if (tipo === "projeto") { await tentar(async () => abrirProjeto(await arquivo.enviarProjeto(arquivos[0]))); return; }
    if (n && "arquivo" in n.params && (n.tipo === tipo || (tipo === "tabela" && ["serie", "decisoes", "textos"].includes(n.tipo)))) { P.sel = n.id; await trazer(n, arquivos); return; }
    await trazer(A.acrescentar(tipo, { x: m.x - 110, y: m.y - 30 }), arquivos);
  },
});

/* O botão mostra o que virá: a lua quando está claro, o sol quando está escuro. */
let temaAgora = document.documentElement.dataset.tema;
function botaoTema(gira) { const b = $("[data-acao=tema]"), sol = temaAgora === "escuro", nome = `Mudar para o tema ${sol ? "claro" : "escuro"}`; b.innerHTML = ic(sol ? "sol" : "lua"); b.setAttribute("aria-label", nome); b.dataset.dica = nome; b.classList.toggle("gira", !!gira); }
function porTema(t) {
  temaAgora = t;
  const troca = () => { document.documentElement.dataset.tema = temaAgora; botaoTema(true); if (P.id) { C.desenhar(); doca.pintar(); detalhes.pintar(); explorar.repintar(); avisar("tema"); } };
  /* As duas versões da tela se fundem. Sem isso, cada cor trocaria no seu tempo. */
  if (document.startViewTransition && !semMovimento() && !document.hidden) { const v = document.startViewTransition(troca); v.ready.catch(() => {}); v.finished.catch(() => {}); } else troca();
}
function trocarTema(t = temaAgora === "escuro" ? "claro" : "escuro") { if (t === temaAgora) return; lembrar("tema", t); porTema(t); api(`/tema/${t}`, { method: "PUT" }).catch(() => {}); }
/* Quem nunca escolheu acompanha o Windows. */
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => { if (!lembrar("tema")) porTema(e.matches ? "escuro" : "claro"); });
const TAMANHO = { maior: ["Aumentar a interface", "mais", () => tamanho.mudar(1), "Ctrl +"], menor: ["Diminuir a interface", "menos", () => tamanho.mudar(-1), "Ctrl −"], normal: ["Tamanho normal da interface", "ajustar", () => tamanho.mudar(0), "Ctrl 0"] };
const ACOES = {
  salvar: ["Salvar", "salvar", () => arquivo.salvar()], salvar_como: ["Salvar como…", "salvar", () => arquivo.salvar(true)], abrir_arquivo: ["Abrir arquivo…", "pasta", arquivo.abrirArquivo], ...TAMANHO,
  menu_arquivo: ["Arquivo", "desce", () => paineis.menu($("[data-acao=menu_arquivo]"), [{ nome: "Salvar", ic: "salvar", tecla: "Ctrl S", faz: () => arquivo.salvar() }, { nome: "Salvar como…", ic: "salvar", tecla: "Ctrl Shift S", faz: () => arquivo.salvar(true) }, null, { nome: "Abrir arquivo…", ic: "pasta", tecla: "Ctrl Shift O", faz: arquivo.abrirArquivo }, { nome: "Importar projeto de agentes…", ic: "codigo", faz: importar }])],
  modelos: ["Modelos abertos", "agente", () => A.catalogo("modelos")], dados_abertos: ["Dados abertos", "globo", () => A.catalogo("dados")],
  catalogo: ["Catálogo", "globo", () => A.catalogo(lembrar("catalogo") || "modelos")],
  codigo: ["Código em um framework de agentes", "codigo", () => { const c = [P.no(P.sel), P.capsulas().find((q) => q.tipo === "cap_equipe"), P.capsulas().find(P.conversa)].find((q) => q && P.conversa(q)); if (c) A.codigo(c.id); else recado("Este projeto ainda não tem um agente. Acrescente um agente ou uma equipe para ver o código."); }],
  importar: ["Importar projeto de agentes", "codigo", importar],
  servico: ["Serviço local", "fora", () => tentar(servico.abrir)],
  executar: ["Executar o fluxo", "tocar", () => tentar(executar)], galeria: ["Projetos e exemplos", "pasta", A.galeria], manual: ["Manual", "ajuda", () => manual()], busca: ["Buscar", "lupa", () => buscar(Object.entries(ACOES).filter(([k]) => !["busca", "exibir", "menu_arquivo", "catalogo"].includes(k)).map(([, [nome, i, faz]]) => ({ nome, sub: "ação", ic: i, faz })).concat(exibir.acoes().map((a) => ({ ...a, sub: "exibir" }))))],
  exibir: ["Exibir", "janela", () => exibir.abrirMenu($("[data-acao=exibir]"), { organizar: () => ACOES.arrumar[2](), tamanhos: Object.values(TAMANHO).map(([nome, i, faz, tecla]) => ({ nome, ic: i, faz, tecla })) })], foco: ["Modo foco", "foco", paineis.alternarFoco], padrao: ["Voltar painéis ao padrão", "desfazer", paineis.padrao], tema: ["Trocar tema", "lua", () => trocarTema()],
  desfazer: ["Desfazer", "desfazer", () => voltar(P.desfazer)], refazer: ["Refazer", "refazer", () => voltar(P.refazer)], mais: ["Aproximar", "mais", () => C.zoom(1.2)], menos: ["Afastar", "menos", () => C.zoom(1 / 1.2)], tudo: ["Ver tudo", "ajustar", () => C.enquadrar(null)],
  nova_aba: ["Novo projeto em outra aba", "novo", () => abas.nova()], fechar_aba: ["Fechar esta aba", "fechar", () => abas.fechar()],
  arrumar: ["Organizar o fluxo", "arrumar", () => { organizar(); mudou(true); C.desenhar(); topo(); C.enquadrar(null); recado("Fluxo organizado.", DESFAZ); }],
};
addEventListener("keydown", (e) => {
  if (e.key === "F11") { e.preventDefault(); if (!explorar.aberto()) paineis.alternarFoco(); return; }
  if (tamanho.tecla(e)) return;
  if ($("dialog[open]")) return;
  if (explorar.aberto()) { explorar.tecla(e); return; }
  if (e.ctrlKey && e.key === "Tab") { e.preventDefault(); abas.vizinha(e.shiftKey ? -1 : 1); return; }
  if (e.ctrlKey && !e.shiftKey && !e.altKey && ["n", "w"].includes(e.key.toLowerCase())) { e.preventDefault(); ACOES[e.key.toLowerCase() === "n" ? "nova_aba" : "fechar_aba"][2](); return; }
  if (e.target.closest?.(".janela") && !(e.key === "F1" || (e.ctrlKey && e.key.toLowerCase() === "k"))) return; /* a janela de dados cuida das suas */
  const t = e.target, escreve = /INPUT|TEXTAREA|SELECT/.test(t.tagName) && !["range", "checkbox"].includes(t.type), k = e.key.toLowerCase(), faz = (n) => { e.preventDefault(); ACOES[n][2](); };
  if (e.key === "F1") faz("manual");
  else if (e.ctrlKey && k === "k") faz("busca");
  else if (e.ctrlKey && k === "o") faz(e.shiftKey ? "abrir_arquivo" : "galeria");
  else if (e.ctrlKey && k === "s") { t.blur?.(); faz(e.shiftKey ? "salvar_como" : "salvar"); } else if (e.ctrlKey && e.key === "Enter") { e.preventDefault(); t.blur(); ACOES.executar[2](); } else if (escreve) { if (e.key === "Escape") t.blur(); } else if (e.ctrlKey && k === "z") faz(e.shiftKey ? "refazer" : "desfazer");
  else if (e.ctrlKey && k === "y") faz("refazer");
  else if (e.ctrlKey && k === "d") { e.preventDefault(); if (P.sel) { P.duplicar(P.sel); mudou(); selecionou(); } } else if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); A.remover(); } else if (e.key === "Escape") { P.sel = null; P.selFio = null; selecionou(); }
});
/* Um arquivo solto fora do canvas não pode abrir no lugar do programa. */
for (const n of ["dragover", "drop"]) addEventListener(n, (e) => e.preventDefault());
addEventListener("beforeunload", () => { garantir().catch(() => {}); });
document.addEventListener("arqueia-fechar", () => { garantir().catch(() => {}); });

/* ---------------------------------------------------------------- começo */
async function comecar() {
  $$("[data-acao]").forEach((b) => { if (b.dataset.ic) b.innerHTML = ic(b.dataset.ic) + b.innerHTML; b.onclick = ACOES[b.dataset.acao][2]; });
  botaoTema(); servico.comecar(); tamanho.comecar(); ligarDicas(); paineis.montar($("#estudio"));
  C.montar($("#canvas")); lista.montar($("[data-painel=blocos]")); detalhes.montar($("[data-painel=detalhes]")); doca.montar($("[data-painel=doca]")); explorar.montar($("#explorar")); janelas.montar($("#app")); codigo.montar($("#codigo"));
  const campo = $("#projeto-nome");
  campo.onchange = () => renomear(campo.value).then(topo); campo.onkeydown = (e) => { if (e.key === "Enter") campo.blur(); };
  Object.assign(cat, await api("/catalogo"));
  const pedido = await tentar(arquivo.pedido), ps = await api("/projetos"), ultimo = ps.find((p) => p.id === lembrar("projeto") && !p.estragado) || ps.find((p) => !p.estragado);
  abas.montar($("#abas"), ps);
  await abrirProjeto(pedido || (ultimo ? ultimo.id : (await api("/projetos", { corpo: { exemplo: "central" } })).id));
  document.body.dataset.pronto = "1";
  if (!lembrar("visto")) { lembrar("visto", true); if (!pedido) manual(); }
}
tentar(comecar);
