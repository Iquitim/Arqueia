/* Painel de detalhes: o que é o bloco escolhido, como ajustar, como se saiu e o que fazer a seguir. */
import { $, $$, api, avisar, duracao, esc, ic, lembrar, num, plural, recado, tentar } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, atual, custoDe, doModelo, garantir, mudou, parar, rapido, treinar, treinando } from "./estado.js";
import { camposHtml, ligarCampos } from "./campos.js";
import { escolher, secaoDados, trazer } from "./dados.js";
import { conferencia, guia, ligarConferencia, ligarGuia, slmDe, temGuia } from "./guia-dados.js";
import { veredito } from "./graficos.js";
import { A, C } from "./canvas.js";
import { notaCurta } from "./lebre.js";
import { exemplosDoAgente, ligarSlm, passosSlm, tecnica } from "./slm.js";
import { ligarDados } from "./abertos/fonte.js";
import { ligarNucleo, notaPrompt, secaoNucleo } from "./nucleo.js";
import { avisosHtml, equipeHtml, fichaHtml, fioHtml, ligarEquipe, ligarFio, lugarHtml } from "./equipe/ficha.js";
import { ligarTrazido, trazidoHtml } from "./codigo/importar.js";

let el, extras = false, testes = {}, ultimo = null;
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;

/* ---------------------------------------------------------------- partes */
const cabeca = (n, b) => `<div class="p-topo" style="--cor:var(--cat-${b.cat})"><span class="chapa">${ic(b.icone)}</span><div><input class="p-nome" value="${esc(P.nomeDe(n))}" maxlength="60" aria-label="Nome do bloco"><small>${n.pai ? `Peça de ${esc(P.nomeDe(P.no(n.pai)))}` : esc(b.tecnico || (P.nomeDe(n) === b.nome ? b.grupo : b.nome))}</small></div></div>`;
function problemas(cap, so = null) {
  const s = S.sit[cap];
  if (!s) return "";
  const l = [...s.problemas.filter((p) => !so || p.no === so), ...(!so && s.erro && !s.problemas.length ? [{ no: cap, texto: s.erro }] : [])];
  return l.map((p) => `<div class="problema"><span>${esc(p.texto)}</span>${p.no !== P.sel ? `<button class="botao mini-b" data-ir="${p.no}">Mostrar</button>` : ""}</div>`).join("");
}
function ligacoes(n) {
  const b = P.bloco(n), entra = P.fios.filter((f) => f.para === n.id), sai = P.fios.filter((f) => f.de === n.id), item = (id, fio) => `<div class="usa"><button class="botao leve" data-ir="${id}">${esc(P.nomeDe(P.no(id)))}</button><button class="icone mini-i" data-corta="${fio}" aria-label="Remover ligação" data-dica="Remover ligação">${ic("fechar")}</button></div>`;
  const alvos = P.nos.filter((q) => P.combina(n.id, q.id) && !P.fios.some((f) => f.de === n.id && f.para === q.id)), fontes = P.nos.filter((q) => P.combina(q.id, n.id) && !P.fios.some((f) => f.para === n.id && f.de === q.id));
  const lista = (nome, k, l) => (l.length ? `<select data-ligar="${k}" aria-label="${nome}"><option value="">${nome}…</option>${l.map((q) => `<option value="${q.id}">${esc(P.nomeDe(q))}</option>`).join("")}</select>` : "");
  if (!b.entra.length && !b.sai) return "";
  return `<details class="p-secao mais" ${entra.length || !b.entra.length ? "" : "open"}><summary>Ligações</summary><div class="pilha">${b.entra.length ? `<div><span class="sec">Recebe ${b.entra.map(P.tipoEm).join(" e ")}</span>${entra.map((f) => item(f.de, P.fios.indexOf(f))).join("")}${lista("Receber de", "de", fontes)}</div>` : ""}${b.sai ? `<div><span class="sec">Entrega ${P.tipoEm(b.sai)}</span>${sai.map((f) => item(f.para, P.fios.indexOf(f))).join("")}${lista("Entregar para", "para", alvos)}</div>` : ""}</div></details>`;
}
const acoes = (n) => `<div class="p-rodape linha">${P.conversa(n) || (n.tipo === "llm" && n.params.modelo) ? botao("data-usar-fora", "fora", "Usar fora", "leve") : ""}${botao("data-duplicar", "copiar", "Duplicar", "leve")}${botao("data-remover", "lixo", "Remover", "leve")}</div>`;

