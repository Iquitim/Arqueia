/* A prova da equipe: os mesmos pedidos para ela e para um agente só. Diz com todas as letras quando ela não compensa. */
import { $, $$, api, esc, ic, num, plural, quando, tentar } from "../base.js";
import { P } from "../projeto.js";
import { garantir, mudou } from "../estado.js";

const vistas = {};
const rota = (cap) => `/projetos/${P.id}/agente/${cap}/prova`;
const casosDe = (n) => n.params.prova || [];
/* A lista de pedidos mora no bloco Equipe. Agentes ligados direto não têm onde guardá-la, e ela vale só enquanto o programa está aberto. */
const soltos = {};
const lista = (n) => (n.tipo === "cap_equipe" ? casosDe(n) : (soltos[`${P.id}/${n.id}`] ||= []));
function por(n, l) { if (n.tipo !== "cap_equipe") { soltos[`${P.id}/${n.id}`] = l; return; } P.guardar(`${n.id}.prova`); n.params.prova = l; mudou(true); }

function placar(u) {
  const e = u.equipe, s = u.so, t = e.casos.length, linha = (nome, q) => `<tr><th scope="row">${esc(nome)}</th><td><i class="medidor"><i style="width:${(100 * q.certos) / Math.max(1, t)}%"></i></i></td><td>${q.certos} de ${t}</td><td>${num(q.segundos, 1)} s</td><td>${q.tokens ? num(q.tokens, 0) : "nenhum"}</td></tr>`;
  const caso = (q, i) => { const o = s.casos[i], um = (nome, x) => `<div><b>${x.certo ? "✓" : "✗"} ${esc(nome)}</b><p>${esc(x.resposta)}</p></div>`; return `<details class="pv-caso"><summary><span class="selo ${q.certo ? "bom" : "erro"}">${q.certo ? "✓" : "✗"} equipe</span><span class="selo ${o.certo ? "bom" : "erro"}">${o.certo ? "✓" : "✗"} sozinho</span><b>${esc(q.pedido)}</b></summary><div class="pv-lado">${um("Equipe", q)}${um(u.contra, o)}</div></details>`; };
  return `<section class="pv-saiu"><div class="linha entre"><h3>${esc(u.veredito.titulo)}</h3><small class="sec">${quando(u.quando)}</small></div><p>${esc(u.veredito.texto)}</p><div class="rolavel"><table class="compacta"><thead><tr><th></th><th>Acertos</th><th></th><th>Tempo</th><th>Tokens</th></tr></thead><tbody>${linha("Equipe", e)}${linha(u.contra, s)}</tbody></table></div>${e.casos.map(caso).join("")}</section>`;
}
export function painel(c, n) {
  const k = `${P.id}/${n.id}`, v = (vistas[k] ||= { d: null, contra: "", segue: false }), vale = () => c.isConnected && c.dataset.prova === k;
  c.dataset.prova = k;
  const pintar = () => {
    if (!vale() || !v.d) return;
    const l = lista(n), anda = v.d.anda, contra = v.d.contra.some((q) => q.id === v.contra) ? v.contra : v.d.contra[0]?.id || "";
    c.innerHTML = `<div class="pv"><section><h3>A equipe compensa?</h3><p class="sec">Escreva pedidos com a resposta que você já conhece. Os dois respondem aos mesmos, e a tela compara acertos, tempo e tokens. Pedidos de permissão são recusados durante a prova.</p>
      <div class="pv-casos">${l.map((q, i) => `<div class="pv-linha"><input type="text" data-pv="pedido" data-n="${i}" value="${esc(q.pedido)}" placeholder="Quantos entregadores preciso amanhã?" aria-label="Pedido ${i + 1}" maxlength="2000"><input type="text" data-pv="esperado" data-n="${i}" value="${esc(q.esperado)}" placeholder="4" aria-label="O que deve aparecer na resposta ${i + 1}" maxlength="500"><button class="icone mini-i" data-tira="${i}" aria-label="Tirar pedido ${i + 1}">${ic("lixo")}</button></div>`).join("")}</div>
      <small class="sec">À direita, o que precisa aparecer na resposta. Separe com ponto e vírgula quando for mais de uma coisa.</small>
      <div class="linha"><button class="botao mini-b" data-mais ${l.length >= 30 ? "disabled" : ""}>${ic("mais")}Acrescentar pedido</button></div>
      <div class="linha"><label class="pv-contra"><span>Comparar com</span><select data-contra>${v.d.contra.map((q) => `<option value="${esc(q.id)}" ${q.id === contra ? "selected" : ""}>${esc(q.nome)}</option>`).join("")}</select></label>${anda ? `<button class="botao" data-para>${ic("parar")}Parar</button><span class="sec" role="status">${anda.feitos} de ${plural(anda.total, "resposta", "respostas")}</span>` : `<button class="botao principal" data-roda ${l.some((q) => q.pedido.trim() && q.esperado.trim()) ? "" : "disabled"}>${ic("tocar")}Rodar a prova</button>`}</div>${v.d.erro ? `<p class="problema">${esc(v.d.erro)}</p>` : ""}</section>${v.d.ultima ? placar(v.d.ultima) : ""}</div>`;
    $$("[data-pv]", c).forEach((i) => { i.onchange = () => { const x = lista(n).map((q) => ({ ...q })); x[i.dataset.n][i.dataset.pv] = i.value; por(n, x); $("[data-roda]", c)?.toggleAttribute("disabled", !x.some((q) => q.pedido.trim() && q.esperado.trim())); }; });
    $$("[data-tira]", c).forEach((b) => { b.onclick = () => { por(n, lista(n).filter((_, i) => i !== Number(b.dataset.tira))); pintar(); }; });
    $("[data-mais]", c).onclick = () => { por(n, [...lista(n), { pedido: "", esperado: "" }]); pintar(); $$("[data-pv=pedido]", c).at(-1).focus(); };
    $("[data-contra]", c).onchange = (e) => { v.contra = e.target.value; };
    const roda = $("[data-roda]", c), para = $("[data-para]", c);
    if (roda) roda.onclick = () => tentar(async () => { roda.disabled = true; await garantir(); await api(rota(n.id), { corpo: { casos: lista(n).filter((q) => q.pedido.trim() && q.esperado.trim()), contra: v.contra || contra } }); await seguir(); }).finally(() => { roda.disabled = false; });
    if (para) para.onclick = () => tentar(() => api(rota(n.id), { method: "DELETE" }));
  };
  const seguir = async () => { if (v.segue) return; v.segue = true; const pid = P.id; try { do { v.d = await api(rota(n.id)); pintar(); if (v.d.anda) await new Promise((r) => setTimeout(r, 400)); } while (v.d.anda && pid === P.id); } finally { v.segue = false; } };
  if (v.d) pintar(); else c.innerHTML = '<div class="d-vazio"><p>Abrindo…</p></div>';
  tentar(async () => { await garantir(); await seguir(); });
}
