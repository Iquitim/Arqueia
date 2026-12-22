/* Explorar o Transformer: o diagrama à esquerda, o que a peça escolhida faz no centro e o próximo token à direita. */
import { $, $$, api, esc, ic, lembrar, num, pct, plural, recado } from "../base.js";
import { P } from "../projeto.js";
import { barras, mostraPedaco, pintarFaixa } from "../graficos.js";
import { desenhar, mostrarPeca } from "./diagrama.js";
import { conta } from "./contas-texto.js";
import { controles, ligarControles, padrao, sobra } from "./amostragem.js";
import { criar } from "./midia.js";
import * as espaco from "./espaco.js";
import { comPrompt, promptDe } from "../prompt.js";

export const abas = (f) => (f.modelo.midia ? [["criar", "Criar", "Peça desenhos, sons ou vídeos novos"], ["ver", "Ver", "O que cada peça faz"], ["conta", "Conta", "A fórmula de cada peça, com números reais"], ["espaco", "Espaço", "O espaço vetorial: quem fica perto de quem"]] : [["ver", "Ver", "O que cada peça faz com a frase"], ["conta", "Conta", "A fórmula de cada peça, com números reais"], ["espaco", "Espaço", "O espaço vetorial: quem fica perto de quem"], ...(f.modelo.decisoes ? [] : [["escrever", "Escrever", "Peça textos ao modelo"]])]);
const FAIXA_ALTA = 18;

export async function montar(s) {
  const ps = s.m.pecas, at = ps.find((p) => p.tipo === "atencao");
  Object.assign(s, { fora: new Set(), peca: s.peca && ps.some((p) => p.id === s.peca) ? s.peca : (at || ps.find((p) => p.tipo === "embedding")).id, cabeca: {}, pos: null, am: padrao(1), passo: null, chaveFrase: `frase.${P.id}.${s.cap}` });
  s.midia = s.m.midia; s.fixo = !!(s.midia || s.m.decisoes); /* sem sorteio a ajustar: cria em outra aba, ou só decide */
  s.hexa = s.midia && s.midia.tipo !== "som" ? s.midia.livro.map((c) => `rgb(${c.map((x) => Math.round(Math.max(0, Math.min(255, x)))).join()})`) : null;
  s.tok = (i) => { const id = s.r.ids[i]; return s.hexa && id < s.hexa.length ? `<i class="tok-cor" style="background:${s.hexa[id]}"></i>` : mostraPedaco(s.r.pedacos[i]); };
  s.semente = 3; s.rotulo = 0; s.quantos = 30;
  s.escolher = (id) => { s.peca = id; if (!["ver", "conta"].includes(s.aba)) return; pintar(s); };
  s.ligar = async (id, liga) => { if (liga) s.fora.delete(id); else s.fora.add(id); s.peca = id; await calcular(s); $(`[data-liga="${id}"]`, s.el)?.focus({ preventScroll: true }); };
  s.pintar = () => pintar(s);
  s.frase = s.midia ? "" : lembrar(s.chaveFrase) || (await fraseDe(s.cap, s.f));
  if (!s.vivo) return;
  if (["criar", "escrever", "espaco"].includes(s.aba)) pintar(s); else { s.el.innerHTML = '<p class="ex-espera sec">Abrindo o modelo…</p>'; await calcular(s); }
}
/* Uma frase dos próprios dados é o melhor começo: o modelo só conhece aquele assunto. */
export async function fraseDe(cap, ficha) {
  const caso = ficha.medidas.pratica?.casos[0]?.comeco; if (caso) return caso;
  const f = P.fonteDe(cap);
  try { if (ficha.modelo.decisoes) { const l = (await api(`/projetos/${P.id}/dados/${f.params.arquivo}?tipo=decisoes`)).linhas.filter((q) => q[1] !== "Conversar").map((q) => q[0]), r = ficha.modelo.decisoes.rotulos.find((q) => q !== "Conversar"); return l.sort((a, b) => b.split(" ").length - a.split(" ").length)[0] || `quero ver ${r.toLowerCase()}`; } const p = await api(`/projetos/${P.id}/dados/${f.params.arquivo}?tipo=textos`), ls = p.tipo === "tabela" ? p.linhas.find((q) => q[1])?.[1] : null; if (ls) return ls; const l = p.comeco.split("\n").find((q) => q.split(" ").length > 6) || p.comeco; return l.split(" ").slice(0, 9).join(" "); } catch { return "Era uma vez"; }
}
const pedido = (s) => (s.midia ? { rotulo: s.rotulo, semente: s.semente, quantos: s.quantos, ...padrao() } : { texto: s.frase, ...s.am });
export async function calcular(s) {
  const vez = (s.vez = (s.vez || 0) + 1), x = { ...pedido(s), fora: [...s.fora] };
  if (!s.midia && !s.frase.trim()) return;
  const [r, inteiro] = await Promise.all([s.pede("olhar", x), s.fora.size ? s.pede("olhar", { ...x, fora: [] }) : null]);
  if (!r || !s.vivo || vez !== s.vez) return;
  s.r = r; s.inteiro = inteiro; s.n = r.ids.length;
  if (s.pos === null || s.pos >= s.n) s.pos = s.n - 1;
  await pintar(s);
}

