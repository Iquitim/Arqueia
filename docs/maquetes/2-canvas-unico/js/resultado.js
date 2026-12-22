/* O que cada bloco de decisão entregou, e o quadro do fluxo inteiro. */
(() => {
  const { $$, esc, ic, num, P } = ARQ, F = ARQ.fluxo, V = ARQ.vereditos;
  const horas = (m) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60}` : ""}`), pct = (v) => (v > 0.99 ? "> 99%" : v < 0.01 ? "< 1%" : `${num(v * 100)}%`);
  const tabela = (cab, linhas) => `<div class="rolavel"><table class="compacta"><thead><tr>${cab.map((c) => `<th class="${c[0] === "#" ? "num" : ""}">${c.replace("#", "")}</th>`).join("")}</tr></thead><tbody>${linhas.join("")}</tbody></table></div>`;
  const TIPOS = {
    plano(r, n) {
      const [a, b] = r.ganho, frase = r.meta === "risco" ? `Este plano cuida de ${num(a, 1)} dos atrasos esperados. Na ordem de chegada, seriam ${num(b, 1)}.` : `Na ordem de chegada, caberiam ${num(b)}.`;
      return `<p><b>${r.vai} de ${r.casos.length} pedidos cabem em ${n.params.horas} h.</b> ${a > b + 0.05 ? frase : "Aqui, a ordem de chegada daria o mesmo resultado."}</p>
        ${tabela(["Pedido", "Cliente", "#Tempo", "#Risco", ""], r.casos.map((c) => `<tr class="${c.vai ? "" : "apagada"}"><td><b>${c.id}</b></td><td>${c.cliente}</td><td class="num">${horas(c.min)}</td><td class="num">${pct(c.risco)}</td><td>${c.vai ? `<span class="selo bom">sai hoje</span>` : "fica"}</td></tr>`))}<p class="sec">O plano prioriza quem tem mais chance de atrasar. Ele não calcula rotas nem trânsito.</p>`;
    },
    avisos(r) {
      if (!r.casos.length) return `<p>Nenhum pedido passou do corte de risco. Não há aviso a mandar.</p>`;
      return `${r.certos < r.casos.length ? `<p class="aviso-texto"><b>${r.casos.length - r.certos} de ${r.casos.length} mensagens não conferem com o pedido.</b> Não envie antes de corrigir o modelo de texto.</p>` : ""}${r.casos.map((c) => `<div class="carta"><div class="linha entre"><b>${c.id} · ${c.cliente}</b><span class="selo ${c.confere ? "bom" : "erro"}">${c.confere ? "✓ confere" : "! não confere"}</span></div><p>${esc(c.texto || "(vazio)")}</p><small>${c.produto}, ${pct(c.risco)} de chance de atraso</small></div>`).join("")}<p class="sec">Nada é enviado. A conferência compara cliente, produto, cuidado e situação.</p>`;
    },
    equipe: (r, n) => `<p class="grande"><b>${r.pessoas}</b> ${r.pessoas === 1 ? "pessoa" : "pessoas"}</p><p>${num(r.amanha)} unidades previstas${n.params.folga ? `, mais ${num(r.faixa)} de folga` : ""}, a ${n.params.cada} por pessoa.</p>`,
    comparar(r) {
      const maior = Math.max(...r.l.map((q) => V.valor(r.f, q.v)));
      return `<p><b>${r.empate.length > 1 ? `${r.empate.length} modelos estão empatados na frente.` : `${esc(P.nome(r.l[0].c))} está na frente.`}</b> ${r.empate.length > 1 ? "A diferença entre eles pode ser acaso. Prefira o mais simples de explicar." : ""}</p>${r.l.map((q) => `<div class="metodo"><span>${esc(P.nome(q.c))}</span><span class="medidor"><i style="width:${(V.valor(r.f, q.v) / maior) * 100}%"></i></span><b>${V.placar(r.f, q.v)}</b></div>`).join("")}${r.f === "serie" ? `<p class="sec">Aqui, barra menor é melhor.</p>` : ""}`;
    },
  };
  ARQ.resultado = {
    de(n) { const r = F.saida(n.id); if (!r) return `<p class="sec">Execute o fluxo para ver o resultado.</p>`; return `${F.velho() ? `<p class="aviso-texto">Algo mudou no fluxo. Execute de novo para atualizar.</p>` : ""}${r.falta ? `<p class="aviso-texto">${esc(r.falta)}</p>` : TIPOS[r.tipo](r, n)}`; },
    quadro(c, executando) {
      const ns = P.nos.filter((n) => F.decide(n)), S = F.saidas();
      if (!F.feito() && !executando) { c.innerHTML = `<div class="d-vazio"><p>Execute para os dados percorrerem o fluxo. O resultado de cada bloco aparece aqui e no próprio bloco.</p><button class="botao principal" data-executar>${ic("tocar")}Executar</button></div>`; } else {
        const prontos = ns.filter((n) => S[n.id]);
        c.innerHTML = `${F.velho() && !executando ? `<div class="faixa-aviso"><span>Algo mudou desde a última execução.</span><button class="botao" data-executar>${ic("tocar")}Executar de novo</button></div>` : ""}<div class="quadro">${prontos.map((n) => `<section><button class="quadro-nome" data-ver="${n.id}" style="--cor:var(--cat-saida)"><span class="chapa">${ic(P.bloco(n).icone)}</span><b>${esc(P.nome(n))}</b></button>${S[n.id].falta ? `<p class="aviso-texto">${esc(S[n.id].falta)}</p>` : TIPOS[S[n.id].tipo](S[n.id], n)}</section>`).join("")}</div>${!ns.length ? `<div class="d-vazio"><p>Os modelos rodaram. Para transformar previsão em decisão, acrescente um bloco de “Decidir e entregar”.</p></div>` : ""}`;
      }
      $$("[data-executar]", c).forEach((b) => { b.onclick = ARQ.executar; });
      $$("[data-ver]", c).forEach((b) => { b.onclick = () => { P.sel = b.dataset.ver; P.selFio = null; ARQ.mudouSelecao(); ARQ.canvas.mostrar(P.sel); }; });
    },
  };
})();
