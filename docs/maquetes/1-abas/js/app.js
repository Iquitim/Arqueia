/* Montagem geral: navegação, tema, busca e atalhos. */
(() => {
  const { $, $$, esc, ic } = ARQ;
  const e = ARQ.estado;
  const ler = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
  const gravar = (k, v) => { try { localStorage.setItem(k, v); } catch { /* a maquete funciona sem memória */ } };
  Object.assign(e, { espaco: "dados", projeto: null, agente: null, origem: null, foco: false, guiaFechado: false, recente: null });
  e.tema = ler("arq-tema") || (matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro");
  /* Dois tipos de projeto, cada um com as próprias etapas. */
  const ESPACOS = {
    modelo: [["dados", "Dados"], ["arquitetura", "Arquitetura"], ["laboratorio", "Laboratório"]],
    agente: [["montagem", "Montagem"], ["conhecimento", "Conhecimento"], ["execucao", "Execução"]],
  };
  const espacos = () => (e.agente ? ESPACOS.agente : e.projeto ? ESPACOS.modelo : []);
  const aberto = () => (e.agente ? ARQ.agentes[e.agente] : ARQ.projetos[e.projeto]);

  const nomeTreinar = (t) => ({ pausado: "Retomar", concluido: "Treinar de novo" }[t] || "Treinar");
  function botoesAcao() {
    const t = ARQ.treino.estado();
    if (e.agente) {
      return ARQ.agente.rodando() ? `<button class="botao" data-t="h-parar">${ic("parar")}Parar</button>` : `<button class="botao principal" data-t="h-executar">${ic("tocar")}Executar</button>`;
    }
    if (!e.projeto) return "";
    if (t === "treinando") return `<button class="botao" data-t="pausar">${ic("pausa")}Pausar</button><button class="botao" data-t="parar">${ic("parar")}Parar</button>`;
    return `<button class="botao principal" data-t="treinar">${ic("tocar")}${nomeTreinar(t)}</button>`;
  }
  ARQ.topo = () => {
    document.documentElement.dataset.tema = e.tema;
    const ativo = document.activeElement, foco = ativo && ativo.dataset ? ativo.dataset.t : null;
    const logo = `../../../marca/Arqueia-logo-horizontal${e.tema === "escuro" ? "-fundo-escuro" : ""}.svg`, outro = e.tema === "escuro" ? "claro" : "escuro";
    $("#topo").innerHTML = `<div class="marca"><button class="icone" style="width:auto;height:auto;padding:0" data-t="inicio" aria-label="Arqueia: ir para a abertura"><img src="${logo}" alt=""></button><span id="nome-projeto">${aberto() ? `<b>${esc(aberto().nome)}</b><span class="selo">${e.agente ? "Agente" : "Modelo"}</span>` : ""}</span></div>
      ${espacos().length ? `<nav class="segmento" aria-label="Espaços">${espacos().map(([i, n]) => `<button data-t="ir-${i}" ${i === e.espaco ? 'aria-current="page"' : ""}>${n}</button>`).join("")}</nav>` : "<span></span>"}
      <div class="acoes"><button class="icone" data-t="buscar" aria-label="Buscar" data-dica="Buscar (Ctrl+K)">${ic("lupa")}</button><button class="icone" data-t="tema" aria-label="Usar tema ${outro}" data-dica="Usar tema ${outro}">${ic("tema")}</button><button class="icone" data-t="ajuda" aria-label="Ajuda" data-dica="Ajuda (F1)">${ic("ajuda")}</button>${botoesAcao()}</div>`;
    $$("[data-t]", $("#topo")).forEach((b) => { b.onclick = () => COMANDOS[b.dataset.t](); });
    if (foco) { const b = $(`#topo [data-t="${foco}"]`); if (b) b.focus(); }
    guia();
    ARQ.rodape();
  };

  function passoDoAgente() {
    if (e.espaco === "montagem") return ["Veja quem participa e o que cada um pode fazer.", ["Ver o que ele sabe", () => ARQ.ir("conhecimento")]];
    if (e.espaco === "conhecimento") return ["Confira o que o agente sabe. Depois, veja-o trabalhar.", ["Executar", ARQ.agente.executar]];
    if (ARQ.agente.rodando()) return ["Acompanhe cada decisão. O agente para e pergunta antes de enviar algo para fora."];
    if (!ARQ.agente.fim()) return ["Execute o agente e acompanhe cada decisão."];
    const f = ARQ.agente.falhou();
    return f ? ["O especialista discordou da agenda. Descubra por quê.", ["Investigar o modelo", () => ARQ.investigar(f.no)]] : ["Mude um ajuste na Montagem, execute de novo e veja a diferença."];
  }
  function proximoPasso() {
    const t = ARQ.treino.estado(), treinar = [nomeTreinar(t), ARQ.treino.comecar];
    if (e.agente) return passoDoAgente();
    if (!e.projeto) return ["Escolha entre um modelo e um agente. Os exemplos mostram o caminho completo."];
    if (e.origem && e.espaco === "laboratorio" && t !== "treinando") return ["Veja como o modelo decidiu e o que falta a ele."];
    if (e.espaco === "dados") return ["Veja se os dados fazem sentido. Depois, conheça a arquitetura.", ["Ir para a Arquitetura", () => ARQ.ir("arquitetura")]];
    if (e.espaco === "arquitetura") {
      return ARQ.problemasAtuais().length ? ["Há algo para ajustar. O painel à direita explica o que é e como corrigir."] : ["Mude um bloco e veja o que acontece com o modelo. Quando gostar, treine.", t === "treinando" ? null : treinar];
    }
    if (t === "concluido") return ["O treino terminou. Veja se a mudança valeu a pena.", ["Comparar", () => ARQ.abrirLaboratorio("comparar")]];
    if (t === "treinando") return ["Acompanhe a linha de validação: ela mostra se o modelo aprende ou só decora."];
    return ["Treine o modelo para ver o aprendizado acontecer.", treinar];
  }
  function guia() {
    const g = $("#guia"), [texto, acao] = proximoPasso();
    g.classList.toggle("oculto", e.guiaFechado || e.foco);
    g.innerHTML = `<b>Próximo passo</b><p>${esc(texto)}</p>${acao ? `<button class="botao" data-g>${esc(acao[0])}</button>` : ""}<button class="botao leve" data-g-fechar>Dispensar</button>`;
    if (acao) $("[data-g]", g).onclick = acao[1];
    $("[data-g-fechar]", g).onclick = () => { e.guiaFechado = true; guia(); ARQ.recado("Sugestões ocultas. Para trazê-las de volta, abra a Ajuda (F1)."); };
  }
  ARQ.rodape = () => {
    const t = ARQ.treino.estado();
    const texto = e.agente && ARQ.agente.rodando() ? "Execução simulada em andamento" : { treinando: `Treino simulado em andamento · ${Math.round(ARQ.treino.fracao() * 100)}%`, pausado: "Treino pausado" }[t] || "Pronto";
    $("#rodape").innerHTML = `<span>${texto}</span><span>CPU · sem rede · maquete 0.1</span>`;
  };

  ARQ.atualizar = () => {
    const vista = ARQ.vistas[e.espaco], m = $("#principal"), antes = $(".miolo", m), rolagem = antes ? antes.scrollTop : 0;
    document.body.classList.toggle("foco", e.foco);
    ARQ.pararRaioX();
    ARQ.topo();
    vista.montar(m);
    const depois = $(".miolo", m);
    if (depois) depois.scrollTop = rolagem;
  };
  ARQ.ir = (espaco) => { $("#recado").classList.add("oculto"); e.espaco = espaco; $("#principal").innerHTML = ""; ARQ.atualizar(); };
  ARQ.abrirProjeto = (id, quieto) => { Object.assign(e, { projeto: id, agente: null, origem: null, recente: { tipo: "modelo", id } }); if (!quieto) ARQ.ir("dados"); };
  ARQ.abrirAgente = (id, espaco = "montagem", sel = null) => { Object.assign(e, { agente: id, projeto: null, origem: null, recente: { tipo: "agente", id } }); ARQ.agente.selecionar(sel); ARQ.ir(espaco); };
  ARQ.fecharProjeto = () => { Object.assign(e, { projeto: null, agente: null, origem: null }); ARQ.ir("dados"); };

  function itensBusca() {
    const itens = [...espacos().map(([i, n]) => [`Ir para ${n}`, () => ARQ.ir(i)]), ...Object.entries(ARQ.projetos).map(([i, p]) => [`Abrir exemplo: ${p.nome}`, () => ARQ.abrirProjeto(i)]), ...Object.entries(ARQ.agentes).map(([i, a]) => [`Abrir agente: ${a.nome}`, () => ARQ.abrirAgente(i)])];
    if (e.agente) itens.push(["Executar o agente", ARQ.agente.executar], ["Ver a memória", () => ARQ.abrirConhecimento("memoria")], ["Ver o grafo de conhecimento", () => ARQ.abrirConhecimento("grafo")]);
    if (e.projeto) {
      itens.push(["Treinar o modelo", ARQ.treino.comecar], ["Abrir o Raio X", () => ARQ.abrirLaboratorio("raiox")], ["Comparar versões", () => ARQ.abrirLaboratorio("comparar")], ["Usar o modelo", () => ARQ.abrirLaboratorio("usar")], ["Usar em um agente", ARQ.usarEmAgente]);
      ARQ.projetos[e.projeto].nos.forEach((n, i) => itens.push([`Bloco ${i + 1}: ${ARQ.tipos[n.tipo].nome}`, () => { ARQ.vistas.arquitetura.selecionar(n.id); ARQ.ir("arquitetura"); }]));
    }
    return [...itens, ["Trocar tema", COMANDOS.tema], ["Modo foco", COMANDOS.foco], ["Ajuda", ajuda]];
  }
  function buscar() {
    const itens = itensBusca(), limpo = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
    ARQ.dialogo("Buscar", `<input type="search" id="busca" placeholder="Bloco, ação, exemplo ou ajuda" aria-label="Buscar"><div id="achados"></div>`, (d) => {
      const campo = $("#busca", d);
      const pintar = () => {
        const achados = itens.map(([n], i) => [n, i]).filter(([n]) => limpo(n).includes(limpo(campo.value))).slice(0, 9);
        $("#achados", d).innerHTML = achados.map(([n, i]) => `<button class="item" data-i="${i}">${esc(n)}</button>`).join("") || `<p class="sec">Nada encontrado. Tente outra palavra.</p>`;
        $$("[data-i]", d).forEach((b) => { b.onclick = () => { d.close(); itens[b.dataset.i][1](); }; });
      };
      campo.oninput = pintar;
      campo.onkeydown = (ev) => { if (ev.key === "Enter") { ev.preventDefault(); const b = $("[data-i]", d); if (b) b.click(); } };
      pintar();
      campo.focus();
    });
  }
  const AJUDA = { dados: "Aqui você confere com o que o modelo vai aprender.", arquitetura: "Aqui você monta o modelo. Arraste os blocos, ligue as portas e observe o custo no alto.", laboratorio: "Aqui você treina, olha por dentro, compara e usa o modelo.", montagem: "Aqui você decide quem participa do agente e o que cada um pode fazer. O nome técnico desse conjunto em volta do modelo é harness.", conhecimento: "Aqui você vê, corrige e apaga o que o agente sabe.", execucao: "Aqui você acompanha cada passo, dá permissões e investiga falhas." };
  const ATALHOS = [["Ctrl+K", "Buscar qualquer coisa"], ["Ctrl+Z e Ctrl+Y", "Desfazer e refazer na Arquitetura"], ["Delete", "Remover o bloco ou a ligação"], ["Setas", "Mover o bloco em foco"], ["F11", "Modo foco"], ["F1", "Esta ajuda"]];
  function ajuda() {
    ARQ.dialogo("Ajuda", `<p>${aberto() ? AJUDA[e.espaco] : "Crie um modelo para ensinar uma tarefa, ou um agente para usar modelos, memória e ferramentas em conjunto."}</p><table><tbody>${ATALHOS.map(([a, b]) => `<tr><td class="mono">${a}</td><td>${b}</td></tr>`).join("")}</tbody></table>${e.guiaFechado ? `<div><button class="botao" data-sugestoes>Mostrar o próximo passo sugerido</button></div>` : ""}`, (d) => {
      const b = $("[data-sugestoes]", d);
      if (b) b.onclick = () => { e.guiaFechado = false; d.close(); guia(); };
    });
  }
  const COMANDOS = {
    inicio: () => ARQ.fecharProjeto(), buscar, ajuda,
    tema: () => { e.tema = e.tema === "escuro" ? "claro" : "escuro"; gravar("arq-tema", e.tema); ARQ.topo(); },
    foco: () => { e.foco = !e.foco; ARQ.atualizar(); ARQ.recado(e.foco ? "Modo foco. F11 sai." : "Painéis de volta."); },
    treinar: () => ARQ.treino.comecar(), pausar: () => ARQ.treino.pausar(), parar: () => ARQ.treino.parar(),
    "h-executar": () => ARQ.agente.executar(), "h-parar": () => ARQ.agente.parar(),
    ...Object.fromEntries(Object.values(ESPACOS).flat().map(([i]) => [`ir-${i}`, () => ARQ.ir(i)])),
  };
  addEventListener("keydown", (ev) => {
    const tecla = ev.key.toLowerCase(), digitando = /^(INPUT|SELECT|TEXTAREA)$/.test(ev.target.tagName) && ev.target.type !== "range";
    if (ev.ctrlKey && tecla === "k") { ev.preventDefault(); buscar(); return; }
    if (ev.key === "F1") { ev.preventDefault(); ajuda(); return; }
    if (ev.key === "F11") { ev.preventDefault(); COMANDOS.foco(); return; }
    if ($("#dialogo").open || digitando || e.espaco !== "arquitetura" || !e.projeto) return;
    if (ev.ctrlKey && tecla === "z" && !ev.shiftKey) { ev.preventDefault(); ARQ.desfazer(); } else if (ev.ctrlKey && (tecla === "y" || tecla === "z")) { ev.preventDefault(); ARQ.refazer(); } else if (ev.key === "Delete") ARQ.removerBloco();
  });
  ARQ.atualizar();
})();
