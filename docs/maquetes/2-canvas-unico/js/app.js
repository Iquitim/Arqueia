/* Junta tudo: topo, lista de blocos, atalhos e as ações que as outras partes usam. */
(() => {
  const { $, $$, esc, ic, num, P } = ARQ, C = ARQ.canvas, T = ARQ.treinos;
  const st = { nome: "Meu laboratório", busca: "", grupos: { fontes: true, modelos: true, decidir: true, agente: true }, dentro: {} };

  /* Lista de blocos */
  const GRUPOS = [
    ["fontes", "Dados", ["textos", "pedidos", "demanda", "hoje"]],
    ["modelos", "Modelos", ["cap_slm", "cap_tabela", "cap_serie"]],
    ["decidir", "Decidir e entregar", ["avisos", "plano", "equipe", "comparar"]],
    ["agente", "Agente e apoios", ["agente", "memoria", "grafo", "agenda", "parceiro"]],
    ...Object.entries(ARQ.familias).map(([k, f]) => [k, f.nome, Object.keys(ARQ.blocos).filter((t) => ARQ.blocos[t].em?.includes(k))]),
  ];
  const semAcento = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const capDoFoco = () => { const n = P.sel && P.no(P.sel); return n ? (P.familia(n) ? n : n.pai ? P.no(n.pai) : null) : null; };
  function paleta() {
    const c = capDoFoco(), fam = c && c.aberta ? P.familia(c) : null, q = semAcento(st.busca.trim());
    const gs = fam ? [GRUPOS.find((g) => g[0] === fam), ...GRUPOS.filter((g) => g[0] !== fam)] : GRUPOS;
    const item = (t) => { const b = ARQ.blocos[t]; return `<button class="pega" data-tipo="${t}" style="--cor:var(--cat-${b.cat})" data-dica="${esc(b.como)}"><span class="chapa">${ic(b.icone)}</span>${esc(b.nome)}</button>`; };
    const h = gs.map(([k, nome, ts]) => {
      const l = q ? ts.filter((t) => semAcento(`${ARQ.blocos[t].nome} ${ARQ.blocos[t].como}`).includes(q)) : ts;
      return l.length ? `<details data-grupo="${k}" ${q || (fam ? st.dentro[k] ?? k === fam : st.grupos[k]) ? "open" : ""}><summary>${nome}${k === fam ? `<small>cápsula aberta</small>` : ""}</summary><div>${l.map(item).join("")}</div></details>` : "";
    }).join("");
    $("#blocos").innerHTML = h || `<p class="sec">Nenhum bloco com “${esc(st.busca)}”.</p>`;
    $$("[data-grupo] summary").forEach((s) => { s.onclick = () => { const g = s.parentElement; (fam ? st.dentro : st.grupos)[g.dataset.grupo] = !g.open; }; });
  }

  /* Topo */
  ARQ.topo = () => {
    const c = capDoFoco(), p = P.pode();
    $("#trilha").innerHTML = c ? `<button class="botao leve" data-fluxo>Fluxo</button>${ic("seta")}<b>${esc(P.nome(c))}</b>` : "";
    const b = $("[data-fluxo]"); if (b) b.onclick = () => { P.sel = null; P.selFio = null; ARQ.mudouSelecao(); C.enquadrar(null); };
    $("[data-acao=desfazer]").disabled = !p.desfazer; $("[data-acao=refazer]").disabled = !p.refazer;
  };
  ARQ.mudouSelecao = () => { C.desenhar(); ARQ.topo(); paleta(); ARQ.painel.pintar(); if (!["conversa", "resultado"].includes(ARQ.doca.aba())) ARQ.doca.pintar(); };
  ARQ.mudou = () => { T.acompanhar(); ARQ.mudouSelecao(); if (["conversa", "resultado"].includes(ARQ.doca.aba()) && !ARQ.doca.ocupado()) ARQ.doca.pintar(); };

  /* Ações */
  ARQ.acrescentar = (tipo, op) => {
    const b = ARQ.blocos[tipo];
    if (!op) {
      const c = b.em && [capDoFoco(), ...P.capsulas().filter((q) => q.aberta), ...P.capsulas()].find((q) => q && b.em.includes(P.familia(q)));
      if (c) { if (!c.aberta) P.abrir(c.id, true); op = { pai: c.id, depois: P.sel }; } else op = C.lugarLivre();
    }
    const id = P.acrescentar(tipo, op), n = P.no(id);
    ARQ.mudou();
    C.mostrar(n.pai || id);
    if (b.familia) { ARQ.recado(`Criei e liguei aos dados: ${b.nome}. Abra para mudar por dentro.`); }
    else if (n.pai && !op.pai) ARQ.recado("Criei um modelo em volta desta peça, já completo.");
    else if (b.sai === "apoio" && P.fios.some((f) => f.de === id)) ARQ.recado(`Já liguei ao agente: ${b.nome}.`);
    else if (ARQ.fluxo.decide(n)) ARQ.recado(`Criei e liguei: ${b.nome}. Execute para ver o resultado.`);
  };
  ARQ.ligar = (de, para) => {
    if (P.no(de).pai === para) { C.desenhar(); return; }
    if (!P.combina(de, para)) { C.desenhar(); ARQ.recado(P.porqueNao(de, para)); return; }
    P.guardar(); P.ligar(de, para);
    ARQ.mudou();
  };
  /* Abrir move a câmera o mínimo, e fechar volta para onde ela estava. */
  const antes = {};
  ARQ.alternar = (id) => {
    const n = P.no(id);
    if (!n.aberta) antes[id] = C.visao();
    P.abrir(id, !n.aberta); P.sel = id; P.selFio = null; ARQ.mudouSelecao();
    if (n.aberta) { C.mostrar(id); antes[id].depois = C.visao(); } else if (antes[id]) { const { depois, ...q } = antes[id], a = C.visao(); if (depois && Math.abs(depois.x - a.x) + Math.abs(depois.y - a.y) < 4 && depois.z === a.z) C.voltarA(q); delete antes[id]; }
  };
  const DESFAZ = { nome: "Desfazer", faz: () => desfazer(P.desfazer) };
  ARQ.removerSelecao = () => {
    if (P.selFio !== null) { P.guardar(); P.fios.splice(P.selFio, 1); P.selFio = null; ARQ.mudou(); ARQ.recado("Ligação removida.", DESFAZ); return; }
    const n = P.sel && P.no(P.sel);
    if (!n) return;
    const nome = P.nome(n);
    T.parar(n.id); P.remover(n.id); ARQ.mudou();
    ARQ.recado(`Removido: ${nome}.`, DESFAZ);
  };
  ARQ.treinar = async (cap) => {
    const c = P.no(cap), pr = P.problemas(cap), f = P.familia(c);
    if (pr.length) { P.sel = pr[0].no; P.selFio = null; ARQ.mudouSelecao(); ARQ.recado(pr[0].texto); return false; }
    if (T.algum()) { ARQ.recado("Já há um modelo aprendendo. Espere ele terminar."); return false; }
    const usada = T.noFluxo(cap), promessa = T.treinar(cap);
    if (f === "slm") { ARQ.mudouSelecao(); ARQ.doca.mostrar("treino"); }
    if (!await promessa) return false;
    const v = T.versoes(cap).at(-1);
    if (!usada) { ARQ.recado(`${P.nome(c)} aprendeu: ${ARQ.vereditos.placar(f, v)}.`); return true; }
    ARQ.conseguiu("treino");
    const x = ARQ.vereditos.contra(f, v, usada);
    ARQ.recado(`${P.nome(c)}: a versão ${v.n} ${x.quem === "outro" ? "usou outros dados" : `é ${x.texto.toLowerCase()}`}.`, { nome: "Usar no fluxo", faz: () => ARQ.usar(cap, v.n) });
    return true;
  };
  ARQ.usar = (cap, n) => { T.usarNoFluxo(cap, n); ARQ.mudou(); ARQ.recado(`O fluxo e o agente agora usam a versão ${n} de ${P.nome(P.no(cap))}.`); };
  ARQ.recomecar = (k = "central") => { P.guardar(); if (T.algum()) T.parar(T.algum()); const slm = P.EXEMPLOS[k](); ARQ.fluxo.limpar(); ARQ.doca.limpar(); preparar(slm); ARQ.mudou(); C.enquadrar(null, false); };
  function preparar(slm) { if (slm) T.carregarExemplo(slm); P.capsulas().forEach((c) => { if (T.rapido(c.id)) T.salvar(c.id); }); }

  /* Executar faz os dados percorrerem o fluxo. Só pergunta se faltar um treino demorado. */
  let executando = false;
  ARQ.executar = async () => {
    const caps = P.capsulas(), ruim = caps.find((c) => T.estado(c.id) === "problema" && !T.noFluxo(c.id));
    if (executando) return;
    if (!P.nos.length) { ARQ.recado("Acrescente um bloco para começar."); return; }
    if (ruim) { await ARQ.treinar(ruim.id); return; }
    caps.forEach((c) => { if (T.rapido(c.id) && !T.noFluxo(c.id)) T.salvar(c.id); });
    const falta = caps.filter((c) => !T.noFluxo(c.id));
    if (!falta.length) { correr(); return; }
    const total = falta.reduce((a, c) => a + T.custo(c.id).segundos, 0);
    ARQ.dialogo("Falta treinar", `<p>${falta.map((c) => `<b>${esc(P.nome(c))}</b>`).join(" e ")} ainda não aprendeu. Leva cerca de ${num(Math.max(1, total))} s neste computador.</p><div class="linha"><button class="botao principal" data-sim>Treinar e executar</button><button class="botao" data-nao>Executar sem ele</button></div>`, (d) => {
      $("[data-sim]", d).onclick = async () => { d.close(); for (const c of falta) if (!await ARQ.treinar(c.id)) return; correr(); };
      $("[data-nao]", d).onclick = () => { d.close(); correr(); };
    });
  };
  async function correr() {
    executando = true;
    ARQ.doca.mostrar("resultado");
    await ARQ.fluxo.executar(async (id) => { C.semPulso(); C.pulsar(id); ARQ.doca.executando(true); await new Promise((r) => setTimeout(r, ARQ.semMovimento() ? 0 : 230)); });
    C.semPulso(); executando = false;
    ARQ.doca.executando(false);
    ARQ.conseguiu("executa");
    ARQ.painel.pintar();
    const pend = P.capsulas().find((c) => T.estado(c.id) === "mudou" || T.estado(c.id) === "rascunho");
    if (pend) ARQ.recado(`${P.nome(pend)} mudou, mas o fluxo usou a versão ${T.noFluxo(pend.id).n}, que você escolheu.`);
  }

  /* Exemplos: várias famílias, e não só árvore ou LEBRE. */
  const GALERIA = [
    ["central", "caminhao", "Central de entregas", "Texto, tabela e série juntos: prever, planejar o dia, avisar o cliente e conversar."],
    ["licao", "dentro", "Lição: por dentro do Transformer", "Um contador de histórias pequeno, feito para ser aberto e desmontado."],
    ["metodos", "comparar", "Quatro métodos, a mesma tabela", "Árvore, vizinhos, árvores em sequência e rede neural lado a lado."],
    ["previsoes", "serie", "Quatro jeitos de prever", "Repetir a semana, tendência, combinar dias e copo de provas."],
    ["planejar", "plano", "Pesquisa operacional", "A mesma previsão e dois objetivos: menos atrasos ou mais entregas."],
  ];
  const projeto = () => ARQ.dialogo("Por onde começar", `<div class="comecos">${GALERIA.map(([k, i, t, d]) => `<button data-comeco="${k}" style="--cor:var(--acao)"><span class="chapa">${ic(i)}</span><span><b>${t}</b><small>${d}</small></span></button>`).join("")}<button data-comeco="vazio" style="--cor:var(--texto-2)"><span class="chapa">${ic("mais")}</span><span><b>Canvas vazio</b><small>Você monta tudo.</small></span></button></div><p class="sec">O fluxo atual volta com Ctrl+Z. A maquete não salva arquivos: ao fechar a página, tudo volta ao exemplo.</p>`, (d) => {
    $$("[data-comeco]", d).forEach((b) => { b.onclick = () => {
      d.close();
      if (b.dataset.comeco !== "vazio") { ARQ.recomecar(b.dataset.comeco); return; }
      if (T.algum()) T.parar(T.algum());
      P.vazio(); ARQ.fluxo.limpar(); ARQ.doca.limpar(); ARQ.mudou(); C.enquadrar(null, false);
    }; });
  });
  const ajuda = () => ARQ.dialogo("Ajuda", `<p>Dados entram pela esquerda, modelos aprendem com eles, e o agente usa os modelos. Cada modelo é uma cápsula: abra, mude as peças e treine de novo.</p><table><tbody>${[["Mover o canvas", "arrastar o fundo"], ["Zoom", "roda do mouse"], ["Ligar blocos", "puxar da bolinha da direita, ou “Ligar a” no painel"], ["Pôr uma peça no meio", "soltar sobre um fio"], ["Abrir uma cápsula", "clique duplo ou Enter"], ["Remover", "Delete"], ["Duplicar", "Ctrl+D"], ["Desfazer e refazer", "Ctrl+Z e Ctrl+Y"], ["Buscar bloco", "Ctrl+K"], ["Mover com o teclado", "setas"]].map(([a, b]) => `<tr><td>${a}</td><td><b>${b}</b></td></tr>`).join("")}</tbody></table>`);
  function tema(t) { document.documentElement.dataset.tema = t; $("#logo").src = t === "escuro" ? "../../../marca/Arqueia-logo-horizontal-fundo-escuro.svg" : "../../../marca/Arqueia-logo-horizontal.svg"; }
  const desfazer = (f) => { if (f()) ARQ.mudou(); };
  const ACOES = {
    executar: () => ARQ.executar(), projeto, ajuda, desfazer: () => desfazer(P.desfazer), refazer: () => desfazer(P.refazer), mais: () => C.zoom(1.2), menos: () => C.zoom(1 / 1.2), tudo: () => C.enquadrar(null),
    tema: () => { tema(document.documentElement.dataset.tema === "escuro" ? "claro" : "escuro"); ARQ.painel.pintar(); },
  };
  addEventListener("keydown", (e) => {
    if (ARQ.dentro.aberto()) { ARQ.dentro.tecla(e); return; }
    if ($("#dialogo").open) return;
    const escreve = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && e.target.type !== "range" && e.target.type !== "checkbox", k = e.key.toLowerCase();
    const faz = (f) => { e.preventDefault(); f(); };
    if (e.key === "F1") faz(ajuda);
    else if (e.ctrlKey && k === "k") faz(() => $("#busca").focus());
    else if (escreve) return;
    else if (e.ctrlKey && k === "z") faz(e.shiftKey ? ACOES.refazer : ACOES.desfazer);
    else if (e.ctrlKey && k === "y") faz(ACOES.refazer);
    else if (e.ctrlKey && k === "d") faz(() => { if (P.sel) { P.duplicar(P.sel); ARQ.mudou(); } });
    else if (e.key === "Delete" || e.key === "Backspace") faz(ARQ.removerSelecao);
    else if (e.key === "Escape") { P.sel = null; P.selFio = null; ARQ.mudouSelecao(); }
  });

  let ultimo = 0;
  T.ouvir((cap, tipo) => {
    if (tipo === "passo") { if (performance.now() - ultimo < 110) return; ultimo = performance.now(); C.atualizarEstado(cap); ARQ.doca.passo(cap); return; }
    ARQ.mudou();
  });

  /* Início */
  $$("[data-acao]").forEach((b) => { b.innerHTML = `${b.dataset.ic ? ic(b.dataset.ic) : ""}${b.textContent}`; b.onclick = () => ACOES[b.dataset.acao](); });
  $("#busca").oninput = (e) => { st.busca = e.target.value; paleta(); };
  $("#blocos").addEventListener("pointerdown", (e) => { const b = e.target.closest("[data-tipo]"); if (b && e.button === 0) { e.preventDefault(); C.arrastarDaLista(e, b.dataset.tipo); } });
  $("#blocos").addEventListener("click", (e) => { const b = e.target.closest("[data-tipo]"); if (b && e.detail === 0) ARQ.acrescentar(b.dataset.tipo); });
  tema(matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro");
  C.montar($("#canvas")); ARQ.painel.montar($("#painel")); ARQ.doca.montar($("#doca")); ARQ.dentro.montar($("#dentro"));
  preparar(P.EXEMPLOS.central());
  ARQ.mudou();
  C.enquadrar(null, false);
})();
