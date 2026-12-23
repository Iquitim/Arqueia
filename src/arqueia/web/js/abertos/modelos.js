/* Catálogo de modelos abertos: o que são, o que roda neste computador, baixar, testar e usar. */
import { $, $$, api, avisar, confirmar, dialogo, esc, ic, num, plural, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { mudou } from "../estado.js";
import { A, C } from "../canvas.js";
import * as B from "./baixas.js";
import { T, abrirPagina, cabeca, cartao, detalhe, elo, fatos, favoritos, fechar, ligarBaixas, pintar, recarregar, secao, trocar, vista } from "./casca.js";
import { resultadoHtml } from "./resultado-ajuste.js";
import { foraHtml, ligarFora } from "../usar-fora/ajuste.js";

let D = null;
const versao = {}, testes = {};
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const CLASSE = { bem: "bom", devagar: "aviso", nao: "erro" }, SINAL = { bem: "✓", devagar: "◷", nao: "!" };
export const selo = (s) => `<span class="selo ${CLASSE[s.nivel]}">${SINAL[s.nivel]} ${esc(s.nome)}</span>`;
export const catalogo = () => D;
export const bilhoes = (n) => (n >= 1e9 ? `${num(n / 1e9, 1)} bilhões` : `${num(n / 1e6, 0)} milhões`);

/* ---------------------------------------------------------------- itens */
/* Tudo vira a mesma lista: modelos do catálogo, arquivos da pessoa, os do Ollama e os ajustes feitos aqui. */
function itens() {
  if (!D) return [];
  return [...D.modelos.map((m) => ({ ...m, que: "modelo" })), ...D.proprios.map((p) => ({ ...p, id: p.ref, que: "proprio" })), ...D.ollama.modelos.map((m) => ({ id: `ollama:${m}`, ref: m, nome: m, que: "ollama" })), ...D.ajustes.map((a) => ({ ...a, que: "ajuste" }))];
}
const arquivoDe = (m) => m.arquivos.find((a) => a.ref === versao[m.id]) || m.arquivos.find((a) => a.tem) || m.arquivos.find((a) => a.parte) || m.arquivos[0];
const aqui = (i) => (i.que === "modelo" ? i.arquivos.some((a) => a.tem) : i.que !== "ajuste");
function passa(i, f) {
  if (f === "ajustes") return i.que === "ajuste";
  if (f === "ollama") return i.que === "ollama";
  if (f === "favoritos") return favoritos.has(i.id);
  if (f === "aqui") return aqui(i);
  if (i.que !== "modelo") return false;
  return f === "todos" || (f === "recomendados" ? i.recomendado : f === "aceita" ? i.ajusta : f.startsWith("de:") ? i.criador === f.slice(3) : i.categorias.includes(f));
}
function menu() {
  const l = itens(), n = (k) => l.filter((i) => passa(i, k)).length, um = (k, nome, icone) => ({ k, nome, ic: icone, n: n(k) });
  return [um("recomendados", "Recomendados para você", "certo"), um("todos", "Todos", "lista"), um("aqui", "Neste computador", "baixar"), um("favoritos", "Favoritos", "estrela"), um("ajustes", "Meus fine-tunings", "ajuste"), ...(D.ollama.modelos.length ? [um("ollama", "Do seu Ollama", "copo")] : []),
    { secao: "Para que serve" }, ...D.categorias.map(([k, nome, i]) => um(k, nome, k === "codigo" ? "codigo" : i)), um("aceita", "Aceita fine-tuning", "ajuste"), { secao: "Quem criou" }, ...[...new Set(D.modelos.map((m) => m.criador))].sort().map((c) => um(`de:${c}`, c, "pessoa"))];
}
function cartaoDe(i) {
  if (i.que === "ollama") return cartao({ id: i.id, icone: "copo", nome: i.nome, meta: "Do seu Ollama", resumo: "Este modelo já está no Ollama deste computador. Ele roda por lá.", pe: '<span class="selo">No Ollama</span>' });
  if (i.que === "proprio") return cartao({ id: i.id, icone: "novo", nome: i.nome, meta: `Arquivo seu, ${B.gb(i.tamanho)}`, resumo: i.tem ? "Um arquivo GGUF que você trouxe. A Arqueia não conferiu a origem nem a licença." : "O arquivo não está mais no lugar.", pe: i.tem ? selo(i.selo) : '<span class="selo erro">! Não encontrado</span>' });
  if (i.que === "ajuste") return cartao({ id: i.id, icone: "ajuste", nome: i.nome, meta: `Fine-tuning de ${nomeDe(i.modelo)}`, resumo: `${plural(i.pares, "par estudado", "pares estudados")}. Erro na prova: de ${num(i.erro[0])} para ${num(i.erro[1])}.`, pe: `<span class="selo bom">✓ Pronto</span><small class="sec">${B.gb(i.tamanho)}</small>` });
  const a = arquivoDe(i), b = B.baixaDe(a.ref);
  return cartao({ id: i.id, icone: "agente", nome: i.nome, meta: `${i.criador}, ${i.licenca}`, resumo: i.frase, pe: B.viva(b) ? B.barra(b) : `${selo(a.selo)}<small class="sec">${a.tem ? "✓ Baixado" : a.parte ? `${B.gb(a.parte)} de ${B.gb(a.tamanho)}` : B.gb(a.tamanho)}</small>` });
}
export const nomeDe = (k) => D?.modelos.find((m) => m.id === k)?.nome || k;

/* ---------------------------------------------------------------- o computador: em uma linha no alto, inteiro ao pé do menu */
const faixa = () => { const t = D.maquina.textos; return `<div class="cat-faixa">${ic("chip")}<span><b>O que lemos deste computador:</b> ${t.placa ? `placa ${esc(t.placa)}` : "sem placa de vídeo dedicada"}, ${t.memoria} de memória e ${t.disco} livres no disco</span></div>`; };
function rodape() {
  const m = D.maquina, t = m.textos;
  return `<div class="cat-maquina"><span class="cat-m-titulo">Este computador</span><dl><dt>${ic("chip")}</dt><dd>${esc(m.processador)}<small>${plural(m.nucleos, "núcleo lógico", "núcleos lógicos")}</small></dd><dt>${ic("memoria")}</dt><dd>${t.memoria} de memória<small>${t.livre} livres agora</small></dd><dt>${ic("imagem")}</dt><dd>${t.placa ? esc(t.placa) : "Sem placa de vídeo dedicada"}</dd><dt>${ic("pasta")}</dt><dd>${t.disco} livres no disco<small data-dica="${esc(D.pasta)}">Os modelos ocupam ${B.gb(D.ocupa)}</small></dd></dl><div class="cat-maq-botoes">${botao("data-reler-maquina", "refazer", "Ler de novo", "mini-b")}${botao("data-mudar-pasta", "pasta", "Mudar pasta", "mini-b")}${botao("data-relatorio", "copiar", "Relatório", "mini-b")}</div>${botao("data-trazer-gguf", "subir", "Trazer um arquivo GGUF", "mini-b")}${D.pecas.ocupa ? botao("data-remove-pecas", "lixo", "Remover peças de treino", "mini-b") : ""}<small class="sec">Esta leitura fica só aqui. Nada sobre o seu computador é enviado.</small></div>`;
}
function ligarMenu(el) {
  $("[data-reler-maquina]", el).onclick = () => tentar(async () => { D = await api("/abertos/modelos?de_novo=true"); pintar(); recado("Li o computador de novo."); });
  $("[data-relatorio]", el).onclick = () => tentar(async () => {
    const { texto } = await api("/abertos/relatorio");
    dialogo("Relatório deste computador", `<p>Se algo não funcionou com a sua placa ou com a sua memória, conte aqui e copie o texto. A Arqueia não envia nada: quem decide para onde ele vai é você.</p><textarea class="relatorio" rows="14" aria-label="Relatório">${esc(texto)}</textarea><div class="linha fim"><button class="botao principal" data-copia-rel>${ic("copiar")}Copiar</button></div>`, (d) => { const t = $("textarea", d); t.focus(); t.setSelectionRange(texto.length, texto.length); $("[data-copia-rel]", d).onclick = () => navigator.clipboard.writeText(t.value).then(() => recado("Relatório copiado."), () => { t.select(); recado("Não consegui copiar. O texto está selecionado: use Ctrl+C."); }); });
  });
  $("[data-mudar-pasta]", el).onclick = () => tentar(async () => { if ((await api("/abertos/pasta", { method: "POST" })).mudou) { recado("Mudando os modelos de lugar…"); B.acompanhar(); } });
  const rp = $("[data-remove-pecas]", el);
  if (rp) rp.onclick = () => tentar(async () => { const n = D.pecas.originais; if (!(await confirmar("Remover as peças de treino?", `Libera ${B.gb(D.pecas.ocupa)}: o PyTorch${n ? ` e os pesos originais de ${plural(n, "modelo", "modelos")}` : ""}. Os seus fine-tunings e os modelos de conversar continuam. Para treinar de novo, é preciso baixar outra vez.`, "Remover", true))) return; await api("/abertos/pecas", { method: "DELETE" }); await recarregar(); avisar("abertos"); recado("As peças de treino foram removidas."); });
  $("[data-trazer-gguf]", el).onclick = () => tentar(async () => { const { ref } = await api("/abertos/modelos/trazer", { method: "POST" }); if (!ref) return; await carregar(); T.filtro = "aqui"; T.sel = ref; pintar(); });
}

/* ---------------------------------------------------------------- a página do modelo */
const usos = (i) => (T.op.no && P.no(T.op.no)?.tipo === "llm" ? `Usar em ${esc(P.nomeDe(P.no(T.op.no)))}` : "Usar no projeto");
function detalheDe(i) {
  if (i.que === "ajuste") return `${cabeca("ajuste", i.nome, `Fine-tuning de ${nomeDe(i.modelo)}`)}${resultadoHtml(i)}${foraHtml(i)}<div class="cat-acoes"><div class="linha">${botao("data-usa-ajuste", "certo", usos(i), "principal")}${botao("data-renomeia", "pincel", "Renomear")}${botao("data-apaga-ajuste", "lixo", "Apagar")}</div></div>`;
  if (i.que === "ollama") return `${cabeca("copo", i.nome, "Do seu Ollama")}<p>Quem roda este modelo é o Ollama. Ele precisa estar aberto. A Arqueia não mede nem confere os modelos de lá.</p><div class="cat-acoes"><div class="linha">${botao("data-usar", "certo", usos(i), "principal")}</div></div>`;
  if (i.que === "proprio") return `${cabeca("novo", i.nome, `Arquivo seu, ${B.gb(i.tamanho)}`)}<div class="nota-aviso">A Arqueia não conferiu este arquivo. Use só modelos de origem que você conhece, e veja a licença com quem publicou.</div>${i.tem ? seloHtml(i.selo) : '<div class="problema">O arquivo não está mais no lugar.</div>'}<p class="cat-caminho">${esc(i.caminho)}</p>${testeHtml(i.ref)}<div class="cat-acoes"><div class="linha">${i.tem ? botao("data-usar", "certo", usos(i), "principal") + botao("data-testa", "tocar", "Testar") : ""}${botao("data-apaga", "fechar", "Tirar da lista")}</div><small>Tirar da lista não apaga o arquivo.</small></div>`;
  return doCatalogo(i);
}
const seloHtml = (s) => `<div class="cat-selo ${s.nivel}">${selo(s)}<p>${esc(s.motivo)}${s.estimativa ? " <b>É uma estimativa</b>: teste para medir de verdade." : ""}</p>${s.agora ? `<p class="aviso-texto">${esc(s.agora)}</p>` : ""}</div>`;
const testeHtml = (ref) => { const t = testes[ref]; return !t ? "" : t.espera ? '<div class="cat-teste"><p class="sec">Abrindo o modelo e pedindo uma resposta. A primeira vez demora mais…</p></div>' : `<div class="cat-teste"><b>${t.ritmo ? `${num(t.ritmo, 0)} tokens por segundo` : "Respondeu"}</b>${t.onde ? `<small class="sec">Mais rápido ${t.onde === "processador" ? "no processador" : `na placa ${esc(t.onde)}`}. É lá que ele vai rodar.</small>` : ""}<small class="sec">Pedimos: “O que é um modelo de linguagem?”</small><p>${esc(t.texto)}</p>${t.avisos.map((a) => `<p class="aviso-texto">${esc(a)}</p>`).join("")}</div>`; };
const nota = ([a, z]) => (a === null || a === undefined ? "não testado" : `${a} de ${z}`);
function doCatalogo(i) {
  const a = arquivoDe(i), b = B.baixaDe(a.ref), indo = B.viva(b), meus = D.ajustes.filter((q) => q.modelo === i.id);
  const versoes = i.arquivos.length < 2 ? "" : `<div class="campo"><span class="rotulo">Versão do arquivo</span><div class="cat-versoes">${i.arquivos.map((q) => `<label class="${q === a ? "eu" : ""}"><input type="radio" name="cat-versao" value="${esc(q.ref)}" ${q === a ? "checked" : ""}><span><b>${esc(q.bits)}, ${B.gb(q.tamanho)}${q.tem ? " ✓" : ""}</b><small>${esc(q.explica)}</small></span>${selo(q.selo)}</label>`).join("")}</div></div>`;
  const acoes = a.tem ? `<div class="linha">${botao("data-usar", "certo", usos(i), "principal")}${botao("data-testa", "tocar", testes[a.ref]?.espera ? "Testando…" : "Testar", testes[a.ref]?.espera ? "espera" : "")}${i.ajusta ? botao("data-ajusta", "ajuste", "Fazer fine-tuning") : ""}${botao('data-apaga aria-label="Apagar do computador" data-dica="Apagar do computador"', "lixo", "")}</div>`
    : b && (indo || ["pausado", "falhou"].includes(b.estado)) ? `${B.barra(b)}<div class="linha">${B.controles(b)}</div>`
    : `<div class="linha">${botao(`data-baixa-ja="${esc(a.ref)}"`, "baixar", a.parte ? `Continuar, faltam ${B.gb(a.tamanho - a.parte)}` : `${T.op.no ? "Baixar e usar" : "Baixar"}, ${B.gb(a.tamanho)}`, a.selo.nivel === "nao" ? "" : "principal")}${i.ajusta ? botao("data-ajusta", "ajuste", "Fazer fine-tuning") : ""}</div><small>Vem de huggingface.co e fica neste computador. Depois, funciona sem internet.</small>`;
  return `${cabeca("agente", i.nome, `${i.criador}, ${i.licenca}`)}<p>${esc(i.frase)}</p>${seloHtml(a.selo)}
    ${fatos([["Serve para", esc(i.serve)], ["Limites", esc(i.limites)], ["Ferramentas", `${nota(i.ferramentas)} nos nossos testes`], ["Português", `${nota(i.portugues)} nos nossos testes`], ["Raciocínio", i.sempre_pensa ? "Sempre pensa antes de responder" : i.pensa ? "Pode ser ligado no bloco" : "Não tem"], ["Parâmetros", bilhoes(i.parametros)], ["Janela de contexto", `${num(i.contexto, 0)} tokens. A Arqueia usa até ${num(i.usa_contexto, 0)}, para poupar memória`], ["Fine-tuning", i.ajusta ? (meus.length ? `Aceita. Você já fez ${meus.length}` : "Aceita") : "Não na Arqueia"]])}
    ${versoes}${testeHtml(a.ref)}
    ${secao("testes", "Como testamos", `<p>Cada modelo respondeu a ${i.ferramentas[1]} pedidos que exigiam escolher a ferramenta certa e a ${i.portugues[1]} perguntas em português, com contas, resumo e fatos. O teste é pequeno: serve para comparar, e não garante o resultado no seu caso. Feito em ${D.conferido.split("-").reverse().join("/")}.</p>`)}
    ${secao("origem", "Licença, origem e segurança", `${fatos([["Licença", `${esc(i.licenca)}. Pode usar, mudar e distribuir, também em produtos, mantendo o aviso da licença`], ["Página oficial", elo(i.origem, i.repo)], ["Arquivo", esc(a.nome)], ["SHA-256", `<code>${esc(a.sha256)}</code>`]])}<p>Quando o download termina, a Arqueia confere essa assinatura. Se um byte for diferente, o arquivo é descartado.</p>`)}
    <div class="cat-acoes">${acoes}</div>`;
}
function ligar(el, i) {
  const q = (s, f) => { const b = $(s, el); if (b) b.onclick = () => tentar(() => f(b)); }, ref = i.que === "modelo" ? arquivoDe(i).ref : i.ref;
  $$('[name="cat-versao"]', el).forEach((r) => { r.onchange = () => { versao[i.id] = r.value; pintar(); }; });
  q("[data-baixa-ja]", async () => { if (T.op.no) usar(ref, "", false); await B.baixar(ref); detalhe(); });
  q("[data-usar]", () => usar(ref)); q("[data-ajusta]", () => abrirPagina("ajuste", `Fine-tuning de ${i.nome}`, { modelo: i.id }));
  q("[data-testa]", async () => { testes[ref] = { espera: true }; detalhe(); try { testes[ref] = await api("/abertos/modelos/testar", { corpo: { ref } }); } catch (e) { delete testes[ref]; throw e; } finally { await carregar(); pintar(); } });
  q("[data-apaga]", async () => { const meu = i.que === "proprio"; if (!meu && !(await confirmar(`Apagar ${i.nome}?`, `Libera ${B.gb(arquivoDe(i).tamanho)}. Dá para baixar de novo quando quiser. Os fine-tunings feitos com ele continuam guardados.`, "Apagar", true))) return; await api("/abertos/modelos/apagar", { corpo: { ref } }); if (meu) T.sel = null; await recarregar(); avisar("abertos"); });
  q("[data-usa-ajuste]", () => { const m = D.modelos.find((k) => k.id === i.modelo); usar(arquivoDe(m).ref, i.id); });
  q("[data-apaga-ajuste]", async () => { if (!(await confirmar(`Apagar ${i.nome}?`, "O fine-tuning não pode ser recuperado. O modelo original continua.", "Apagar", true))) return; await api(`/abertos/ajustes/${i.id}`, { method: "DELETE" }); T.sel = null; await recarregar(); avisar("abertos"); });
  q("[data-renomeia]", (b) => { const h = $("h2", el); h.contentEditable = "plaintext-only"; h.focus(); getSelection().selectAllChildren(h); b.disabled = true; const fim = () => tentar(async () => { h.onblur = null; const nome = h.textContent.trim(); if (nome && nome !== i.nome) await api(`/abertos/ajustes/${i.id}`, { method: "PATCH", corpo: { nome } }); await recarregar(); avisar("abertos"); }); h.onblur = fim; h.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); h.blur(); } if (e.key === "Escape") { e.preventDefault(); h.textContent = i.nome; h.blur(); } }; });
  if (i.que === "ajuste") ligarFora(el, i);
  ligarBaixas(el);
}

