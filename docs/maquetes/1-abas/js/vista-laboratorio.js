/* Espaço Laboratório: treino simulado, Raio X, comparação e uso do modelo. */
(() => {
  const { $, $$, esc, ic, num } = ARQ;
  const TOTAL = 400, DURACAO = 8000, ABAS = [["treino", "Treino"], ["raiox", "Raio X"], ["comparar", "Comparar"], ["usar", "Usar"]];
  const st = { aba: "treino", treinos: {}, usar: { inicio: 0, texto: "", escrevendo: null, km: 70, itens: 5 } };
  let relogio = null;
  const id = () => ARQ.estado.projeto, proj = () => ARQ.projetos[id()];
  const treino = () => (st.treinos[id()] ||= { estado: "parado", a: [], b: [] });
  const ruido = (i, s) => Math.sin(i * 0.61 + s) * 0.5 + Math.sin(i * 0.23 + s * 3) * 0.5;

  function ponto(p, i) {
    const q = i / (TOTAL - 1), amp = p.inicio - p.fim, cai = Math.exp(-5 * q);
    const a = p.fim * 0.93 + amp * cai + ruido(i, 1) * amp * 0.018;
    const b = p.fim + amp * cai + Math.max(0, q - 0.78) * amp * 0.16 + ruido(i, 7) * amp * 0.008;
    return [a, b];
  }
  /* Um único relógio, pelo tempo real: a velocidade não depende do computador. */
  let ultimo = 0;
  function andar(agora) {
    const passou = Math.min(250, agora - ultimo);
    ultimo = agora;
    let ativo = false, acabou = false;
    for (const [pid, t] of Object.entries(st.treinos)) {
      if (t.estado !== "treinando") continue;
      t.conta = Math.min(TOTAL, t.conta + (passou / DURACAO) * TOTAL);
      while (t.a.length < Math.floor(t.conta)) { const [a, b] = ponto(ARQ.projetos[pid], t.a.length); t.a.push(a); t.b.push(b); }
      if (t.a.length >= TOTAL) { t.estado = "concluido"; acabou = true; ARQ.recado(`${ARQ.projetos[pid].nome}: treino simulado concluído.`); } else ativo = true;
    }
    if (acabou) ARQ.topo();
    if (id() && ARQ.estado.espaco === "laboratorio" && st.aba === "treino") { if (acabou) vivo(); else quadro(); }
    ARQ.rodape();
    relogio = ativo ? setTimeout(() => andar(performance.now()), 33) : null;
  }
  function comecar() {
    if (ARQ.problemasAtuais().length) { ARQ.ir("arquitetura"); ARQ.recado("O modelo ainda tem ajustes pendentes. Veja o painel à direita."); return; }
    const t = treino();
    if (t.estado !== "pausado") { t.a = []; t.b = []; t.conta = 0; }
    t.estado = "treinando"; st.aba = "treino";
    ARQ.ir("laboratorio");
    if (!relogio) { ultimo = performance.now(); relogio = setTimeout(() => andar(performance.now()), 33); }
  }
  function pausar() { treino().estado = "pausado"; ARQ.atualizar(); }
  function parar() { treino().estado = "cancelado"; ARQ.recado("Treino interrompido. O último ponto guardado pode ser usado."); ARQ.atualizar(); }
  ARQ.treino = { comecar, pausar, parar, estado: () => (id() ? treino().estado : "parado"), fracao: () => treino().a.length / TOTAL };

  const AMOSTRAS = [[0.05, "a o de e a que o o de"], [0.25, "a menina foi a casa e a casa foi"], [0.5, "A menina foi até a casa e viu o gato na casa."], [0.8, "A menina foi até o rio, guardou a pedra no bolso e voltou para casa."]];
  function diagnostico(t, p) {
    const q = t.a.length / TOTAL, v = t.b.at(-1);
    if (!t.a.length) return ["", "Ainda não começou", "nenhum, porque o treino não foi iniciado.", ""];
    if (q < 0.25) return ["", "Começo do aprendizado", "o erro está caindo depressa nos dois grupos.", "É o esperado nesta fase. Deixe continuar."];
    if (v > p.ref) return ["", "Ainda atrás da referência", `“${p.refNome}” ainda erra menos.`, "Aguarde antes de mudar a arquitetura."];
    if (q > 0.9) return ["aviso", "Pode estar começando a decorar", "o erro continua baixo no treino, mas voltou a subir um pouco na validação.", "Use o melhor ponto salvo. Depois, experimente mais dados ou um modelo menor."];
    return ["bom", "Aprendendo bem", `o modelo já erra menos que “${p.refNome}” em dados que não estudou.`, "Continue até a validação parar de melhorar."];
  }

  const ESTADOS = { parado: ["", "Não iniciado"], treinando: ["", "Treinando"], pausado: ["aviso", "Pausado"], cancelado: ["erro", "Interrompido"], concluido: ["bom", "✓ Concluído"] };
  function tabelaTreino(t, aberta) {
    if (!t.a.length) return "";
    const linhas = [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(f * (TOTAL - 1))).filter((i) => i < t.a.length);
    return `<details id="tabela-treino" ${aberta ? "open" : ""}><summary>Ver como tabela</summary><table><thead><tr><th>Progresso</th><th class="num">Treino</th><th class="num">Validação</th></tr></thead><tbody>${linhas.map((i) => `<tr><td>${num((i / (TOTAL - 1)) * 100)}%</td><td class="num">${num(t.a[i], 2)}</td><td class="num">${num(t.b[i], 2)}</td></tr>`).join("")}</tbody></table></details>`;
  }
  function amostras(q) {
    const mostra = AMOSTRAS.filter(([c]) => q >= c).slice(-3);
    const corpo = mostra.map(([c, s]) => `<div class="passo" style="grid-template-columns:52px 1fr"><span class="mono">${num(c * 100)}%</span><span>${esc(s)}</span></div>`).join("");
    return `<div class="cartao pilha"><h2>O que ele já escreve</h2>${corpo || `<p class="sec">As primeiras tentativas aparecem aqui durante o treino.</p>`}</div>`;
  }
  /* Parte fixa da tela: refeita só quando o estado muda. */
  function vivo() {
    const el = $("#vivo");
    if (!el) return;
    const t = treino(), p = proj(), TITULO = { slm: "Veja o palpite se formar", tabular: "Veja a decisão ganhar forma", serie: "Veja a previsão se aproximar" }[id()];
    el.innerHTML = `<div class="duplo"><div class="pilha"><div class="cartao pilha">
      <div class="linha entre"><h2>${esc(p.metrica)}</h2><span class="selo ${ESTADOS[t.estado][0]}">${ESTADOS[t.estado][1]}</span></div>
      <div class="progresso" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-label="Progresso do treino"><i></i></div>
      <div id="curvas"></div>
      <div class="linha entre"><div class="legenda"><span><i style="background:var(--serie-1)"></i>Treino: dados que o modelo estuda</span><span><i style="background:var(--serie-2)"></i>Validação: dados que ele não estuda</span></div><span class="selo estimado">simulação</span></div>
      ${t.estado === "treinando" ? "" : tabelaTreino(t, false)}</div><div id="escritos"></div></div>
      <div class="pilha"><div class="cartao pilha"><h2>${TITULO}</h2><div id="formando"></div></div>
      <div class="cartao pilha"><h2>O que está acontecendo</h2><div id="leitura" class="pilha"></div></div>
      ${t.estado === "concluido" ? `<button class="botao principal" data-ir="comparar">Comparar com a versão aprovada</button>` : ""}
      ${t.a.length ? `<details class="cartao"><summary>Ficha do experimento</summary><table><tbody><tr><td>Semente</td><td class="mono">42</td></tr><tr><td>Dados</td><td class="mono">${esc(p.fonte)}@v1</td></tr><tr><td>Ambiente</td><td class="mono">cpu · simulado</td></tr></tbody></table></details>` : ""}</div></div>`;
    st.visto = {};
    quadro();
    ligarAbas(el);
  }
  const muda = (chave, valor, f) => { if (st.visto[chave] !== valor) { st.visto[chave] = valor; f(); } };
  function formando(q) {
    const el = $("#formando");
    if (id() === "slm") el.innerHTML = ARQ.palpiteTreino(q);
    else if (id() === "tabular") muda("prof", Math.min(3, Math.floor(q * 4)), () => { el.innerHTML = `${ARQ.mapaArvore(ARQ.arvore.crescer(st.visto.prof))}<p class="sec">${["Ainda sem perguntas.", "Com 1 pergunta.", "Com 2 perguntas em sequência.", "Com 3 perguntas em sequência."][st.visto.prof]}</p>`; });
    else {
      const { real, prev } = ARQ.previsaoSerie(), k = Math.min(1, q * 1.4);
      ARQ.linhas(el, { series: [{ nome: "Previsto", cor: "var(--serie-1)", pontos: prev.map((v) => 235 + (v - 235) * k) }, { nome: "Ocorrido", cor: "var(--serie-2)", pontos: real }], n: real.length, min: 160, max: 300, eixo: "dias", casas: 0, W: 430, H: 220 });
    }
  }
  /* Parte que anda: refeita a cada quadro do treino. */
  function quadro() {
    const el = $("#vivo");
    if (!el || !$("#curvas", el)) return;
    const t = treino(), p = proj(), q = t.a.length / TOTAL, barra = $(".progresso", el);
    barra.setAttribute("aria-valuenow", Math.round(q * 100));
    $("i", barra).style.width = `${q * 100}%`;
    ARQ.linhas($("#curvas", el), {
      series: [{ nome: "Treino", cor: "var(--serie-1)", pontos: t.a }, { nome: "Validação", cor: "var(--serie-2)", pontos: t.b }],
      n: TOTAL, min: 0, max: p.inicio > 20 ? Math.ceil(p.inicio / 20) * 20 : 10, ref: p.ref, refNome: p.refNome, eixo: "fim do treino", casas: p.inicio > 20 ? 0 : 1,
    });
    formando(q);
    const [cor, titulo, sinal, acao] = diagnostico(t, p);
    muda("leitura", titulo, () => { $("#leitura", el).innerHTML = `<span><span class="selo ${cor}">${esc(titulo)}</span></span><p><b>Sinal observado:</b> ${esc(sinal)}</p>${acao ? `<p><b>O que tentar:</b> ${esc(acao)}</p><p class="sec">A leitura é uma hipótese, não uma certeza.</p>` : ""}`; });
    if (id() === "slm") muda("escritos", AMOSTRAS.filter(([c]) => q >= c).length, () => { $("#escritos", el).innerHTML = amostras(q); });
  }

  const MUDANCAS = {
    slm: [["v4", "Vocabulário ajustado ao corpus", -6.2, -9.1, -3.4, "+3% de tempo"], ["v5", "Mais uma camada de atenção", -0.8, -3.5, 2.1, "+31% de tempo"], ["v6", "Metade dos números por pedaço", 8.4, 5.2, 11.3, "−58% de tempo"]],
    tabular: [["v4", "Três perguntas em sequência", -7.5, -11.8, -2.9, "mesmo tempo"], ["v5", "Coluna “dia da semana”", -0.6, -4.1, 3.2, "+1 coluna"], ["v6", "Só uma pergunta", 10.2, 5.9, 12.1, "mais simples"]],
    serie: [["v4", "LEBRE com rigor de 5%", -8.8, -12, -4.6, "mesmo tempo"], ["v5", "Feriados como entrada", -1.1, -4.4, 2.3, "+1 entrada"], ["v6", "Sem mudança de estrutura", 9.7, 6, 12.4, "mais simples"]],
  };
  const veredito = (baixo, alto) => {
    if (alto < 0) return `<span class="selo bom">✓ melhor</span>`;
    return baixo > 0 ? `<span class="selo erro">✕ pior</span>` : `<span class="selo">≈ sem evidência suficiente</span>`;
  };
  function comparar(el) {
    const linha = ([v, m, d, b, a, c]) => `<tr><td><b>${v}</b></td><td>${esc(m)}</td><td class="num">${d > 0 ? "+" : "−"}${num(Math.abs(d), 1)}%</td><td>${ARQ.intervalo(d, b, a, 14)}</td><td>${esc(c)}</td><td>${veredito(b, a)}</td><td><button class="botao" data-aprovar="${v}" ${a < 0 ? "" : "disabled"}>Aprovar</button></td></tr>`;
    el.innerHTML = `<div class="cartao pilha"><div class="linha entre"><div><h2>Valeu a pena mudar?</h2><p class="sec">Cada versão é comparada com a aprovada (v3), nos mesmos casos de teste.</p></div><span class="selo estimado">valores fictícios</span></div>
      <div class="rolavel"><table><thead><tr><th>Versão</th><th>O que mudou</th><th class="num">Erro</th><th>← menos erro · mais erro →</th><th>Custo</th><th>Conclusão</th><th></th></tr></thead><tbody>${MUDANCAS[id()].map(linha).join("")}</tbody></table></div></div>
      <div class="explica"><b>Como ler</b><span>O ponto é a diferença medida, e a barra é a faixa provável. Se a barra cruza a linha do zero, a melhora pode ser só acaso.</span></div>`;
    $$("[data-aprovar]", el).forEach((b) => {
      b.onclick = () => ARQ.dialogo(`Aprovar a ${b.dataset.aprovar}?`, `<p>Ela passa a ser usada no lugar da v3 nos agentes que usam este modelo e nas próximas exportações.</p><p class="sec">A v3 continua guardada, e a troca pode ser desfeita.</p><div class="linha"><button class="botao principal" data-sim>Aprovar</button><button class="botao" data-fechar>Cancelar</button></div>`, (d) => {
        $("[data-sim]", d).onclick = () => { d.close(); ARQ.recado("Versão aprovada (simulação). A troca ficaria registrada no histórico."); };
      });
    });
  }

  const INICIOS = [["Era uma vez uma menina que", " morava perto do rio e guardava sementes no bolso. Um dia, ela plantou uma no quintal."], ["O cachorro de seu João", " esperou na porta até o sol nascer. Depois, correu para a padaria."], ["Qual é a capital da França?", " A menina perguntou para a avó, e a avó contou outra história."]];
  const PROX = [["morava", 34], ["tinha", 21], ["gostava", 14], ["foi", 9], ["outros", 22]];
  function usarTexto(el) {
    const u = st.usar, [ini] = INICIOS[u.inicio];
    el.innerHTML = `<div class="duplo"><div class="cartao pilha"><div class="linha entre"><h2>Continuar um texto</h2><span class="linha"><span class="selo">v3 aprovada</span><span class="selo estimado">resposta fictícia</span></span></div>
      <div class="campo"><label for="inicio">Começo da história</label><select id="inicio">${INICIOS.map(([t], i) => `<option value="${i}" ${i === u.inicio ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></div>
      <p style="font-size:17px;min-height:80px"><b>${esc(ini)}</b><span id="gerado">${esc(u.texto)}</span></p><div><button class="botao principal" data-gerar>${ic("tocar")}Gerar</button></div>
      ${u.inicio === 2 ? `<div class="explica"><b>Por que ele não responde?</b><span>Este modelo aprendeu a continuar contos. Ele não estudou perguntas nem conhecimentos gerais.</span></div>` : ""}</div>
      <div class="cartao pilha"><h2>Próximo pedaço</h2><p class="sec">Depois de “Era uma vez uma menina que”</p>${PROX.map(([t, v]) => `<div class="barra-prob"><span>${t}</span><i style="width:${v * 2.2}%"></i><span class="mono">${v}%</span></div>`).join("")}</div></div>`;
    $("#inicio", el).onchange = (e) => { clearInterval(u.escrevendo); u.inicio = Number(e.target.value); u.texto = ""; usarTexto(el); };
    $("[data-gerar]", el).onclick = () => {
      clearInterval(u.escrevendo); u.texto = "";
      const partes = INICIOS[u.inicio][1].split(/(?= )/);
      let i = 0;
      u.escrevendo = setInterval(() => {
        u.texto += partes[i++] || "";
        const g = $("#gerado");
        if (g) g.textContent = u.texto;
        if (i >= partes.length) clearInterval(u.escrevendo);
      }, 110);
    };
  }
  function usarTabela(el) {
    const u = st.usar, r = ARQ.arvore.prever(ARQ.arvore.crescer(3), u);
    const campo = ([c, n, m]) => `<div class="campo"><label for="u-${c}"><span>${n}</span><output>${u[c]}</output></label><input type="range" id="u-${c}" data-u="${c}" min="0" max="${m}" value="${u[c]}"></div>`;
    el.innerHTML = `<div class="duplo"><div class="cartao pilha"><h2>Testar um pedido</h2>${[["km", "Distância (km)", 100], ["itens", "Itens", 12]].map(campo).join("")}</div>
      <div class="cartao pilha"><h2>${r.p >= 0.5 ? "Deve atrasar" : "Deve chegar no prazo"}</h2><p>Entre ${r.n} casos parecidos do treino, ${num(r.p * 100)}% atrasaram.</p><h3>Caminho da decisão</h3>${r.caminho.map((q, i) => `<div class="passo"><span class="n">${i + 1}</span><span>${esc(ARQ.perguntaArvore(q))} <b>${q.sim ? "Sim" : "Não"}</b></span></div>`).join("")}<span><span class="selo estimado">cálculo real, dados fictícios</span></span></div></div>`;
    $$("[data-u]", el).forEach((i) => {
      i.oninput = () => {
        u[i.dataset.u] = Number(i.value);
        $("output", i.parentElement).textContent = i.value;
      };
      i.onchange = () => { usarTabela(el); $(`#${i.id}`, el).focus(); };
    });
  }
  function usar(el) {
    if (id() === "slm") usarTexto(el);
    else if (id() === "tabular") usarTabela(el);
    else el.innerHTML = `<div class="grade"><div class="cartao numero"><span class="sec">Previsão para amanhã</span><strong>248 unidades</strong><p class="sec">Faixa provável: 229 a 267</p><span class="selo estimado">valor fictício</span></div><div class="cartao numero"><span class="sec">Referência: repetir ontem</span><strong>251 unidades</strong><span class="selo estimado">valor fictício</span></div></div>`;
  }

  function ligarAbas(el) {
    $$("[data-ir]", el).forEach((b) => { b.onclick = () => { st.aba = b.dataset.ir; ARQ.atualizar(); }; });
  }
  ARQ.abrirLaboratorio = (aba) => { st.aba = aba; ARQ.ir("laboratorio"); };
  ARQ.vistas.laboratorio = {
    montar(el) {
      el.innerHTML = `<div class="miolo pilha" style="height:100%"><div class="linha entre"><div><h1>${esc(proj().nome)}</h1><p class="sec">${esc(proj().familia)}</p></div><button class="botao" data-levar>${ic("agente")}Usar em um agente</button></div>${ARQ.faixaOrigem()}${ARQ.abas(ABAS, st.aba, "ir")}<div id="vivo" class="pilha"></div></div>`;
      ligarAbas(el);
      ARQ.ligarOrigem(el);
      $("[data-levar]", el).onclick = ARQ.usarEmAgente;
      const c = $("#vivo", el);
      ({ treino: vivo, raiox: () => ARQ.raioX(c), comparar: () => comparar(c), usar: () => usar(c) })[st.aba]();
    },
  };
})();
