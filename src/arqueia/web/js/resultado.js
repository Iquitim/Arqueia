/* O que cada bloco entregou, do jeito que se lê melhor cada tipo. */
import { $$, baixar, dialogo, esc, ic, num, plural } from "./base.js";
import { P } from "./projeto.js";
import { S, atual, executar } from "./estado.js";
import { tabelaHtml } from "./dados.js";
import { A } from "./canvas.js";

const MAX = 8, CORES = ["var(--cat-processamento)", "var(--cat-saida)", "var(--cat-entrada)", "var(--cat-representacao)", "var(--acao)"];
/* Põe primeiro as colunas que o bloco criou ou usou. */
function tabela(t, primeiro = [], n = MAX) {
  if (!t) return "";
  const ord = [...t.nomes.keys()].sort((a, b) => (primeiro.includes(t.nomes[b]) - primeiro.includes(t.nomes[a])) || a - b), quais = [ord.find((i) => !primeiro.includes(t.nomes[i])), ...ord.filter((i) => primeiro.includes(t.nomes[i])), ...ord.filter((i) => !primeiro.includes(t.nomes[i])).slice(1)].filter((i) => i !== undefined);
  return t.n ? tabelaHtml(quais.map((i) => t.nomes[i]), t.tipos, t.linhas.slice(0, n).map((l) => quais.map((i) => l[i])), "curta") : '<p class="sec">Nenhuma linha.</p>';
}
function mapaRota(b) {
  const W = 330, H = 230, xs = b.pontos.map((p) => p[0]), ys = b.pontos.map((p) => p[1]), a = [Math.min(...xs), Math.min(...ys)], e = [Math.max(...xs), Math.max(...ys)], k = Math.min((W - 40) / (e[0] - a[0] || 1), (H - 40) / (e[1] - a[1] || 1)), dx = (W - k * (e[0] - a[0])) / 2, dy = (H - k * (e[1] - a[1])) / 2, p = (i) => [dx + (b.pontos[i][0] - a[0]) * k, H - dy - (b.pontos[i][1] - a[1]) * k], o = [...b.ordem, b.ordem[0]].map(p);
  return `<svg class="grafico rota" viewBox="0 0 ${W} ${H}" role="img" aria-label="Rota por ${b.pontos.length} paradas"><polyline points="${o.map((q) => q.map((v) => v.toFixed(1)).join()).join(" ")}" fill="none" stroke="var(--serie-1)" stroke-width="2" stroke-linejoin="round"/>${b.ordem.map((i, n) => { const [x, y] = p(i), r = b.ordem.length > 40 ? 4 : 9; return `<circle cx="${x}" cy="${y}" r="${r}" fill="${n ? "var(--painel)" : "var(--serie-1)"}" stroke="var(--serie-1)" stroke-width="1.6" data-dica="Parada ${n + 1}"/>${r > 4 ? `<text class="sem" x="${x}" y="${y + 3.5}" text-anchor="middle" style="fill:${n ? "var(--texto)" : "var(--sobre-acao)"}">${n + 1}</text>` : ""}`; }).join("")}</svg>`;
}
const prova = (b) => (b.otima ? "Não existe resposta melhor: todas as combinações foram consideradas." : "É a melhor resposta que coube no tempo. Pode haver uma um pouco melhor.");
/* Nomes e quantidades, do maior ao menor. */
function barras(l, casas = 2, n = 12) {
  const m = Math.max(1e-9, ...l.map(([, v]) => v || 0));
  return `<div class="barras largas">${l.slice(0, n).map(([t, v]) => `<div class="barra topo"><span data-dica="${esc(t)}">${esc(t)}</span><i><b style="width:${Math.max(0, (100 * (v || 0)) / m)}%"></b></i><em>${num(v, casas)}</em></div>`).join("")}</div>${l.length > n ? `<small class="sec">E mais ${plural(l.length - n, "grupo", "grupos")}, na tabela.</small>` : ""}`;
}
const TIPOS = {
  filtrar: (b, t) => `<p><b class="grande-n">${num(t.n, 0)}</b> de ${plural(b.antes, "linha", "linhas")}</p>${b.passou > t.n ? `<small class="sec">${num(b.passou, 0)} cumprem as condições. Ficaram só ${plural(t.n, "a primeira", "as primeiras")}.</small>` : ""}${tabela(t, [...b.usadas, b.ordenar].filter(Boolean))}`,
  calcular: (b, t) => `${b.soma === undefined ? "" : `<p><b class="grande-n">${num(b.soma)}</b> ao todo</p><small class="sec">De ${num(b.menor)} a ${num(b.maior)}, média ${num(b.media)}.</small>`}${b.vazios ? `<p class="aviso-texto">${plural(b.vazios, "linha ficou", "linhas ficaram")} sem valor: faltam dados ou a conta não existe ali.</p>` : ""}${tabela(t, [b.coluna])}`,
  resumir: (b) => (b.barras.length ? `<p class="sec">${esc(b.mostra)}${b.grupo ? `, por ${esc(b.grupo)}` : ""}</p>${barras(b.barras)}` : '<p class="sec">Nenhuma linha para resumir.</p>'),
  regras: (b, t) => `${barras(b.contagem, 0)}${b.sem ? `<p class="aviso-texto">${plural(b.sem, "linha ficou", "linhas ficaram")} sem resposta. Preencha “Se nenhuma valer”.</p>` : ""}${tabela(t, [b.coluna])}`,
  pares(b) {
    const f = b.fora || { a: 0, b: 0 }, sobra = [[f.a, 0], [f.b, 1]].filter(([q]) => q).map(([q, i]) => `${q} de ${esc(b.lados[i])}`);
    return `<p><b class="grande-n">${num(b.soma)}</b> ${b.por ? `de ${esc(b.por)}, somando os ${b.pares.length} pares` : "pares"}</p><div class="pares">${b.pares.slice(0, 14).map(([x, y, v]) => `<div><b>${esc(x)}</b>${ic("pares")}<b>${esc(y)}</b><em>${b.por ? num(v) : ""}</em></div>`).join("")}</div>${b.pares.length > 14 ? `<small class="sec">E mais ${b.pares.length - 14}, na tabela.</small>` : ""}<small class="sec">${b.simples !== null && b.simples !== undefined && Math.abs(b.simples - b.soma) > 1e-6 ? `Pegando sempre o melhor par que sobrou, a soma seria ${num(b.simples)}. ` : ""}${sobra.length ? `Sem par: ${sobra.join(" e ")}. ` : ""}${prova(b)}</small>`;
  },
  aplicar: (b, t) => `${b.modelos.map((m) => (m.tarefa === "classificar" ? `<p><b class="grande-n">${m.quantos}</b> de ${t.n} com ${esc(m.foco)}</p>` : "")).join("")}${tabela(t, b.modelos.map((m) => m.coluna))}`,
  escolher(b, t) {
    const min = b.objetivo === "min", feito = min ? b.valor : b.usado, f = b.limite ? Math.min(100, (100 * feito) / b.limite) : 0, custo = b.por_custo ? ` (${esc(b.por_custo)})` : "", s = b.simples;
    const texto = min
      ? `Somam ${num(b.valor)}${b.por_valor ? ` (${esc(b.por_valor)})` : ""}, para a meta de ${num(b.limite)}. ${s !== null && s > b.usado * 1.0001 ? `Pegando primeiro quem rende mais pelo que custa, seriam ${num(s)}. ` : ""}`
      : `Ocupam ${num(b.usado)}. ${s > 0 && b.valor - s > Math.abs(s) * 0.001 ? `Seguindo a ordem da lista, o ganho seria ${num(s)}; assim, é ${num(b.valor)}. ` : "Seguir a ordem da lista daria no mesmo. "}`;
    const regra = [b.maximo && `no máximo ${b.maximo}`, b.grupo && `até ${b.por_grupo} por ${esc(b.grupo)}`].filter(Boolean).join(" e ");
    return `<p>${min ? `<b class="grande-n">${num(b.usado)}</b>${custo || " ao todo"}, com ${plural(b.quais.length, "escolhido", "escolhidos")} de ${b.total}` : `<b class="grande-n">${b.quais.length}</b> de ${b.total} cabem em ${num(b.limite)}${custo}`}</p><div class="medidor grosso"><i style="width:${f}%"></i></div><small class="sec">${regra ? `Com o limite: ${regra}. ` : ""}${texto}${prova(b)}</small>${tabela(t, [b.por_valor, b.por_custo, b.grupo].filter(Boolean))}`;
  },
  dimensionar(b, t) {
    const i = t.nomes.indexOf(b.recurso);
    if (b.coluna) { const r = t.nomes.indexOf(b.rotulo); return `<p><b class="grande-n">${num(b.total, 0)}</b> ${esc(b.recurso)} ao todo</p>${barras(t.linhas.map((l) => [String(l[r] ?? ""), l[i]]), 0)}<small class="sec">Cada um atende ${num(b.cada)} de ${esc(b.coluna)}. A conta arredonda para cima em cada linha.</small>`; }
    const m = Math.max(1, ...t.linhas.map((l) => l[i]));
    return `<p><b class="grande-n">${num(t.linhas[0][i], 0)}</b> ${esc(b.recurso)} no próximo período</p><div class="colunas-p">${t.linhas.slice(0, 14).map((l) => `<div data-dica="${esc(l[0])}: previsão ${num(l[1])}, até ${num(l[2])}"><span><i style="height:${(100 * l[i]) / m}%"></i></span><b>${num(l[i], 0)}</b><small>${esc(dia(l[0]))}</small></div>`).join("")}</div><small class="sec">Cada um atende ${num(b.cada)}, ${b.folga ? "contando a parte de cima da faixa provável" : "sem folga"}.${b.medida ? "" : " A faixa é aproximada."}</small>`;
  },
  distribuir(b) {
    const m = Math.max(1e-9, b.maior);
    return `<p><b class="grande-n">${num(b.maior)}</b> ${b.por ? esc(b.por) : "itens"} na maior parte</p><div class="cargas">${b.cargas.map((c, i) => `<div><span>${esc(b.quem)} ${i + 1}</span><div>${b.tarefas[i].map((q, j) => `<i style="width:${(100 * q) / m}%;background:${CORES[j % 5]}" data-dica="${num(q)}"></i>`).join("")}</div><b>${num(c)}</b></div>`).join("")}</div><small class="sec">${b.simples - b.maior > 1e-6 ? `Dando um item por vez a cada parte, a maior ficaria com ${num(b.simples)}. ` : ""}${prova(b)}</small>`;
  },
  rota: (b) => `<p><b class="grande-n">${num(b.distancia)}${b.km ? " km" : ""}</b> para ${plural(b.pontos.length, "parada", "paradas")}</p>${b.pontos.length > 1 ? mapaRota(b) : ""}<small class="sec">${b.simples > b.distancia * 1.001 ? `Na ordem da lista seriam ${num(b.simples)}${b.km ? " km" : ""}. ` : ""}Distância em linha reta, sem ruas nem trânsito. ${b.otima ? "Nenhuma ordem é mais curta." : "Pode haver uma ordem um pouco mais curta."}</small>`,
  escrever(b, t) {
    const i = t.nomes.indexOf("texto"), c = t.nomes.indexOf("conferido"), ruins = c < 0 ? 0 : t.n - b.conferidos;
    return `${ruins ? `<p class="aviso-texto"><b>${ruins} de ${t.n} não trazem os dados da linha.</b> Confira antes de usar.</p>` : ""}${b.cortou ? `<p class="aviso-texto">Só as primeiras ${b.limite} linhas foram escritas.</p>` : ""}${t.linhas.slice(0, 6).map((l) => `<div class="carta"><div class="linha entre"><b>${esc(l.slice(0, 2).filter((v) => v !== null).join(" · "))}</b>${c < 0 ? "" : `<span class="selo ${l[c] === "sim" ? "bom" : "erro"}">${l[c] === "sim" ? "✓ confere" : "! não confere"}</span>`}</div><p>${esc(l[i] || "(não escreveu nada)")}</p></div>`).join("") || '<p class="sec">Nenhuma linha passou do corte.</p>'}<small class="sec">Nada é enviado a ninguém. A conferência procura os dados da linha no texto, e não julga o resto.</small>`;
  },
  comparar(b) {
    const m = Math.max(...b.itens.map((q) => q.erro));
    return `<div class="metodos">${b.itens.map((q) => `<div class="metodo tres"><span>${esc(q.modelo)}<small>${esc(q.placar)}</small></span><i class="medidor"><i style="width:${Math.max(2, (100 * q.erro) / m)}%"></i></i><span class="contra ${q.contra.quem}">${esc(q.contra.texto)}</span></div>`).join("")}</div><small class="sec">Barra menor: menos erro. Empate quer dizer que a diferença pode ser acaso. Nesse caso, prefira o mais simples de explicar.</small>`;
  },
};
const dia = (n) => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(n); return m ? `${m[3]}/${m[2]}` : n; };
export function corpoDe(n) {
  const r = S.saidas[n.id];
  if (!r) return '<p class="sec">Execute o fluxo para ver o resultado.</p>';
  return r.falta ? `<p class="problema">${esc(r.falta)}</p>` : TIPOS[r.corpo.tipo] ? TIPOS[r.corpo.tipo](r.corpo, r.tabela) : `<p>${esc(r.linha)}</p>`;
}
const verTudo = (n) => { const t = S.saidas[n.id].tabela; dialogo(P.nomeDe(n), `${tabelaHtml(t.nomes, t.tipos, t.linhas)}${t.n > t.linhas.length ? `<p class="sec">Primeiras ${t.linhas.length} de ${num(t.n, 0)} linhas. O CSV traz todas.</p>` : ""}`, null, "largo"); };