/* ---------------------------------------------------------------- levar para o projeto */
/* O bloco de onde a pessoa veio, o escolhido, um vazio ou o único. Com vários em uso, cria outro. */
function blocoLlm() {
  const l = P.nos.filter((n) => n.tipo === "llm"), eu = l.find((n) => n.id === T.op.no) || l.find((n) => n.id === P.sel) || l.find((n) => !n.params.modelo) || (l.length === 1 ? l[0] : null);
  if (eu) return eu;
  const ag = P.capsulas().find((c) => P.familia(c) === "agente" && !P.nucleo(c.id)), n = A.acrescentar("llm", ag ? { x: ag.x - 300, y: ag.y + P.tamanho(ag).a + 40, sel: ag.id } : undefined);
  if (ag && P.nucleo(ag.id) !== n) P.ligar(n.id, ag.id);
  return n;
}
export function usar(ref, ajuste = "", sai = true) {
  const n = blocoLlm(), m = D?.modelos.find((k) => k.arquivos.some((a) => a.ref === ref));
  P.guardar(); Object.assign(n.params, { modelo: ref, ajuste, ...(m && !m.pensa ? { pensar: false } : {}) });
  mudou(); C.desenhar(); avisar("abertos"); avisar("selecao");
  if (!sai) return;
  fechar(); A.ir(n.id);
  const ag = P.fios.filter((f) => f.de === n.id).map((f) => P.no(f.para)).find((q) => P.familia(q) === "agente");
  recado(`${P.nomeDe(n)} agora usa ${ajuste ? D.ajustes.find((a) => a.id === ajuste)?.nome : m?.nome || ref}.${ag ? " Já dá para conversar." : " Ligue-o a um agente para conversar."}`, ag ? { nome: "Conversar", faz: () => { A.ir(ag.id); A.aba("conversa"); } } : undefined);
}
export async function carregar() { D = await api("/abertos/modelos"); favoritos.clear(); D.favoritos.forEach((f) => favoritos.add(f)); }

