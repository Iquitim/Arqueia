/* Modelos de tabela montados a partir das peças da cápsula. Cálculo REAL sobre pedidos fictícios. */
(() => {
  const T = ARQ.T, COLUNAS = [["km", "Distância", "km", 100], ["itens", "Itens", "itens", 12]];

  function pedidos() {
    let semente = 10;
    const u = () => { semente = (semente * 16807) % 2147483647; return semente / 2147483647; };
    return [...Array(480)].map(() => {
      const km = u() * 100, itens = u() * 12, risco = (km > 62 ? 0.75 : 0) + (itens > 7 && km > 25 ? 0.6 : 0) + 0.07;
      return { km, itens, atrasou: u() < Math.min(0.93, risco) };
    });
  }
  const TODOS = pedidos(), treino = TODOS.slice(0, 160), teste = TODOS.slice(160, 320), final = TODOS.slice(320);
  const parte = (ys) => (ys.length ? ys.reduce((a, y) => a + y, 0) / ys.length : 0), impureza = (ys) => { const q = parte(ys); return (2 * ys.reduce((a, y) => a + (y - q) ** 2, 0)) / (ys.length || 1); };

  function crescer(xs, ys, prof) {
    const folha = { p: parte(ys), n: ys.length };
    if (!prof || ys.length < 8 || folha.p === 0 || folha.p === 1) return folha;
    let melhor = null;
    for (let e = 0; e < xs[0].length; e++) {
      const vs = xs.map((x) => x[e]).sort((a, b) => a - b);
      for (let i = 3; i < vs.length - 3; i++) {
        const corte = (vs[i] + vs[i - 1]) / 2, a = [], b = [];
        xs.forEach((x, k) => (x[e] < corte ? a : b).push(ys[k]));
        const custo = (a.length * impureza(a) + b.length * impureza(b)) / ys.length;
        if (!melhor || custo < melhor.custo) melhor = { e, corte, custo };
      }
    }
    if (!melhor || melhor.custo > impureza(ys) - 1e-6) return folha;
    const lado = (sim) => { const k = xs.map((_, i) => i).filter((i) => (xs[i][melhor.e] >= melhor.corte) === sim); return crescer(k.map((i) => xs[i]), k.map((i) => ys[i]), prof - 1); };
    return { ...folha, ...melhor, sim: lado(true), nao: lado(false) };
  }
  const descer = (no, x, passos) => { while (no.sim) { const sim = x[no.e] >= no.corte; if (passos) passos.push({ e: no.e, corte: no.corte, sim }); no = sim ? no.sim : no.nao; } return no; };

  function rede(xs, ys, neuronios) {
    const r = T.sorteador(4), d = xs[0].length, W = { a: T.peso(d, neuronios, 1, r), b: T.peso(1, neuronios, 0.5, r), c: T.peso(neuronios, 2, 0.5, r), v: T.cheio(1, 2, 0) }, X = T.M(xs.length, d, Float32Array.from(xs.flat())), aj = T.ajustador(W, 0.03);
    const f = (x) => T.soma(T.mult(T.relu(T.soma(T.mult(x, W.a), W.b)), W.c), W.v);
    for (let i = 0; i < 350; i++) { T.surpresa(f(X), ys); T.voltar(); aj.passo(1 - (0.8 * i) / 350); }
    return (x) => T.semGravar(() => T.chances(f(T.M(1, d, Float32Array.from(x))), 0)[1]);
  }
  function linear(xs, ys) {
    const d = xs[0].length, w = new Array(d + 1).fill(0), f = (x) => 1 / (1 + Math.exp(-x.reduce((a, v, i) => a + v * w[i], w[d])));
    const maior = xs[0].map((_, i) => Math.max(...xs.map((x) => Math.abs(x[i])), 1e-6));
    for (let n = 0; n < 1500; n++) { const g = new Array(d + 1).fill(0); xs.forEach((x, k) => { const e = f(x) - ys[k]; x.forEach((v, i) => { g[i] += e * v; }); g[d] += e; }); g.forEach((v, i) => { w[i] -= (3 * v) / xs.length / (i < d ? maior[i] ** 2 : 1); }); }
    return f;
  }

  const APRENDE = {
    arvore(p, xs, ys) { const a = crescer(xs, ys, p.prof); return { p: (x) => descer(a, x).p, arvore: a }; },
    floresta(p, xs, ys) {
      const r = T.sorteador(21), as = [...Array(p.arvores)].map(() => { const k = xs.map(() => r.ate(xs.length)); return crescer(k.map((i) => xs[i]), k.map((i) => ys[i]), p.prof); });
      return { p: (x) => as.reduce((s, a) => s + descer(a, x).p, 0) / as.length };
    },
    vizinhos(p, xs, ys) { return { p: (x) => parte(xs.map((z, i) => [z.reduce((s, v, j) => s + (v - x[j]) ** 2, 0), ys[i]]).sort((a, b) => a[0] - b[0]).slice(0, p.k).map((q) => q[1])) }; },
    linear(p, xs, ys) { return { p: linear(xs, ys) }; },
    /* Cada árvore corrige o que sobrou de erro das anteriores. */
    boosting(p, xs, ys) {
      const s = (z) => 1 / (1 + Math.exp(-z)), as = [], F = new Array(ys.length).fill(0);
      for (let i = 0; i < p.rodadas; i++) { const a = crescer(xs, ys.map((y, k) => y - s(F[k])), 2); as.push(a); xs.forEach((x, k) => { F[k] += 0.8 * descer(a, x).p; }); }
      return { p: (x) => s(as.reduce((t, a) => t + 0.8 * descer(a, x).p, 0)) };
    },
    /* Compara o caso com o jeito típico de cada grupo, uma coluna por vez. */
    bayes(p, xs, ys) {
      const g = [0, 1].map((c) => { const l = xs.filter((_, i) => ys[i] === c), m = xs[0].map((_, j) => parte(l.map((x) => x[j]))); return { q: l.length / xs.length, m, v: m.map((u, j) => parte(l.map((x) => (x[j] - u) ** 2)) + 1e-6) }; });
      return { p: (x) => { const [a, b] = g.map((k) => Math.log(k.q + 1e-9) - x.reduce((t, z, j) => t + (z - k.m[j]) ** 2 / (2 * k.v[j]) + Math.log(k.v[j]) / 2, 0)); return 1 / (1 + Math.exp(a - b)); } };
    },
    redinha(p, xs, ys) { return { p: rede(xs, ys, p.neuronios) }; },
  };

  /* Percorre as peças em ordem. Cada uma entrega dados preparados ou uma chance de atraso. */
  function treinar(nos, fios) {
    const ordem = ARQ.ordenarPecas(nos, fios, "decisao"), v = {}, ys = treino.map((c) => (c.atrasou ? 1 : 0));
    for (const n of ordem) {
      const a = v[n.de[0]], p = n.params;
      if (n.tipo === "colunas") { const usa = COLUNAS.filter(([c]) => p[c]).map(([c]) => c); v[n.id] = { x: (c) => usa.map((k) => c[k]), nomes: usa, desfaz: (_, z) => z }; }
      else if (n.tipo === "escala") {
        const xs = treino.map(a.x), m = xs[0].map((_, i) => xs.reduce((s, x) => s + x[i], 0) / xs.length), d = xs[0].map((_, i) => Math.sqrt(xs.reduce((s, x) => s + (x[i] - m[i]) ** 2, 0) / xs.length) || 1);
        v[n.id] = { x: (c) => a.x(c).map((q, i) => (q - m[i]) / d[i]), nomes: a.nomes, desfaz: (i, z) => a.desfaz(i, z * d[i] + m[i]) };
      } else if (APRENDE[n.tipo]) { const m = APRENDE[n.tipo](p, treino.map(a.x), ys); v[n.id] = { ...m, p: (c) => m.p(a.x(c)), dados: a }; }
      else if (n.tipo === "votacao") { const ms = n.de.map((i) => v[i]); v[n.id] = { p: (c) => ms.reduce((s, m) => s + m.p(c), 0) / ms.length }; }
      else if (n.tipo === "decisao") v[n.id] = { p: a.p, corte: p.corte / 100 };
    }
    const fim = v[ordem.at(-1).id], erra = (cs) => cs.filter((c) => (fim.p(c) >= fim.corte) !== c.atrasou).length / cs.length;
    return { prever: fim.p, corte: fim.corte, pecas: v, erroTreino: erra(treino), erroTeste: erra(teste), erroFinal: erra(final), referencia: Math.min(parte(teste.map((c) => +c.atrasou)), 1 - parte(teste.map((c) => +c.atrasou))) };
  }
  /* Explica um caso quando há uma árvore só. */
  function caminho(modelo, caso) {
    const a = Object.values(modelo.pecas).filter((m) => m.arvore);
    if (a.length !== 1) return null;
    const passos = [], d = a[0].dados, folha = descer(a[0].arvore, d.x(caso), passos);
    return { n: folha.n, p: folha.p, passos: passos.map((q) => { const col = COLUNAS.find(([c]) => c === d.nomes[q.e]); return { texto: `${d.desfaz(q.e, q.corte).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} ${col[2]} ou mais?`, sim: q.sim }; }) };
  }
  /* Quando não há um caminho de perguntas: quanto a chance muda ao trocar cada coluna pelo valor típico. */
  function pesa(modelo, caso) {
    const p = modelo.prever(caso);
    return COLUNAS.map(([c, nome]) => { const tipico = [...treino].sort((a, b) => a[c] - b[c])[80][c]; return { nome, tipico, efeito: p - modelo.prever({ ...caso, [c]: tipico }) }; }).filter((q) => Math.abs(q.efeito) > 0.005);
  }
  ARQ.tabela = { COLUNAS, treino, teste, treinar, caminho, pesa, METODOS: Object.keys(APRENDE) };
})();