function medidas(cap, a) {
  const m = a?.medidas, f = P.familia(P.no(cap));
  if (!m) return "";
  const it = (v, t) => `<div class="medida"><strong>${v}</strong><small>${t}</small></div>`;
  if (f === "texto") return `<div class="medidas">${it(num(m.parametros, 0), m.redes > 1 ? `parâmetros em cada uma das ${m.redes} redes do comitê` : "parâmetros")}${it(duracao(m.segundos), "de treino")}${m.decide ? "" : it(`${num(m.final, 0)}%`, "de acerto na prova final")}${m.pratica ? it(`${m.pratica.certos} de ${m.pratica.total}`, m.decide ? "pedidos novos decididos certo" : "textos certos na prática") : ""}</div>`;
  if (f === "serie") return `<div class="medidas">${it(num(m.erro), "de erro médio")}${it(num(m.final), "na prova final")}</div>`;
  if (m.matriz) return `<div class="medidas">${it(num(m.ajuste, 0), "casos novos na prova")}${it(`${num(m.final, 0)}%`, "de acerto na prova final")}</div>`;
  return `<div class="medidas">${it(num(m.r2 * 100, 0) + "%", "da variação explicada")}${it(num(m.final), "de erro na prova final")}</div>`;
}
function secaoModelo(n) {
  const s = S.sit[n.id], a = atual(n.id), fam = P.familia(n), t = S.treinos[n.id] || s?.treino;
  if (!s) return "";
  if (treinando(n.id)) return `<div class="p-secao"><div class="linha entre"><b>Aprendendo</b><span class="sec" data-passos>${t.passo} de ${t.total} passos</span></div><div class="progresso"><i style="width:${(100 * t.passo) / Math.max(1, t.total)}%"></i></div><div class="linha">${botao("data-aba=treino", "serie", "Acompanhar")}${botao("data-pausar", "pausa", "Pausar")}</div></div>`;
  const quer = !s.problemas.length && !s.salva, parado = t && ["pausado", "interrompido"].includes(t.estado);
  const parou = parado ? `<div class="nota-aviso">${t.estado === "pausado" ? `Pausado no passo ${t.passo}.` : esc(t.mensagem || "O treino foi interrompido.")}</div><div class="linha">${botao("data-treinar", "tocar", "Continuar", "principal")}${botao("data-descartar", "lixo", "Descartar treino")}</div>` : "";
  const falhou = t?.estado === "falhou" ? `<div class="problema">${esc(t.mensagem)}</div>` : "";
  return `<div class="p-secao">${falhou}${parou}${a?.leitura ? `${a.antiga ? `<p class="sec">Do desenho anterior, versão ${s.uso}:</p>` : ""}${veredito(a.leitura)}${medidas(n.id, a)}` : ""}
    ${quer && !parado ? `${fam === "texto" ? '<p class="sec" data-custo>Calculando o tamanho…</p>' : ""}<div class="linha">${botao("data-treinar", fam === "texto" ? "tocar" : "certo", fam === "texto" ? "Treinar" : s.rascunho ? "Salvar versão" : "Calcular e salvar", "principal")}</div>` : ""}
    ${a ? `<div class="linha">${botao("data-explorar", "dentro", "Explorar", quer ? "" : "principal")}${s.versoes ? botao("data-aba=versoes", "lista", plural(s.versoes, "versão", "versões")) : ""}${s.uso ? botao("data-usar-fora", "fora", "Usar fora") : ""}</div>` : ""}</div>${rapido(n.id) && P.aprendiz(n.id) ? `${P.aprendiz(n.id).tipo === "lebre" ? notaCurta() : ""}${metodosHtml(n)}` : ""}`;
}
/* Todos os métodos pelo nome conhecido, em grupos. Um clique troca, e o teste põe a nota de cada um ao lado. */
const primeira = (t) => `${t.split(". ")[0].replace(/\.$/, "")}.`;
function metodosHtml(n) {
  const at = P.aprendiz(n.id), fam = P.familia(n), t = testes[n.id], q = t && t.a === S.sit[n.id].assinatura ? t : null, nota = Object.fromEntries((q?.l || []).map((x) => [x.tipo, x])), pode = !S.sit[n.id].problemas.length, acerta = q?.l.some((x) => x.acerto !== null && x.acerto !== undefined), melhor = q?.l.find((x) => !x.falta)?.tipo;
  const um = (k) => {
    const b = cat.blocos[k], x = nota[k], eu = at.tipo === k, sinal = x && !eu && !x.falta ? { empate: "≈", melhor: "▲", pior: "▼" }[x.contra?.quem] || "" : "", diz = { empate: "Empata com o atual: a diferença pode ser acaso.", melhor: "Melhor que o atual, além do acaso.", pior: "Pior que o atual, além do acaso." }[x?.contra?.quem];
    return `<button class="opcao-metodo${eu ? " eu" : ""}" data-metodo="${k}" aria-pressed="${eu}" data-dica="${esc(x?.falta || diz || b.como)}"><span class="chapa">${ic(b.icone)}</span><span><b>${esc(b.nome)}</b><i>${esc(b.tecnico)}</i><small>${esc(primeira(b.como))}</small></span><em>${x?.falta ? "<small>não serve aqui</small>" : x ? `<b>${sinal} ${acerta ? `${num(x.acerto, 0)}%` : num(x.erro)}</b>${k === melhor ? "<small>menor erro</small>".replace("menor erro", acerta ? "acerta mais" : "erra menos") : ""}` : eu ? "<small>em uso</small>" : ""}</em></button>`;
  };
  return `<details class="p-secao metodos-lista" ${lembrar("metodos") === false ? "" : "open"}><summary>Método: <b>${esc(cat.blocos[at.tipo].nome)}</b></summary>${pode ? `<div>${botao("data-testar", "comparar", t?.espera ? "Testando…" : q ? "Testar de novo" : "Testar todos os métodos")}</div><small class="sec">${q ? `${acerta ? "Acertos" : "Erro médio"} de cada um na mesma prova. ▲ melhor que o atual, ▼ pior, ≈ pode ser acaso.${fam === "serie" ? " Quem não cuida do ciclo é testado junto com a peça Ciclo." : ""}` : "Todos aprendem com os mesmos dados e fazem a mesma prova. Clique em um para usar."}</small>` : ""}${cat.grupos_metodos[fam].map(([g, l]) => `<div class="grupo-metodos"><h4>${esc(g)}</h4>${l.map(um).join("")}</div>`).join("")}</details>`;
}
function trocaMetodo(n) {
  const cap = P.no(n.pai), fam = P.familia(cap);
  if (!cat.metodos[fam]?.includes(n.tipo)) return "";
  return `<div class="campo"><label for="p-metodo">Método</label><select id="p-metodo">${cat.grupos_metodos[fam].map(([g, l]) => `<optgroup label="${esc(g)}">${l.map((t) => `<option value="${t}" ${t === n.tipo ? "selected" : ""}>${esc(cat.blocos[t].nome)}</option>`).join("")}</optgroup>`).join("")}</select></div>`;
}
function solta(n) {
  if (!n.pai || P.caminho(n.pai).has(n.id)) return "";
  const r = P.rivais(n.id)[0];
  return `<div class="explica"><span>${P.familia(P.no(n.pai)) === "equipe" ? "Ninguém chama este agente. Ligue-o a outro." : "Esta peça está solta e não faz parte do modelo."}</span>${r ? `<div class="linha">${botao(`data-trocar="${r.id}"`, "refazer", `Pôr no lugar de ${esc(P.nomeDe(r))}`)}${P.bloco(n).sai === "palpite" ? botao(`data-votar="${r.id}"`, "votacao", "Votar junto") : ""}</div>` : ""}</div>`;
}
/* ---------------------------------------------------------------- memória e conhecimento */
const memoria = (n) => `<div class="pilha">${n.params.itens.map((t, i) => `<div class="lembranca"><span>${esc(t)}</span><button class="icone mini-i" data-esquece="${i}" aria-label="Apagar">${ic("lixo")}</button></div>`).join("") || '<p class="sec">Vazia. Escreva aqui ou diga ao agente: “lembre que…”.</p>'}<form class="linha junta" data-anota><input type="text" placeholder="Nova anotação" maxlength="300" aria-label="Nova anotação"><button class="botao">Guardar</button></form></div>`;
const conhecimento = (n) => `<div class="pilha">${n.params.fatos.length ? grafoFatos(n.params.fatos) : ""}${n.params.fatos.map((f, i) => `<div class="lembranca"><span><b>${esc(f[0])}</b> ${esc(f[1])} <b>${esc(f[2])}</b></span><button class="icone mini-i" data-esquece="${i}" aria-label="Apagar">${ic("lixo")}</button></div>`).join("") || '<p class="sec">Sem fatos ainda.</p>'}<form class="fato" data-fato><input type="text" placeholder="Bruno" aria-label="Quem" maxlength="80"><input type="text" placeholder="dirige" aria-label="Relação" maxlength="80"><input type="text" placeholder="a van azul" aria-label="O quê" maxlength="80"><button class="botao">Acrescentar</button></form></div>`;
function grafoFatos(fs) {
  const ns = [...new Set(fs.flatMap((f) => [f[0], f[2]]))].slice(0, 14), W = 300, H = 190, p = Object.fromEntries(ns.map((n, i) => { const a = (2 * Math.PI * i) / ns.length - Math.PI / 2; return [n, [W / 2 + 108 * Math.cos(a), H / 2 + 74 * Math.sin(a)]]; }));
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Fatos ligados">${fs.filter((f) => p[f[0]] && p[f[2]]).map((f) => `<line x1="${p[f[0]][0]}" y1="${p[f[0]][1]}" x2="${p[f[2]][0]}" y2="${p[f[2]][1]}" stroke="var(--borda-forte)"><title>${esc(f.join(" "))}</title></line>`).join("")}${ns.map((n) => `<circle cx="${p[n][0]}" cy="${p[n][1]}" r="6" fill="var(--serie-1)"/><text x="${p[n][0]}" y="${p[n][1] + (p[n][1] < H / 2 ? -11 : 20)}" text-anchor="middle">${esc(n.slice(0, 16))}</text>`).join("")}</svg>`;
}

