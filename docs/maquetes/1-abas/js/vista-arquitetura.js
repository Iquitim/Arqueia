/* Espaço Arquitetura: grafo, validação, custo ao vivo e detalhes do bloco. */
(() => {
  const { $, $$, esc, ic, num, curto, tempo } = ARQ;
  const CTX = 256, TOKENS = 20e6, FLOPS = 60e9;
  const modelo = { sel: null, fio: null, lista: false, visoes: {}, passado: {}, futuro: {}, base: {} };
  let tela = null, raiz = null, editando = false, proximo = 100;

  const proj = () => ARQ.projetos[ARQ.estado.projeto];
  const tipo = (n) => ARQ.tipos[n.tipo];
  const acha = (id) => proj().nos.find((n) => n.id === id);
  const nome = (n) => n.nome || tipo(n).nome;
  const anterior = (id) => { const l = proj().ligacoes.find((q) => q.para === id); return l && acha(l.de); };
  function dim(n, visto = new Set()) {
    if (!n || visto.has(n.id)) return null;
    visto.add(n.id);
    return n.params.d || (tipo(n).entra === "vetor" ? dim(anterior(n.id), visto) : null);
  }
  function noCaminho() {
    const ids = new Set(), fila = proj().nos.filter((n) => tipo(n).final).map((n) => n.id);
    while (fila.length) { const id = fila.pop(); if (ids.has(id)) continue; ids.add(id); const a = anterior(id); if (a) fila.push(a.id); }
    return ids;
  }
  function problemas() {
    const ps = [], uteis = noCaminho();
    if (!proj().nos.some((n) => tipo(n).final)) ps.push({ no: null, titulo: "Falta uma saída", texto: "Acrescente um bloco de Saída para o modelo produzir um resultado." });
    for (const n of proj().nos) {
      const t = tipo(n), a = anterior(n.id), p = n.params;
      if (t.entra && !a) ps.push({ no: n.id, titulo: "Falta uma entrada", texto: `${nome(n)} precisa receber algo de um bloco anterior.` });
      if (t.entra === "vetor" && a && p.d && dim(a) && dim(a) !== p.d) {
        ps.push({ no: n.id, titulo: "Os tamanhos não combinam", texto: `${nome(a)} entrega ${dim(a)} números por pedaço, mas ${nome(n)} espera ${p.d}.`, botao: `Usar ${dim(a)} aqui`, corrigir: () => { p.d = dim(a); } });
      }
      if (n.tipo === "atencao" && p.d % p.cabecas) {
        const c = [...Array(p.cabecas)].map((_, i) => p.cabecas - i).find((q) => p.d % q === 0);
        ps.push({ no: n.id, titulo: "As cabeças não dividem o tamanho", texto: `${p.d} números não podem ser repartidos igualmente entre ${p.cabecas} cabeças.`, botao: `Usar ${c} cabeças`, corrigir: () => { p.cabecas = c; } });
      }
      if (!uteis.has(n.id) && !ps.some((q) => q.no === n.id)) ps.push({ no: n.id, titulo: "Bloco solto", texto: `${nome(n)} não chega até a saída, então não participa do modelo.` });
    }
    return ps;
  }
  function custo() {
    const uteis = noCaminho(), ns = proj().nos.filter((n) => uteis.has(n.id)), vocab = (ns.find((n) => n.tipo === "token") || { params: { vocab: 0 } }).params.vocab;
    let p = 0, ativ = 0;
    for (const n of ns) {
      const { d, repetir: r } = n.params;
      if (n.tipo === "emb") p += vocab * d;
      if (n.tipo === "atencao") { p += r * (4 * d * d + 2 * n.params.expansao * d * d + 4 * d); ativ += r * d * 14; }
      if (n.tipo === "recorrente") { p += r * (6 * d * d + 3 * d); ativ += r * d * 6; }
      if (n.tipo === "norm") p += 2 * (dim(n) || 0);
    }
    return { p, mem: p * 16 + ativ * 16 * CTX * 4, seg: (6 * p * TOKENS) / FLOPS };
  }
  ARQ.custoAtual = custo;
  ARQ.problemasAtuais = problemas;

  /* Histórico */
  const id = () => ARQ.estado.projeto;
  const foto = () => JSON.stringify({ nos: proj().nos, ligacoes: proj().ligacoes });
  function guardar() { (modelo.passado[id()] ||= []).push(foto()); modelo.futuro[id()] = []; }
  function voltar(de, para) {
    const pilha = modelo[de][id()] || [];
    if (!pilha.length) return;
    (modelo[para][id()] ||= []).push(foto());
    Object.assign(proj(), JSON.parse(pilha.pop()));
    modelo.sel = modelo.fio = null;
    redesenhar();
  }
  ARQ.desfazer = () => voltar("passado", "futuro");
  ARQ.refazer = () => voltar("futuro", "passado");
  function mudar(f) { guardar(); f(); redesenhar(); }

  function ligar(de, para) {
    const a = acha(de), b = acha(para), ta = tipo(a), tb = tipo(b);
    if (!tb.entra || ta.final) { ARQ.recado(ta.final ? `${nome(a)} é o fim do modelo e não envia nada adiante.` : `${nome(b)} é um começo e não recebe ligações.`); tela.desenhar(); return; }
    if (ta.sai !== tb.entra) {
      const NOMES = { texto: "textos", ids: "números de pedaços", vetor: "listas de valores", tabela: "uma tabela", serie: "uma série", previsao: "previsões" };
      const ponte = Object.values(ARQ.tipos).find((t) => t.entra === ta.sai && t.sai === tb.entra);
      ARQ.recado(`${nome(a)} envia ${NOMES[ta.sai]}, e ${nome(b)} espera ${NOMES[tb.entra]}. ${ponte ? `Sugestão: coloque ${ponte.nome} entre eles.` : "Esses blocos não se combinam."}`);
      tela.desenhar(); return;
    }
    let q = a; const visto = new Set();
    while (q && !visto.has(q.id)) { if (q.id === para) { ARQ.recado("Essa ligação criaria uma volta, que este tipo de modelo não aceita."); tela.desenhar(); return; } visto.add(q.id); q = anterior(q.id); }
    mudar(() => { proj().ligacoes = proj().ligacoes.filter((l) => l.para !== para); proj().ligacoes.push({ de, para }); });
  }
  function acrescentar(t) {
    mudar(() => {
      const s = modelo.sel && acha(modelo.sel), n = { id: `x${proximo++}`, tipo: t, x: s ? s.x : 270, y: s ? s.y + 130 : 340, params: { ...ARQ.tipos[t].params } };
      if (n.params.d && s && dim(s)) n.params.d = dim(s);
      while (proj().nos.some((o) => Math.abs(o.x - n.x) < 200 && Math.abs(o.y - n.y) < 80)) n.y += 110;
      proj().nos.push(n); modelo.sel = n.id; modelo.fio = null;
    });
    tela.ajustar();
    tela.revelar(modelo.sel, 340);
    ARQ.recado("Bloco acrescentado. Ligue-o pelas portas ou pelo painel à direita.");
  }
  function remover() {
    if (modelo.fio !== null) { const f = modelo.fio; modelo.fio = null; mudar(() => { proj().ligacoes.splice(f, 1); }); return; }
    const s = modelo.sel;
    if (!s) return;
    modelo.sel = null;
    mudar(() => {
      const antes = proj().ligacoes.find((l) => l.para === s), depois = proj().ligacoes.filter((l) => l.de === s);
      proj().ligacoes = proj().ligacoes.filter((l) => l.de !== s && l.para !== s);
      if (antes) for (const l of depois) if (tipo(acha(antes.de)).sai === tipo(acha(l.para)).entra) proj().ligacoes.push({ de: antes.de, para: l.para });
      proj().nos = proj().nos.filter((n) => n.id !== s);
    });
    ARQ.recado("Bloco removido. Ctrl+Z desfaz.");
  }
  ARQ.removerBloco = remover;

  function resumo(n) {
    const p = n.params;
    switch (n.tipo) {
      case "texto": case "tabela": case "serie": return `${proj().total} ${proj().unidade}`;
      case "token": return `${num(p.vocab)} pedaços conhecidos`;
      case "emb": return `${p.d} números por pedaço`;
      case "atencao": case "recorrente": return `${p.repetir} ${p.repetir > 1 ? "camadas" : "camada"}`;
      case "preparo": return `${p.colunas} colunas`;
      case "arvore": return `até ${p.profundidade} perguntas`;
      case "lebre": return `evidência de ${p.alfa}%`;
      default: return { norm: "estabiliza os valores", saida: "probabilidades", avaliar: "casos nunca vistos" }[n.tipo];
    }
  }
  function rotulo(l) {
    const a = acha(l.de), b = acha(l.para), s = tipo(a).sai, d = dim(a);
    const erro = s === "vetor" && b.params.d && d && b.params.d !== d;
    const formato = { ids: `Formato técnico: [lote, ${CTX}]`, vetor: `Formato técnico: [lote, ${CTX}, ${d || "?"}]` }[s];
    if (erro) return { erro, dica: formato, texto: `${d} ≠ ${b.params.d}` };
    return { dica: formato, texto: { texto: "textos", ids: "números", vetor: `${d || "?"} valores`, tabela: "tabela", serie: "série", previsao: "previsões" }[s] };
  }

  function painelCusto() {
    if (id() !== "slm") return `<div><small>Custo</small><strong>não estimado nesta maquete</strong></div>`;
    const c = custo(), b = modelo.base.slm || c, dif = (v, w) => {
      const q = w ? Math.round((v / w - 1) * 100) : 0;
      return q ? `<small class="${q > 0 ? "sobe" : "desce"}">${q > 0 ? "▲" : "▼"} ${num(Math.abs(q))}% sobre o original</small>` : `<small>igual ao original</small>`;
    };
    return `<div><small>Parâmetros</small><strong>${curto(c.p)}</strong>${dif(c.p, b.p)}</div><div><small>Memória para treinar</small><strong>~${num(c.mem / 1e6)} MB</strong>${dif(c.mem, b.mem)}</div><div><small>Tempo de treino</small><strong>~${tempo(c.seg / 2)} a ${tempo(c.seg * 3)}</strong>${dif(c.seg, b.seg)}</div><span class="selo estimado">conta aproximada, não medida</span>`;
  }
  function campo(n, c) {
    return `<div class="campo"><label for="c-${c.chave}"><span>${esc(c.nome)}</span><output>${num(n.params[c.chave])}</output></label><input id="c-${c.chave}" type="range" data-campo="${c.chave}" min="${c.min}" max="${c.max}" step="${c.passo}" value="${n.params[c.chave]}"><small>${esc(c.ajuda)}</small></div>`;
  }
  const FECHAR = `<button class="botao leve" data-recolher>Fechar</button>`;
  function situacao() {
    const n = problemas().length;
    return `<button class="selo situacao ${n ? "erro" : "bom"}" data-situacao>${n ? `! ${n} ${n > 1 ? "ajustes" : "ajuste"} a fazer` : "✓ pronto para treinar"}</button>`;
  }
  function pintarCusto() {
    const c = $("#custo", raiz);
    c.innerHTML = painelCusto() + situacao();
    $("[data-situacao]", c).onclick = () => { modelo.sel = modelo.fio = null; modelo.aberto = true; redesenhar(); };
  }
  function recolher() { modelo.sel = modelo.fio = null; modelo.aberto = false; redesenhar(); }
  function detalhes() {
    const ps = problemas(), n = modelo.sel && acha(modelo.sel);
    const aviso = (lista) => lista.map((p) => `<div class="problema"><b>${esc(p.titulo)}</b><span>${esc(p.texto)}</span>${p.botao ? `<button class="botao" data-corrigir="${ps.indexOf(p)}">${esc(p.botao)}</button>` : p.no && p.no !== modelo.sel ? `<button class="botao" data-ver="${p.no}">Ver bloco</button>` : ""}</div>`).join("");
    if (modelo.fio !== null && proj().ligacoes[modelo.fio]) {
      const l = proj().ligacoes[modelo.fio];
      return `<div class="linha entre"><h2>Ligação</h2>${FECHAR}</div><p>De <b>${esc(nome(acha(l.de)))}</b> para <b>${esc(nome(acha(l.para)))}</b></p><p class="sec">Passa por aqui: ${esc(rotulo(l).texto)}</p><button class="botao" data-remover>Remover ligação</button>`;
    }
    if (!n) return `<div class="linha entre"><h2>${ps.length ? "O que falta ajustar" : "Modelo pronto"}</h2>${FECHAR}</div>${ps.length ? aviso(ps) : `<span><span class="selo bom">✓ sem problemas</span></span><p class="sec">Este modelo pode ser treinado, inspecionado e exportado.</p>`}<p class="sec">Selecione um bloco para ver como ele funciona e ajustá-lo.</p>`;
    const t = tipo(n), simples = t.campos.filter((c) => !c.avancado), extra = t.campos.filter((c) => c.avancado);
    const mexido = extra.some((c) => n.params[c.chave] !== t.params[c.chave]);
    const destinos = t.final ? [] : proj().nos.filter((m) => m.id !== n.id && tipo(m).entra === t.sai);
    return `<div class="linha entre"><div class="linha"><span style="color:var(--cat-${t.cat})">${ic(n.tipo)}</span><h2>${esc(nome(n))}</h2></div>${FECHAR}</div>${aviso(ps.filter((p) => p.no === n.id))}
      <div class="explica"><b>Como funciona</b><span>${esc(t.como)}</span></div>
      ${simples.map((c) => campo(n, c)).join("") || `<p class="sec">Este bloco não precisa de ajustes.</p>`}
      ${extra.length ? `<details id="mais" ${modelo.mais ? "open" : ""}><summary>Mais ajustes <span class="selo">${mexido ? "personalizados" : "recomendados"}</span></summary><div class="pilha" style="margin-top:12px">${extra.map((c) => campo(n, c)).join("")}</div></details>` : ""}
      ${destinos.length ? `<div class="campo"><label for="ligar-a">Ligar a</label><select id="ligar-a"><option value="">Escolha um bloco</option>${destinos.map((m) => `<option value="${m.id}">${esc(nome(m))} (${esc(resumo(m))})</option>`).join("")}</select></div>` : ""}
      <button class="botao" data-remover>Remover bloco</button>`;
  }
  function listaBlocos() {
    return `<div class="miolo" style="height:100%;padding-top:100px"><table><thead><tr><th>Bloco</th><th>Configuração</th><th>Recebe de</th><th>Situação</th></tr></thead><tbody>${proj().nos.map((n) => { const a = anterior(n.id), ruim = problemas().some((p) => p.no === n.id); return `<tr><td><button class="botao leve" data-ver="${n.id}">${esc(nome(n))}</button></td><td>${esc(resumo(n))}</td><td>${a ? esc(nome(a)) : "—"}</td><td>${ruim ? `<span class="selo erro">! ajustar</span>` : `<span class="selo bom">✓ ok</span>`}</td></tr>`; }).join("")}</tbody></table></div>`;
  }

  function painel() {
    const d = $("#detalhes", raiz), aberto = !!modelo.sel || modelo.fio !== null || modelo.aberto;
    d.hidden = !aberto;
    d.parentElement.classList.toggle("aberta", aberto);
    if (!aberto) { d.innerHTML = ""; return; }
    d.innerHTML = detalhes();
    $("[data-recolher]", d).onclick = recolher;
    const mais = $("#mais", d);
    if (mais) mais.ontoggle = () => { modelo.mais = mais.open; };
    if (tela && modelo.sel) tela.revelar(modelo.sel, 340);
    $$("[data-corrigir]", d).forEach((b) => { const p = problemas()[b.dataset.corrigir]; b.onclick = () => mudar(p.corrigir); });
    ligarVer(d);
    $$("[data-remover]", d).forEach((b) => { b.onclick = remover; });
    const sel = $("#ligar-a", d);
    if (sel) sel.onchange = () => sel.value && ligar(modelo.sel, sel.value);
    $$("[data-campo]", d).forEach((i) => {
      i.oninput = () => {
        if (!editando) { guardar(); editando = true; }
        acha(modelo.sel).params[i.dataset.campo] = Number(i.value);
        $("output", i.parentElement).textContent = num(i.value);
        pintarCusto();
        if (tela) tela.desenhar();
      };
      i.onchange = () => { editando = false; const f = i.id; painel(); const e = $(`#${f}`, raiz); if (e) e.focus(); ARQ.topo(); };
    });
  }
  function ligarVer(el) { $$("[data-ver]", el).forEach((b) => { b.onclick = () => { modelo.sel = b.dataset.ver; modelo.fio = null; redesenhar(); }; }); }
  function redesenhar() {
    if (!raiz || !raiz.isConnected) return;
    pintarCusto();
    if (modelo.lista) { $("#area", raiz).innerHTML = listaBlocos(); ligarVer($("#area", raiz)); } else if (tela) tela.desenhar();
    $("[data-cmd=desfazer]", raiz).disabled = !(modelo.passado[id()] || []).length;
    $("[data-cmd=refazer]", raiz).disabled = !(modelo.futuro[id()] || []).length;
    painel(); ARQ.topo();
  }

  ARQ.vistas.arquitetura = {
    montar(el) {
      raiz = el;
      modelo.base[id()] ||= custo();
      if (modelo.sel && !acha(modelo.sel)) modelo.sel = null;
      modelo.fio = null;
      modelo.aberto = !modelo.sel && problemas().length > 0;
      const doProjeto = { slm: ["texto", "token", "emb", "atencao", "recorrente", "norm", "saida"], tabular: ["tabela", "preparo", "arvore", "avaliar"], serie: ["serie", "lebre", "avaliar"] }[id()];
      const grupos = Object.keys(ARQ.categorias).map((c) => [c, doProjeto.filter((t) => ARQ.tipos[t].cat === c)]).filter(([, q]) => q.length);
      el.innerHTML = `<div class="duas com-flutuante"><aside class="lateral paleta"><h2>Blocos</h2><p class="sec">Clique para acrescentar.</p>${grupos.map(([c, ts]) => `<h3 style="--cor:var(--cat-${c})"><i></i>${ARQ.categorias[c]}</h3>${ts.map((t) => `<button class="item" style="--cor:var(--cat-${c})" data-novo="${t}">${ic(t)}${esc(ARQ.tipos[t].nome)}</button>`).join("")}`).join("")}</aside>
        <section class="canvas-area" aria-label="Arquitetura do modelo"><div id="area" style="position:absolute;inset:0"></div><div class="custo" id="custo"></div>
        <div class="barra-canvas"><button class="icone" data-cmd="desfazer" aria-label="Desfazer" data-dica="Desfazer (Ctrl+Z)">${ic("desfazer")}</button><button class="icone" data-cmd="refazer" aria-label="Refazer" data-dica="Refazer (Ctrl+Y)">${ic("refazer")}</button><button class="icone" data-cmd="menos" aria-label="Diminuir" data-dica="Diminuir">${ic("menos")}</button><button class="icone" data-cmd="mais" aria-label="Aumentar" data-dica="Aumentar">${ic("mais")}</button><button class="icone" data-cmd="ajustar" aria-label="Ajustar à tela" data-dica="Ajustar à tela">${ic("ajustar")}</button><button class="icone" data-cmd="lista" aria-label="Alternar entre desenho e lista" data-dica="Desenho ou lista">${ic("lista")}</button></div>
        <aside class="lateral flutuante pilha" id="detalhes" aria-label="Detalhes" hidden></aside></section></div>`;
      const montarTela = (enquadrar) => {
        if (modelo.lista) { tela = null; return; }
        tela = ARQ.canvas($("#area", el), {
          tipos: ARQ.tipos, nos: () => proj().nos, ligacoes: () => proj().ligacoes, visao: (modelo.visoes[id()] ||= { x: 60, y: 110, z: 1, nova: true }),
          sel: () => modelo.sel, selFio: () => modelo.fio, erro: (n) => problemas().some((p) => p.no === n.id), resumo, rotulo,
          combina: (a, b) => tipo(acha(a)).sai === tipo(acha(b)).entra, antesDeMudar: guardar, aoLigar: ligar,
          aoSel: (s) => { modelo.sel = s; modelo.fio = null; modelo.aberto = false; redesenhar(); }, aoSelFio: (i) => { modelo.fio = i; modelo.sel = null; redesenhar(); },
        });
        const v = modelo.visoes[id()];
        if (v.nova || enquadrar) { delete v.nova; tela.ajustar(); }
      };
      montarTela();
      $$("[data-novo]", el).forEach((b) => { b.onclick = () => { if (modelo.lista) { modelo.lista = false; montarTela(); } acrescentar(b.dataset.novo); }; });
      const cmd = { desfazer: ARQ.desfazer, refazer: ARQ.refazer, menos: () => tela && tela.zoom(1 / 1.2), mais: () => tela && tela.zoom(1.2), ajustar: () => tela && tela.ajustar(), lista: () => { modelo.lista = !modelo.lista; montarTela(true); redesenhar(); } };
      $$("[data-cmd]", el).forEach((b) => { b.onclick = cmd[b.dataset.cmd]; });
      redesenhar();
    },
    selecionar(s) { modelo.sel = s; },
  };
})();
