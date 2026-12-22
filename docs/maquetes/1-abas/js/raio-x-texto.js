/* Raio X do SLM: a viagem de uma frase, da entrada ao palpite. Valores FICTÍCIOS. */
(() => {
  const { $, $$, esc, num } = ARQ;
  const FRASE = ["A", "menina", "guardou", "a", "semente", "no"];
  const CODIGOS = [17, 842, 2310, 5, 1977, 48];
  const ETAPAS = ["Pedaços", "Significado", "Atenção", "Camadas", "Palpite"];
  const st = { etapa: 0, treinado: true, alvo: 5, cabeca: 1, ousadia: 1, sorteios: {}, ultimo: null };

  /* 1. Pedaços */
  const pedacos = () => `<div class="cena"><div class="fichas">${FRASE.map((p, i) => `<div class="ficha" style="--i:${i}"><b>${p}</b><i></i><span>${CODIGOS[i]}</span></div>`).join("")}</div></div>`;

  /* 2. Significado: [palavra, grupo, x, y treinado, x, y antes] */
  const GRUPOS = { pessoas: "var(--cat-saida)", natureza: "var(--cat-entrada)", acoes: "var(--cat-processamento)", lugares: "var(--cat-representacao)" };
  const MAPA = [["menina", "pessoas", 120, 80, 510, 230], ["menino", "pessoas", 190, 52, 90, 150], ["avó", "pessoas", 165, 122, 350, 60], ["João", "pessoas", 80, 128, 250, 250],
    ["semente", "natureza", 500, 70, 140, 250], ["flor", "natureza", 560, 108, 420, 170], ["rio", "natureza", 455, 120, 60, 60], ["árvore", "natureza", 560, 44, 290, 130],
    ["guardou", "acoes", 130, 232, 570, 70], ["plantou", "acoes", 205, 262, 200, 90], ["abriu", "acoes", 85, 270, 450, 265], ["correu", "acoes", 215, 212, 340, 205],
    ["bolso", "lugares", 480, 222, 200, 190], ["casa", "lugares", 560, 250, 520, 140], ["quintal", "lugares", 455, 268, 130, 45], ["padaria", "lugares", 560, 204, 590, 270]];
  function significado() {
    const ponto = ([p, g, x, y, ax, ay]) => `<g class="palavra" style="transform:translate(${st.treinado ? x : ax}px,${st.treinado ? y : ay}px)"><circle r="${FRASE.includes(p) ? 9 : 6}" fill="${GRUPOS[g]}" stroke="var(--painel)" stroke-width="2"/><text y="-13" text-anchor="middle" class="${FRASE.includes(p) ? "forte" : ""}">${p}</text></g>`;
    const nomes = [["pessoas", 135, 22], ["natureza", 515, 16], ["ações", 150, 306], ["lugares", 515, 306]].map(([n, x, y]) => `<text x="${x}" y="${y}" text-anchor="middle" class="grupo" opacity="${st.treinado ? 1 : 0}">${n}</text>`).join("");
    return `<div class="cena"><div class="segmento" role="group" aria-label="Momento"><button data-treinado="0" aria-pressed="${!st.treinado}">Antes do treino</button><button data-treinado="1" aria-pressed="${st.treinado}">Depois do treino</button></div>
      <svg class="grafico" viewBox="0 0 650 314" role="img" aria-label="Mapa de palavras ${st.treinado ? "agrupadas por uso parecido" : "espalhadas ao acaso"}">${nomes}${MAPA.map(ponto).join("")}</svg></div>`;
  }

  /* 3. Atenção em arcos */
  const FIXOS = { "5-1": [0.03, 0.09, 0.41, 0.03, 0.36, 0.08], "5-2": [0.02, 0.05, 0.08, 0.12, 0.62, 0.11], "4-1": [0.06, 0.2, 0.47, 0.17, 0.1], "2-1": [0.12, 0.7, 0.18] };
  function pesos(i) {
    if (FIXOS[`${i}-${st.cabeca}`]) return FIXOS[`${i}-${st.cabeca}`];
    const w = FRASE.slice(0, i + 1).map((_, j) => 0.15 + ((i * 7 + j * 13 + st.cabeca * 11) % 10) / 9), s = w.reduce((a, b) => a + b, 0);
    return w.map((q) => q / s);
  }
  const X = (i) => 58 + i * 106;
  function atencao() {
    const w = pesos(st.alvo), base = 196;
    const arcos = w.map((q, j) => {
      const a = X(st.alvo), b = X(j), alto = 34 + Math.abs(a - b) * 0.3;
      const d = j === st.alvo ? `M${a - 12} ${base}C${a - 30} ${base - 52} ${a + 30} ${base - 52} ${a + 12} ${base}` : `M${a} ${base}C${a} ${base - alto} ${b} ${base - alto} ${b} ${base}`;
      return `<path class="arco" pathLength="1" d="${d}" stroke-width="${1.5 + q * 22}" opacity="${0.25 + q}" style="--i:${st.alvo - j}" data-dica="“${FRASE[st.alvo]}” olha para “${FRASE[j]}”: ${num(q * 100)}%"/>`;
    }).join("");
    const palavras = FRASE.map((p, i) => {
      const q = w[i] || 0, sel = i === st.alvo;
      return `<g class="alvo-palavra${sel ? " sel" : ""}" data-alvo="${i}" tabindex="0" role="button" aria-pressed="${sel}" aria-label="Ver para onde “${p}” olha"><rect x="${X(i) - 46}" y="${base}" width="92" height="38" rx="10" fill="color-mix(in oklab, var(--serie-1) ${Math.round(q * 85)}%, var(--painel-2))"/><text x="${X(i)}" y="${base + 25}" text-anchor="middle" style="${q > 0.5 ? "fill:#fff" : ""}">${p}</text><text class="pct" x="${X(i)}" y="${base + 56}" text-anchor="middle">${i <= st.alvo ? `${num(q * 100)}%` : "ainda não lida"}</text></g>`;
    }).join("");
    return `<div class="cena"><div class="linha"><span class="sec">Cabeça de atenção</span><div class="segmento" role="group" aria-label="Cabeça de atenção">${[1, 2, 3, 4].map((c) => `<button data-cabeca="${c}" aria-pressed="${c === st.cabeca}">${c}</button>`).join("")}</div></div>
      <svg class="grafico arcos" viewBox="0 0 650 262" role="group" aria-label="Atenção da palavra ${FRASE[st.alvo]}">${arcos}${palavras}</svg></div>`;
  }

  /* 4. Como o palpite muda a cada camada */
  const CAMADAS = [["Entrada", [["o", 12], ["a", 10], ["de", 9]]], ["Camada 1", [["chão", 17], ["rio", 13], ["o", 9]]], ["Camada 2", [["chão", 24], ["bolso", 18], ["rio", 14]]], ["Camada 3", [["bolso", 37], ["chão", 22], ["quintal", 12]]], ["Camada 4", [["bolso", 57], ["chão", 19], ["quintal", 13]]]];
  const camadas = () => `<div class="cena"><div class="andares">${CAMADAS.map(([n, ps], i) => `<div class="andar" style="--i:${i}"><b>${n}</b>${ps.map(([p, v], k) => `<div class="${k ? "" : "lider"}"><span>${p}</span><i style="--v:${v}%"></i><small>${v}%</small></div>`).join("")}</div>`).join('<span class="seta" aria-hidden="true">→</span>')}</div></div>`;

  /* 5. Palpite: a conversão de notas em chances é calculada de verdade */
  const NOTAS = [["bolso", 3.1], ["chão", 2], ["quintal", 1.6], ["rio", 1.1], ["cabelo", 0.2], ["trovão", -1.2]];
  ARQ.chances = (notas, t) => { const e = notas.map(([, s]) => Math.exp(s / t)), s = e.reduce((a, b) => a + b, 0); return e.map((q) => q / s); };
  function palpite() {
    const ps = ARQ.chances(NOTAS, st.ousadia), total = Object.values(st.sorteios).reduce((a, b) => a + b, 0);
    return `<div class="cena"><p class="frase-grande">A menina guardou a semente no <span class="lacuna">${st.ultimo || "…"}</span></p>
      <div class="campo" style="max-width:420px"><label for="ousadia"><span>Ousadia</span><output>${num(st.ousadia, 1)}</output></label><input id="ousadia" type="range" min="0.3" max="2.5" step="0.1" value="${st.ousadia}"><small>Baixa: quase sempre a mais provável. Alta: aceita palavras improváveis.</small></div>
      <div id="chances">${NOTAS.map(([p], i) => `<div class="barra-prob"><span>${p}</span><i style="width:${ps[i] * 100}%"></i><span class="mono">${num(ps[i] * 100)}%</span></div>`).join("")}</div>
      <div class="linha"><button class="botao principal" data-sortear="1">Escolher uma palavra</button><button class="botao" data-sortear="50">Escolher 50 vezes</button><span class="sec" id="contagem">${total ? `Em ${total} ${total === 1 ? "escolha" : "escolhas"}: ${Object.entries(st.sorteios).sort((a, b) => b[1] - a[1]).map(([p, n]) => `${p} ${n}`).join(" · ")}` : ""}</span></div></div>`;
  }
  function sortear(n) {
    const ps = ARQ.chances(NOTAS, st.ousadia);
    for (let k = 0; k < n; k++) {
      let r = Math.random(), i = 0;
      while (i < ps.length - 1 && r > ps[i]) r -= ps[i++];
      st.ultimo = NOTAS[i][0];
      st.sorteios[st.ultimo] = (st.sorteios[st.ultimo] || 0) + 1;
    }
  }

  const TEXTOS = [
    ["O texto vira números", "O modelo não lê letras. Ele recebe uma fila de pedaços, e cada pedaço tem um número no vocabulário.", "como a frase foi cortada e numerada.", "que o número tenha algum significado. Ele é só um endereço."],
    ["Palavras de uso parecido se aproximam", "Antes do treino, as palavras ficam espalhadas ao acaso. Aprendendo a prever textos, o modelo aproxima as que aparecem em situações parecidas.", "quais palavras o modelo usa de modo parecido.", "que o modelo saiba o que é uma menina ou uma semente. O mapa real tem muito mais que duas dimensões."],
    ["Cada palavra consulta as anteriores", "Clique em uma palavra. Arcos mais grossos indicam de onde ela trouxe mais informação. Ela nunca olha para a frente.", "quanto cada palavra anterior pesou nesta cabeça de atenção.", "que o modelo “entendeu” a frase, nem que essa palavra causou a resposta."],
    ["O palpite amadurece camada a camada", "No começo, o modelo arrisca palavras comuns. A cada camada, o contexto pesa mais e o palpite fica mais específico.", "qual seria o palpite se o modelo parasse naquela camada.", "que ele raciocine em etapas, como uma pessoa."],
    ["O modelo não responde: ele aposta", "Cada palavra possível recebe uma chance, e uma delas é escolhida. Por isso a mesma pergunta pode gerar textos diferentes.", "as chances de cada continuação e o efeito da ousadia.", "que a palavra mais provável seja verdadeira."],
  ];
  function matriz() {
    if (st.etapa !== 2) return "";
    return `<details><summary>Ver como tabela</summary><table><tbody>${pesos(st.alvo).map((w, j) => `<tr><td>${FRASE[j]}</td><td class="num">${num(w * 100)}%</td></tr>`).join("")}</tbody></table></details>`;
  }
  function pintar(el) {
    const [titulo, texto, mostra, nao] = TEXTOS[st.etapa];
    el.innerHTML = `${ARQ.trilho(ETAPAS, st.etapa)}<div class="duplo raio"><div class="cartao palco-raio"><div class="linha entre"><h2>${titulo}</h2><span class="selo estimado">${st.etapa === 4 ? "cálculo real, notas fictícias" : "valores fictícios"}</span></div>${[pedacos, significado, atencao, camadas, palpite][st.etapa]()}</div>
      <div class="pilha"><div class="cartao pilha"><p>${texto}</p>${matriz()}<div class="linha">${st.etapa ? `<button class="botao" data-passo="-1">Voltar</button>` : ""}${st.etapa < 4 ? `<button class="botao" data-passo="1">Próxima etapa: ${ETAPAS[st.etapa + 1]}</button>` : ""}</div></div>${ARQ.limites(mostra, nao)}</div></div>`;
    const ir = (i) => { st.etapa = i; if (document.body.contains(el)) pintar(el); else ARQ.pararRaioX(); };
    ARQ.ligarTrilho(el, ETAPAS.length, () => st.etapa, ir);
    $$("[data-passo]", el).forEach((b) => { b.onclick = () => { ARQ.pararRaioX(); ir(st.etapa + Number(b.dataset.passo)); const f = $(`[data-etapa="${st.etapa}"]`, el); if (f) f.focus(); }; });
    $$("[data-treinado]", el).forEach((b) => {
      b.onclick = () => {
        ARQ.pararRaioX();
        st.treinado = b.dataset.treinado === "1";
        $$("[data-treinado]", el).forEach((o) => o.setAttribute("aria-pressed", o === b));
        $$(".palavra", el).forEach((g, i) => { const m = MAPA[i]; g.style.transform = st.treinado ? `translate(${m[2]}px,${m[3]}px)` : `translate(${m[4]}px,${m[5]}px)`; });
        $$(".grupo", el).forEach((t) => t.setAttribute("opacity", st.treinado ? 1 : 0));
      };
    });
    $$("[data-cabeca]", el).forEach((b) => { b.onclick = () => { ARQ.pararRaioX(); st.cabeca = Number(b.dataset.cabeca); pintar(el); $(`[data-cabeca="${st.cabeca}"]`, el).focus(); }; });
    $$("[data-alvo]", el).forEach((g) => {
      const usar = () => { ARQ.pararRaioX(); st.alvo = Number(g.dataset.alvo); pintar(el); $(`[data-alvo="${st.alvo}"]`, el).focus(); };
      g.onclick = usar;
      g.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); usar(); } };
    });
    const o = $("#ousadia", el);
    if (o) o.oninput = () => {
      ARQ.pararRaioX();
      st.ousadia = Number(o.value); st.sorteios = {}; st.ultimo = null;
      $("output", o.parentElement).textContent = num(st.ousadia, 1);
      $("#contagem", el).textContent = ""; $(".lacuna", el).textContent = "…";
      const ps = ARQ.chances(NOTAS, st.ousadia);
      $$("#chances .barra-prob", el).forEach((b, i) => { $("i", b).style.width = `${ps[i] * 100}%`; $(".mono", b).textContent = `${num(ps[i] * 100)}%`; });
    };
    $$("[data-sortear]", el).forEach((b) => { b.onclick = () => { ARQ.pararRaioX(); sortear(Number(b.dataset.sortear)); pintar(el); $(`[data-sortear="${b.dataset.sortear}"]`, el).focus(); }; });
  }
  ARQ.familiasRaioX.slm = pintar;

  /* Usado pela vista de treino: chances que se concentram conforme o progresso. */
  ARQ.palpiteTreino = (q) => {
    const ps = ARQ.chances(NOTAS.map(([p, s]) => [p, s * Math.min(1, q * 1.3)]), 1);
    return `<p class="frase-grande">A menina guardou a semente no <span class="lacuna">?</span></p>${NOTAS.map(([p], i) => `<div class="barra-prob"><span>${esc(p)}</span><i style="width:${ps[i] * 100}%"></i><span class="mono">${num(ps[i] * 100)}%</span></div>`).join("")}`;
  };
})();
