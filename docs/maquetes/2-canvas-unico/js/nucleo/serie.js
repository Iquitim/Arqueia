/* Previsão de séries montada a partir das peças. Cálculo REAL sobre uma demanda fictícia. */
(() => {
  /* Ordem das peças, da entrada para a saída. Usada por tabela e série. */
  ARQ.ordenarPecas = (nos, fios, final) => {
    const feitos = new Set(), ordem = [], de = (id) => fios.filter((f) => f.para === id).map((f) => f.de);
    (function ir(id) { if (feitos.has(id)) return; feitos.add(id); de(id).forEach(ir); ordem.push({ ...nos.find((n) => n.id === id), de: de(id) }); })(nos.find((n) => n.tipo === final).id);
    return ordem;
  };
  const DIAS = 120, SUSTO = 45, MUDANCA = 75, AQUECE = 21, FINAL = 96, r = ARQ.T.sorteador(12), SEMANA = [-22, -8, 2, 6, 12, 30, -20];
  const real = [...Array(DIAS)].map((_, i) => Math.round((i < MUDANCA ? 210 : 258) + SEMANA[i % 7] + r.normal() * 6 + (i === SUSTO ? 62 : 0)));
  const media = (l) => l.reduce((a, b) => a + b, 0) / l.length;

  /* Cada método vê só o passado: a previsão do dia i usa apenas os dias anteriores. */
  const METODOS = {
    ultimo: (y) => ({ prev: [...Array(DIAS + 1)].map((_, i) => (i ? y[i - 1] : y[0])) }),
    media: (y, p) => ({ prev: [...Array(DIAS + 1)].map((_, i) => (i ? media(y.slice(Math.max(0, i - p.janela), i)) : y[0])) }),
    suave: (y, p) => { let n = y[0]; const prev = [n]; for (let i = 0; i < DIAS; i++) { n += (p.velocidade / 100) * (y[i] - n); prev.push(n); } return { prev }; },
    semana: (y) => ({ prev: [...Array(DIAS + 1)].map((_, i) => y[i - 7] ?? y[0]) }),
    tendencia: (y, p) => { let n = y[0], t = 0; const prev = [n]; for (let i = 0; i < DIAS; i++) { const a = n; n = 0.3 * y[i] + 0.7 * (n + t); t = (p.embalo / 100) * (n - a) + (1 - p.embalo / 100) * t; prev.push(n + t); } return { prev }; },
    /* Aprende, só com o passado, quanto pesam ontem, anteontem e o mesmo dia da semana anterior. */
    autorreg: (y) => {
      const A = [...Array(4)].map((_, i) => [...Array(5)].map((__, j) => (i === j ? 2 : 0))), prev = [], olha = (i) => [y[i - 1] / 100, y[i - 2] / 100, y[i - 7] / 100, 1];
      for (let i = 0; i <= DIAS; i++) {
        if (i < 8) { prev.push(y[Math.max(0, i - 1)]); } else {
          const G = A.map((l) => [...l]);
          for (let c = 0; c < 4; c++) for (let l = 0; l < 4; l++) if (l !== c) { const f = G[l][c] / G[c][c]; for (let k = c; k < 5; k++) G[l][k] -= f * G[c][k]; }
          prev.push(100 * olha(i).reduce((s, x, k) => s + (x * G[k][4]) / G[k][k], 0));
        }
        if (i >= 7 && i < DIAS) { const x = olha(i); for (let a = 0; a < 4; a++) { for (let b = 0; b < 4; b++) A[a][b] += x[a] * x[b]; A[a][4] += (x[a] * y[i]) / 100; } }
      }
      return { prev };
    },
    /* O copo enche com erros grandes e seguidos. Só ao transbordar o nível muda. Regra SIMPLIFICADA, inspirada na ideia da LEBRE. */
    provas: (y, p) => {
      let n = media(y.slice(0, 7)), copo = 0;
      const prev = [n], copos = [], trocas = [];
      for (let i = 0; i < DIAS; i++) {
        copo = i < 14 ? 0 : Math.max(0, copo + (Math.abs(y[i] - n) - 15) / 10);
        copos.push(Math.min(1, copo / p.rigor));
        if (i < 14) n = media(y.slice(0, i + 1));
        else if (copo >= p.rigor) { n = media(y.slice(i - 2, i + 1)); trocas.push(i); copo = 0; }
        prev.push(n);
      }
      return { prev, copos, trocas };
    },
  };
  function treinar(nos, fios) {
    const v = {}, ordem = ARQ.ordenarPecas(nos, fios, "prever");
    for (const n of ordem) {
      const a = v[n.de[0]] || { y: real, volta: new Array(DIAS + 1).fill(0) };
      if (n.tipo === "historico") v[n.id] = a;
      else if (n.tipo === "ciclo") {
        const d = n.params.dias, desvio = a.y.map((q, i) => (i >= d ? q - media(a.y.slice(i - d + 1, i + 1)) : null));
        const parte = [...Array(DIAS + 1)].map((_, i) => { const l = []; for (let j = i - d; j >= d; j -= d) l.push(desvio[j]); return l.length ? media(l.slice(0, 6)) : 0; });
        v[n.id] = { y: a.y.map((q, i) => q - parte[i]), volta: a.volta.map((q, i) => q + parte[i]) };
      } else if (METODOS[n.tipo]) { const m = METODOS[n.tipo](a.y, n.params); v[n.id] = { ...m, prev: m.prev.map((q, i) => q + a.volta[i]) }; }
      else if (n.tipo === "votacao") { const ms = n.de.map((i) => v[i]); v[n.id] = { prev: ms[0].prev.map((_, i) => media(ms.map((m) => m.prev[i]))) }; }
      else v[n.id] = a;
    }
    const fim = v[ordem.at(-1).id], todos = real.map((q, i) => Math.abs(q - fim.prev[i])), erros = todos.slice(AQUECE, FINAL), copo = Object.values(v).find((m) => m.copos);
    return { prev: fim.prev.slice(0, DIAS), amanha: fim.prev[DIAS], erro: media(erros), erroFinal: media(todos.slice(FINAL)), faixa: [...erros].sort((a, b) => a - b)[Math.floor(erros.length * 0.8)], referencia: media(real.map((q, i) => (i ? Math.abs(q - real[i - 1]) : 0)).slice(AQUECE, FINAL)), copos: copo && copo.copos, trocas: copo && copo.trocas, pecas: v };
  }
  ARQ.serie = { METODOS: Object.keys(METODOS), FINAL, DIAS, SUSTO, MUDANCA, AQUECE, real, treinar };
})();