/* ---------------------------------------------------------------- estrutura */
export async function pintar(s) {
  if (s.aba === "criar") { criar(s); return; }
  if (s.aba === "escrever") { escrever(s); return; }
  if (s.aba === "espaco") { if ($(".ex-espaco", s.el)) espaco.repintar(s); else await espaco.montar(s, pedido); return; }
  if (!s.r) { s.el.innerHTML = '<p class="ex-espera sec">Abrindo o modelo…</p>'; await calcular(s); return; }
  if (!$(".ex-texto", s.el)) {
    s.el.innerHTML = `<div class="ex-texto"><aside class="ex-diagrama" aria-label="Diagrama do modelo"></aside><section class="ex-centro"><div class="ex-frase"></div><div class="ex-pedacos"></div><p class="aviso-texto ex-aviso"></p><div class="ex-area"></div></section><aside class="ex-lado" aria-live="polite"></aside></div><div class="ex-visita oculto" role="status"></div>`;
    frase(s);
  }
  desenhar(s, $(".ex-diagrama", s.el));
  pedacos(s); lado(s);
  const p = s.m.pecas.find((q) => q.id === s.peca), a = $(".ex-area", s.el), vez = (s.vezP = (s.vezP || 0) + 1), h = Math.max(0, s.cabeca[p.id] ?? 0);
  const c = await s.pede("conta", { ...pedido(s), fora: [...s.fora], peca: p.id, pos: s.pos, cabeca: h });
  if (!c || !s.vivo || vez !== s.vezP) return;
  if (s.aba === "conta") conta(s, a, p, c); else ver(s, a, p, c);
}
function frase(s) {
  const c = $(".ex-frase", s.el);
  if (s.midia) {
    c.innerHTML = `<label class="linha junta">Um exemplo de <select class="curta" data-rot>${s.midia.rotulos.map((q, i) => `<option value="${i}" ${i === s.rotulo ? "selected" : ""}>${esc(q)}</option>`).join("")}</select></label><button class="botao" data-outro>${ic("refazer")}Criar outro</button><label class="linha junta campo-faixa">até o token <input type="range" min="4" max="48" value="${s.quantos}" data-q></label><button class="botao" data-visita>${ic("tocar")}Visita guiada</button>`;
    $("[data-rot]", c).onchange = (e) => { s.rotulo = Number(e.target.value); s.pos = null; calcular(s); }; $("[data-outro]", c).onclick = () => { s.semente += 1; s.pos = null; calcular(s); }; $("[data-q]", c).onchange = (e) => { s.quantos = Number(e.target.value); s.pos = null; calcular(s); };
  } else {
    c.innerHTML = `<label for="ex-frase">${s.m.decisoes ? "Pedido" : "Frase"}</label><input type="text" id="ex-frase" maxlength="1500" autocomplete="off" value="${esc(s.frase)}">${s.fixo ? "" : `<button class="botao" data-proximo>${ic("mais")}Escrever o próximo</button>`}<button class="botao" data-visita>${ic("tocar")}Visita guiada</button>`;
    let t; const i = $("#ex-frase", c);
    i.oninput = () => { s.frase = i.value; s.pos = null; lembrar(s.chaveFrase, s.frase); clearTimeout(t); t = setTimeout(() => calcular(s), 130); };
    if (!s.fixo) $("[data-proximo]", c).onclick = async () => { const r = await s.pede("escrever", { texto: s.frase, ...s.am, quantos: 1 }); if (!r) return; if (!r.texto || r.texto === "\n") { recado("O modelo decidiu terminar aqui."); return; } s.frase += r.texto; i.value = s.frase; i.scrollLeft = 1e5; s.pos = null; lembrar(s.chaveFrase, s.frase); calcular(s); };
  }
  $("[data-visita]", c).onclick = () => visitar(s, 0);
}
function pedacos(s) {
  const c = $(".ex-pedacos", s.el), des = s.midia ? [] : s.r.ids.filter((i) => i === 0);
  const rola = c.scrollLeft;
  c.innerHTML = s.r.ids.map((id, i) => `<button data-pos="${i}" aria-pressed="${i === s.pos}" class="${id === 0 && !s.midia ? "fora" : ""}" data-dica="Ver a partir deste token">${s.tok(i)}</button>`).join("");
  c.scrollLeft = rola; $('[aria-pressed="true"]', c)?.scrollIntoView({ block: "nearest", inline: "nearest" });
  $$("[data-pos]", c).forEach((b) => { b.onclick = () => { s.pos = Number(b.dataset.pos); pintar(s); }; });
  $(".ex-aviso", s.el).textContent = [des.length ? `Ele não conhece ${plural(des.length, "token", "tokens")} desta frase e lê como “?”.` : "", s.r.cortou && !s.midia ? `A frase é longa. Aqui aparecem os últimos ${s.n} tokens.` : ""].filter(Boolean).join(" ");
}
const itens = (s, l) => l.slice(0, 7).map(([t, p, i, antes]) => [s.hexa && i < s.hexa.length ? `cor ${i + 1}` : t, p, antes]);
const quantosFicam = (s) => (s.fixo ? "" : sobra(s.r.ficaram[s.pos], s.m.vocab, s.am));
function lado(s) {
  const c = $(".ex-lado", s.el), p = s.r.proximos[s.pos], q = s.inteiro?.proximos[s.pos], antes = q?.[0], agora = p[0], foi = antes && (p.find((x) => x[2] === antes[2])?.[1] ?? 0), certo = s.pos < s.n - 1;
  const nota = !antes ? "" : agora[2] !== antes[2] ? `<b>O palpite mudou de “${mostraPedaco(antes[0])}” para “${mostraPedaco(agora[0])}”.</b> Aqui, o que você desligou fazia falta.` : Math.abs(antes[1] - foi) < 0.05 ? "<b>Quase nada mudou.</b> Para esta frase, o resto do modelo dá conta sozinho." : `<b>“${mostraPedaco(antes[0])}” foi de ${pct(antes[1])} para ${pct(foi)}.</b> A peça ajuda, mas não decide sozinha.`;
  c.innerHTML = `<h3>Depois de “${s.tok(s.pos)}”, vem…</h3><div data-barras>${barras(itens(s, p), s.m.decisoes ? "largas" : "")}</div>${s.fixo ? "" : `<p class="sec" data-sobra>${quantosFicam(s)}</p>`}${certo ? `<p class="sec">Na frase, veio “${s.tok(s.pos + 1)}”.</p>` : ""}${nota ? `<div class="explica"><p>${nota}</p><button class="botao mini-b" data-religar>Religar tudo</button></div>` : ""}
    ${s.fixo ? "" : `<h3>Como ele escolhe</h3>${controles(s.am, s.m.vocab)}`}
    <details><summary>O que isto mostra e o que não prova</summary><p class="sec">Os números são os do modelo de verdade. Mas olhar muito para um token não prova que ele causou o palpite: para isso, desligue a peça e compare. Desligar também não é igual a treinar sem ela, porque as outras aprenderiam a compensar. Nada aqui altera o modelo salvo.</p></details>`;
  const r = $("[data-religar]", c); if (r) r.onclick = () => { s.fora.clear(); calcular(s); };
  if (s.fixo) return;
  let t; ligarControles(c, s.am, () => {
    clearTimeout(t);
    t = setTimeout(async () => {
      const n = await s.pede("olhar", { ...pedido(s), fora: [...s.fora] }), p2 = s.m.pecas.find((q2) => q2.id === s.peca);
      if (!n || !s.vivo || !$("[data-barras]", c)) return;
      s.r = n; $("[data-barras]", c).innerHTML = barras(itens(s, n.proximos[s.pos])); $("[data-sobra]", c).textContent = quantosFicam(s); desenhar(s, $(".ex-diagrama", s.el));
      if (p2.tipo === "proxima") { const k = await s.pede("conta", { ...pedido(s), fora: [...s.fora], peca: p2.id, pos: s.pos }), a = $(".ex-area", s.el); if (k && a && s.peca === p2.id && s.vivo) { if (s.aba === "conta") conta(s, a, p2, k); else ver(s, a, p2, k); } }
    }, 80);
  });
}

