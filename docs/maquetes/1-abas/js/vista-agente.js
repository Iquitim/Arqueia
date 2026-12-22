/* Espaços Montagem e Execução do agente. A execução é um roteiro SIMULADO. */
(() => {
  const { $, $$, esc, ic } = ARQ;
  const st = { de: null, sel: null, passo: -1, rodando: false, permitido: null, parou: false, enviados: 0 };
  let tela = null, raiz = null, relogio = null;
  const ag = () => ARQ.agenteAtual(), acha = (id) => ag().nos.find((q) => q.id === id);
  const naExecucao = () => ARQ.estado.espaco === "execucao" && ARQ.estado.agente === st.de && raiz && raiz.isConnected;
  const GRUPOS = { processamento: "Modelos", representacao: "Conhecimento", entrada: "Mundo externo", saida: "Saída" };

  function trocou() {
    if (st.de === ARQ.estado.agente) return;
    clearInterval(relogio); relogio = null;
    Object.assign(st, { de: ARQ.estado.agente, passo: -1, rodando: false, permitido: null, parou: false, enviados: 0 });
  }
  function canvas(area, ativo, aoSel) {
    const tipos = ARQ.tiposAgente;
    const t = ARQ.canvas(area, {
      tipos, nos: () => ag().nos, ligacoes: () => ag().ligacoes, sel: () => st.sel, selFio: () => (ativo() ? ag().ligacoes.findIndex((l) => l.para === ativo()) : null),
      erro: () => false, resumo: ARQ.resumoAgente, rotulo: (l) => ({ texto: tipos[acha(l.para).tipo].rotulo }), combina: () => false, ativo, antesDeMudar() {}, aoSel, aoSelFio() {},
      aoLigar: () => { ARQ.recado("Nesta maquete, as ligações do agente são fixas."); t.desenhar(); },
    });
    t.ajustar();
    return t;
  }

  /* Montagem */
  const AJUSTES = {
    condutor: () => `<div class="campo"><label for="limite"><span>Máximo de passos</span><output>${ag().limite}</output></label><input type="range" id="limite" min="3" max="12" value="${ag().limite}"><small>Ao chegar ao limite, o agente para e avisa. Nada continua escondido.</small></div>`,
    memoria: () => `<button class="botao" data-saber="memoria">Ver o que ele lembra</button>`,
    grafo: () => `<button class="botao" data-saber="grafo">Ver as relações</button>`,
    especialista: (q) => `<p><b>Versão:</b> v3, aprovada no Laboratório.</p><button class="botao" data-investigar="${q.id}">Abrir o modelo</button>`,
    mcp: () => `<p><b>Permissão:</b> ler a agenda. Não pode alterar.</p>`,
    a2a: () => `<div class="campo"><label for="regra">Pode enviar dados?</label><select id="regra"><option value="perguntar">Perguntar antes de cada envio</option><option value="nunca" ${ag().regra === "nunca" ? "selected" : ""}>Nunca</option></select></div>`,
  };
  function ficha() {
    const d = $("#ficha-agente", raiz), q = st.sel && acha(st.sel);
    if (d.hidden === !!q) { d.hidden = !q; d.parentElement.classList.toggle("aberta", !!q); tela.ajustar(q ? 320 : 0); }
    if (!q) { d.innerHTML = ""; return; }
    const t = ARQ.tiposAgente[q.tipo];
    d.innerHTML = `<div class="linha entre"><div class="linha"><span style="color:var(--cat-${t.cat})">${ic(q.icone || t.icone)}</span><h2>${esc(q.nome)}</h2></div><button class="botao leve" data-recolher>Fechar</button></div>
      <div class="explica"><b>Como funciona</b><span>${esc(t.como)}</span></div>${AJUSTES[q.tipo] ? AJUSTES[q.tipo](q) : `<p class="sec">Este componente não precisa de ajustes.</p>`}`;
    $("[data-recolher]", d).onclick = () => escolher(null);
    const limite = $("#limite", d), regra = $("#regra", d);
    if (limite) limite.oninput = () => { ag().limite = Number(limite.value); $("output", d).textContent = limite.value; tela.desenhar(); resumoTopo(); };
    if (regra) regra.onchange = () => { ag().regra = regra.value; tela.desenhar(); resumoTopo(); };
    $$("[data-saber]", d).forEach((b) => { b.onclick = () => ARQ.abrirConhecimento(b.dataset.saber); });
    $$("[data-investigar]", d).forEach((b) => { b.onclick = () => ARQ.investigar(b.dataset.investigar); });
  }
  function escolher(s) { st.sel = s; tela.desenhar(); ficha(); }
  function resumoTopo() {
    const a = ag(), meus = a.nos.filter((q) => q.modelo).length, fora = a.nos.some((q) => q.tipo === "a2a");
    const envio = !fora ? "nenhum" : a.regra === "nunca" ? "bloqueado" : "só com permissão";
    $("#resumo-agente", raiz).innerHTML = `<div><small>Modelos feitos aqui</small><strong>${meus}</strong></div><div><small>Limite</small><strong>${a.limite} passos</strong></div><div><small>Envio para fora</small><strong>${envio}</strong></div>`;
  }
  ARQ.vistas.montagem = {
    montar(el) {
      raiz = el;
      trocou();
      const grupo = (c) => `<h3 style="--cor:var(--cat-${c})"><i></i>${GRUPOS[c]}</h3>${Object.values(ARQ.tiposAgente).filter((t) => t.cat === c).map((t) => `<div class="item" style="--cor:var(--cat-${c})">${ic(t.icone)}${esc(t.nome)}</div>`).join("")}`;
      el.innerHTML = `<div class="duas com-flutuante"><aside class="lateral paleta"><h2>Componentes</h2><p class="sec">Nesta maquete, o agente já vem montado.</p>${Object.keys(GRUPOS).map(grupo).join("")}</aside>
        <section class="canvas-area" aria-label="Montagem do agente"><div id="area-agente" style="position:absolute;inset:0"></div><div class="custo" id="resumo-agente"></div><aside class="lateral flutuante pilha" id="ficha-agente" aria-label="Detalhes" hidden></aside></section></div>`;
      tela = canvas($("#area-agente", el), () => null, escolher);
      resumoTopo(); ficha();
    },
  };

  /* Execução */
  const textoPasso = (p) => {
    if (!p.pede || st.permitido === null) return p.texto;
    return st.permitido ? "Você permitiu uma vez. Pergunta enviada (simulação)." : "Você não permitiu. Nada foi enviado.";
  };
  function trilha() {
    if (st.passo < 0) return `<p class="sec">Clique em Executar para acompanhar cada decisão.</p>`;
    const passos = ARQ.roteiro().slice(0, st.passo + 1).map((p, i) => `<div class="passo${p.falha ? " falha" : ""}"><span class="n">${p.falha ? "!" : i + 1}</span><div><button class="botao leve titulo-passo" data-no-trilha="${p.no}">${esc(p.titulo)}</button><p class="sec">${esc(textoPasso(p))}</p>${p.falha ? `<button class="botao" data-investigar="${p.no}">Investigar o modelo</button>` : ""}</div></div>`).join("");
    return passos + (st.parou ? `<div class="problema"><b>Parou no limite de ${ag().limite} passos</b><span>Ele ainda não tinha respondido. Aumente o limite no Modelo condutor ou simplifique a tarefa.</span><button class="botao" data-limite>Ajustar o limite</button></div>` : "");
  }
  function resultado() {
    if (st.parou) return "parou no limite";
    if (st.rodando) return "em andamento";
    if (st.passo < 0) return "não iniciado";
    return st.passo >= ARQ.roteiro().length - 1 ? "respondeu" : "interrompido";
  }
  function pintar() {
    if (!naExecucao()) return;
    const d = $("#trilha", raiz);
    tela.desenhar();
    $("#placar", raiz).innerHTML = `<div><small>Passos</small><strong>${st.passo + 1} de até ${ag().limite}</strong></div><div><small>Envios para fora</small><strong>${st.enviados}</strong></div><div><small>Resultado</small><strong>${resultado()}</strong></div>`;
    d.innerHTML = `<div class="linha entre"><h2>Passo a passo</h2><span class="selo estimado">simulação</span></div><div>${trilha()}</div>`;
    $$("[data-no-trilha]", d).forEach((b) => { b.onclick = () => { st.sel = b.dataset.noTrilha; tela.desenhar(); }; });
    $$("[data-investigar]", d).forEach((b) => { b.onclick = () => { if (st.rodando) parar(); ARQ.investigar(b.dataset.investigar); }; });
    const lim = $("[data-limite]", d);
    if (lim) lim.onclick = () => { st.sel = "c"; ARQ.ir("montagem"); };
    if (st.rodando || st.parou) d.scrollTop = d.scrollHeight;
    ARQ.rodape();
  }
  function parar(aviso) {
    clearInterval(relogio);
    relogio = null; st.rodando = false;
    ARQ.topo(); pintar();
    if (aviso) ARQ.recado(aviso);
  }
  function permissao() {
    ARQ.dialogo("Permitir este envio?", `<p>O agente quer enviar ao agente da <b>Transportadora</b>:</p><div class="explica">“O pedido 1002 está confirmado para amanhã?”</div><p class="sec">Sai deste computador: só o número do pedido e a pergunta.</p><div class="linha"><button class="botao principal" data-permitir>Permitir uma vez</button><button class="botao" data-fechar>Não permitir</button></div>`, (d) => {
      st.permitido = false;
      $("[data-permitir]", d).onclick = () => { st.permitido = true; st.enviados++; d.close(); };
      d.addEventListener("close", pintar, { once: true });
    });
  }
  function passo() {
    if ($("#dialogo").open || !naExecucao()) return; // espera a pessoa responder ou voltar
    const ps = ARQ.roteiro();
    if (st.passo >= ps.length - 1) { parar(); return; }
    if (st.passo + 1 >= ag().limite) { st.parou = true; parar(); return; }
    st.passo++; st.sel = null;
    pintar();
    if (ps[st.passo].pede) permissao();
  }
  ARQ.agente = {
    rodando: () => st.rodando && ARQ.estado.espaco === "execucao" && ARQ.estado.agente === st.de,
    fim: () => !st.rodando && st.passo >= 0,
    falhou: () => ARQ.roteiro().slice(0, st.passo + 1).find((p) => p.falha),
    selecionar: (s) => { st.sel = s; },
    parar: () => parar("Execução interrompida."),
    executar() {
      trocou();
      clearInterval(relogio);
      Object.assign(st, { passo: -1, rodando: true, sel: null, permitido: null, parou: false, enviados: 0 });
      ARQ.ir("execucao");
      passo();
      relogio = setInterval(passo, 1300);
    },
  };
  ARQ.vistas.execucao = {
    montar(el) {
      raiz = el;
      trocou();
      el.innerHTML = `<div class="duas assistir"><section class="canvas-area" aria-label="O agente em ação"><div id="area-agente" style="position:absolute;inset:0"></div><div class="custo" id="placar"></div></section><aside class="lateral direita pilha" id="trilha" aria-label="Execução passo a passo"></aside></div>`;
      tela = canvas($("#area-agente", el), () => (st.rodando && st.passo >= 0 ? ARQ.roteiro()[st.passo].no : null), (s) => { st.sel = s; tela.desenhar(); });
      ARQ.topo();
      pintar();
    },
  };
})();