/* ``so``: mostra um bloco só. */
export function quadro(c, so) {
  const ns = P.nos.filter((n) => P.comSaida(n) && (!so || n.id === so)), prontos = ns.filter((n) => S.saidas[n.id]), alvo = P.capsulas().find((q) => P.familia(q) !== "agente" && atual(q.id));
  if (!prontos.length) { c.innerHTML = `<div class="d-vazio"><p>${S.executando ? "Calculando…" : ns.length || !P.nos.length ? "Execute para os dados percorrerem o fluxo. O resultado de cada bloco aparece aqui e no próprio bloco." : "Para agir sobre os dados, acrescente um bloco de “Usar modelos”, “Trabalhar a tabela” ou “Decidir”."}</p>${ns.length && !S.executando ? `<button class="botao principal" data-executar>${ic("tocar")}Executar</button>` : alvo ? `<button class="botao" data-explora="${alvo.id}">${ic("foco")}Explorar ${esc(P.nomeDe(alvo))}</button>` : ""}</div>`; $$("[data-explora]", c).forEach((b) => { b.onclick = () => A.explorar(b.dataset.explora); }); } else {
    c.innerHTML = `${S.velho && !S.executando ? `<div class="faixa-aviso"><span>Algo mudou desde a última execução.</span><button class="botao mini-b" data-executar>${ic("tocar")}Executar de novo</button></div>` : ""}<div class="quadro${so ? " um" : ""}">${prontos.map((n) => { const t = S.saidas[n.id].tabela; return `<section><div class="linha entre junta"><button class="quadro-nome" data-ver="${n.id}" style="--cor:var(--cat-saida)"><span class="chapa">${ic(P.bloco(n).icone)}</span><b>${esc(P.nomeDe(n))}</b></button>${t ? `<span class="linha junta"><button class="icone mini-i" data-tudo="${n.id}" aria-label="Ver a tabela inteira" data-dica="Ver a tabela inteira">${ic("tabela")}</button><button class="icone mini-i" data-csv="${n.id}" aria-label="Baixar CSV" data-dica="Baixar CSV">${ic("baixar")}</button></span>` : ""}</div>${corpoDe(n)}</section>`; }).join("")}</div>`;
  }
  $$("[data-executar]", c).forEach((b) => { b.onclick = () => executar(); });
  $$("[data-ver]", c).forEach((b) => { b.onclick = () => A.ir(b.dataset.ver); });
  $$("[data-tudo]", c).forEach((b) => { b.onclick = () => verTudo(P.no(b.dataset.tudo)); });
  $$("[data-csv]", c).forEach((b) => { b.onclick = () => baixar(`/projetos/${P.id}/saida/${b.dataset.csv}`); });
}