/* ---------------------------------------------------------------- ver */
const faixaDe = (s) => s.r.faixas.find((f) => f.id === s.peca);
/* Uma linha por token, uma coluna por número: o "pensamento" do modelo ao sair da peça. */
function saida(s, titulo = "O que sai daqui") {
  const f = faixaDe(s); if (!f) return "";
  const de = s.m.pecas.find((p) => p.id === s.peca).de[0], a = s.r.faixas.find((q) => q.id === de)?.palpites[s.pos], b = f.palpites[s.pos];
  return `${a ? `<div class="ex-antes"><span><small>Se parasse antes desta peça, diria</small><b>${mostraPedaco(a[0])}</b> ${pct(a[1])}</span>${ic("seta")}<span><small>Depois dela</small><b>${mostraPedaco(b[0])}</b> ${pct(b[1])}</span></div>` : ""}<h3>${titulo}</h3><div class="ex-faixas"><div class="ex-rot">${s.r.ids.map((_, i) => `<button data-pos="${i}" aria-pressed="${i === s.pos}">${s.tok(i)}</button>`).join("")}</div><canvas data-faixa style="height:${s.n * FAIXA_ALTA}px"></canvas></div><p class="sec">Cada linha é um token, e cada quadradinho, um dos ${s.r.d} números que o descrevem${s.r.d > 64 ? " (os 64 primeiros)" : ""}. <i class="quad" style="background:var(--serie-1)"></i> positivo, <i class="quad" style="background:var(--serie-2)"></i> negativo.</p>`;
}
function ligarSaida(s, el) {
  const f = faixaDe(s), c = $("[data-faixa]", el); if (c) pintarFaixa(c, f.sai.flat(), f.sai.length, f.sai[0].length);
  $$(".ex-area [data-pos]", s.el).forEach((b) => { b.onclick = () => { s.pos = Number(b.dataset.pos); pintar(s); }; });
}
const cab = (s, p, texto) => `<div class="ex-nome"><h3>${esc(s.nomes[p.id])}</h3>${P.bloco(p).tecnico ? `<small class="sec">${esc(P.bloco(p).tecnico)}</small>` : ""}</div><p class="ex-guia">${texto}</p>${s.fora.has(p.id) ? '<p class="nota-aviso">Esta peça está desligada: o que entra passa direto.</p>' : ""}`;
function ver(s, el, p, c) {
  const V = {
    tokenizador: () => `${cab(s, p, s.midia ? `${s.midia.tipo === "som" ? "O som foi cortado em fatias" : "A imagem foi cortada em quadradinhos"}, e cada um virou um número. O primeiro token diz o tipo pedido.` : `O modelo não lê letras nem ideias. Ele recebe <b>tokens</b>: a menor parte que ele lê, como uma palavra, um trecho de palavra ou um sinal. Cada token tem um número no vocabulário dele, de ${num(c.vocabulario, 0)}.`)}<div class="tokens">${s.r.ids.map((id, i) => `<span class="${id === 0 && !s.midia ? "fora" : ""}">${s.tok(i)}<small>${id}</small></span>`).join("")}</div>`,
    embedding: () => `${cab(s, p, `Cada token vira um vetor de ${s.r.d} números: o endereço dele no espaço vetorial. Ninguém escolheu esses números. Eles começam sorteados, e o treino os muda até tokens de uso parecido ficarem próximos.`)}<h3>Tokens mais próximos de “${s.tok(s.pos)}”</h3>${barras(c.parecidos.map(([t, q]) => [t, Math.max(0, q)]))}${saida(s, "O vetor de cada token")}<button class="botao" data-ver-espaco>${ic("espaco")}Ver no espaço vetorial</button>`,
    atencao: () => atencao(s, p, c),
    densa: () => { const l = c.depois_curva, a = l.filter((q) => Math.abs(q) > 0.05).length; return `${cab(s, p, "Aqui nenhum token olha para outro. Cada um passa sozinho por um grupo de neurônios, que acendem ou não conforme o que ele reuniu.")}<h3>${a} de ${l.length} neurônios acenderam para “${s.tok(s.pos)}”</h3>${neuronios(c)}${saida(s)}`; },
    vizinhanca: () => `${cab(s, p, `Mistura só os últimos ${c.janela} tokens, sempre com os mesmos pesos. O que está mais longe precisa chegar por outra peça.`)}<h3>Quanto veio de cada um</h3>${barras(c.partes.map((q, i) => [s.r.pedacos[s.pos - i] ?? "", q / (c.partes.reduce((a, b) => a + b, 0) || 1)]).filter((_, i) => s.pos - i >= 0))}${saida(s)}`,
    norma: () => `${cab(s, p, "Depois de muitas somas, os números podem crescer demais. Esta peça divide todos pela intensidade média, e o treino fica estável.")}<div class="ex-antes"><span><small>Intensidade antes</small><b>${num(c.norma.rms)}</b></span>${ic("seta")}<span><small>Depois</small><b>${num(Math.sqrt(c.sai.reduce((a, q) => a + q * q, 0) / c.sai.length))}</b></span></div>${saida(s)}`,
    somar: () => `${cab(s, p, `Soma ${p.de.map((q) => esc(s.nomes[q])).join(" e ")}, número por número. Assim, cada caminho pode cuidar de uma coisa.`)}${saida(s)}`,
    proxima: () => `${cab(s, p, `A lista final de “${s.tok(s.pos)}” é comparada com a de cada um dos ${num(c.forma[0], 0)} tokens do vocabulário. Quanto mais combinam, maior a nota, o <b>logit</b>. O <b>softmax</b> transforma as notas em chances.`)}${barras(c.itens.map(([t, q, , antes]) => [t, q, antes]))}<h3>O palpite em cada ponto</h3><div class="tokens">${s.r.ids.map((_, i) => `<span>${s.tok(i)}<small>→ ${mostraPedaco(s.r.diz[i])}</small></span>`).join("")}</div>`,
  };
  const d = el.scrollTop; el.innerHTML = V[p.tipo](); el.scrollTop = d;
  if (p.tipo === "atencao") ligarAtencao(s, el, p);
  ligarSaida(s, el);
  const ve = $("[data-ver-espaco]", el); if (ve) ve.onclick = () => $('[data-ex="espaco"]').click();
  const l = $(".ex-arcos", el), eu = l && $('[aria-pressed="true"]', l); if (eu) l.scrollLeft = eu.offsetLeft - l.clientWidth + eu.offsetWidth + 60;
}
function neuronios(c) { const a = c.antes_curva, b = c.depois_curva, W = 760, H = 120, m = Math.max(1e-9, ...a.map(Math.abs), ...b.map(Math.abs)), k = (H / 2 - 4) / m, w = W / a.length, r = (l, cor, op) => l.map((q, i) => `<rect x="${(i * w + w * 0.1).toFixed(1)}" width="${(w * 0.8).toFixed(1)}" y="${(q > 0 ? H / 2 - q * k : H / 2).toFixed(1)}" height="${Math.max(0.5, Math.abs(q) * k).toFixed(1)}" fill="${cor}" opacity="${op}"/>`).join(""); return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Neurônios antes e depois da curva">${r(a, "var(--borda-forte)", 0.35)}${r(b, "var(--serie-1)", 1)}<line class="grade-l" x1="0" x2="${W}" y1="${H / 2}" y2="${H / 2}"/></svg><div class="legenda"><span><i class="quad" style="background:var(--borda-forte);opacity:.5"></i>antes da curva</span><span><i class="quad" style="background:var(--serie-1)"></i>o que passou adiante</span></div>`; }

/* ---------------------------------------------------------------- atenção */
const pesos = (s, p) => { const at = faixaDe(s)?.atencao, h = s.cabeca[p.id] ?? -1; if (!at) return null; return h >= 0 ? at[h] : at[0].map((l, i) => l.map((_, j) => at.reduce((a, m) => a + m[i][j], 0) / at.length)); };
function atencao(s, p) {
  const texto = "Cada token olha para os anteriores e traz deles o que ajuda. Fio mais grosso: olhou mais. O futuro fica escondido, senão ele copiaria a resposta.", m = pesos(s, p), h = s.cabeca[p.id] ?? -1, n = s.n;
  if (!m) return cab(s, p, texto);
  const w = Math.max(44, Math.min(92, ($(".ex-area", s.el).clientWidth - 44) / n)), W = w * n, A = Math.min(190, 60 + n * 9), l = m[s.pos], x = (i) => (i + 0.5) * w, alto = (k) => A - 24 - ((A - 34) * 1.3 * k) / Math.max(8, n - 1), ord = l.map((q, i) => [i, q]).slice(0, s.pos + 1).sort((a, b) => b[1] - a[1]);
  const arcos = l.slice(0, s.pos + 1).map((q, i) => (q < 0.01 ? "" : i === s.pos ? `<circle cx="${x(i)}" cy="${A - 10}" r="${3 + q * 9}" class="arco" style="fill:var(--serie-1);opacity:${0.25 + q * 0.75}" data-dica="Olha ${pct(q)} para si mesmo"/>` : `<path class="arco" d="M${x(s.pos)} ${A}C${x(s.pos)} ${alto(s.pos - i)} ${x(i)} ${alto(s.pos - i)} ${x(i)} ${A}" style="stroke-width:${1 + q * 15};opacity:${0.2 + q * 0.8}" data-dica="Olha ${pct(q)} para “${esc(s.r.pedacos[i])}”"/>`)).join("");
  const imagem = s.hexa ? `<div><h3>Na imagem</h3><div class="ex-pix" style="grid-template-columns:repeat(${s.midia.lado},1fr)">${s.r.ids.slice(1).map((id, i) => `<i class="${i + 1 === s.pos ? "eu" : ""}" style="background:${s.hexa[id]};--o:${Math.min(1, (l[i + 1] || 0) * 4)}" data-dica="${pct(l[i + 1] || 0)}"></i>`).join("")}</div><p class="sec">Borda mais forte: olhou mais.</p></div>` : "";
  return `${cab(s, p, texto)}<div class="ex-cabecas"><button data-cab="-1" aria-pressed="${h < 0}"><canvas data-mini="-1"></canvas>Média</button>${faixaDe(s).atencao.map((_, i) => `<button data-cab="${i}" aria-pressed="${h === i}"><canvas data-mini="${i}"></canvas>Cabeça ${i + 1}</button>`).join("")}</div>
    <h3>“${s.tok(s.pos)}” olha mais para “${s.tok(ord[0][0])}”: ${pct(ord[0][1])}</h3><div class="rolavel ex-arcos"><div style="width:${W}px"><svg width="${W}" height="${A}" aria-hidden="true">${arcos}</svg><div class="linha-tok">${s.r.ids.map((_, i) => `<button data-pos="${i}" aria-pressed="${i === s.pos}" class="${i > s.pos ? "futuro" : ""}" style="width:${w - 6}px">${s.tok(i)}<small>${i > s.pos ? "escondido" : pct(l[i])}</small></button>`).join("")}</div></div></div>
    <div class="ex-dois">${imagem}<div><h3>Todos olhando para todos</h3><div class="ex-grade"><div class="ex-rot">${s.r.ids.map((_, i) => `<button data-pos="${i}" aria-pressed="${i === s.pos}">${s.tok(i)}</button>`).join("")}</div><canvas data-mapa style="height:${n * FAIXA_ALTA}px;width:${n * FAIXA_ALTA}px"></canvas></div><p class="sec">Linha: quem olha. Coluna: para quem. A metade vazia é o futuro. Clique em uma linha para segui-la.</p></div></div>${saida(s)}`;
}
function ligarAtencao(s, el, p) {
  const at = faixaDe(s)?.atencao; if (!at) return;
  const media = at[0].map((l, i) => l.map((_, j) => at.reduce((a, m) => a + m[i][j], 0) / at.length));
  $$("[data-mini]", el).forEach((c) => { const m = c.dataset.mini === "-1" ? media : at[c.dataset.mini]; pintarFaixa(c, m.flat(), s.n, s.n, 1); });
  const g = $("[data-mapa]", el); pintarFaixa(g, pesos(s, p).flat(), s.n, s.n, 1);
  g.onclick = (e) => { s.pos = Math.max(0, Math.min(s.n - 1, Math.floor((e.offsetY / g.clientHeight) * s.n))); pintar(s); };
  $$("[data-cab]", el).forEach((b) => { b.onclick = () => { s.cabeca[p.id] = Number(b.dataset.cab); pintar(s); }; });
}

/* ---------------------------------------------------------------- escrever */
function escrever(s) {
  s.textos ||= []; s.quantos2 ||= 60; s.am2 ||= padrao();
  s.el.innerHTML = `<div class="ex-escrever"><section class="pilha"><p class="ex-guia">Dê o começo, e o modelo continua. Ele escreve sobre o que estudou, e não responde perguntas sobre outros assuntos. ${comPrompt(s.cap)}</p><div class="campo"><label for="es-t">Começo</label><textarea id="es-t" rows="4">${esc(s.frase)}</textarea></div>${controles(s.am2, s.m.vocab)}<div class="campo"><label for="es-q"><span>Tamanho máximo</span><output>${s.quantos2} tokens</output></label><input type="range" id="es-q" min="5" max="400" step="5" value="${s.quantos2}"></div><button class="botao principal" data-vai>${ic("tocar")}Escrever</button></section><section class="pilha" data-textos aria-live="polite"></section></div>`;
  const lista = () => { $("[data-textos]", s.el).innerHTML = s.textos.map((t) => `<div class="escrito"><p><span class="sec">${esc(t.comeco)}</span><b>${esc(t.texto || " (terminou aqui)")}</b></p>${t.desconhecidas?.length ? `<p class="aviso-texto">Não conhece: ${esc(t.desconhecidas.join(", "))}.</p>` : ""}</div>`).join("") || '<p class="sec">Os textos aparecem aqui, do mais novo para o mais antigo.</p>'; };
  $("#es-t", s.el).oninput = (e) => { s.frase = e.target.value; s.r = null; lembrar(s.chaveFrase, s.frase); };
  ligarControles(s.el, s.am2); $("#es-q", s.el).oninput = (e) => { s.quantos2 = Number(e.target.value); $("output", e.target.parentElement).textContent = `${s.quantos2} tokens`; };
  $("[data-vai]", s.el).onclick = async (e) => { const b = e.currentTarget; b.disabled = true; const r = await s.pede("escrever", { texto: s.frase, ...s.am2, quantos: s.quantos2, prompt: promptDe(s.cap) }); b.disabled = false; if (r && s.vivo) { s.textos.unshift(r); lista(); } };
  lista();
}

/* ---------------------------------------------------------------- visita guiada, com os números desta frase */
function roteiro(s) {
  const ps = s.m.pecas, ach = (t) => ps.find((p) => p.tipo === t), ats = ps.filter((p) => p.tipo === "atencao"), n = s.n - 1, ult = s.tok(n), l = [];
  const forte = (p) => { const at = s.r.faixas.find((f) => f.id === p.id).atencao, m = at[0][n].map((_, j) => at.reduce((a, h) => a + h[n][j], 0) / at.length), j = m.indexOf(Math.max(...m)); return [s.tok(j), pct(m[j])]; };
  l.push([ach("tokenizador"), "Tudo vira tokens", `Token é a menor parte que o modelo lê. Esta frase tem ${s.n}, e cada um tem um número no vocabulário.`], [ach("embedding"), "Cada token vira um vetor", "É o embedding: uma lista de números, mostrada em cores, que diz onde o token fica no espaço vetorial. Quem é usado de modo parecido fica próximo."]);
  if (ats[0]) { const [q, w] = forte(ats[0]); l.push([ats[0], "Os tokens olham para trás", `Siga os fios. Aqui, “${ult}” olha mais para “${q}”: ${w}. É assim que ele busca o que importa, mesmo longe.`]); }
  if (ach("densa")) l.push([ach("densa"), "Cada um pensa sozinho", "Depois de reunir informação, cada token passa pela rede densa, o feed-forward. Compare o palpite de antes e o de depois dela."]);
  if (ats.length > 1) { const [q, w] = forte(ats.at(-1)); l.push([ats.at(-1), "Tudo se repete, mais fundo", `Agora as listas já carregam o que foi reunido antes. Nesta camada, “${ult}” olha mais para “${q}”: ${w}.`]); }
  l.push([ach("proxima"), "Sai uma chance para cada token", `O favorito é “${mostraPedaco(s.r.diz[n])}”, com ${pct(s.r.proximos[n][0][1])}. ${s.m.decisoes ? "Depois do sinal →, o token é a decisão: cada opção do agente é um token." : "Ele sorteia um, conforme a temperatura, junta à frase e recomeça. É assim que nasce um texto inteiro."}`], [ats[0] || ach("densa"), "Agora é com você", "Desligue uma peça na chave ao lado dela e veja o palpite mudar. Depois abra a aba Conta, para ver a fórmula com os mesmos números."]);
  return l.filter((q) => q[0]);
}
async function visitar(s, i) {
  const v = $(".ex-visita", s.el), sair = () => { s.passo = null; v.classList.add("oculto"); };
  if (i < 0) { sair(); return; }
  if (i === 0) { s.fora.clear(); s.pos = null; s.cabeca = {}; if (s.aba !== "ver") { s.aba = "ver"; $$("[data-ex]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.ex === "ver")); } await calcular(s); }
  const l = roteiro(s); if (i >= l.length) { sair(); return; }
  s.passo = i; s.peca = l[i][0].id; s.pos = s.n - 1; pintar(s); mostrarPeca($(".ex-diagrama", s.el), s.peca);
  const fim = i === l.length - 1;
  v.classList.remove("oculto");
  v.innerHTML = `<div><small>${i + 1} de ${l.length}</small><h3>${l[i][1]}</h3><p>${l[i][2]}</p></div><div class="linha junta">${i ? '<button class="botao" data-ant>Anterior</button>' : ""}<button class="botao principal" data-seg>${fim ? "Explorar" : "Próximo"}</button>${fim ? "" : '<button class="botao leve" data-sai>Sair</button>'}</div>`;
  const q = (a, f) => { const b = $(a, v); if (b) b.onclick = f; }; q("[data-ant]", () => visitar(s, i - 1)); q("[data-seg]", () => visitar(s, fim ? -1 : i + 1)); q("[data-sai]", sair);
  $("[data-seg]", v).focus({ preventScroll: true });
}
export function escapar(s) { if (s.passo === null || s.passo === undefined) return false; visitar(s, -1); return true; }
export function tecla(s, e) { if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || !s.r || !["ver", "conta"].includes(s.aba)) return; const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; if (s.passo !== null) visitar(s, Math.max(0, s.passo + d)); else { s.pos = Math.max(0, Math.min(s.n - 1, s.pos + d)); pintar(s); } }