/* ---------------------------------------------------------------- painel vazio: o próximo passo */
function inicio() {
  const temDados = P.nos.some((n) => n.params.arquivo), caps = P.capsulas().filter((c) => !P.conversa(c)), pronto = caps.some((c) => S.sit[c.id]?.uso), saiu = P.nos.some((n) => P.comSaida(n) && S.saidas[n.id]), ag = P.capsulas().find(P.conversa), alvo = caps.find((c) => atual(c.id));
  const passos = [["Traga dados", "Arraste um arquivo para o canvas, ou acrescente um bloco de dados.", temDados, "data-novo=tabela"], ["Ensine um modelo", "Ligue os dados a um modelo. Ele mostra se aprendeu ou não.", pronto, "data-novo=cap_tabela"], ["Veja como ele pensa", "Explorar abre o modelo e mostra a conta de cada resposta.", false, alvo ? `data-explora="${alvo.id}"` : ""], ["Transforme em decisão", "Regras, melhor escolha, pares, divisão, rota. Depois, Executar.", saiu, `data-novo=${caps.length ? "aplicar" : "regras"}`], ["Converse", "Ligue tudo a um agente e pergunte.", false, ag ? `data-conversa="${ag.id}"` : "data-novo=cap_agente"]];
  return `<div class="p-corpo"><div><h2>${esc(P.nome)}</h2><p class="sec">${P.nos.length ? "Clique em um bloco para ver o que ele faz." : "Comece por um arquivo seu ou por um exemplo."}</p></div><div class="desafios">${passos.map(([t, d, ok, a], i) => `<button class="${ok ? "feito" : ""}" ${a} ${a ? "" : "disabled"}><span>${ok ? "✓" : i + 1}</span><span><b>${t}</b><small>${d}</small></span></button>`).join("")}</div><div class="linha">${botao("data-galeria", "novo", "Exemplos e projetos")}${botao("data-manual", "ajuda", "Manual")}</div></div>`;
}
function doFio() {
  const f = P.fios[P.selFio], a = P.no(f.de), b = P.no(f.para), c = cat.blocos;
  const agentes = fioHtml(f);
  if (agentes) return `<div class="p-corpo"><h2>${esc(P.nomeDe(a))} → ${esc(P.nomeDe(b))}</h2>${agentes}<div class="linha">${botao("data-remover", "lixo", "Remover ligação")}</div></div>`;
  return `<div class="p-corpo"><h2>Ligação</h2><p><b>${esc(P.nomeDe(a))}</b> entrega ${P.tipoEm(c[a.tipo].sai)} para <b>${esc(P.nomeDe(b))}</b>.</p><div class="linha">${botao("data-remover", "lixo", "Remover ligação")}</div></div>`;
}

