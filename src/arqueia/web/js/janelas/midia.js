/* Imagens, sons e vídeos: todos os exemplos, em páginas. Dá para mudar o tipo, excluir e pintar. */
import { $, $$, api, esc, ic, num, plural, tentar } from "../base.js";
import { exemploMidia } from "../dados.js";
import { historia } from "./historia.js";

const PAG = 48, NOVO = "\u0000novo";
export async function montar(j) {
  const el = j.corpo, m = { ini: j.antes?.ini || 0, rotulo: j.antes?.rotulo || "", tipos: new Map(), apaga: new Set(), pinta: new Map(), r: null, aberto: null, cor: null }, h = historia(() => { pintar(); j.mudou(); });
  el.classList.add("md");
  el.innerHTML = '<div class="gr-barra md-filtros"></div><div class="md-area"><div class="md-grade"></div><aside class="md-lado oculto" aria-label="Pintar"></aside></div>';
  const grade = $(".md-grade", el), lado = $(".md-lado", el);
  const ler = async () => { m.r = await api(`${j.raiz()}/midia?${new URLSearchParams({ ini: m.ini, n: PAG, rotulo: m.rotulo })}`); m.cor ??= m.r.cores.length - 1; };
  const nomes = () => [...new Set([...m.r.rotulos.map((q) => q[0]), ...m.tipos.values()])];
  const idsDe = (q) => m.pinta.get(q.i) || q.ids;
  const vista = (q) => (m.pinta.has(q.i) ? { ...q, quadros: [idsDe(q).map((k) => m.r.cores[k])] } : q);
  function pintar() {
    const r = m.r, fim = Math.min(r.total, m.ini + PAG), desce = grade.scrollTop;
    $(".md-filtros", el).innerHTML = `<label class="linha junta">Tipo <select class="curta" data-filtro><option value="">Todos (${num(r.todas, 0)})</option>${r.rotulos.map(([n, q]) => `<option value="${esc(n)}" ${n === m.rotulo ? "selected" : ""}>${esc(n)} (${num(q, 0)})</option>`).join("")}</select></label><span class="vao"></span><button class="icone" data-vai="-1" aria-label="Página anterior" ${m.ini ? "" : "disabled"}>${ic("anterior")}</button><small>${r.total ? `${num(m.ini + 1, 0)} a ${num(fim, 0)} de ${num(r.total, 0)}` : "nenhum"}</small><button class="icone" data-vai="1" aria-label="Próxima página" ${fim < r.total ? "" : "disabled"}>${ic("seta")}</button>`;
    grade.innerHTML = r.itens.map((q) => { const t = m.tipos.get(q.i) ?? q.rotulo, morta = m.apaga.has(q.i); return `<figure class="${morta ? "morta" : ""}${m.aberto === q.i ? " eu" : ""}${m.tipos.has(q.i) || m.pinta.has(q.i) ? " mudou" : ""}" data-i="${q.i}">${r.midia === "imagem" ? `<button class="md-abre" data-abre="${q.i}" aria-label="Pintar o exemplo ${q.i + 1}" data-dica="Clique para pintar">${exemploMidia(vista(q))}</button>` : exemploMidia(q)}<figcaption><small>${num(q.i + 1, 0)}</small><select data-tipo="${q.i}" aria-label="Tipo do exemplo ${q.i + 1}" ${morta ? "disabled" : ""}>${nomes().map((n) => `<option ${n === t ? "selected" : ""}>${esc(n)}</option>`).join("")}<option value="${NOVO}">Novo tipo…</option></select><button class="icone mini-i" data-apaga="${q.i}" aria-label="${morta ? "Trazer de volta" : "Excluir"}" data-dica="${morta ? "Trazer de volta" : "Excluir"}">${ic(morta ? "desfazer" : "lixo")}</button></figcaption></figure>`; }).join("") || '<p class="sec">Nenhum exemplo deste tipo.</p>';
    grade.scrollTop = desce;
    $("[data-filtro]", el).onchange = (e) => { m.rotulo = e.target.value; m.ini = 0; m.aberto = null; tentar(async () => { await ler(); grade.scrollTop = 0; pintar(); }); };
    $$("[data-vai]", el).forEach((b) => { b.onclick = () => { m.ini += PAG * Number(b.dataset.vai); m.aberto = null; tentar(async () => { await ler(); grade.scrollTop = 0; pintar(); }); }; });
    $$("[data-apaga]", el).forEach((b) => { b.onclick = () => { const i = Number(b.dataset.apaga), tira = m.apaga.has(i), a = () => m.apaga.add(i), d = () => m.apaga.delete(i); if (tira) h.fazer(d, a); else h.fazer(a, d); }; });
    $$("[data-tipo]", el).forEach((s) => { s.onchange = () => (s.value === NOVO ? novoTipo(s) : tipar(Number(s.dataset.tipo), s.value)); });
    $$("[data-abre]", el).forEach((b) => { b.onclick = () => { const i = Number(b.dataset.abre); m.aberto = m.aberto === i ? null : i; pintar(); }; });
    pintor();
  }
  function tipar(i, v) { const tinha = m.tipos.has(i), a = m.tipos.get(i), eu = m.r.itens.find((q) => q.i === i)?.rotulo; h.fazer(() => { if (v === eu) m.tipos.delete(i); else m.tipos.set(i, v); }, () => { if (tinha) m.tipos.set(i, a); else m.tipos.delete(i); }); }
  function novoTipo(s) {
    const i = Number(s.dataset.tipo), c = document.createElement("input"); let foi = false;
    c.type = "text"; c.maxLength = 30; c.placeholder = "Nome do tipo"; c.setAttribute("aria-label", "Nome do novo tipo"); s.replaceWith(c); c.focus();
    const acaba = (vale) => { if (foi) return; foi = true; const v = c.value.replace(/\s+/g, " ").trim(); if (vale && v) tipar(i, v); else pintar(); };
    c.onkeydown = (e) => { if (e.key === "Enter") acaba(true); else if (e.key === "Escape") { e.preventDefault(); acaba(false); } }; c.onblur = () => acaba(true);
  }
  /* O desenho ampliado, com as cores que o modelo conhece. Arrastar pinta. */
  function pintor() {
    const q = m.r.itens.find((x) => x.i === m.aberto);
    lado.classList.toggle("oculto", !q);
    if (!q) { lado.innerHTML = ""; return; }
    const ids = idsDe(q);
    lado.innerHTML = `<div class="linha entre"><b>Exemplo ${num(q.i + 1, 0)}</b><button class="icone mini-i" data-larga aria-label="Fechar o desenho">${ic("fechar")}</button></div><div class="md-tela" style="grid-template-columns:repeat(${m.r.lado},1fr)">${ids.map((k, p) => `<i data-q="${p}" style="background:${m.r.cores[k]}"></i>`).join("")}</div><div class="md-cores" role="group" aria-label="Cores">${m.r.cores.map((c, k) => `<button data-cor="${k}" aria-pressed="${k === m.cor}" aria-label="Cor ${k + 1}" style="background:${c}"></button>`).join("")}</div><small class="sec">Escolha uma cor e clique ou arraste. São as ${m.r.cores.length} cores que o modelo conhece.</small>`;
    $("[data-larga]", lado).onclick = () => { m.aberto = null; pintar(); };
    $$("[data-cor]", lado).forEach((b) => { b.onclick = () => { m.cor = Number(b.dataset.cor); $$("[data-cor]", lado).forEach((x) => x.setAttribute("aria-pressed", x === b)); }; });
    const tela = $(".md-tela", lado);
    tela.onpointerdown = (e) => {
      e.preventDefault();
      const novo = [...ids], antes = m.pinta.get(q.i), poe = (ev) => { const c = document.elementFromPoint(ev.clientX, ev.clientY)?.closest?.("[data-q]"); if (c && tela.contains(c)) { novo[c.dataset.q] = m.cor; c.style.background = m.r.cores[m.cor]; } };
      const fim = () => { removeEventListener("pointermove", poe); removeEventListener("pointerup", fim); removeEventListener("pointercancel", fim); if (novo.some((k, p) => k !== ids[p])) h.fazer(() => { if (novo.some((k, p) => k !== q.ids[p])) m.pinta.set(q.i, novo); else m.pinta.delete(q.i); }, () => { if (antes) m.pinta.set(q.i, antes); else m.pinta.delete(q.i); }); };
      poe(e); addEventListener("pointermove", poe); addEventListener("pointerup", fim); addEventListener("pointercancel", fim);
    };
  }
  try { await ler(); } catch (e) { if (!m.rotulo) throw e; m.rotulo = ""; m.ini = 0; await ler(); }
  if (m.ini >= m.r.total && m.ini) { m.ini = 0; await ler(); }
  const lem = () => ({ ini: m.ini, rotulo: m.rotulo, topo: grade.scrollTop }); let guardada = null;
  return {
    ...h,
    sujo: () => m.tipos.size + m.apaga.size + m.pinta.size > 0,
    resumo: () => `${plural(m.r.todas - m.apaga.size, "exemplo", "exemplos")}, ${plural(m.r.rotulos.length, "tipo", "tipos")}`,
    corpo: () => ({ rotulos: Object.fromEntries(m.tipos), apagar: [...m.apaga], pintar: Object.fromEntries(m.pinta) }),
    lembranca: () => guardada || lem(),
    limpar: () => { guardada = lem(); m.tipos.clear(); m.apaga.clear(); m.pinta.clear(); h.limpar(); },
    pronto: () => { pintar(); if (j.antes) grade.scrollTop = j.antes.topo; },
  };
}