vista("modelos", {
  nome: "Modelos", titulo: "Modelos abertos", icone: "agente", busca: "Buscar por nome, criador ou uso", un: ["modelo", "modelos"], lendo: "Lendo o catálogo e o seu computador…", convite: ["Escolha um modelo", "Aqui aparecem para que ele serve, os limites, a licença e se roda bem neste computador."],
  pronto: () => !!D, carregar, itens, passa, menu, cartao: cartaoDe, detalhe: detalheDe, ligar, rodape, ligarMenu,
  texto: (i) => [i.nome, i.criador, i.frase, i.serve, i.licenca, i.repo, ...(i.categorias || []).map((k) => D.categorias.find((c) => c[0] === k)?.[1])].join(" "),
  comeco: (op) => { const s = D.modelos.find((m) => m.id === op.item); return s && !s.recomendado ? "todos" : D.modelos.some((m) => m.recomendado) ? "recomendados" : "leves"; },
  aviso: () => "Só modelos com licença Apache 2.0 ou MIT, sem cadastro.",
  nota: (f) => (f === "recomendados" ? `${faixa()}<p>Rodam bem aqui, usam ferramentas e respondem bem em português nos nossos testes.</p>` : f === "ajustes" ? "<p>Cada um é um arquivo pequeno, que muda as respostas de um modelo sem alterar o original.</p>" : f === "todos" ? `${faixa()}<p>Do menor ao maior. O selo compara cada modelo com este computador.</p>` : ""),
  vazio: (f) => ({ aqui: "Nenhum modelo baixado ainda. Escolha um nos recomendados.", favoritos: "Marque a estrela de um modelo para ele aparecer aqui.", ajustes: "Você ainda não fez nenhum. Abra um modelo que aceite e use Fazer fine-tuning.", recomendados: "Nenhum modelo capaz roda bem neste computador. Veja os leves." })[f] || "Nenhum modelo nesta lista.",
  daBaixa: (id) => D?.modelos.find((m) => m.arquivos.some((a) => a.ref === id) || id === `original:${m.id}`)?.id || null,
});
export const paraModelos = (op) => trocar("modelos", op);