/* Um SLM pronto, ou treinando, mostra primeiro como está. Antes disso, o treino é o fim do terceiro passo. */
function montarSlm(n) { const cima = treinando(n.id) || S.sit[n.id]?.salva; return `${cima ? secaoModelo(n) : ""}${passosSlm(n, camposHtml(n, extras), cima ? "" : secaoModelo(n))}`; }

/* ---------------------------------------------------------------- pintar */
export function pintar() {
  const n = P.sel && P.no(P.sel), corpo = $(".pn-corpo", el), desce = corpo.scrollTop, mesmo = ultimo === `${P.id}/${P.sel}`, ativo = document.activeElement, foco = corpo.contains(ativo) && ativo.id;
  /* Quem está escrevendo não perde o texto por causa de uma novidade do motor. */
  if (mesmo && n && corpo.contains(ativo) && /INPUT|TEXTAREA/.test(ativo.tagName) && !["range", "checkbox"].includes(ativo.type) && ativo.value !== ativo.defaultValue) return;
  if (mesmo && corpo.dataset.segura) return;
  ultimo = `${P.id}/${P.sel}`;
  if (P.selFio !== null && P.fios[P.selFio]) { corpo.innerHTML = doFio(); ligarFio(corpo, P.fios[P.selFio]); }
  else if (!n) corpo.innerHTML = P.id ? inicio() : "";
  else {
    const b = P.bloco(n), fam = P.familia(n), s = S.saidas[n.id];
    corpo.innerHTML = `${cabeca(n, b)}<div class="p-corpo"><p>${esc(b.como)}</p>${fam === "texto" && !P.fonteDe(n.id)?.params.arquivo || fam === "equipe" ? "" : fam ? problemas(n.id) : n.pai ? problemas(n.pai, n.id) : ""}${s?.falta ? `<div class="problema">${esc(s.falta)}</div>` : ""}${solta(n)}
      ${temGuia(n) ? guia(n) : "arquivo" in n.params ? `${secaoDados(n)}${slmDe(n) && n.params.arquivo ? conferencia(slmDe(n).id) : ""}` : ""}${n.pai ? trocaMetodo(n) : ""}${fam === "texto" ? montarSlm(n) : fam === "agente" ? `<div class="linha">${botao("data-aba=conversa", "fala", "Conversar", "principal")}${botao("data-abrir", "ajustar", n.aberta ? "Recolher" : "Abrir")}${botao("data-codigo", "codigo", "Código")}</div>${avisosHtml(n)}${secaoNucleo(n)}${camposHtml(n, extras)}${notaPrompt(n)}${fichaHtml(n)}` : fam === "equipe" ? equipeHtml(n, extras) : n.tipo === "membro" ? `${lugarHtml(n)}${camposHtml(n, extras)}` : camposHtml(n, extras)}${n.tipo === "lebre" ? notaCurta() : ""}${n.tipo === "codigo" ? trazidoHtml(n) : ""}${n.tipo === "memoria" ? memoria(n) : ""}${n.tipo === "conhecimento" ? conhecimento(n) : ""}
      ${fam && !["agente", "equipe", "texto"].includes(fam) ? secaoModelo(n) : ""}
      ${s && !s.falta && P.comSaida(n) ? `<div class="p-secao"><b>${esc(s.linha)}</b><div class="linha">${botao(`data-ver-saida="${n.id}"`, "comparar", "Ver resultado")}</div></div>` : ""}
      ${n.pai && fam === null && !P.conversa(P.no(n.pai)) && atual(n.pai) && P.caminho(n.pai).has(n.id) ? `<div class="linha">${botao("data-explorar-peca", "dentro", "Ver esta peça por dentro")}</div>` : ""}${ligacoes(n)}${acoes(n)}</div>`;
    ligar(corpo, n);
  }
  comuns(corpo);
  corpo.scrollTop = mesmo ? desce : 0;
  if (foco) document.getElementById(foco)?.focus({ preventScroll: true });
}
function comuns(c) {
  ligarDados(c);
  $$("[data-ir]", c).forEach((b) => { b.onclick = () => A.ir(b.dataset.ir); });
  $$("[data-remover]", c).forEach((b) => { b.onclick = A.remover; });
  $$("[data-novo]", c).forEach((b) => { b.onclick = () => A.acrescentar(b.dataset.novo); });
  $$("[data-aba]", c).forEach((b) => { b.onclick = () => A.aba(b.dataset.aba); });
  const q = (s, f) => { const b = $(s, c); if (b) b.onclick = () => f(b.dataset); };
  q("[data-galeria]", A.galeria); q("[data-manual]", A.manual); q("[data-explora]", (d) => A.explorar(d.explora)); q("[data-conversa]", (d) => { A.ir(d.conversa); A.aba("conversa"); });
}
function ligar(c, n) {
  const q = (s, f) => { const b = $(s, c); if (b) b.onclick = () => f(b); }, redesenha = () => { avisar("selecao"); };
  $(".p-nome", c).onchange = (e) => { const v = e.target.value.trim(); P.guardar(); if (v && v !== P.bloco(n).nome) n.nome = v; else delete n.nome; mudou(true); redesenha(); };
  $(".p-nome", c).onkeydown = (e) => { if (e.key === "Enter") e.target.blur(); };
  if (P.familia(n) === "texto") ligarSlm(c, n);
  if (P.familia(n) === "agente") ligarNucleo(c, n);
  if (P.conversa(n)) ligarEquipe(c, n, A);
  ligarTrazido(c, n, pintar);
  if (temGuia(n)) { ligarGuia(c); const s = slmDe(n), ex = $("[data-exemplos-do-agente]", c); if (ex && s) ex.onclick = () => tentar(() => exemplosDoAgente(ex.dataset.exemplosDoAgente, n)); } else if ("arquivo" in n.params && slmDe(n)) ligarConferencia(c, slmDe(n).id);
  ligarCampos(c, n, (k, v, refaz) => {
    if (n.tipo === "cap_texto" && ["partida", "base"].includes(k)) { tecnica(n, k, v); return; }
    if (n.tipo === "cap_equipe" && k === "forma") { if (v !== n.params.forma) { P.mudarForma(n.id, v); mudou(); redesenha(); } return; }
    if (k) { P.guardar(`${n.id}.${k}`); n.params[k] = v; mudou(); C.desenhar(); } if (refaz) pintar(); });
  $$("details.mais", c).forEach((d) => { d.ontoggle = () => { if (d.querySelector("[data-campo]")) extras = d.open; }; });
  $$("[data-trazer]", c).forEach((b) => { b.onclick = () => escolher(n); });
  const zona = $(".solta-aqui", c);
  if (zona) { zona.ondragover = (e) => { e.preventDefault(); zona.classList.add("alvo"); }; zona.ondragleave = () => zona.classList.remove("alvo"); zona.ondrop = (e) => { e.preventDefault(); zona.classList.remove("alvo"); trazer(n, [...e.dataTransfer.files]); }; }
  q("[data-codigo]", () => A.codigo(n.id)); q("[data-ver-dados]", () => A.abrirDados(n.id)); q("[data-sobre-lebre]", () => A.manual("lebre"));
  const ml = $(".metodos-lista", c); if (ml) ml.ontoggle = () => lembrar("metodos", ml.open);
  $$("[data-corta]", c).forEach((b) => { b.onclick = () => { P.guardar(); P.fios.splice(Number(b.dataset.corta), 1); mudou(); redesenha(); }; });
  $$("[data-ligar]", c).forEach((s) => { s.onchange = () => { if (s.value) A.ligar(...(s.dataset.ligar === "de" ? [s.value, n.id] : [n.id, s.value])); }; });
  q("[data-duplicar]", () => { P.duplicar(n.id); mudou(); redesenha(); });
  q("[data-abrir]", () => A.alternar(n.id)); q("[data-usar-fora]", () => A.usarFora(n.id));
  q("[data-treinar]", () => A.treinar(n.id)); q("[data-explorar]", () => A.explorar(n.id)); q("[data-explorar-peca]", () => A.explorar(n.pai, n.id));
  q("[data-pausar]", () => tentar(() => parar(n.id, false))); q("[data-descartar]", () => tentar(() => parar(n.id, true)));
  q("[data-ver-saida]", () => A.aba("resultado", n.id));
  q("[data-trocar]", (b) => { P.trocar(n.id, b.dataset.trocar); mudou(); redesenha(); }); q("[data-votar]", (b) => { P.votar(n.id, b.dataset.votar); mudou(); redesenha(); });
  const m = $("#p-metodo", c); if (m) m.onchange = () => { P.trocarMetodo(n.id, m.value); mudou(); redesenha(); };
  q("[data-testar]", () => tentar(async () => { testes[n.id] = { espera: true }; pintar(); try { await garantir(); const a = S.sit[n.id].assinatura; testes[n.id] = { a, l: await api(`${doModelo(n.id)}/testar`, { method: "POST" }) }; } catch (e) { delete testes[n.id]; throw e; } finally { if (P.sel === n.id) pintar(); } }));
  $$("[data-metodo]", c).forEach((b) => { b.onclick = () => { const a = P.aprendiz(n.id); if (a.tipo === b.dataset.metodo) return; P.trocarMetodo(a.id, b.dataset.metodo); mudou(); redesenha(); recado(`Agora o método é ${cat.blocos[b.dataset.metodo].nome}. Ctrl+Z volta.`); }; });
  const lista = n.tipo === "memoria" ? "itens" : "fatos";
  $$("[data-esquece]", c).forEach((b) => { b.onclick = () => { P.guardar(); n.params[lista].splice(Number(b.dataset.esquece), 1); mudou(); redesenha(); }; });
  const f = $("[data-anota],[data-fato]", c);
  if (f) f.onsubmit = (e) => { e.preventDefault(); const vs = $$("input", f).map((i) => i.value.trim()); if (vs.some((v) => !v)) { recado("Preencha antes de guardar."); return; } P.guardar(); n.params[lista].push(n.tipo === "memoria" ? vs[0] : vs); $$("input", f).forEach((i) => { i.value = ""; i.defaultValue = ""; }); mudou(); ultimo = null; redesenha(); $("[data-anota] input,[data-fato] input", el)?.focus(); };
  if ($("[data-custo]", c)) custoDe(n.id).then((k) => { const p = $("[data-custo]", c); if (p && k && P.sel === n.id) p.innerHTML = `<b>${num(k.parametros, 0)} parâmetros</b>${k.redes > 1 ? `, em um comitê de ${k.redes} redes que decidem juntas,` : ""} e um vocabulário de ${num(k.vocabulario, 0)} tokens. O treino deve levar cerca de ${duracao(k.segundos)}.`; }).catch((e) => { const p = $("[data-custo]", c); if (p) p.textContent = e.message; });
}
/* Durante o treino, só o que muda é atualizado. */
export function passo(cap) { const t = S.treinos[cap]; if (P.sel !== cap || !t) return; const p = $("[data-passos]", el); if (p) { p.textContent = `${t.passo} de ${t.total} passos`; const i = $(".p-secao .progresso i", el); if (i) i.style.width = `${(100 * t.passo) / Math.max(1, t.total)}%`; } }
export function montar(onde) {
  el = onde;
  el.insertAdjacentHTML("beforeend", '<div class="pn-corpo"></div>');
  /* Enquanto um controle deslizante está na mão, o painel não é refeito. */
  const corpo = $(".pn-corpo", el);
  corpo.addEventListener("pointerdown", (e) => { if (e.target.type === "range") { corpo.dataset.segura = "1"; addEventListener("pointerup", () => { delete corpo.dataset.segura; pintar(); }, { once: true }); } });
}
