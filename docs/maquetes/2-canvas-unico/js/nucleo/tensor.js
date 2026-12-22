/* Motor numérico mínimo: matrizes com cálculo automático dos ajustes. Roda de verdade, em um núcleo. */
globalThis.ARQ ||= {};
(() => {
  let fita = [], gravando = true;
  const M = (l, c, d) => ({ l, c, d: d || new Float32Array(l * c), g: null });
  const grad = (m) => (m.g ||= new Float32Array(m.d.length));
  const anota = (saida, volta) => { if (gravando) { grad(saida); fita.push(volta); } return saida; };

  /* Sorteio com semente: o mesmo desenho com a mesma semente dá o mesmo resultado. */
  function sorteador(semente) {
    let s = semente >>> 0 || 1;
    const u = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return { u, normal: () => Math.sqrt(-2 * Math.log(u() + 1e-9)) * Math.cos(6.2831853 * u()), ate: (n) => Math.floor(u() * n) };
  }
  function peso(l, c, escala, r) { const m = M(l, c); for (let i = 0; i < m.d.length; i++) m.d[i] = r.normal() * escala; grad(m); return m; }
  function cheio(l, c, v) { const m = M(l, c); m.d.fill(v); grad(m); return m; }

  function mult(a, b) {
    const s = M(a.l, b.c), n = a.l, k = a.c, c = b.c, A = a.d, B = b.d, S = s.d;
    for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const v = A[i * k + j]; if (v) for (let q = 0, o = i * c, p = j * c; q < c; q++) S[o + q] += v * B[p + q]; }
    return anota(s, () => {
      const ga = grad(a), gb = grad(b), G = s.g;
      for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) {
        const v = A[i * k + j]; let t = 0;
        for (let q = 0, o = i * c, p = j * c; q < c; q++) { const g = G[o + q]; t += g * B[p + q]; gb[p + q] += v * g; }
        ga[i * k + j] += t;
      }
    });
  }
  function soma(a, b) {
    const s = M(a.l, a.c), umaLinha = b.l === 1 && a.l !== 1, c = a.c;
    for (let i = 0; i < s.d.length; i++) s.d[i] = a.d[i] + b.d[umaLinha ? i % c : i];
    return anota(s, () => { const ga = grad(a), gb = grad(b); for (let i = 0; i < s.d.length; i++) { ga[i] += s.g[i]; gb[umaLinha ? i % c : i] += s.g[i]; } });
  }
  function relu(a) {
    const s = M(a.l, a.c);
    for (let i = 0; i < s.d.length; i++) s.d[i] = a.d[i] > 0 ? a.d[i] : 0;
    return anota(s, () => { const ga = grad(a); for (let i = 0; i < s.d.length; i++) if (a.d[i] > 0) ga[i] += s.g[i]; });
  }
  function norma(a, ganho, vies) {
    const s = M(a.l, a.c), c = a.c, z = new Float32Array(a.d.length), dp = new Float32Array(a.l);
    for (let i = 0; i < a.l; i++) {
      let m = 0, v = 0;
      for (let j = 0; j < c; j++) m += a.d[i * c + j];
      m /= c;
      for (let j = 0; j < c; j++) v += (a.d[i * c + j] - m) ** 2;
      dp[i] = Math.sqrt(v / c + 1e-5);
      for (let j = 0; j < c; j++) { const k = i * c + j; z[k] = (a.d[k] - m) / dp[i]; s.d[k] = z[k] * ganho.d[j] + vies.d[j]; }
    }
    return anota(s, () => {
      const ga = grad(a), gg = grad(ganho), gv = grad(vies);
      for (let i = 0; i < a.l; i++) {
        let m = 0, mz = 0;
        for (let j = 0; j < c; j++) { const k = i * c + j, g = s.g[k]; gg[j] += g * z[k]; gv[j] += g; const h = g * ganho.d[j]; m += h; mz += h * z[k]; }
        m /= c; mz /= c;
        for (let j = 0; j < c; j++) { const k = i * c + j; ga[k] += (s.g[k] * ganho.d[j] - m - z[k] * mz) / dp[i]; }
      }
    });
  }
  function busca(ids, tabela) {
    const c = tabela.c, s = M(ids.length, c);
    for (let i = 0; i < ids.length; i++) s.d.set(tabela.d.subarray(ids[i] * c, ids[i] * c + c), i * c);
    return anota(s, () => { const g = grad(tabela); for (let i = 0; i < ids.length; i++) for (let j = 0; j < c; j++) g[ids[i] * c + j] += s.g[i * c + j]; });
  }
  /* Cada posição só olha para trás. `fora` traz as cabeças desligadas. `guarda` recebe os pesos. */
  function atencao(q, k, v, lote, T, cabecas, fora, guarda) {
    const d = q.c, dh = d / cabecas, esc = 1 / Math.sqrt(dh), s = M(q.l, d), P = new Float32Array(lote * cabecas * T * T), N = guarda ? new Float32Array(P.length) : null;
    for (let b = 0; b < lote; b++) for (let h = 0; h < cabecas; h++) {
      if (fora && fora.has(h)) continue;
      for (let t = 0; t < T; t++) {
        const qi = (b * T + t) * d + h * dh, base = (b * cabecas + h) * T * T + t * T;
        let maior = -1e9, total = 0;
        for (let u = 0; u <= t; u++) { const ki = (b * T + u) * d + h * dh; let x = 0; for (let j = 0; j < dh; j++) x += q.d[qi + j] * k.d[ki + j]; x *= esc; P[base + u] = x; if (N) N[base + u] = x; if (x > maior) maior = x; }
        for (let u = 0; u <= t; u++) total += P[base + u] = Math.exp(P[base + u] - maior);
        for (let u = 0; u <= t; u++) { const w = P[base + u] /= total, vi = (b * T + u) * d + h * dh; for (let j = 0; j < dh; j++) s.d[qi + j] += w * v.d[vi + j]; }
      }
    }
    if (guarda) { guarda.pesos = P; guarda.notas = N; }
    return anota(s, () => {
      const gq = grad(q), gk = grad(k), gv = grad(v), dw = new Float32Array(T);
      for (let b = 0; b < lote; b++) for (let h = 0; h < cabecas; h++) for (let t = 0; t < T; t++) {
        const qi = (b * T + t) * d + h * dh, base = (b * cabecas + h) * T * T + t * T;
        let media = 0;
        for (let u = 0; u <= t; u++) { const vi = (b * T + u) * d + h * dh, w = P[base + u]; let x = 0; for (let j = 0; j < dh; j++) { const g = s.g[qi + j]; x += g * v.d[vi + j]; gv[vi + j] += g * w; } dw[u] = x; media += w * x; }
        for (let u = 0; u <= t; u++) { const e = P[base + u] * (dw[u] - media) * esc; if (e) { const ki = (b * T + u) * d + h * dh; for (let j = 0; j < dh; j++) { gq[qi + j] += e * k.d[ki + j]; gk[ki + j] += e * q.d[qi + j]; } } }
      }
    });
  }
  /* Mistura as últimas posições com pesos próprios de cada canal. */
  function vizinhanca(a, w, lote, T) {
    const c = a.c, s = M(a.l, c);
    const cada = (f) => { for (let b = 0; b < lote; b++) for (let t = 0; t < T; t++) for (let j = 0; j < w.l && j <= t; j++) f((b * T + t) * c, (b * T + t - j) * c, j * c); };
    cada((o, i, p) => { for (let q = 0; q < c; q++) s.d[o + q] += a.d[i + q] * w.d[p + q]; });
    return anota(s, () => { const ga = grad(a), gw = grad(w); cada((o, i, p) => { for (let q = 0; q < c; q++) { ga[i + q] += s.g[o + q] * w.d[p + q]; gw[p + q] += s.g[o + q] * a.d[i + q]; } }); });
  }
  function chances(m, linha, ousadia = 1) {
    const o = linha * m.c, p = new Float32Array(m.c);
    let maior = -1e9, t = 0;
    for (let j = 0; j < m.c; j++) maior = Math.max(maior, m.d[o + j]);
    for (let j = 0; j < m.c; j++) t += p[j] = Math.exp((m.d[o + j] - maior) / ousadia);
    for (let j = 0; j < m.c; j++) p[j] /= t;
    return p;
  }
  /* Surpresa média diante da resposta certa. Devolve também quantas vezes o primeiro palpite acertou. */
  function surpresa(m, alvos) {
    const n = alvos.length, P = gravando ? new Float32Array(m.d.length) : null;
    let erro = 0, certos = 0;
    for (let i = 0; i < n; i++) {
      const p = chances(m, i);
      let topo = 0;
      for (let j = 1; j < m.c; j++) if (p[j] > p[topo]) topo = j;
      if (topo === alvos[i]) certos++;
      erro -= Math.log(p[alvos[i]] + 1e-9);
      if (P) P.set(p, i * m.c);
    }
    if (gravando) fita.push(() => { const g = grad(m); for (let i = 0; i < n; i++) for (let j = 0; j < m.c; j++) g[i * m.c + j] += (P[i * m.c + j] - (j === alvos[i] ? 1 : 0)) / n; });
    return { erro: erro / n, acerto: certos / n };
  }
  function voltar() { for (let i = fita.length - 1; i >= 0; i--) fita[i](); fita = []; }
  function semGravar(f) { const antes = gravando; gravando = false; try { return f(); } finally { gravando = antes; } }

  /* Ajuste dos pesos (Adam), com limite para o passo não disparar. */
  function ajustador(pesos, taxa) {
    const lista = Object.values(pesos).map((p) => ({ p, m: new Float32Array(p.d.length), v: new Float32Array(p.d.length) }));
    let n = 0;
    return {
      passo(fator = 1) {
        n++;
        let t = 0;
        for (const { p } of lista) for (let i = 0; i < p.g.length; i++) t += p.g[i] * p.g[i];
        const corte = Math.min(1, 1 / (Math.sqrt(t) + 1e-6)), a = 1 - 0.9 ** n, b = 1 - 0.99 ** n;
        for (const { p, m, v } of lista) for (let i = 0; i < p.g.length; i++) {
          const g = p.g[i] * corte;
          m[i] = 0.9 * m[i] + 0.1 * g; v[i] = 0.99 * v[i] + 0.01 * g * g;
          p.d[i] -= (taxa * fator * (m[i] / a)) / (Math.sqrt(v[i] / b) + 1e-8);
          p.g[i] = 0;
        }
      },
    };
  }
  ARQ.T = { M, sorteador, peso, cheio, mult, soma, relu, norma, busca, atencao, vizinhanca, chances, surpresa, voltar, semGravar, ajustador };
})();
