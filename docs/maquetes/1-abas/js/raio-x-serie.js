/* Raio X da série: a evidência que autoriza mudar. Regra SIMPLIFICADA, não é o cálculo real da LEBRE. */
(() => {
  const { $, num } = ARQ;
  const N = 60, MUDA = 34, SUSTO = 16;
  const st = { dia: 12, rigor: 10 };
  const ciclo = (i) => 18 * Math.sin(i * 0.9);
  const REAL = [...Array(N)].map((_, i) => (i < MUDA ? 210 : 260) + ciclo(i) + 7 * Math.sin(i * 2.3) + (i === SUSTO ? 48 : 0));

  /* Erros acima do normal enchem o copo; dias normais esvaziam. Ao transbordar, o nível muda. */
  function simular(rigor) {
    let nivel = 210, copo = 0;
    const prev = [], copos = [], trocas = [];
    for (let i = 0; i < N; i++) {
      prev.push(nivel + ciclo(i));
      copo = Math.max(0, copo + (Math.abs(REAL[i] - prev[i]) - 14) / 10);
      copos.push(Math.min(copo, rigor));
      if (copo >= rigor) {
        const ult = [i - 2, i - 1, i].filter((k) => k >= 0).map((k) => REAL[k] - ciclo(k));
        nivel = ult.reduce((a, b) => a + b, 0) / ult.length;
        trocas.push(i); copo = 0;
      }
    }
    return { prev, copos, trocas };
  }
  ARQ.previsaoSerie = () => ({ real: REAL, prev: simular(10).prev });

  function situacao(s) {
    const d = st.dia, troca = s.trocas.findLast((t) => t <= d);
    if (troca !== undefined && d - troca < 5) return troca < MUDA ? ["aviso", "Mudou cedo demais", "Um único dia estranho bastou para encher o copo. Aumente o rigor para exigir mais provas."] : ["bom", "Mudança aceita", "A evidência passou do limite, então o modelo ajustou o próprio nível."];
    if (d >= MUDA && !s.trocas.some((t) => t >= MUDA && t <= d)) return ["aviso", "Juntando provas", "Os erros continuam grandes dia após dia. Pode ser uma mudança de verdade."];
    if (d >= SUSTO && d < SUSTO + 4) return ["", "Um susto", "O dia 16 fugiu do padrão. Sozinho, pode ser só acaso, então o modelo espera."];
    return ["", "Tudo normal", "Os erros são pequenos, e o copo fica vazio. Não há motivo para mudar."];
  }
  function atualizar(el) {
    const s = simular(st.rigor), d = st.dia, n = d + 1, cheio = s.trocas.includes(d) ? 1 : s.copos[d] / st.rigor, [cor, titulo, texto] = situacao(s), feitas = s.trocas.filter((t) => t <= d);
    ARQ.linhas($("#rx-serie", el), { series: [{ nome: "Previsto", cor: "var(--serie-1)", pontos: s.prev.slice(0, n) }, { nome: "Ocorrido", cor: "var(--serie-2)", pontos: REAL.slice(0, n) }], n: N, min: 160, max: 300, eixo: "dia 59", casas: 0, marcas: feitas.map((t) => [t, "mudou"]) });
    $("#liquido", el).style.transform = `scaleY(${cheio})`;
    $("#copo-valor", el).textContent = `${num(cheio * 100)}% do limite`;
    $("#situacao", el).innerHTML = `<span class="selo ${cor}">${titulo}</span><p>${texto}</p>`;
    $("#estrutura", el).innerHTML = `<span class="peca">nível inicial</span><span class="peca">ciclo semanal</span>${feitas.map((t) => `<span class="peca nova">+ nível do dia ${t}</span>`).join("")}`;
    $("#rx-dia", el).value = d;
    $("#rx-dia", el).parentElement.querySelector("output").textContent = d;
    const b = $("[data-tocar-serie]", el);
    b.innerHTML = ARQ.tocandoRaioX() ? `${ARQ.ic("pausa")}Pausar` : `${ARQ.ic("tocar")}Assistir`;
  }
  function pintar(el) {
    el.innerHTML = `<div class="duplo"><div class="cartao pilha"><div class="linha entre"><h2>O modelo vê um dia por vez</h2><span class="selo estimado">dados fictícios, regra simplificada</span></div><div id="rx-serie"></div>
      <div class="legenda"><span><i style="background:var(--serie-1)"></i>Previsto</span><span><i style="background:var(--serie-2)"></i>Ocorrido</span></div>
      <div class="linha" style="flex-wrap:nowrap"><button class="botao principal" data-tocar-serie></button><div class="campo" style="flex:1"><label for="rx-dia"><span>Dia</span><output></output></label><input id="rx-dia" type="range" min="1" max="${N - 1}"></div></div>
      <div><h3>Peças do modelo</h3><div class="linha" id="estrutura" style="margin-top:8px"></div></div></div>
      <div class="pilha"><div class="cartao pilha"><h2>O copo das provas</h2><div class="linha" style="flex-wrap:nowrap;align-items:flex-start"><div class="copo" role="img" aria-labelledby="copo-valor"><i id="liquido"></i></div><div class="pilha"><b id="copo-valor"></b><div id="situacao" class="pilha" aria-live="off"></div></div></div>
      <div class="campo"><label for="rx-rigor"><span>Rigor</span><output>${st.rigor}</output></label><input id="rx-rigor" type="range" min="2" max="20" value="${st.rigor}"><small>Tamanho do copo. Maior: menos enganos, reação mais lenta.</small></div></div>
      ${ARQ.limites("quando os erros se acumularam e quando o modelo aceitou mudar.", "qual acontecimento causou a mudança.")}</div></div>`;
    const b = $("[data-tocar-serie]", el);
    b.onclick = () => {
      if (ARQ.tocandoRaioX()) { ARQ.pararRaioX(); atualizar(el); return; }
      if (st.dia >= N - 1) st.dia = 1;
      ARQ.tocarRaioX(() => {
        if (!document.body.contains(b)) { ARQ.pararRaioX(); return; }
        st.dia++;
        if (st.dia >= N - 1) ARQ.pararRaioX();
        atualizar(el);
      }, 190);
      atualizar(el);
    };
    $("#rx-dia", el).oninput = (e) => { ARQ.pararRaioX(); st.dia = Number(e.target.value); atualizar(el); };
    $("#rx-rigor", el).oninput = (e) => { st.rigor = Number(e.target.value); e.target.parentElement.querySelector("output").textContent = st.rigor; atualizar(el); };
    atualizar(el);
  }
  ARQ.familiasRaioX.serie = pintar;
})();
