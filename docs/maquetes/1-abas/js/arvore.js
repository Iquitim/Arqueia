/* Árvore de decisão mínima, calculada de verdade sobre pontos FICTÍCIOS. */
(() => {
  let semente = 10; // escolhida para o exemplo ser didático
  const sorte = () => { semente = (semente * 16807) % 2147483647; return semente / 2147483647; };
  const gerar = (n) => [...Array(n)].map(() => {
    const km = sorte() * 100, itens = sorte() * 12, risco = (km > 62 ? 0.75 : 0) + (itens > 7 && km > 25 ? 0.6 : 0) + 0.07;
    return { km, itens, atrasou: sorte() < Math.min(0.93, risco) };
  });
  const treino = gerar(160), teste = gerar(160);
  const parte = (ps) => (ps.length ? ps.filter((p) => p.atrasou).length / ps.length : 0);
  const gini = (ps) => { const q = parte(ps); return 2 * q * (1 - q); };
  function crescer(ps, prof) {
    const folha = { p: parte(ps), n: ps.length };
    if (!prof || ps.length < 8 || folha.p === 0 || folha.p === 1) return folha;
    let melhor = null;
    for (const eixo of ["km", "itens"]) {
      const vs = ps.map((p) => p[eixo]).sort((a, b) => a - b);
      for (let i = 3; i < vs.length - 3; i++) {
        const corte = (vs[i] + vs[i - 1]) / 2, a = ps.filter((p) => p[eixo] < corte), b = ps.filter((p) => p[eixo] >= corte);
        const custo = (a.length * gini(a) + b.length * gini(b)) / ps.length;
        if (!melhor || custo < melhor.custo) melhor = { eixo, corte, a, b, custo };
      }
    }
    if (!melhor || melhor.custo > gini(ps) - 1e-6) return folha;
    return { ...folha, eixo: melhor.eixo, corte: melhor.corte, sim: crescer(melhor.b, prof - 1), nao: crescer(melhor.a, prof - 1) };
  }
  function prever(no, caso, caminho = []) {
    if (!no.eixo) return { p: no.p, n: no.n, caminho };
    const sim = caso[no.eixo] >= no.corte;
    caminho.push({ eixo: no.eixo, corte: no.corte, sim });
    return prever(sim ? no.sim : no.nao, caso, caminho);
  }
  const erro = (no, ps) => (100 * ps.filter((p) => (prever(no, p).p >= 0.5) !== p.atrasou).length) / ps.length;
  ARQ.arvore = { treino, teste, crescer: (prof) => crescer(treino, prof), prever, erro };
})();
