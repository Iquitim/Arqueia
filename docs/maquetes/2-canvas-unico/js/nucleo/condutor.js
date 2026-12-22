/* O agente. Quem decide é um conjunto de REGRAS simples, não um modelo. As ferramentas respondem de verdade. */
(() => {
  const P = ARQ.P, num = (v, c = 0) => v.toLocaleString("pt-BR", { maximumFractionDigits: c });
  const BICHOS = ["gato", "cachorro", "coelho", "passarinho", "macaco", "cavalo"];
  const lista = (l) => (l.length > 1 ? `${l.slice(0, -1).join(", ")} e ${l.at(-1)}` : l[0]);

  /* Devolve os passos em ordem. Um passo pode pedir permissão antes de continuar. */
  function* conversar(idAgente, pergunta) {
    const F = ARQ.fluxo, ag = P.no(idAgente), meus = P.ligados(idAgente), t = pergunta.toLowerCase(), acha = (tipo) => meus.find((n) => n.tipo === tipo), mem = acha("memoria");
    const curta = !!mem && mem.params.itens.some((i) => /curta|breve|direto/i.test(i)), nomeDito = t.match(/(?:me chamo|meu nome é|sou (?:o|a)) (\p{L}+)/u);
    const modelo = (fam) => meus.find((n) => P.familia(n) === fam && ARQ.treinos.noFluxo(n.id));
    const falta = (fam, para) => { const n = meus.find((q) => P.familia(q) === fam); return n ? `Tenho o modelo “${P.nome(n)}”, mas ele ainda não foi treinado.` : `Não tenho ${para}. Ligue ${{ slm: "um modelo de texto", tabela: "um classificador", serie: "uma previsão" }[fam]} a mim.`; };
    const quem = mem && mem.params.itens.map((i) => i.match(/^Nome: (.+)/)).find(Boolean), oi = quem ? `${quem[1]}, ` : "";
    /* `mais` só aparece se a memória não pedir respostas curtas. */
    const diz = (s, mais) => { const x = oi ? oi + s[0].toLowerCase() + s.slice(1) : s; return mais && !curta ? `${x} ${mais}` : x; };
    const fonteCasos = meus.find((n) => ["plano", "avisos"].includes(n.tipo) && F.casosDe(n.id).length) || acha("grafo"), casos = fonteCasos ? ARQ.HOJE : [];
    const usa = (tipo, titulo) => { const n = acha(tipo), r = n && F.calcular(n.id); return { n, r, passo: n && { no: n.id, titulo, texto: r.falta || r.linha } }; };

    if (nomeDito) {
      const como = nomeDito[1][0].toUpperCase() + nomeDito[1].slice(1);
      if (!mem) { yield { resposta: `Oi, ${como}! Vou esquecer isso logo, porque não tenho o bloco Memória ligado a mim.` }; return; }
      yield { no: mem.id, titulo: "Guardou na memória", texto: `Nome: ${como}`, grava: () => { mem.params.itens = [...mem.params.itens.filter((i) => !i.startsWith("Nome: ")), `Nome: ${como}`]; } };
      yield { resposta: `Prazer, ${como}! Guardei o seu nome.${curta ? "" : " Você pode ver e apagar isso no bloco Memória."}` }; return;
    }
    const n = t.match(/(?:pedido|aviso|mensagem)\D{0,20}(\d{3,6})/) || t.match(/\b(1\d{3})\b/), km = t.match(/(\d+(?:,\d+)?)\s*(?:km|quil)/), it = t.match(/(\d+)\s*(?:itens|item)/), caso = n && casos.find((c) => c.id === Number(n[1]));
    if (n && !km) {
      if (!casos.length) { yield { resposta: "Não vejo os pedidos de hoje. Ligue a mim um Plano do dia ou os Avisos ao cliente." }; return; }
      yield { no: fonteCasos.id, titulo: "Procurou o pedido", texto: caso ? `${caso.id}: ${caso.produto} para ${caso.cliente}, ${caso.km} km, ${caso.itens} itens` : `O pedido ${n[1]} não está na lista.` };
      if (!caso) { yield { resposta: `Não encontrei o pedido ${n[1]}. Os de hoje vão de ${casos[0].id} a ${casos.at(-1).id}.` }; return; }
      if (/client|quem|produto|o que (?:é|tem|vai)|dist[aâ]nc|longe|itens/.test(t)) { yield { resposta: diz(`O pedido ${caso.id} é de ${caso.produto}, para ${caso.cliente}.`, `São ${caso.itens} itens, a ${caso.km} km.`), fonte: "Pedidos de hoje" }; return; }
    }
    if (/avis|mensag|escrev|redij/.test(t) && !/hist/.test(t)) {
      const { n: b, r, passo } = usa("avisos", "Pediu os avisos");
      if (!b) { yield { resposta: "Para isso, ligue a mim o bloco Avisos ao cliente." }; return; }
      yield passo;
      if (r.falta) { yield { resposta: r.falta }; return; }
      const slm = F.prontos(F.modelos(b.id, "slm"))[0], tab = F.prontos(F.modelos(b.id, "tabela")), s = caso && (F.risco(tab, caso) >= b.params.corte / 100 ? "atraso" : "prazo"), x = caso ? { ...caso, ...F.redigir(slm.v.modelo, s, caso) } : r.casos[0];
      if (!x) { yield { resposta: diz("Nenhum pedido está em risco agora, então não há aviso a mandar.") }; return; }
      yield { resposta: diz(`Escrevi o aviso do pedido ${x.id}.`, x.confere ? "Conferi cliente, produto e situação." : "") + (x.confere ? "" : " Atenção: a mensagem não confere com o pedido. Não envie sem revisar."), citacao: x.texto, fonte: `${P.nome(slm.n)}, versão ${slm.v.n}` }; return;
    }
    if (/plano|priori|primeiro|cabe|sai(?:r|em)? hoje|entregar hoje|horas/.test(t)) {
      const { n: b, r, passo } = usa("plano", "Montou o plano");
      if (!b) { yield { resposta: "Para isso, ligue a mim o bloco Plano do dia." }; return; }
      yield passo;
      if (r.falta) { yield { resposta: r.falta }; return; }
      const vao = r.casos.filter((c) => c.vai).map((c) => c.id), ficam = r.casos.filter((c) => !c.vai).map((c) => c.id);
      yield { resposta: diz(vao.length ? `Em ${b.params.horas} h, saem ${lista(vao)}.` : `Nenhum pedido cabe em ${b.params.horas} h.`, ficam.length ? `Ficam ${lista(ficam)}.` : "Não fica nenhum."), fonte: P.nome(b) }; return;
    }
    if (/pesso|equipe|gente|entregador/.test(t)) {
      const { n: b, r, passo } = usa("equipe", "Calculou a equipe");
      if (!b) { yield { resposta: "Para isso, ligue a mim o bloco Equipe de amanhã." }; return; }
      yield passo;
      yield r.falta ? { resposta: r.falta } : { resposta: diz(`${r.pessoas} pessoas amanhã.`, `A previsão é de ${num(r.amanha)} unidades${b.params.folga ? `, mais ${num(r.faixa)} de folga` : ""}.`), fonte: P.nome(b) }; return;
    }
    if (n || km || it || /atras|risco|prazo|entrega/.test(t)) {
      const m = modelo("tabela"), dado = km && it ? { km: Number(km[1].replace(",", ".")), itens: Number(it[1]) } : caso;
      if (!m) { yield { resposta: falta("tabela", "quem preveja atrasos") }; return; }
      const v = ARQ.treinos.noFluxo(m.id);
      if (!dado) {
        if (!casos.length || km || it) { yield { resposta: "Para prever, preciso do número do pedido ou da distância e dos itens. Por exemplo: “70 km e 5 itens atrasa?”" }; return; }
        const l = casos.filter((c) => v.modelo.prever(c) >= v.modelo.corte).map((c) => c.id);
        yield { no: m.id, titulo: `Perguntou a ${P.nome(m)}`, texto: `${l.length} de ${casos.length} pedidos em risco` };
        yield { resposta: diz(l.length ? `Em risco de atraso hoje: ${lista(l)}.` : "Nenhum pedido em risco hoje."), fonte: `${P.nome(m)}, versão ${v.n}` }; return;
      }
      const p = v.modelo.prever(dado), atrasa = p >= v.modelo.corte;
      yield { no: m.id, titulo: `Perguntou a ${P.nome(m)}`, texto: `${num(dado.km, 1)} km e ${dado.itens} itens → ${num(p * 100)}% de chance de atraso`, caso: dado };
      const a = caso && acha("agenda"), adiado = a && caso.id === 1002, par = adiado && acha("parceiro");
      if (a) yield { no: a.id, titulo: "Leu a agenda", texto: adiado ? "Entrega reagendada para o dia seguinte." : "Entrega marcada para hoje, sem mudanças." };
      if (par) {
        if (par.params.regra === "nunca") yield { no: par.id, titulo: "Não consultou a transportadora", texto: "Bloqueado pela sua regra. Nada foi enviado." };
        else { const sim = yield { no: par.id, titulo: "Quer consultar a transportadora", texto: `Enviaria: “O pedido ${caso.id} está confirmado para amanhã?”`, pede: true }; yield { no: par.id, titulo: sim ? "Consultou a transportadora" : "Você não permitiu", texto: sim ? "Resposta: confirmado para amanhã (simulação)." : "Nada foi enviado." }; }
      }
      if (adiado) { yield { resposta: diz("Vai atrasar um dia: a agenda mostra que a entrega foi adiada.", atrasa ? "O modelo também previa atraso." : "O modelo previa “no prazo”, porque só conhece distância e itens."), fonte: "Agenda", discorda: atrasa ? null : { no: m.id, caso: dado } }; return; }
      yield { resposta: diz(`${atrasa ? "Deve atrasar" : "Deve chegar no prazo"}.`, `A chance de atraso é de ${num(p * 100)}%.`), fonte: `${P.nome(m)}, versão ${v.n}` }; return;
    }
    if (/hist[oó]ria|conte|era uma vez/.test(t)) {
      const m = modelo("slm");
      if (!m) { yield { resposta: falta("slm", "quem escreva") }; return; }
      const v = ARQ.treinos.noFluxo(m.id);
      if (v.fonte.texto !== null || v.fonte.acervo !== "historias") { yield { resposta: `Não posso: ${P.nome(m)} aprendeu com outros textos, e não com histórias.` }; return; }
      const bicho = BICHOS.find((b) => t.includes(b)) || "coelho", inicio = `Bia tem um ${bicho}. O ${bicho} gosta de`;
      yield { no: m.id, titulo: `Pediu a ${P.nome(m)}`, texto: `Começo dado: “${inicio}…”` };
      yield { resposta: diz("Aqui está:"), citacao: `${inicio} ${ARQ.slm.escrever(v.modelo, inicio, 46, 0.5)}`, fonte: `${P.nome(m)}, versão ${v.n}` }; return;
    }
    if (/demanda|previs[aã]o|unidades|vend(?:a|er|as|emos)\b/.test(t) || (/amanh/.test(t) && /quant/.test(t))) {
      const m = modelo("serie");
      if (!m) { yield { resposta: falta("serie", "quem preveja a demanda") }; return; }
      const v = ARQ.treinos.noFluxo(m.id);
      yield { no: m.id, titulo: `Perguntou a ${P.nome(m)}`, texto: `Próximo dia → ${num(v.modelo.amanha)} unidades` };
      yield { resposta: diz(`Devem sair perto de ${num(v.modelo.amanha)} unidades amanhã.`, `Em 8 de cada 10 dias, o erro ficou em até ${num(v.modelo.faixa)}.`), fonte: `${P.nome(m)}, versão ${v.n}` }; return;
    }
    const sei = [modelo("tabela") && "prever atrasos", acha("plano") && "montar o plano do dia", acha("avisos") && "escrever avisos", acha("equipe") && "calcular a equipe", modelo("serie") && "estimar a demanda", modelo("slm") && "escrever com o modelo de texto", mem && "lembrar o seu nome"].filter(Boolean);
    yield { resposta: sei.length ? `Não sei responder a isso. Com o que está ligado a mim, posso ${sei.length > 1 ? `${sei.slice(0, -1).join(", ")} ou ${sei.at(-1)}` : sei[0]}.` : `Ainda não tenho nenhum bloco ligado a mim. Puxe um fio de um modelo até ${P.nome(ag)}.` };
  }
  ARQ.condutor = { conversar };
})();
