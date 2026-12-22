/* O projeto: um grafo só, com cápsulas dentro. Toda mudança passa por aqui e pode ser desfeita. */
(() => {
  const P = ARQ.P = { nos: [], fios: [], sel: null, selFio: null };
  const passado = [], futuro = [];
  let conta = 0;
  const bloco = (n) => ARQ.blocos[n.tipo], clone = (x) => JSON.parse(JSON.stringify(x));
  P.no = (id) => P.nos.find((n) => n.id === id);
  P.bloco = bloco;
  P.nome = (n) => n.nome || bloco(n).nome;
  P.familia = (n) => bloco(n).familia;
  P.filhos = (cap) => P.nos.filter((n) => n.pai === cap);
  P.fiosDentro = (cap) => P.fios.filter((f) => { const n = P.no(f.de); return n && n.pai === cap; });
  P.fonteDe = (cap) => { const f = P.fios.find((q) => q.para === cap); return f ? P.no(f.de) : null; };
  P.aprendiz = (cap) => { const u = P.caminho(cap), l = P.filhos(cap).filter((n) => u.has(n.id) && ARQ[P.familia(P.no(cap))].METODOS?.includes(n.tipo)); return l.length === 1 ? l[0] : null; };
  P.ligados = (id) => P.fios.filter((f) => f.para === id).map((f) => P.no(f.de));
  P.capsulas = () => P.nos.filter((n) => P.familia(n));
  const prontos = {};
  P.textoDe = (fonte) => fonte.params.texto ?? (prontos[fonte.params.acervo] ||= ARQ.acervos[fonte.params.acervo].texto());
  P.acervoDe = (cap) => { const f = P.fonteDe(cap); return f && f.tipo === "textos" && f.params.texto === null ? ARQ.acervos[f.params.acervo] : null; };

  const foto = () => clone({ nos: P.nos, fios: P.fios });
  P.guardar = () => { passado.push(foto()); if (passado.length > 80) passado.shift(); futuro.length = 0; };
  function trocar(de, para) { if (!de.length) return false; para.push(foto()); const f = de.pop(); P.nos = f.nos; P.fios = f.fios; if (!P.no(P.sel)) P.sel = null; P.selFio = null; return true; }
  P.desfazer = () => trocar(passado, futuro);
  P.refazer = () => trocar(futuro, passado);
  P.pode = () => ({ desfazer: passado.length > 0, refazer: futuro.length > 0 });

  /* Tamanhos: a cápsula aberta cresce para caber as peças. */
  const PECA = { l: 160, a: 52, vx: 26, vy: 24 }, BORDA = 20, TOPO = 52;
  P.PECA = PECA;
  P.tamanho = (n) => {
    if (n.pai) return { l: PECA.l, a: PECA.a };
    if (!P.familia(n)) return { l: 226, a: bloco(n).cat === "saida" && n.tipo !== "agente" ? 84 : 58 };
    if (!n.aberta) return { l: 248, a: 104 };
    const fs = P.filhos(n.id);
    return { l: Math.max(300, ...fs.map((f) => f.x + PECA.l + BORDA)), a: Math.max(130, ...fs.map((f) => f.y + PECA.a + BORDA)) };
  };
  P.posicao = (n) => { if (!n.pai) return { x: n.x, y: n.y }; const c = P.no(n.pai); return { x: c.x + n.x, y: c.y + n.y }; };

  /* Dispõe as peças em ordem de leitura, com caminhos paralelos um sob o outro. */
  P.arrumarDentro = (cap) => {
    const fs = P.filhos(cap), fios = P.fiosDentro(cap), nivel = {}, POR = fs.length > 5 ? 4 : 3;
    const prof = (id, visto = new Set()) => { if (nivel[id] !== undefined) return nivel[id]; if (visto.has(id)) return 0; visto.add(id); const de = fios.filter((f) => f.para === id); return (nivel[id] = de.length ? 1 + Math.max(...de.map((f) => prof(f.de, visto))) : 0); };
    fs.forEach((n) => prof(n.id));
    const soltos = fs.filter((n) => !fios.some((f) => f.de === n.id || f.para === n.id)), presos = fs.filter((n) => !soltos.includes(n));
    let y = TOPO + 8;
    for (let faixa = 0; faixa <= Math.floor(Math.max(0, ...presos.map((n) => nivel[n.id])) / POR); faixa++) {
      let maior = 0;
      for (let c = 0; c < POR; c++) { const aqui = presos.filter((n) => nivel[n.id] === faixa * POR + c); aqui.forEach((n, i) => { n.x = BORDA + c * (PECA.l + PECA.vx); n.y = y + i * (PECA.a + PECA.vy); }); maior = Math.max(maior, aqui.length); }
      y += maior * (PECA.a + PECA.vy) + (maior ? 10 : 0);
    }
    soltos.forEach((n, i) => { n.x = BORDA + (i % POR) * (PECA.l + PECA.vx); n.y = y + Math.floor(i / POR) * (PECA.a + PECA.vy); });
  };
  /* Abrir afasta os vizinhos, e fechar devolve cada um ao lugar. */
  P.abrir = (id, aberta) => {
    const c = P.no(id);
    if (!c || !!c.aberta === aberta) return;
    const antes = P.tamanho(c);
    c.aberta = aberta;
    const depois = P.tamanho(c);
    if (aberta) {
      const dx = depois.l - antes.l, dy = depois.a - antes.a;
      c.afastou = {};
      for (const n of P.nos) {
        if (n.pai || n === c) continue;
        const t = P.tamanho(n);
        if (n.x >= c.x + antes.l - 20) { n.x += dx; c.afastou[n.id] = [dx, 0]; } else if (n.y >= c.y + antes.a - 10 && n.x + t.l > c.x) { n.y += dy; c.afastou[n.id] = [0, dy]; }
      }
    } else { for (const [i, [dx, dy]] of Object.entries(c.afastou || {})) { const n = P.no(i); if (n) { n.x -= dx; n.y -= dy; } } delete c.afastou; }
  };

  function novo(tipo, extra) { const n = { id: `n${++conta}`, tipo, x: 0, y: 0, params: clone(ARQ.blocos[tipo].params), ...extra }; P.nos.push(n); return n; }
  const fio = (de, para) => P.fios.push({ de, para });
  P.criarCapsula = (familia, x, y, nome, receita = ARQ.familias[familia].receita) => {
    const c = novo(ARQ.familias[familia].capsula, { x, y, nome, aberta: false });
    const ps = receita.map((t) => novo(t, { pai: c.id }));
    ps.slice(1).forEach((p, i) => fio(ps[i].id, p.id));
    P.arrumarDentro(c.id);
    return c;
  };

  /* Ligações: o tipo que sai precisa combinar com o que entra. */
  function volta(de, para) { const fila = [de], visto = new Set(); while (fila.length) { const a = fila.pop(); if (a === para) return true; if (visto.has(a)) continue; visto.add(a); P.fios.filter((f) => f.para === a).forEach((f) => fila.push(f.de)); } return false; }
  /* Alguns blocos só usam certos tipos de modelo, e só se comparam modelos iguais em tipo. */
  const serve = (a, b) => { const f = P.familia(a), q = bloco(b).aceita; return !f || !q || (q.includes(f) && (b.tipo !== "comparar" || P.ligados(b.id).every((m) => P.familia(m) === f))); };
  P.combina = (de, para) => { const a = P.no(de), b = P.no(para); return !!a && !!b && a !== b && a.pai === b.pai && bloco(b).entra.includes(bloco(a).sai) && serve(a, b) && !volta(de, para); };
  const NOMES = { texto: "textos", tabela: "uma tabela", serie: "uma série", modelo: "um modelo", apoio: "um apoio", casos: "pedidos a decidir", resultado: "um resultado", ids: "pedaços numerados", vetor: "significados", dados: "colunas", dias: "dias em ordem", palpite: "um palpite", conversa: "uma conversa", fim: "o resultado" };
  P.porqueNao = (de, para) => {
    const a = P.no(de), b = P.no(para);
    if (a.pai !== b.pai) return "As peças de dentro só se ligam na mesma cápsula. Para usar o modelo todo, ligue a cápsula.";
    if (!bloco(b).entra.length) return `${P.nome(b)} é um ponto de partida e não recebe ligações.`;
    if (volta(de, para)) return "Essa ligação criaria uma volta sem fim.";
    if (bloco(b).entra.includes(bloco(a).sai) && !serve(a, b)) return b.tipo === "comparar" ? "Só dá para comparar modelos do mesmo tipo." : `${P.nome(b)} não usa esse tipo de modelo. Ele aceita ${bloco(b).aceita.map((f) => ARQ.blocos[ARQ.familias[f].capsula].nome).join(" ou ")}.`;
    return `${P.nome(b)} recebe ${bloco(b).entra.map((t) => NOMES[t]).join(" ou ")}, e ${P.nome(a)} entrega ${NOMES[bloco(a).sai]}.`;
  };
  P.ligar = (de, para) => {
    if (P.fios.some((f) => f.de === de && f.para === para)) return;
    if (!bloco(P.no(para)).varias) P.fios = P.fios.filter((f) => f.para !== para);
    fio(de, para);
  };

  /* Acrescentar já deixa a peça ligada, sempre que houver um lugar óbvio. */
  function encaixar(n, f) { P.fios = P.fios.filter((q) => q !== f); P.ligar(f.de, n.id); P.ligar(n.id, f.para); }
  const cabe = (tipo, f) => { const b = ARQ.blocos[tipo], a = P.no(f.de), z = P.no(f.para); return b.entra.includes(bloco(a).sai) && bloco(z).entra.includes(b.sai); };
  P.fioQueAceita = (tipo, cap, depois) => { const fs = P.fiosDentro(cap).filter((f) => cabe(tipo, f)); return fs.find((f) => f.de === depois) || fs.at(-1); };
  /* Um modelo novo nunca nasce sem dados: usa a fonte que existe ou traz uma. */
  function alimentar(c, familia) { const t = ARQ.familias[familia].fonte, f = P.nos.find((n) => n.tipo === t) || novo(t, { x: c.x - 300, y: c.y + 15 }); fio(f.id, c.id); }
  /* Peças do caminho que fazem o mesmo papel que uma peça solta. */
  P.rivais = (id) => {
    const n = P.no(id), b = bloco(n);
    if (!n.pai || !b.entra.length || b.sai === "fim" || P.fios.some((f) => f.de === id || f.para === id)) return [];
    const usados = P.caminho(n.pai);
    return P.filhos(n.pai).filter((q) => usados.has(q.id) && q.tipo !== "votacao" && bloco(q).sai === b.sai && bloco(q).entra.join() === b.entra.join() && P.fios.some((f) => f.para === q.id));
  };
  P.trocar = (id, antigo, guarda = true) => {
    if (guarda) P.guardar();
    P.fios.forEach((f) => { if (f.de === antigo) f.de = id; if (f.para === antigo) f.para = id; });
    P.nos = P.nos.filter((n) => n.id !== antigo);
    P.arrumar(P.no(id).pai);
  };
  /* Dois modelos em paralelo, com o resultado decidido por votação. */
  P.votar = (id, outro) => {
    P.guardar();
    const saidas = P.fios.filter((f) => f.de === outro), junta = saidas.map((f) => P.no(f.para)).find((n) => n.tipo === "votacao");
    fio(P.fios.find((f) => f.para === outro).de, id);
    if (junta) fio(id, junta.id); else { const v = novo("votacao", { pai: P.no(id).pai }); saidas.forEach((f) => { f.de = v.id; }); fio(outro, v.id); fio(id, v.id); }
    P.arrumar(P.no(id).pai);
  };
  P.acrescentar = (tipo, op = {}) => {
    const b = ARQ.blocos[tipo];
    P.guardar();
    if (b.familia) {
      const c = P.criarCapsula(b.familia, op.x, op.y, numerar(b.nome));
      alimentar(c, b.familia);
      return (P.sel = c.id);
    }
    if (!b.em) {
      const n = novo(tipo, { x: op.x, y: op.y }), ag = P.nos.find((q) => q.tipo === "agente");
      if ((b.sai === "apoio" || b.sai === "resultado") && ag) fio(n.id, ag.id);
      /* Um bloco de decisão já nasce ligado ao que precisa, se existir. */
      if (b.aceita && tipo !== "comparar") { b.aceita.forEach((f) => { const m = P.capsulas().find((c) => P.familia(c) === f); if (m) fio(m.id, n.id); }); if (b.entra.includes("casos")) fio((P.nos.find((q) => q.tipo === "hoje") || novo("hoje", { x: op.x - 300, y: op.y + 13 })).id, n.id); }
      return (P.sel = n.id);
    }
    let cap = op.pai && P.no(op.pai);
    const nova = !cap;
    if (!cap) { cap = P.criarCapsula(b.em[0], op.x, op.y, numerar(ARQ.blocos[ARQ.familias[b.em[0]].capsula].nome)); P.abrir(cap.id, true); alimentar(cap, b.em[0]); }
    const f = op.fio && cabe(tipo, op.fio) ? op.fio : op.livre ? null : P.fioQueAceita(tipo, cap.id, op.depois);
    if (nova) { const igual = P.filhos(cap.id).find((q) => q.tipo === tipo); if (igual) return (P.sel = igual.id); }
    const n = novo(tipo, { pai: cap.id, x: op.dx ?? 0, y: op.dy ?? 0 }), rival = nova && b.sai === "palpite" && P.rivais(n.id)[0];
    if (rival) { P.trocar(n.id, rival.id, false); return (P.sel = n.id); }
    if (f) encaixar(n, f);
    if (f || !op.livre) refazerEspaco(cap, () => P.arrumarDentro(cap.id));
    return (P.sel = n.id);
  };
  function numerar(nome) { const usados = P.nos.map((n) => n.nome); let i = 2, s = nome; while (usados.includes(s)) s = `${nome} ${i++}`; return s; }
  /* Se a cápsula aberta muda de tamanho, os vizinhos acompanham. */
  function refazerEspaco(c, f) { const era = c.aberta; if (era) P.abrir(c.id, false); f(); if (era) P.abrir(c.id, true); }
  P.arrumar = (cap) => refazerEspaco(P.no(cap), () => P.arrumarDentro(cap));

  P.trocarMetodo = (id, tipo) => { P.guardar(); const n = P.no(id); n.tipo = tipo; n.params = clone(ARQ.blocos[tipo].params); delete n.nome; };
  P.remover = (id) => {
    const n = P.no(id);
    P.guardar();
    const mortos = new Set([id, ...P.filhos(id).map((f) => f.id)]), antes = P.fios.filter((f) => f.para === id), depois = P.fios.filter((f) => f.de === id);
    if (P.familia(n)) P.abrir(id, false);
    P.nos = P.nos.filter((q) => !mortos.has(q.id));
    P.fios = P.fios.filter((f) => !mortos.has(f.de) && !mortos.has(f.para));
    /* Tirar uma peça do meio emenda o caminho. */
    if (n.pai) { if (antes.length === 1) depois.forEach((d) => { if (P.combina(antes[0].de, d.para)) P.ligar(antes[0].de, d.para); }); P.arrumar(n.pai); }
    P.sel = n.pai || null;
  };
  P.duplicar = (id) => {
    const n = P.no(id);
    if (n.pai) { const f = P.fios.find((q) => q.de === id); const novoId = P.acrescentar(n.tipo, { pai: n.pai, depois: id, fio: f }); P.no(novoId).params = clone(n.params); return novoId; }
    P.guardar();
    const mapa = {}, t = P.tamanho(n), copia = (q, extra) => { const m = novo(q.tipo, { ...clone(q), ...extra, id: `n${++conta}` }); delete m.afastou; mapa[q.id] = m.id; return m; };
    const c = copia(n, { x: n.x + 30, y: n.y + t.a + 30, aberta: false, nome: P.familia(n) ? `${P.nome(n)} (cópia)` : n.nome });
    P.filhos(id).forEach((q) => copia(q, { pai: c.id }));
    P.fios.filter((f) => mapa[f.de] && mapa[f.para]).forEach((f) => fio(mapa[f.de], mapa[f.para]));
    P.fios.filter((f) => f.para === id).forEach((f) => fio(f.de, c.id));
    return (P.sel = c.id);
  };

  /* Verificação em linguagem simples, com conserto quando ele é óbvio. */
  P.caminho = (cap) => {
    const fim = P.filhos(cap).find((n) => n.tipo === ARQ.familias[P.familia(P.no(cap))].ultima), usados = new Set();
    if (fim) (function ir(id) { if (usados.has(id)) return; usados.add(id); P.fios.filter((f) => f.para === id).forEach((f) => ir(f.de)); })(fim.id);
    return usados;
  };
  P.problemas = (cap) => {
    const c = P.no(cap), fam = ARQ.familias[P.familia(c)], fs = P.filhos(cap), l = [];
    if (!P.fonteDe(cap)) l.push({ no: cap, texto: `${P.nome(c)} não tem com o que aprender. Ligue a ele ${ARQ.blocos[fam.fonte].nome}.` });
    for (const t of [fam.primeira, fam.ultima]) {
      const q = fs.filter((n) => n.tipo === t);
      if (!q.length) l.push({ no: cap, texto: `Falta a peça ${ARQ.blocos[t].nome}.`, rotulo: "Acrescentar", corrigir: () => { P.guardar(); const n = novo(t, { pai: cap }), solto = fs.find((o) => (t === fam.primeira ? !P.fios.some((f) => f.para === o.id) && P.combina(n.id, o.id) : !P.fios.some((f) => f.de === o.id) && P.combina(o.id, n.id))); if (solto) P.ligar(...(t === fam.primeira ? [n.id, solto.id] : [solto.id, n.id])); P.arrumar(cap); } });
      if (q.length > 1) l.push({ no: q[1].id, texto: `Só pode haver uma peça ${ARQ.blocos[t].nome}.`, rotulo: "Remover esta", corrigir: () => P.remover(q[1].id) });
    }
    if (l.length) return l;
    const usados = P.caminho(cap);
    for (const n of fs.filter((q) => usados.has(q.id))) {
      const de = P.ligados(n.id);
      if (!de.length && n.tipo !== fam.primeira) l.push({ no: n.id, texto: `${P.nome(n)} não recebe nada. Ligue uma peça à entrada.` });
      if (n.tipo === "atencao" && !l.length) { const d = P.largura(n.id); if (d % n.params.cabecas) { const ok = [8, 4, 2, 1].find((q) => q <= n.params.cabecas && d % q === 0); l.push({ no: n.id, texto: `${d} números não se dividem igualmente entre ${n.params.cabecas} cabeças.`, rotulo: `Usar ${ok}`, corrigir: () => { P.guardar(); P.no(n.id).params.cabecas = ok; } }); } }
      if (n.tipo === "somar" && !l.length && new Set(de.map((q) => P.largura(q.id))).size > 1) l.push({ no: n.id, texto: "Os caminhos têm quantidades diferentes de números e não podem ser somados." });
      if (n.tipo === "colunas" && !n.params.km && !n.params.itens) l.push({ no: n.id, texto: "Escolha ao menos uma coluna." });
    }
    return l;
  };
  P.largura = (id) => { const n = P.no(id), visto = new Set(); let q = n; while (q && q.tipo !== "embedding" && !visto.has(q.id)) { visto.add(q.id); q = P.ligados(q.id)[0]; } return q && q.tipo === "embedding" ? q.params.d : 0; };

  /* Exemplos prontos. Cada um devolve o modelo de texto, se houver, para receber os pesos já treinados. */
  const limpo = () => { P.nos = []; P.fios = []; P.sel = null; P.selFio = null; };
  const liga = (para, ...de) => de.forEach((n) => fio(n.id, para.id));
  P.EXEMPLOS = {
    central() {
      limpo();
      const av = novo("textos", { x: 0, y: 23 }), his = novo("pedidos", { x: 0, y: 143 }), hoje = novo("hoje", { x: 0, y: 238 }), dem = novo("demanda", { x: 0, y: 333 });
      const slm = P.criarCapsula("slm", 282, 0, "Redator de avisos"), ris = P.criarCapsula("tabela", 282, 120, "Risco de atraso"), ser = P.criarCapsula("serie", 282, 310, "Demanda de amanhã");
      const avi = novo("avisos", { x: 596, y: 0 }), pla = novo("plano", { x: 596, y: 120 }), esc = novo("equipe", { x: 596, y: 320 });
      const [me, agd, par] = ["memoria", "agenda", "parceiro"].map((t, i) => novo(t, { x: 596, y: 440 + i * 72 })), ag = novo("agente", { x: 886, y: 250, nome: "Assistente" });
      liga(slm, av); liga(ris, his); liga(ser, dem); liga(avi, slm, ris, hoje); liga(pla, ris, hoje); liga(esc, ser); liga(ag, avi, pla, esc, ris, ser, me, agd, par);
      return slm.id;
    },
    licao() {
      limpo();
      const t = novo("textos", { x: 0, y: 23 }), slm = P.criarCapsula("slm", 282, 0, "Contador de histórias"), ag = novo("agente", { x: 620, y: 23, nome: "Assistente" });
      t.params.acervo = "historias"; liga(slm, t); liga(ag, slm);
      return slm.id;
    },
    metodos() {
      limpo();
      const h = novo("pedidos", { x: 0, y: 200 }), c = novo("comparar", { x: 620, y: 190 });
      [["Árvore", "arvore"], ["Vizinhos", "vizinhos"], ["Árvores em sequência", "boosting"], ["Rede neural", "redinha"]].forEach(([nome, t], i) => { const m = P.criarCapsula("tabela", 282, i * 120, nome, t === "arvore" || t === "boosting" ? ["colunas", t, "decisao"] : ["colunas", "escala", t, "decisao"]); liga(m, h); liga(c, m); });
    },
    previsoes() {
      limpo();
      const h = novo("demanda", { x: 0, y: 200 }), c = novo("comparar", { x: 620, y: 130 }), e = novo("equipe", { x: 620, y: 260 });
      [["Repetir a semana", ["semana"]], ["Tendência", ["ciclo", "tendencia"]], ["Combinar dias", ["ciclo", "autorreg"]], ["Copo de provas", ["ciclo", "provas"]]].forEach(([nome, t], i) => { const m = P.criarCapsula("serie", 282, i * 120, nome, ["historico", ...t, "prever"]); liga(m, h); liga(c, m); if (i === 2) liga(e, m); });
    },
    planejar() {
      limpo();
      const his = novo("pedidos", { x: 0, y: 23 }), hoje = novo("hoje", { x: 0, y: 143 }), ris = P.criarCapsula("tabela", 282, 0, "Risco de atraso"), a = novo("plano", { x: 620, y: 0, nome: "Menos atrasos" }), b = novo("plano", { x: 620, y: 120, nome: "Mais entregas" });
      b.params.meta = "mais"; liga(ris, his); liga(a, ris, hoje); liga(b, ris, hoje);
    },
  };
  P.vazio = () => { P.guardar(); P.nos = []; P.fios = []; P.sel = null; };
})();
