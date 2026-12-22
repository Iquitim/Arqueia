/* O que acontece fora das cápsulas: vereditos, decisões e a execução do fluxo. Tudo calculado de verdade. */
(() => {
  const P = ARQ.P, T = ARQ.treinos, num = (v, c = 0) => Number(v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });

  /* Vereditos: o número sempre vem com uma leitura, e diferença pequena não vira vitória. */
  const valor = (f, v) => (f === "slm" ? v.acerto : f === "tabela" ? 100 - v.erro : v.erro);
  function contraBasico(f, v) {
    const ganho = f === "slm" ? v.acerto - v.refAcerto : f === "tabela" ? v.referencia - v.erro : (1 - v.erro / v.referencia) * 100, nivel = ganho < 3 ? 0 : ganho < 12 ? 1 : 2;
    const basico = { slm: "olhar só a palavra anterior", tabela: "chutar sempre o mais comum", serie: "repetir ontem" }[f];
    return { nivel, ganho, texto: [`Não supera o básico, que é ${basico}`, `Um pouco melhor que ${basico}`, `Bem melhor que ${basico}`][nivel], curto: ["não supera o básico", "supera o básico por pouco", "bem melhor que o básico"][nivel] };
  }
  /* Só dá para comparar quem fez a mesma prova. */
  const mesmaProva = (a, b) => JSON.stringify(a.fonte) === JSON.stringify(b.fonte);
  function contra(f, v, antes) {
    if (!mesmaProva(v, antes)) return { quem: "outro", custo: "", texto: "Dados diferentes, não dá para comparar" };
    const a = valor(f, v), b = valor(f, antes), n = f === "slm" ? 24 * 32 : 160, p = Math.min(0.99, Math.max(0.01, b / 100));
    const margem = f === "serie" ? b * 0.05 : 200 * Math.sqrt((p * (1 - p)) / n), d = f === "serie" ? b - a : a - b;
    let quem = d > margem ? "melhor" : d < -margem ? "pior" : "igual";
    if (quem === "igual" && v.pratica && antes.pratica) { const e = v.pratica.certos - antes.pratica.certos; if (Math.abs(e) > 3) quem = e > 0 ? "melhor" : "pior"; }
    const tam = f === "slm" ? 1 - v.modelo.parametros / antes.modelo.parametros : 0, custo = Math.abs(tam) < 0.02 ? "" : tam > 0 ? `${num(tam * 100)}% menor` : `${num(-tam * 100)}% maior`;
    return { quem, custo, texto: { melhor: "Melhor", pior: "Pior", igual: "Praticamente igual" }[quem] + (custo ? `, e ${custo}` : "") };
  }
  const placar = (f, v) => (v.pratica ? `${v.pratica.certos} de ${v.pratica.total} avisos certos` : f === "serie" ? `erra ${num(v.erro, 1)} por dia` : `${num(valor(f, v))}% de acerto`);
  const barra = (f, v) => (v.pratica ? (v.pratica.certos / v.pratica.total) * 100 : valor(f, v));
  ARQ.vereditos = { contraBasico, contra, placar, valor, barra };

  const casosDe = (id) => P.ligados(id).filter((n) => n.tipo === "hoje").flatMap(() => ARQ.HOJE);
  const modelos = (id, f) => P.ligados(id).filter((n) => P.familia(n) === f).map((n) => ({ n, v: T.noFluxo(n.id) })), prontos = (l) => l.filter((q) => q.v);
  const risco = (ms, c) => ms.reduce((s, q) => s + q.v.modelo.prever(c), 0) / ms.length;
  const falta = (t) => ({ falta: t });

  /* Pesquisa operacional: a melhor combinação de pedidos que cabe no tempo, por programação dinâmica. */
  function melhorPlano(casos, minutos, vale) {
    const cap = Math.floor(minutos / 5), M = [new Float64Array(cap + 1)];
    casos.forEach((c, i) => { const t = c.min / 5, a = M[i], b = Float64Array.from(a); for (let j = t; j <= cap; j++) b[j] = Math.max(a[j], a[j - t] + vale(c)); M.push(b); });
    const vai = new Set();
    for (let i = casos.length, j = cap; i > 0; i--) if (M[i][j] > M[i - 1][j] + 1e-9) { vai.add(casos[i - 1].id); j -= casos[i - 1].min / 5; }
    return vai;
  }
  const CALCULA = {
    plano(n) {
      const casos = casosDe(n.id), ms = modelos(n.id, "tabela"), ok = prontos(ms), { horas, meta } = n.params;
      if (!casos.length) return falta("Ligue os Pedidos de hoje.");
      if (!ok.length) return falta(ms.length ? "O classificador ligado ainda não foi treinado." : "Ligue um classificador, para saber o risco de cada pedido.");
      const l = casos.map((c) => ({ ...c, risco: risco(ok, c) })), vale = (c) => (meta === "risco" ? c.risco + 0.001 : 1 + c.risco / 100), vai = melhorPlano(l, horas * 60, vale), soma = (s, f) => l.filter((c) => s.has(c.id)).reduce((t, c) => t + f(c), 0);
      const fila = new Set(); let usado = 0;
      for (const c of l) if (usado + c.min <= horas * 60) { fila.add(c.id); usado += c.min; }
      l.forEach((c) => { c.vai = vai.has(c.id); });
      const mede = (s) => (meta === "risco" ? soma(s, (c) => c.risco) : s.size), min = soma(vai, (c) => c.min);
      return { tipo: "plano", casos: l.sort((a, b) => b.vai - a.vai || b.risco - a.risco), vai: vai.size, min, meta, ganho: [mede(vai), mede(fila)], linha: `${vai.size} de ${l.length} pedidos em ${num(min / 60, 1)} h` };
    },
    avisos(n) {
      const casos = casosDe(n.id), slm = prontos(modelos(n.id, "slm"))[0], ok = prontos(modelos(n.id, "tabela"));
      if (!casos.length) return falta("Ligue os Pedidos de hoje.");
      if (!ok.length) return falta("Ligue um classificador, para saber quem está em risco.");
      if (!slm) return falta("Ligue um modelo de texto já treinado, para escrever as mensagens.");
      const l = casos.map((c) => ({ ...c, risco: risco(ok, c) })).filter((c) => n.params.todos || c.risco >= n.params.corte / 100).map((c) => { const s = c.risco >= n.params.corte / 100 ? "atraso" : "prazo"; return { ...c, ...redigir(slm.v.modelo, s, c) }; });
      const certos = l.filter((c) => c.confere).length;
      return { tipo: "avisos", casos: l, certos, linha: !l.length ? "ninguém a avisar" : certos === l.length ? `${l.length} ${l.length === 1 ? "aviso escrito" : "avisos escritos"}` : `${l.length - certos} de ${l.length} com erro` };
    },
    equipe(n) {
      const s = prontos(modelos(n.id, "serie"))[0];
      if (!s) return falta("Ligue uma previsão já treinada.");
      const { amanha, faixa } = s.v.modelo, alvo = amanha + (n.params.folga ? faixa : 0), pessoas = Math.ceil(alvo / n.params.cada);
      return { tipo: "equipe", amanha, faixa, alvo, pessoas, linha: `${pessoas} ${pessoas === 1 ? "pessoa" : "pessoas"}` };
    },
    comparar(n) {
      const l = P.ligados(n.id).map((c) => ({ c, v: T.noFluxo(c.id) })).filter((q) => q.v), f = l[0] && P.familia(l[0].c);
      if (l.length < 2) return falta("Ligue ao menos dois modelos treinados.");
      if (l.some((q) => !mesmaProva(q.v, l[0].v))) return falta("Estes modelos aprenderam com dados diferentes. Para comparar, use os mesmos dados.");
      l.sort((a, b) => (f === "slm" ? b.v.acerto - a.v.acerto : a.v.erro - b.v.erro));
      const empate = l.filter((q) => q === l[0] || contra(f, q.v, l[0].v).quem === "igual");
      return { tipo: "comparar", f, l, empate, linha: empate.length > 1 ? `${empate.length} empatados na frente` : `melhor: ${P.nome(l[0].c)}` };
    },
  };
  function redigir(m, situacao, c) {
    const texto = ARQ.slm.escrever(m, ARQ.comecoDeAviso(situacao, c.cliente, c.produto), m.dic.modo === "letra" ? 170 : 40, 0.1, () => 0.5);
    return { situacao, texto, confere: ARQ.confereAviso(texto, situacao, c.cliente, c.produto) };
  }

  /* O resultado só muda quando se executa. Se algo mudou depois, a tela avisa. */
  let saidas = {}, chave = null;
  const assinar = () => JSON.stringify([P.nos.filter((n) => !n.pai && !P.familia(n) && n.tipo !== "memoria").map((n) => [n.id, n.params]), P.fios.filter((f) => !P.no(f.de)?.pai), P.capsulas().map((c) => [c.id, T.noFluxo(c.id)?.n])]);
  const calcular = (id) => { const n = P.no(id), f = CALCULA[n.tipo]; return f ? f(n) : null; };
  function ordem() {
    const topo = P.nos.filter((n) => !n.pai), peso = (n) => (P.bloco(n).cat === "entrada" ? 0 : P.familia(n) ? 1 : CALCULA[n.tipo] ? 2 : 3);
    return topo.filter((n) => P.fios.some((f) => f.de === n.id || f.para === n.id) && peso(n) < 3).sort((a, b) => peso(a) - peso(b) || a.y - b.y);
  }
  async function executar(aoPasso) {
    saidas = {};
    for (const n of ordem()) {
      await aoPasso(n.id);
      if (!P.no(n.id)) continue;
      const r = calcular(n.id), v = P.familia(n) && T.noFluxo(n.id);
      if (r) saidas[n.id] = r;
      else if (v) saidas[n.id] = { linha: P.familia(n) === "serie" ? `amanhã: ${num(v.modelo.amanha)} unidades` : P.familia(n) === "tabela" ? `${ARQ.HOJE.filter((c) => v.modelo.prever(c) >= v.modelo.corte).length} de ${ARQ.HOJE.length} pedidos em risco` : "pronto para escrever" };
    }
    chave = assinar();
    return saidas;
  }
  ARQ.fluxo = { executar, calcular, redigir, risco, casosDe, modelos, prontos, saida: (id) => saidas[id] || null, saidas: () => saidas, feito: () => chave !== null, velho: () => chave !== null && chave !== assinar(), limpar: () => { saidas = {}; chave = null; }, decide: (n) => !!CALCULA[n.tipo] };
})();
