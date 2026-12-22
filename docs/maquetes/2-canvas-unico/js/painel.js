/* Painel da direita: o que é, como ajustar e o que sai do bloco selecionado. */
(() => {
  const { $, $$, esc, ic, num, P } = ARQ, T = ARQ.treinos;
  const V = ARQ.vereditos, st = ARQ.teste = { caso: { km: 40, itens: 5 } }, frases = {}, metodos = {};
  /* Cada modelo tem a sua frase de teste, de acordo com os textos com que aprendeu. */
  const chaveF = (cap) => `${cap}:${JSON.stringify(P.fonteDe(cap)?.params || "").slice(0, 60)}`;
  ARQ.fraseDe = (cap) => frases[chaveF(cap)] ?? P.acervoDe(cap)?.demo ?? (P.fonteDe(cap) ? P.textoDe(P.fonteDe(cap)).split(/\s+/).slice(0, 4).join(" ") : "");
  ARQ.guardarFrase = (cap, f) => { frases[chaveF(cap)] = f; };
  let el;
  const cabeca = (n, b) => `<div class="p-topo" style="--cor:var(--cat-${b.cat})"><span class="chapa">${ic(b.icone)}</span><div><input class="p-nome" id="p-nome" value="${esc(P.nome(n))}" maxlength="40" aria-label="Nome do bloco"><small>${n.pai ? `Peça de ${esc(P.nome(P.no(n.pai)))}` : P.nome(n) === b.nome ? "" : esc(b.nome)}</small></div></div>`;
  function campo(n, c) {
    const v = n.params[c.k], id = `c-${c.k}`;
    if (c.liga) return `<div class="campo"><label class="chave" for="${id}"><span>${c.nome}</span><input type="checkbox" role="switch" id="${id}" data-campo="${c.k}" ${v ? "checked" : ""}></label><small>${c.ajuda}</small></div>`;
    if (c.opcoes) return `<div class="campo"><span class="rotulo">${c.nome}</span><div class="segmento">${c.opcoes.map(([o, t]) => `<button data-opcao="${c.k}" data-valor="${o}" aria-pressed="${o === v}">${t}</button>`).join("")}</div><small>${c.ajuda}</small></div>`;
    return `<div class="campo"><label for="${id}"><span>${c.nome}</span><output>${v}${c.un}</output></label><input type="range" id="${id}" data-campo="${c.k}" min="${c.min}" max="${c.max}" step="${c.passo}" value="${v}"><small>${c.ajuda}</small></div>`;
  }
  const problemas = (l) => (l.length ? `<div class="problema">${l.map((p, i) => `<div><b>${esc(p.texto)}</b>${p.corrigir ? `<button class="botao" data-corrigir="${i}">${esc(p.rotulo)}</button>` : ""}</div>`).join("")}</div>` : "");
  const secao = (t, c, extra = "") => `<section class="p-secao"><div class="linha entre"><h3>${t}</h3>${extra}</div>${c}</section>`;

  /* Nada selecionado: um convite para mexer. */
  const capDe = (f) => P.capsulas().find((q) => P.familia(q) === f), escolhe = (id) => { P.sel = id; P.selFio = null; ARQ.mudouSelecao(); };
  const DESAFIOS = [
    ["executa", "Execute o fluxo", "Cada bloco mostra o que entregou.", () => ARQ.executar()],
    ["conversa", "Converse com o assistente", "Peça o plano de hoje ou pergunte do pedido 1002.", () => ARQ.doca.perguntar("O pedido 1002 vai atrasar?")],
    ["dentro", "Entre no Transformer", "Siga uma frase até o próximo palpite.", () => ARQ.dentro.abrir(capDe("slm").id)],
    ["treino", "Tire as duas Atenções e treine", "Sem elas, ele continua escrevendo bonito, mas erra quase tudo.", () => { const c = capDe("slm"); if (!c.aberta) ARQ.alternar(c.id); escolhe(P.filhos(c.id).find((q) => q.tipo === "atencao").id); }],
    ["metodos", "Teste outros métodos", "Um clique mede todos na mesma prova.", () => { const c = capDe("tabela"); escolhe(c.id); metodos[c.id] = T.testarMetodos(c.id); ARQ.conseguiu("metodos"); pintar(); $(".metodos", el)?.scrollIntoView({ block: "center" }); }],
  ];
  const feitos = new Set();
  ARQ.conseguiu = (d) => { if (!feitos.has(d)) { feitos.add(d); if (!P.sel) ARQ.painel.pintar(); } };
  /* Só aparece o que dá para fazer com o que está no canvas. */
  function possiveis() {
    const ag = P.nos.some((n) => n.tipo === "agente"), slm = capDe("slm"), tab = capDe("tabela");
    const pode = { executa: P.capsulas().length, conversa: ag, dentro: slm && T.emUso(slm.id), treino: slm && P.filhos(slm.id).some((n) => n.tipo === "atencao"), metodos: tab && P.aprendiz(tab.id) };
    return DESAFIOS.map((d, i) => [d, i]).filter(([d]) => pode[d[0]] || feitos.has(d[0]));
  }
  function inicio() {
    const ms = P.capsulas(), ds = possiveis();
    return `<div class="p-corpo"><div><h2>Seu laboratório</h2><p class="sec">${P.nos.some((n) => ["plano", "avisos", "equipe"].includes(n.tipo)) ? "Os dados entram, os modelos aprendem com eles, e os blocos de decisão dizem o que fazer." : "Os dados entram e os modelos aprendem com eles."} Clique em um bloco para ver o que ele faz, ou execute o fluxo.</p></div>
      ${ms.length ? "" : secao("Comece por um modelo", `<div class="desafios">${["cap_slm", "cap_tabela", "cap_serie"].map((t) => `<button data-criar="${t}" style="--cor:var(--cat-processamento)"><span class="chapa">${ic(ARQ.blocos[t].icone)}</span><div><b>${ARQ.blocos[t].nome}</b><small>${ARQ.blocos[t].como}</small></div></button>`).join("")}</div>`)}
      ${ds.length && ms.length ? secao("Experimente", `<div class="desafios">${ds.map(([[k, t, d], i], o) => `<button data-desafio="${i}" class="${feitos.has(k) ? "feito" : ""}"><span>${feitos.has(k) ? ic("certo") : o + 1}</span><div><b>${t}</b><small>${d}</small></div></button>`).join("")}</div>`) : ""}
      ${ms.length ? secao("Modelos deste fluxo", ms.map((c) => { const [k, t] = T.rotulo(c.id); return `<button class="item linha entre" data-ver="${c.id}"><b>${esc(P.nome(c))}</b><span class="selo ${k}">${t}</span></button>`; }).join("")) : ""}</div>`;
  }

  /* Cápsulas */
  const medida = (t, v, d) => `<div class="medida"><small>${t}</small><strong>${v}</strong>${d ? `<small>${d}</small>` : ""}</div>`;
  function medidas(c, fam) {
    const v = T.emUso(c.id), custo = T.custo(c.id), l = [];
    let topo = "";
    if (v) {
      const b = V.contraBasico(fam, v), usada = T.noFluxo(c.id), x = usada && usada !== v ? V.contra(fam, v, usada) : null;
      topo = `<div class="veredito n${b.nivel}"><strong>${V.placar(fam, v)}</strong><span>${b.texto}.</span>${x ? `<span class="contra ${x.quem}">${x.quem === "outro" ? `O fluxo usa a versão ${usada.n}, feita com outros dados. Não dá para comparar.` : `${x.texto} que a versão ${usada.n}, em uso no fluxo.`}</span>` : ""}</div>`;
      l.push(fam === "slm" ? medida("Próxima palavra certa", `${num(v.acerto)}%`, `básico: ${num(v.refAcerto)}%`) : fam === "tabela" ? medida("Nos dados de estudo", `${num(100 - v.modelo.erroTreino * 100)}%`, "se for bem maior, decorou") : medida("Básico", num(v.referencia, 1), "erro ao repetir ontem"));
    }
    if (custo) l.push(medida("Tamanho", num(custo.parametros), "números ajustáveis"), medida("Tempo de treino", `~${custo.segundos < 90 ? `${num(Math.max(1, custo.segundos))} s` : `${num(custo.segundos / 60)} min`}`, "estimado aqui"));
    return topo + (l.length ? `<div class="medidas">${l.join("")}</div>` : "");
  }
  /* Modelos rápidos já mostram o efeito de cada mudança. Falta só decidir se vale guardar. */
  function aoVivo(c) {
    const f = P.familia(c), r = T.rascunho(c.id), u = T.versoes(c.id).at(-1), x = u && V.contra(f, r, u);
    return `<div class="explica"><span><b>${V.placar(f, r)}</b>, já com a sua mudança.${x && x.quem !== "outro" ? ` ${x.texto} que a versão ${u.n} (${V.placar(f, u)}).` : ""}</span><button class="botao principal" data-salvar>Salvar versão</button></div>`;
  }
  function testes(c, fam) {
    if (fam === "slm" || !P.aprendiz(c.id)) return "";
    const l = metodos[c.id], maior = l && Math.max(...l.map((m) => m.valor));
    return secao("Outros métodos", l ? `<div class="metodos">${l.map((m) => { const eu = P.aprendiz(c.id).tipo === m.tipo; return `<div class="metodo${eu ? " eu" : ""}"><span>${ARQ.blocos[m.tipo].nome}</span><span class="medidor"><i style="width:${(m.valor / maior) * 100}%"></i></span><b>${fam === "serie" ? num(m.valor, 1) : `${num(m.valor)}%`}</b>${eu ? `<small>em uso aqui</small>` : `<button class="botao leve" data-metodo="${m.tipo}">Usar</button>`}</div>`; }).join("")}</div><p class="sec">${fam === "serie" ? "Erro médio: menor é melhor. " : ""}Diferenças de poucos pontos podem ser acaso.</p>` : `<p class="sec">Troca só a peça que aprende e mede todos na mesma prova.</p><button class="botao" data-metodos>${ic("comparar")}Testar os ${ARQ[fam].METODOS.length} métodos</button>`);
  }
  function provaFinal(c, fam) {
    const v = T.salva(c.id);
    if (!v || v.final === null || v.final === undefined) return "";
    const vistas = T.versoes(c.id).filter((q) => q.finalVista).length, t = fam === "serie" ? `erra ${num(v.final)} por dia` : `${num(fam === "tabela" ? 100 - v.final : v.final)}% de acerto`;
    return secao("Prova final", v.finalVista ? `<div class="final"><b>${t}</b> em dados que ficaram guardados.${vistas > 1 ? ` <span class="aviso-texto">Você já abriu ${vistas} provas finais deste modelo. Escolher por elas faz o número parecer melhor do que é.</span>` : ""}</div>` : `<p class="sec">Parte dos dados ficou guardada. Abra só quando decidir qual versão usar, porque escolher olhando a prova engana.</p><button class="botao" data-final>Abrir a prova final</button>`);
  }
  function provar(c, fam) {
    const v = T.emUso(c.id);
    if (!v) return `<p class="sec">Treine o modelo para experimentar.</p>`;
    if (fam === "slm") return `<div class="campo"><label for="p-frase">Comece uma frase</label><textarea id="p-frase" rows="2" maxlength="300">${esc(ARQ.fraseDe(c.id))}</textarea></div><div id="p-chances"></div><div class="linha"><button class="botao" data-continuar>${ic("tocar")}Continuar o texto</button></div><p id="p-escrito" class="escrito" aria-live="polite"></p>`;
    if (fam === "tabela") return `<p class="sec">Clique no mapa para testar um pedido.</p><div id="p-mapa"></div><div class="legenda"><span>● no prazo</span><span>✕ atrasou</span><span>fundo: o que o modelo prevê</span></div><div id="p-decisao" aria-live="polite"></div>`;
    return `<div class="legenda"><span><i style="background:var(--serie-1)"></i>Previsto</span><span><i style="background:var(--serie-2)"></i>Ocorrido</span></div>${ARQ.graficoSerie(v.modelo)}<p><b>Amanhã: ${num(v.modelo.amanha)} unidades.</b> Em 8 de cada 10 dias, o erro ficou em até ${num(v.modelo.faixa)}.</p>${v.modelo.trocas ? `<p class="sec">O nível mudou ${v.modelo.trocas.length === 1 ? "1 vez" : `${v.modelo.trocas.length} vezes`}. A demanda subiu de verdade no dia ${ARQ.serie.MUDANCA}, e o dia ${ARQ.serie.SUSTO} foi só um susto.</p>` : ""}`;
  }
  function ligarProvar(c, fam) {
    const v = T.emUso(c.id);
    if (!v) return;
    if (fam === "slm") {
      const f = $("#p-frase", el), chances = () => { const ids = v.modelo.dic.codificar(f.value), fora = v.modelo.dic.partir(f.value).filter((p) => !v.modelo.dic.conhece(p)); ARQ.guardarFrase(c.id, f.value); $("#p-chances", el).innerHTML = ids.length ? `<small class="sec">Próximo ${v.modelo.dic.modo === "letra" ? "caractere" : "pedaço"} mais provável</small>${ARQ.barras(ARQ.maiores(ARQ.slm.observar(v.modelo, ids).chances(1), v.modelo.dic.lista, 4))}${fora.length ? `<p class="aviso-texto">Ele nunca viu: ${esc([...new Set(fora)].slice(0, 5).join(", "))}. Isso conta como desconhecido.</p>` : ""}` : ""; };
      f.oninput = chances; chances();
      $("[data-continuar]", el).onclick = () => { $("#p-escrito", el).innerHTML = `<b>${esc(f.value.trim())}</b> ${esc(ARQ.slm.escrever(v.modelo, f.value, v.modelo.dic.modo === "letra" ? 160 : 46, 0.5))}`; };
    }
    if (fam === "tabela") {
      const pintar = () => {
        const p = v.modelo.prever(st.caso), sim = p >= v.modelo.corte, cam = ARQ.tabela.caminho(v.modelo, st.caso);
        $("#p-mapa", el).innerHTML = ARQ.mapaDecisao(v.modelo.prever, v.modelo.corte, st.caso);
        $("#p-decisao", el).innerHTML = `<p><b>${st.caso.km} km e ${st.caso.itens} itens: ${sim ? "deve atrasar" : "deve chegar no prazo"}</b> (${num(p * 100)}% de chance de atraso)</p>${cam ? `<ol class="perguntas">${cam.passos.map((q) => `<li><span>${q.texto}</span><b>${q.sim ? "sim" : "não"}</b></li>`).join("")}</ol>` : `<p class="sec">O que mais pesou, comparado a um pedido típico:</p><ol class="perguntas">${ARQ.tabela.pesa(v.modelo, st.caso).map((q) => `<li><span>${q.nome}</span><b>${q.efeito > 0 ? "aumenta" : "diminui"} ${num(Math.abs(q.efeito) * 100)} pontos</b></li>`).join("") || `<li>Nada em especial: é um pedido típico.</li>`}</ol>`}`;
        $("[data-mapa]", el).onclick = (e) => { st.caso = ARQ.pontoNoMapa($("[data-mapa]", el), e); pintar(); };
      };
      pintar();
    }
  }
  function capsula(c, b) {
    const fam = P.familia(c), e = T.estado(c.id), [k, t] = T.rotulo(c.id), pr = P.problemas(c.id), vs = T.versoes(c.id), usada = T.noFluxo(c.id), v = T.salva(c.id), rapido = T.rapido(c.id);
    const ap = { mudou: `O desenho mudou. O fluxo segue com a versão ${usada?.n} até você treinar e escolher outra.`, novo: "Este modelo ainda não aprendeu nada.", rascunho: "", pronto: v && usada && v !== usada ? `Esta é a versão ${v.n}. O fluxo usa a ${usada.n}.` : `Versão ${v?.n}, em uso no fluxo.`, treinando: T.mudouNoTreino(c.id) ? "Ele aprende com o desenho de quando o treino começou. A sua mudança fica para o próximo." : "Aprendendo agora. Veja a curva embaixo.", problema: "Resolva o que está abaixo para treinar." }[e];
    const botao = e === "treinando" ? `<button class="botao" data-parar>${ic("parar")}Parar</button>` : e === "rascunho" ? "" : e === "pronto" ? (v !== usada ? `<button class="botao principal" data-usar="${v.n}">Usar no fluxo</button>` : rapido ? "" : `<button class="botao" data-treinar data-dica="Mesmo desenho, com outro sorteio inicial. Mostra quanto o acaso pesa.">${ic("tocar")}Treinar de novo</button>`) : `<button class="botao principal" data-treinar ${pr.length ? "disabled" : ""}>${ic("tocar")}Treinar</button>`;
    return `${cabeca(c, b)}<div class="p-corpo"><div class="linha entre"><span class="selo ${k}">${t}</span>${botao}</div>${ap ? `<p class="sec">${ap}</p>` : ""}${e === "rascunho" ? aoVivo(c) : ""}${problemas(pr)}${medidas(c, fam)}
      <div class="linha"><button class="botao" data-alternar>${ic(c.aberta ? "abre" : "ajustar")}${c.aberta ? "Recolher" : "Abrir a cápsula"}</button>${fam === "slm" && T.emUso(c.id) ? `<button class="botao" data-dentro>${ic("dentro")}Ver por dentro</button>` : ""}</div>
      ${secao("Experimentar", provar(c, fam))}${testes(c, fam)}${b.campos.length ? secao("Ajustes", b.campos.map((q) => campo(c, q)).join("")) : ""}${provaFinal(c, fam)}
      <details><summary>O que isto prova e o que não prova</summary><p>${{ slm: "Ele é avaliado em textos que não estudou, mas do mesmo tipo. Não conhece o mundo: só este vocabulário.", tabela: "Mostra associação nos dados, e não a causa do atraso.", serie: "Cada previsão usa só dias anteriores. O passado pode não se repetir." }[fam]}</p></details>${rodape(c)}</div>`;
  }

  /* Peças: o que sai delas, com números reais do modelo treinado */
  function saiDaqui(n) {
    const cap = n.pai, v = T.atual(cap), fam = P.familia(P.no(cap));
    if (!v || !P.caminho(cap).has(n.id)) return "";
    if (fam === "slm" && !["proxima", "tokenizador"].includes(n.tipo)) return secao("O que sai daqui", `<p class="sec">${n.tipo === "atencao" ? "Quanto cada pedaço (linha) olha para os anteriores (colunas), na cabeça escolhida." : "Cada linha é um pedaço da frase, e cada cor, um número."}</p>${n.tipo === "atencao" ? `<div class="segmento" id="p-cabecas">${[...Array(n.params.cabecas)].map((_, h) => `<button data-cabeca="${h}" aria-pressed="${h === 0}">${h + 1}</button>`).join("")}</div>` : ""}<div class="faixa" id="p-faixa"></div><button class="botao" data-dentro>${ic("dentro")}Ver a frase passar por aqui</button>`);
    if (n.tipo === "tokenizador") { const ps = v.modelo.dic.partir(ARQ.fraseDe(cap)); return secao("O que sai daqui", `<div class="tokens">${ps.map((p) => `<span class="${v.modelo.dic.conhece(p) ? "" : "fora"}">${p === " " ? "·" : esc(p)}<small>${v.modelo.dic.codificar(p)[0]}</small></span>`).join("")}</div>`); }
    if (n.tipo === "proxima") return secao("O que sai daqui", ARQ.barras(ARQ.maiores(ARQ.slm.observar(v.modelo, v.modelo.dic.codificar(ARQ.fraseDe(cap))).chances(1), v.modelo.dic.lista, 5)));
    const m = v.modelo.pecas && v.modelo.pecas[n.id];
    if (fam === "tabela" && m && n.tipo !== "colunas" && m.prev === undefined && m.x === undefined) return secao("O que sai daqui", `${ARQ.mapaDecisao(m.p, 0.5)}<p class="sec">A fronteira que esta peça desenha.</p>`);
    if (fam === "serie" && m && m.prev) return secao("O que sai daqui", ARQ.graficoSerie({ ...v.modelo, prev: m.prev.slice(0, ARQ.serie.DIAS), amanha: m.prev[ARQ.serie.DIAS], trocas: m.trocas }));
    return "";
  }
  function pintarFaixa(n, h = 0) {
    const c = $("#p-faixa", el), v = T.atual(n.pai);
    if (!c || !v) return;
    const ids = v.modelo.dic.codificar(ARQ.fraseDe(n.pai)), o = ARQ.slm.observar(v.modelo, ids), r = o.rastro[n.id], t = o.ids.length, ps = o.ids.map((i) => v.modelo.dic.lista[i]);
    c.innerHTML = `<div>${ps.map((p) => `<small>${esc(p)}</small>`).join("")}</div><canvas style="aspect-ratio:${n.tipo === "atencao" ? 1 : "auto"};height:${n.tipo === "atencao" ? "auto" : `${t * 18}px`}"></canvas>`;
    if (n.tipo === "atencao") ARQ.pintarFaixa($("canvas", c), r.pesos.subarray(h * t * t, (h + 1) * t * t), t, t, 1); else ARQ.pintarFaixa($("canvas", c), r.saida.d, t, r.saida.c);
    if (n.tipo === "atencao") $("div", c).style.gridTemplateRows = `repeat(${t}, 1fr)`;
  }
  function ligarA(n) {
    const l = P.nos.filter((m) => P.combina(n.id, m.id) && !P.fios.some((f) => f.de === n.id && f.para === m.id));
    return l.length ? `<div class="campo"><label for="p-ligar">Ligar a</label><select id="p-ligar"><option value="">Escolha um bloco</option>${l.map((m) => `<option value="${m.id}">${esc(P.nome(m))}</option>`).join("")}</select></div>` : "";
  }
  const rodape = (n) => `<div class="p-rodape">${ligarA(n)}<div class="linha"><button class="botao" data-duplicar>${ic("copiar")}Duplicar</button><button class="botao" data-remover>${ic("lixo")}Remover</button></div></div>`;

  /* Blocos de fora */
  const FORA = {
    textos: (n) => { const t = P.textoDe(n); return secao("Textos", `<div class="segmento">${Object.entries(ARQ.acervos).map(([k, a]) => `<button data-acervo="${k}" aria-pressed="${n.params.texto === null && n.params.acervo === k}">${a.nome}</button>`).join("")}</div><div class="campo"><textarea id="p-texto" rows="9" spellcheck="false" aria-label="Textos de treino">${esc(t)}</textarea><small>Cole aqui os seus textos, um por linha. Eles não saem deste computador e somem ao fechar a página.</small></div><div class="linha"><button class="botao principal" data-usar-texto disabled>Usar estes textos</button>${n.params.texto === null ? "" : `<button class="botao" data-texto-padrao>Voltar ao exemplo</button>`}</div>`, `<span class="selo estimado">${n.params.texto === null ? "textos gerados por molde" : "seus textos"}</span>`); },
    pedidos: () => secao("Prévia", `<table><thead><tr><th class="num">km</th><th class="num">itens</th><th>atrasou</th></tr></thead><tbody>${ARQ.tabela.treino.slice(0, 7).map((c) => `<tr><td class="num">${num(c.km)}</td><td class="num">${num(c.itens)}</td><td>${c.atrasou ? "sim" : "não"}</td></tr>`).join("")}</tbody></table><p class="sec">Um terço é para estudo, um terço para ajuste e um terço fica guardado para a prova final.</p>`, `<span class="selo estimado">dados fictícios</span>`),
    demanda: () => secao("Prévia", `${ARQ.graficoSerie({ prev: ARQ.serie.real, amanha: ARQ.serie.real.at(-1) }, 60)}<p class="sec">Repare: a semana se repete, e no dia ${ARQ.serie.MUDANCA} o patamar sobe.</p>`, `<span class="selo estimado">dados fictícios</span>`),
    memoria: (n) => secao("O que está guardado", n.params.itens.map((t, i) => `<div class="lembranca"><input type="text" data-lembranca="${i}" value="${esc(t)}" maxlength="120" aria-label="Lembrança ${i + 1}"><button class="icone" data-esquecer="${i}" aria-label="Apagar: ${esc(t)}">${ic("lixo")}</button></div>`).join("") || `<p class="sec">Nada guardado. Diga ao assistente: “me chamo…”.</p>`) + `<p class="sec">Nesta maquete, o assistente usa o seu nome e o pedido de respostas curtas. O resto fica só guardado.</p>`,
    grafo: () => secao("O que ele sabe", `<table><thead><tr><th>pedido</th><th>cliente</th><th class="num">km</th><th class="num">itens</th></tr></thead><tbody>${ARQ.HOJE.map((q) => `<tr><td>${q.id}</td><td>${q.cliente}</td><td class="num">${q.km}</td><td class="num">${q.itens}</td></tr>`).join("")}</tbody></table>`, `<span class="selo estimado">dados fictícios</span>`),
    hoje: () => secao("Pedidos", `<table class="compacta"><thead><tr><th>pedido</th><th>cliente</th><th>produto</th><th class="num">km</th><th class="num">itens</th></tr></thead><tbody>${ARQ.HOJE.map((q) => `<tr><td><b>${q.id}</b></td><td>${q.cliente}</td><td>${q.produto}</td><td class="num">${q.km}</td><td class="num">${q.itens}</td></tr>`).join("")}</tbody></table>`, `<span class="selo estimado">dados fictícios</span>`),
    agenda: () => secao("Permissão", `<p>Pode ler as entregas marcadas. Não pode alterar nada.</p>`, `<span class="selo estimado">simulada</span>`),
    parceiro: () => `<span class="selo estimado">resposta simulada, nada é enviado</span>`,
    agente: (n) => { const l = P.ligados(n.id); return `${secao("O que ele pode usar", l.length ? l.map((m) => `<div class="linha entre usa"><button class="botao leve" data-ver="${m.id}">${ic(P.bloco(m).icone)}${esc(P.nome(m))}</button><button class="icone" data-soltar="${m.id}" aria-label="Desligar ${esc(P.nome(m))}" data-dica="Desligar do agente">${ic("fechar")}</button></div>`).join("") : `<p class="sec">Nada ainda. Puxe um fio de um modelo até ele.</p>`)}<button class="botao principal" data-conversar>Conversar</button><p class="sec">Nesta maquete, quem decide são regras simples. No produto, será um modelo aberto. As respostas dos seus modelos já são reais.</p>`; },
  };

  /* Uma peça fora do caminho nunca fica sem próximo passo. */
  function solta(n) {
    if (!n.pai || P.caminho(n.pai).has(n.id)) return "";
    const r = P.rivais(n.id), vota = P.bloco(n).sai === "palpite";
    return `<div class="explica"><span>${r.length ? `Esta peça ainda não faz parte do modelo. ${esc(P.nome(r[0]))} já faz esse papel.` : "Esta peça ainda não faz parte do modelo. Puxe um fio até ela, ou solte-a sobre um fio."}</span>${r.map((q) => `<button class="botao principal" data-trocar="${q.id}">Usar no lugar de ${esc(P.nome(q))}</button>`).join("")}${r.length && vota ? `<button class="botao" data-votar="${r[0].id}">Juntar as duas em votação</button>` : ""}</div>`;
  }
  function pintar() {
    const n = P.sel && P.no(P.sel), f = P.selFio !== null && P.fios[P.selFio];
    if (f) { el.innerHTML = `<div class="p-corpo"><h2>Ligação</h2><p>De <b>${esc(P.nome(P.no(f.de)))}</b> para <b>${esc(P.nome(P.no(f.para)))}</b>.</p><button class="botao" data-cortar>${ic("lixo")}Remover ligação</button></div>`; $("[data-cortar]", el).onclick = ARQ.removerSelecao; return; }
    if (!n) { el.innerHTML = inicio(); $$("[data-desafio]", el).forEach((b) => { b.onclick = () => DESAFIOS[b.dataset.desafio][3](); }); $$("[data-criar]", el).forEach((b) => { b.onclick = () => ARQ.acrescentar(b.dataset.criar); }); ver(); return; }
    const b = P.bloco(n), fam = P.familia(n), pr = n.pai ? P.problemas(n.pai).filter((q) => q.no === n.id) : fam ? P.problemas(n.id) : [];
    el.innerHTML = fam ? capsula(n, b) : `${cabeca(n, b)}<div class="p-corpo">${problemas(pr)}<p>${b.como}</p>${solta(n)}${n.pai && T.estado(n.pai) === "rascunho" ? aoVivo(P.no(n.pai)) : ""}${ARQ.fluxo.decide(n) ? secao("Resultado", ARQ.resultado.de(n)) : ""}${n.pai && T.estado(n.pai) === "mudou" ? `<div class="explica"><span>O desenho mudou. Treine para ver o efeito.</span><button class="botao principal" data-treinar-pai>${ic("tocar")}Treinar ${esc(P.nome(P.no(n.pai)))}</button></div>` : ""}${b.campos.length ? secao("Ajustes", b.campos.map((c) => campo(n, c)).join("")) : ""}${FORA[n.tipo] ? FORA[n.tipo](n) : n.pai ? saiDaqui(n) : ""}${rodape(n)}</div>`;
    ligar(n, fam, pr);
  }
  const ver = () => $$("[data-ver]", el).forEach((b) => { b.onclick = () => { P.sel = b.dataset.ver; ARQ.mudouSelecao(); }; });
  function ligar(n, fam, pr) {
    const em = (s, f) => { const b = $(s, el); if (b) b.onclick = () => f(b); };
    ver();
    $("#p-nome", el).onchange = (e) => { P.guardar(); n.nome = e.target.value.trim() || undefined; ARQ.mudou(); };
    $$("[data-campo]", el).forEach((i) => {
      let mexendo = false;
      i.oninput = () => { if (!mexendo) { P.guardar(); mexendo = true; } n.params[i.dataset.campo] = i.type === "checkbox" ? i.checked : Number(i.value); const o = $("output", i.parentElement); if (o) o.textContent = `${i.value}${P.bloco(n).campos.find((c) => c.k === i.dataset.campo).un}`; ARQ.canvas.desenhar(); };
      i.onchange = () => { mexendo = false; ARQ.mudou(); $(`#${i.id}`, el)?.focus(); };
    });
    $$("[data-opcao]", el).forEach((b) => { b.onclick = () => { P.guardar(); n.params[b.dataset.opcao] = b.dataset.valor; ARQ.mudou(); $(`[data-valor="${b.dataset.valor}"]`, el).focus(); }; });
    $$("[data-corrigir]", el).forEach((b) => { b.onclick = () => { pr[b.dataset.corrigir].corrigir(); ARQ.mudou(); }; });
    em("[data-treinar]", () => ARQ.treinar(n.id)); em("[data-treinar-pai]", () => ARQ.treinar(n.pai)); em("[data-parar]", () => T.parar(n.id)); em("[data-alternar]", () => ARQ.alternar(n.id));
    em("[data-dentro]", () => ARQ.dentro.abrir(fam ? n.id : n.pai, fam ? null : n.id)); em("[data-duplicar]", () => { P.duplicar(n.id); ARQ.mudou(); }); em("[data-remover]", ARQ.removerSelecao); em("[data-conversar]", () => ARQ.doca.mostrar("conversa", true));
    $$("[data-acervo]", el).forEach((b) => { b.onclick = () => { P.guardar(); n.params.texto = null; n.params.acervo = b.dataset.acervo; ARQ.mudou(); }; });
    em("[data-salvar]", () => ARQ.treinar(fam ? n.id : n.pai));
    $$("[data-usar]", el).forEach((b) => { b.onclick = () => ARQ.usar(n.id, Number(b.dataset.usar)); });
    em("[data-metodos]", () => { metodos[n.id] = T.testarMetodos(n.id); pintar(); $(".metodos", el)?.scrollIntoView({ block: "nearest" }); });
    $$("[data-metodo]", el).forEach((b) => { b.onclick = () => { P.trocarMetodo(P.aprendiz(n.id).id, b.dataset.metodo); ARQ.mudou(); ARQ.recado(`Método trocado: ${ARQ.blocos[b.dataset.metodo].nome}.`, { nome: "Desfazer", faz: () => { P.desfazer(); ARQ.mudou(); } }); }; });
    em("[data-final]", () => { T.atual(n.id).finalVista = true; pintar(); $(".final", el)?.scrollIntoView({ block: "nearest" }); });
    $$("[data-trocar]", el).forEach((b) => { b.onclick = () => { P.trocar(n.id, b.dataset.trocar); ARQ.mudou(); }; });
    em("[data-votar]", (b) => { P.votar(n.id, b.dataset.votar); ARQ.mudou(); });
    const l = $("#p-ligar", el);
    if (l) l.onchange = () => l.value && ARQ.ligar(n.id, l.value);
    $$("[data-soltar]", el).forEach((b) => { b.onclick = () => { P.guardar(); P.fios = P.fios.filter((f) => !(f.de === b.dataset.soltar && f.para === n.id)); ARQ.mudou(); }; });
    $$("[data-lembranca]", el).forEach((i) => { i.onchange = () => { P.guardar(); n.params.itens[i.dataset.lembranca] = i.value; ARQ.mudou(); }; });
    $$("[data-esquecer]", el).forEach((b) => { b.onclick = () => { P.guardar(); n.params.itens.splice(b.dataset.esquecer, 1); ARQ.mudou(); ARQ.recado("Lembrança apagada. Ctrl+Z traz de volta."); }; });
    const tx = $("#p-texto", el);
    if (tx) {
      tx.oninput = () => { $("[data-usar-texto]", el).disabled = tx.value === P.textoDe(n); };
      em("[data-usar-texto]", () => { const palavras = (tx.value.match(/[\p{L}\d]+/gu) || []).length; if (palavras < 300) { ARQ.recado(`São ${palavras} palavras. Cole ao menos 300 para o modelo ter o que aprender.`); return; } P.guardar(); n.params.texto = tx.value; ARQ.mudou(); ARQ.recado("Textos trocados. Agora treine o modelo ligado a eles."); });
      em("[data-texto-padrao]", () => { P.guardar(); n.params.texto = null; ARQ.mudou(); });
    }
    if (fam) ligarProvar(n, fam); else if (n.pai) { pintarFaixa(n); $$("[data-cabeca]", el).forEach((b) => { b.onclick = () => { $$("[data-cabeca]", el).forEach((q) => q.setAttribute("aria-pressed", q === b)); pintarFaixa(n, Number(b.dataset.cabeca)); }; }); }
  }
  ARQ.painel = { montar: (e) => { el = e; }, pintar };
})();
