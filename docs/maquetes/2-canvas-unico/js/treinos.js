/* Treinos e versões de cada cápsula. Tudo aqui é calculado de verdade neste navegador. */
(() => {
  const P = ARQ.P, V = {}, rascunhos = {}, noUso = {}, fila = {}, clone = (x) => JSON.parse(JSON.stringify(x));
  let ms = 18; // tempo por passo, atualizado pela medição real
  const ouvintes = [];
  const avisar = (cap, tipo) => ouvintes.forEach((f) => f(cap, tipo));
  const fam = (cap) => P.familia(P.no(cap)), rapido = (cap) => fam(cap) !== "slm";

  /* A assinatura muda quando muda algo que altera o modelo. Mover blocos não conta. */
  function assinatura(cap) {
    const c = P.no(cap), usados = P.caminho(cap), fonte = P.fonteDe(cap);
    const ns = P.filhos(cap).filter((n) => usados.has(n.id)).map((n) => [n.id, n.tipo, n.params]).sort((a, b) => (a[0] < b[0] ? -1 : 1));
    const fs = P.fiosDentro(cap).filter((f) => usados.has(f.de) && usados.has(f.para)).map((f) => `${f.de}>${f.para}`).sort();
    return JSON.stringify([c.params, ns, fs, fonte && fonte.tipo, fonte && fonte.params]);
  }
  const versoes = (cap) => (V[cap] ||= []);
  const salva = (cap) => { if (!P.no(cap)) return null; const a = assinatura(cap); return versoes(cap).findLast((v) => v.assinatura === a) || null; };
  const rascunho = (cap) => { const r = rascunhos[cap]; return r && P.no(cap) && r.assinatura === assinatura(cap) ? r : null; };
  const atual = (cap) => salva(cap) || rascunho(cap);
  /* O que mostrar na tela: o desenho atual ou, se ele ainda não foi treinado, a última versão. */
  const emUso = (cap) => atual(cap) || versoes(cap).at(-1) || null;
  /* O que os outros blocos usam: só muda quando a pessoa escolhe. */
  const noFluxo = (cap) => versoes(cap).find((v) => v.n === noUso[cap]) || null;
  const usarNoFluxo = (cap, n) => { noUso[cap] = n; };
  function estado(cap) {
    if (fila[cap]) return "treinando";
    if (P.problemas(cap).length) return "problema";
    if (salva(cap)) return "pronto";
    if (rascunho(cap)) return "rascunho";
    return versoes(cap).length ? "mudou" : "novo";
  }
  const ROTULOS = { treinando: ["", "Aprendendo"], problema: ["erro", "! Ajustar"], pronto: ["bom", "✓ Pronto"], rascunho: ["aviso", "Não salvo"], mudou: ["aviso", "Mudou: treine"], novo: ["aviso", "Sem treino"] };
  /* Treinado não quer dizer bom: quem não supera a referência não recebe selo verde. */
  const rotulo = (cap) => { const e = estado(cap); return e === "pronto" && ARQ.vereditos.contraBasico(fam(cap), salva(cap)).nivel === 0 ? ["erro", "Fraco"] : ROTULOS[e]; };

  /* O que mudou em relação à versão anterior, em palavras. */
  function diferenca(antes, agora) {
    if (!antes) return "primeira versão";
    if (antes.assinatura === agora.assinatura) return "mesmo desenho, outro sorteio inicial";
    const A = new Map(antes.nos.map((n) => [n.id, n])), B = new Map(agora.nos.map((n) => [n.id, n])), nome = (n) => ARQ.blocos[n.tipo].nome, l = [];
    for (const [i, n] of B) if (!A.has(i)) l.push(`+ ${nome(n)}`); else if (A.get(i).tipo !== n.tipo) l.push(`${nome(A.get(i))} → ${nome(n)}`);
    for (const [i, n] of A) if (!B.has(i)) l.push(`− ${nome(n)}`);
    const campos = (n, o, b) => b.campos.forEach((c) => { if (o.params[c.k] !== n.params[c.k]) l.push(c.liga ? `${b.nome}: ${c.nome.toLowerCase()} ${n.params[c.k] ? "ligado" : "desligado"}` : `${b.nome}: ${c.nome.toLowerCase()} ${o.params[c.k]} → ${n.params[c.k]}`); });
    for (const [i, n] of B) if (A.has(i) && A.get(i).tipo === n.tipo) campos(n, A.get(i), ARQ.blocos[n.tipo]);
    campos(agora.capsula, antes.capsula, ARQ.blocos[agora.capsula.tipo]);
    if (JSON.stringify(antes.fonte) !== JSON.stringify(agora.fonte)) l.push("outros dados");
    if (!l.length) l.push("ligações diferentes");
    return l.length > 3 ? `${l.slice(0, 3).join(", ")} e mais ${l.length - 3}` : l.join(", ");
  }
  /* A foto do desenho é tirada no começo do treino. Assim, mexer durante o treino não perde nada. */
  function retrato(cap) {
    const usados = P.caminho(cap), d = { nos: clone(P.filhos(cap)), fios: clone(P.fiosDentro(cap)) };
    return { assinatura: assinatura(cap), desenho: d, capsula: clone(P.no(cap)), fonte: clone(P.fonteDe(cap).params), nos: d.nos.filter((n) => usados.has(n.id)) };
  }
  function guardarVersao(cap, foto, extra) {
    const vs = versoes(cap), v = { ...foto, n: (vs.at(-1)?.n || 0) + 1, ...extra };
    v.mudou = diferenca(vs.at(-1), v);
    vs.push(v);
    noUso[cap] ||= v.n;
    return v;
  }
  function voltarPara(cap, n) {
    const v = versoes(cap).find((q) => q.n === n), aberta = P.no(cap).aberta, fonte = P.fonteDe(cap);
    P.guardar();
    P.abrir(cap, false);
    const dentro = new Set(P.filhos(cap).map((q) => q.id));
    P.nos = [...P.nos.filter((q) => !dentro.has(q.id)), ...clone(v.desenho.nos)];
    P.fios = [...P.fios.filter((f) => !dentro.has(f.de)), ...clone(v.desenho.fios)];
    P.no(cap).params = clone(v.capsula.params);
    if (fonte) fonte.params = clone(v.fonte);
    P.abrir(cap, !!aberta);
    P.sel = cap;
  }

  const recorte = (cap) => { const u = P.caminho(cap); return [P.filhos(cap).filter((n) => u.has(n.id)), P.fiosDentro(cap).filter((f) => u.has(f.de) && u.has(f.para))]; };
  function montarSlm(cap, semente) { const [nos, fios] = recorte(cap), texto = P.textoDe(P.fonteDe(cap)); return { m: ARQ.slm.montar(nos, fios, texto, semente), texto }; }
  /* Contagem e tempo previstos, sem treinar. Guarda o último cálculo. */
  const custos = {}, BASE = 21184 * 32;
  function custo(cap) {
    if (rapido(cap) || P.problemas(cap).length) return null;
    const a = assinatura(cap);
    if (custos[cap]?.a !== a) { const { m } = montarSlm(cap); custos[cap] = { a, parametros: m.parametros, vocab: m.dic.lista.length, t: m.contexto }; }
    return { ...custos[cap], segundos: (P.no(cap).params.passos * ms * Math.max(0.3, (custos[cap].parametros * custos[cap].t) / BASE)) / 1000 };
  }

  /* Modelos rápidos */
  function calcular(familia, nos, fios) {
    const t0 = performance.now(), modelo = ARQ[familia].treinar(nos, fios), tab = familia === "tabela", k = tab ? 100 : 1;
    return { modelo, ms: performance.now() - t0, erro: (tab ? modelo.erroTeste : modelo.erro) * k, referencia: modelo.referencia * k, final: modelo.erroFinal * k };
  }
  /* Depois de cada mudança, os modelos rápidos se recalculam sozinhos, sem criar versão. */
  function acompanhar() {
    for (const c of P.capsulas()) if (rapido(c.id) && !P.problemas(c.id).length && !atual(c.id)) rascunhos[c.id] = { ...retrato(c.id), ...calcular(fam(c.id), ...recorte(c.id)), n: null };
  }
  function salvar(cap) { acompanhar(); const r = rascunho(cap); if (!r || salva(cap)) return salva(cap); const { modelo, ms: t, erro, referencia, final } = r; return guardarVersao(cap, retrato(cap), { modelo, ms: t, erro, referencia, final }); }
  /* Troca só a peça que aprende e mede todos os métodos na mesma prova de ajuste. */
  function testarMetodos(cap) {
    const p = P.aprendiz(cap), familia = fam(cap);
    if (!p || P.problemas(cap).length) return null;
    const [nos, fios] = recorte(cap);
    return ARQ[familia].METODOS.map((tipo) => { const meu = tipo === p.tipo, r = calcular(familia, nos.map((n) => (n.id === p.id && !meu ? { ...n, tipo, params: clone(ARQ.blocos[tipo].params) } : n)), fios); return { tipo, meu, erro: r.erro, valor: familia === "tabela" ? 100 - r.erro : r.erro, referencia: r.referencia }; }).sort((a, b) => a.erro - b.erro);
  }

  /* Quando os textos são os avisos do exemplo, dá para conferir se o que ele escreve está certo. */
  function pratica(cap, m, foto) {
    const f = P.fonteDe(cap);
    if (!f || foto.fonte.texto !== null || foto.fonte.acervo !== "avisos") return null;
    const casos = ARQ.casosDeAviso();
    return { certos: casos.filter((c) => ARQ.confereAviso(ARQ.slm.escrever(m, ARQ.comecoDeAviso(...c), m.dic.modo === "letra" ? 170 : 40, 0.1, () => 0.5), ...c)).length, total: casos.length };
  }
  const SEMENTE_ESCRITA = 5;
  function treinar(cap) {
    if (fila[cap] || P.problemas(cap).length) return Promise.resolve(false);
    if (rapido(cap)) { const v = salvar(cap); avisar(cap, "fim"); return Promise.resolve(!!v); }
    const foto = retrato(cap), igual = versoes(cap).filter((v) => v.assinatura === foto.assinatura).length, { m, texto } = montarSlm(cap, 1 + igual), total = P.no(cap).params.passos, acervo = P.acervoDe(cap);
    let tr;
    try { tr = ARQ.slm.treinador(m, texto, total, 1 + igual); } catch (e) { ARQ.recado(e.message); return Promise.resolve(false); }
    const inicio = acervo ? acervo.inicio : m.dic.juntar(m.dic.codificar(texto.slice(0, 200)).slice(0, 4));
    const medir = () => { const a = tr.avaliar(); q.prova.push([tr.feitos(), a.erro, a.acerto]); q.escritos.push([tr.feitos(), ARQ.slm.escrever(m, inicio, m.dic.modo === "letra" ? 70 : 22, 0.6, ARQ.T.sorteador(SEMENTE_ESCRITA).u)]); };
    const q = fila[cap] = { estudo: [], prova: [], escritos: [], total, feitos: 0, referencia: tr.dados.referencia, refAcerto: tr.dados.refAcerto, inicio, pausa: false, foto };
    medir();
    const gasto = { t: 0 };
    return new Promise((fim) => {
      (function andar() {
        if (fila[cap] !== q) { fim(false); return; }
        if (q.pausa) { setTimeout(andar, 120); return; }
        const a = performance.now();
        do { q.estudo.push(tr.passo().erro); q.feitos++; if (q.feitos % Math.max(20, Math.round(total / 16)) === 0) medir(); } while (q.feitos < total && performance.now() - a < 26);
        gasto.t += performance.now() - a;
        if (q.feitos < total) { avisar(cap, "passo"); setTimeout(andar, 4); return; }
        if (q.prova.at(-1)[0] !== total) medir();
        ms = (gasto.t / total) / Math.max(0.3, (m.parametros * m.contexto) / BASE);
        const pr = pratica(cap, m, foto), final = tr.avaliarFinal();
        delete fila[cap]; delete q.foto;
        if (!P.no(cap)) { fim(false); return; }
        guardarVersao(cap, foto, { modelo: m, ms: gasto.t, curva: q, pratica: pr, erro: q.prova.at(-1)[1], acerto: q.prova.at(-1)[2] * 100, final: final ? final.acerto * 100 : null, referencia: q.referencia, refAcerto: q.refAcerto * 100 });
        avisar(cap, "fim"); fim(true);
      })();
    });
  }
  const parar = (cap) => { if (fila[cap]) { delete fila[cap]; avisar(cap, "fim"); } };
  const mudouNoTreino = (cap) => !!fila[cap] && fila[cap].foto.assinatura !== assinatura(cap);

  /* Os exemplos de texto abrem com um treino feito antes, com este mesmo motor. */
  function carregarExemplo(cap) {
    const d = ARQ.exemploTreinado?.[P.fonteDe(cap).params.acervo];
    if (!d) return;
    const { m } = montarSlm(cap), bruto = atob(d.pesos), bytes = new Uint8Array(bruto.length);
    for (let i = 0; i < bruto.length; i++) bytes[i] = bruto.charCodeAt(i);
    const nums = new Float32Array(bytes.buffer);
    if (nums.length !== m.parametros) return;
    let o = 0;
    for (const p of Object.values(m.pesos)) { p.d.set(nums.subarray(o, o + p.d.length)); o += p.d.length; }
    guardarVersao(cap, retrato(cap), { ...d.medidas, modelo: m, curva: d.curva });
  }
  ARQ.treinos = { estado, rotulo, salva, rascunho, atual, emUso, noFluxo, usarNoFluxo, versoes, treinar, salvar, acompanhar, testarMetodos, parar, mudouNoTreino, andamento: (cap) => fila[cap] || null, algum: () => Object.keys(fila)[0] || null, custo, voltarPara, carregarExemplo, rapido, ouvir: (f) => ouvintes.push(f) };
})();
