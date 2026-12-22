/* Modelo de texto montado a partir das peças da cápsula. O treino é REAL, em miniatura. */
(() => {
  const T = ARQ.T;

  /* Textos próprios: historinhas geradas por molde, com relações que o modelo pode descobrir. */
  function historias() {
    const r = T.sorteador(7), um = (l) => l[r.ate(l.length)];
    const nomes = ["Ana", "Bia", "Caio", "Davi", "Eva", "Iara", "Leo", "Nina"];
    const bichos = [["gato", "leite"], ["cachorro", "osso"], ["coelho", "cenoura"], ["passarinho", "semente"], ["macaco", "banana"], ["cavalo", "capim"]];
    const lugares = ["jardim", "quintal", "parque", "bosque", "rio"], fim = ["feliz", "contente", "aliviado"];
    const vistas = new Set();
    while (vistas.size < 620) {
      const n = um(nomes), [b, c] = um(bichos), l = um(lugares), outro = um(nomes.filter((x) => x !== n));
      vistas.add([
        `${n} tem um ${b}. O ${b} gosta de ${c}.`,
        um([`Um dia, o ${b} fugiu para o ${l}.`, `De manhã, o ${b} correu para o ${l}.`]),
        um([`${n} procurou o ${b} no ${l}.`, `${n} chamou ${outro} e os dois foram ao ${l}.`]),
        um([`${n} levou ${c} e o ${b} voltou.`, `O ${b} viu ${c} e voltou para ${n}.`]),
        um([`O ${b} ficou ${um(fim)}.`, `No fim, ${n} abraçou o ${b}.`]),
      ].join(" "));
    }
    return [...vistas].join("\n");
  }

  /* Corte do texto em pedaços. "palavra" usa palavras inteiras, e "letra" usa cada letra. */
  const partir = (t, modo) => (modo === "letra" ? [...t] : t.match(/[\p{L}\d]+|[^\s\p{L}\d]/gu) || []);
  function dicionario(texto, modo) {
    const conta = new Map();
    for (const p of partir(texto.replace(/\n/g, modo === "letra" ? " " : " "), modo)) conta.set(p, (conta.get(p) || 0) + 1);
    const lista = ["¶", "?", ...[...conta].sort((a, b) => b[1] - a[1]).slice(0, 398).map(([p]) => p)], ids = new Map(lista.map((p, i) => [p, i])), soltos = new Map();
    lista.forEach((p, i) => { if (!soltos.has(p.toLowerCase())) soltos.set(p.toLowerCase(), i); });
    const id = (p) => ids.get(p) ?? soltos.get(p.toLowerCase()) ?? 1;
    return {
      lista, modo, conta, conhece: (p) => ids.has(p) || soltos.has(p.toLowerCase()), codificar: (t) => partir(t, modo).map(id), partir: (t) => partir(t, modo),
      juntar: (is) => { const ps = is.map((i) => (i === 0 ? "" : lista[i])); return modo === "letra" ? ps.join("") : ps.join(" ").replace(/ ([.,!?;:])/g, "$1"); },
    };
  }

  /* Ordem de cálculo das peças, da entrada para a saída. */
  function ordenar(nos, fios) {
    const saida = nos.find((n) => n.tipo === "proxima"), feitos = new Set(), ordem = [];
    const entradas = (id) => fios.filter((f) => f.para === id).map((f) => f.de);
    (function visitar(id) { if (feitos.has(id)) return; feitos.add(id); entradas(id).forEach(visitar); ordem.push(nos.find((n) => n.id === id)); })(saida.id);
    return ordem.map((n) => ({ ...n, de: entradas(n.id) }));
  }
  function criarPesos(ordem, vocab, contexto, semente) {
    const r = T.sorteador(semente), W = {}, larguras = {};
    for (const n of ordem) {
      const p = n.params, d = larguras[n.id] = n.tipo === "embedding" ? p.d : larguras[n.de[0]];
      const normal = (x) => { W[`${n.id}.${x}g`] = T.cheio(1, d, 1); W[`${n.id}.${x}v`] = T.cheio(1, d, 0); };
      if (n.tipo === "embedding") { W[`${n.id}.e`] = T.peso(vocab, d, 0.08, r); if (p.posicao) W[`${n.id}.p`] = T.peso(contexto, d, 0.04, r); }
      if (n.tipo === "atencao") { normal("n"); for (const x of "qkv") W[`${n.id}.${x}`] = T.peso(d, d, 1 / Math.sqrt(d), r); W[`${n.id}.o`] = T.peso(d, d, 0.4 / Math.sqrt(d), r); }
      if (n.tipo === "densa") { normal("n"); W[`${n.id}.a`] = T.peso(d, d * p.expansao, 1 / Math.sqrt(d), r); W[`${n.id}.b`] = T.cheio(1, d * p.expansao, 0); W[`${n.id}.c`] = T.peso(d * p.expansao, d, 0.4 / Math.sqrt(d * p.expansao), r); }
      if (n.tipo === "vizinhanca") { normal("n"); W[`${n.id}.w`] = T.peso(p.janela, d, 0.3, r); W[`${n.id}.o`] = T.peso(d, d, 0.4 / Math.sqrt(d), r); }
      if (n.tipo === "norma") normal("n");
      if (n.tipo === "proxima") W[`${n.id}.s`] = T.peso(d, vocab, 0.5 / Math.sqrt(d), r);
    }
    return W;
  }
  /* `op.fora`: peças ou cabeças desligadas ("id" ou "id:cabeça"). `op.rastro`: guarda o que passou em cada peça. */
  function calcular(m, ids, lote, op = {}) {
    const W = m.pesos, t = ids.length / lote, valor = { }, fora = op.fora || new Set();
    for (const n of m.ordem) {
      const w = (x) => W[`${n.id}.${x}`], a = valor[n.de[0]], p = n.params, marca = {};
      let s = a;
      if (n.tipo === "embedding") {
        s = T.busca(ids, w("e"));
        if (p.posicao) s = T.soma(s, T.busca(Array.from(ids, (_, i) => i % t), w("p")));
      } else if (fora.has(n.id) && ["atencao", "densa", "vizinhanca"].includes(n.tipo)) s = a;
      else if (n.tipo === "atencao") {
        const x = T.norma(a, w("ng"), w("nv")), q = T.mult(x, w("q")), k = T.mult(x, w("k")), v = T.mult(x, w("v"));
        const cabecas = new Set([...fora].filter((f) => f.startsWith(`${n.id}:`)).map((f) => Number(f.split(":")[1])));
        const r = T.mult(T.atencao(q, k, v, lote, t, p.cabecas, cabecas, op.rastro ? marca : null), w("o"));
        s = p.atalho ? T.soma(a, r) : r;
      } else if (n.tipo === "densa") { const r = T.mult(T.relu(T.soma(T.mult(T.norma(a, w("ng"), w("nv")), w("a")), w("b"))), w("c")); s = p.atalho ? T.soma(a, r) : r; }
      else if (n.tipo === "vizinhanca") { const r = T.mult(T.vizinhanca(T.norma(a, w("ng"), w("nv")), w("w"), lote, t), w("o")); s = p.atalho ? T.soma(a, r) : r; }
      else if (n.tipo === "norma") s = T.norma(a, w("ng"), w("nv"));
      else if (n.tipo === "somar") s = n.de.slice(1).reduce((x, y) => T.soma(x, valor[y]), a);
      else if (n.tipo === "proxima") s = T.mult(a, w("s"));
      valor[n.id] = s;
      if (op.rastro) op.rastro[n.id] = { saida: s, ...marca };
    }
    return valor[m.saida];
  }

  const contar = (W) => Object.values(W).reduce((a, p) => a + p.d.length, 0);
  function montar(nos, fios, texto, semente = 1) {
    const ordem = ordenar(nos, fios), tk = ordem.find((n) => n.tipo === "tokenizador").params, dic = dicionario(texto, tk.modo);
    const m = { ordem, dic, contexto: tk.contexto, saida: ordem.at(-1).id };
    m.pesos = criarPesos(ordem, dic.lista.length, tk.contexto, semente);
    m.parametros = contar(m.pesos);
    return m;
  }

  /* Separa histórias para estudo e para a prova, e mede a referência: olhar só o pedaço anterior. */
  function preparar(m, texto) {
    const linhas = texto.split(/\n+/).filter((l) => l.trim()), blocos = linhas.length >= 20 ? linhas : texto.match(/[^.!?]+[.!?]*/g) || [texto];
    const estudo = [], prova = [], inicios = [];
    blocos.forEach((l, i) => { const ids = [...m.dic.codificar(l.trim()), 0], alvo = i % 10 === 9 ? prova : estudo; if (alvo === estudo) inicios.push(estudo.length); alvo.push(...ids); });
    const V = m.dic.lista.length, pares = new Map(), total = new Float32Array(V);
    for (let i = 1; i < estudo.length; i++) { const k = estudo[i - 1] * V + estudo[i]; pares.set(k, (pares.get(k) || 0) + 1); total[estudo[i - 1]]++; }
    let e = 0, certos = 0;
    const melhor = new Map();
    for (const [k, n] of pares) { const a = Math.floor(k / V); if (!melhor.has(a) || n > melhor.get(a)[1]) melhor.set(a, [k % V, n]); }
    for (let i = 1; i < prova.length; i++) { const a = prova[i - 1]; e -= Math.log(((pares.get(a * V + prova[i]) || 0) + 0.05) / (total[a] + 0.05 * V)); if ((melhor.get(a) || [])[0] === prova[i]) certos++; }
    return { estudo, prova, inicios, referencia: e / (prova.length - 1), refAcerto: certos / (prova.length - 1) };
  }
  /* A prova tem duas partes: a de ajuste, vista a cada treino, e a final, guardada para o fim. */
  function avaliar(m, dados, final) {
    const t = m.contexto, todas = Math.floor((dados.prova.length - 1) / t), meio = Math.min(24, Math.ceil(todas / 2)), pula = final ? meio : 0, n = final ? Math.min(24, todas - meio) : meio;
    if (!n) return null;
    const ids = [], alvos = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < t; j++) { ids.push(dados.prova[(i + pula) * t + j]); alvos.push(dados.prova[(i + pula) * t + j + 1]); }
    return T.semGravar(() => T.surpresa(calcular(m, ids, n), alvos));
  }
  /* Cada chamada a passo() é um passo real de aprendizado. */
  function treinador(m, texto, passos, semente = 1) {
    const dados = preparar(m, texto), r = T.sorteador(semente + 99), aj = T.ajustador(m.pesos, 0.006), t = m.contexto, lote = 12;
    let n = 0;
    if (dados.estudo.length < t * 4 || !avaliar(m, dados)) throw new Error("O texto é curto demais para este contexto. Cole mais texto ou diminua o contexto.");
    return {
      dados, passos, feitos: () => n,
      passo() {
        const ids = [], alvos = [], max = dados.estudo.length - t - 1;
        for (let b = 0; b < lote; b++) { const i = Math.min(max, r.u() < 0.6 ? dados.inicios[r.ate(dados.inicios.length)] : r.ate(max)); for (let j = 0; j < t; j++) { ids.push(dados.estudo[i + j]); alvos.push(dados.estudo[i + j + 1]); } }
        const e = T.surpresa(calcular(m, ids, lote), alvos);
        T.voltar();
        aj.passo(Math.min(1, (n + 1) / 20) * (1 - 0.85 * (n / passos)));
        n++;
        return e;
      },
      avaliar: () => avaliar(m, dados), avaliarFinal: () => avaliar(m, dados, true),
    };
  }
  /* Roda uma frase e guarda tudo o que passou por dentro. */
  function observar(m, ids, fora) {
    const rastro = {}, corte = ids.slice(-m.contexto);
    const s = T.semGravar(() => calcular(m, corte, 1, { fora, rastro }));
    return { ids: corte, rastro, saida: s, chances: (ousadia) => T.chances(s, corte.length - 1, ousadia) };
  }
  /* O palpite se o cálculo parasse nesta peça: usa a mesma saída do modelo. */
  function palpiteEm(m, obs, id, onde = obs.ids.length - 1) {
    const fim = m.ordem.at(-1), antes = m.ordem.find((n) => n.id === fim.de[0]), x = obs.rastro[id].saida;
    return T.semGravar(() => T.chances(T.mult(antes.tipo === "norma" ? T.norma(x, m.pesos[`${antes.id}.ng`], m.pesos[`${antes.id}.nv`]) : x, m.pesos[`${fim.id}.s`]), onde));
  }
  function escrever(m, inicio, quantos, ousadia, sorte = Math.random, fora) {
    const ids = m.dic.codificar(inicio), novos = [];
    if (!ids.length) ids.push(0);
    for (let i = 0; i < quantos; i++) {
      const p = observar(m, [...ids, ...novos], fora).chances(Math.max(0.05, ousadia));
      let u = sorte(), j = 0;
      while (j < p.length - 1 && (u -= p[j]) > 0) j++;
      if (j === 0) break;
      novos.push(j);
    }
    return m.dic.juntar(novos);
  }
  ARQ.slm = { historias, montar, treinador, observar, palpiteEm, escrever, dicionario, contar };
})();
