/* Trechos prontos para copiar. A chave não aparece na tela, mas vai junto na cópia. */
import { $, $$, esc, ic, recado } from "../base.js";

export const CHAVE = "SUA_CHAVE";
export const copiar = (t, diz = "Copiado.") => navigator.clipboard.writeText(t).then(() => recado(diz), () => recado("Não consegui copiar. Selecione o texto e use Ctrl+C."));

const json = (x) => JSON.stringify(x, null, 2);
/* Pedidos ao serviço local, com o nome e os campos do modelo da pessoa. */
export function doServico(base, o) {
  const url = `${base}/modelos/${o.nome}`;
  return {
    Python: `# pip install requests\nimport requests\n\nr = requests.post(\n    "${url}",\n    headers={"Authorization": "Bearer ${CHAVE}"},\n    json=${json(o.exemplo).replaceAll("\n", "\n    ").replace(/: null/g, ": None").replace(/: true/g, ": True").replace(/: false/g, ": False")},\n)\nprint(r.json())\n`,
    JavaScript: `const r = await fetch("${url}", {\n  method: "POST",\n  headers: { Authorization: "Bearer ${CHAVE}", "Content-Type": "application/json" },\n  body: JSON.stringify(${json(o.exemplo).replaceAll("\n", "\n  ")}),\n});\nconsole.log(await r.json());\n`,
    PowerShell: `$corpo = @'\n${json(o.exemplo)}\n'@\nInvoke-RestMethod "${url}" -Method Post -Headers @{ Authorization = "Bearer ${CHAVE}" } -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($corpo))\n`,
    ...(["slm", "llm", "agente", "equipe"].includes(o.tipo) ? { OpenAI: `# Serve em qualquer programa que aceite a API da OpenAI. pip install openai\nfrom openai import OpenAI\n\ncliente = OpenAI(base_url="${base}/v1", api_key="${CHAVE}")\nr = cliente.chat.completions.create(\n    model="${o.nome}",\n    messages=[{"role": "user", "content": ${JSON.stringify(Object.values(o.exemplo)[0])}}],\n)\nprint(r.choices[0].message.content)\n` } : {}),
  };
}
export function doAgente(base, o) {
  return {
    MCP: json({ mcpServers: { arqueia: { type: "http", url: `${base}/mcp`, headers: { Authorization: `Bearer ${CHAVE}` } } } }),
    ...(["agente", "equipe"].includes(o.tipo) ? { A2A: `Endereço do agente: ${base}/a2a/${o.nome}\nCartão do agente: ${base}/a2a/${o.nome}/.well-known/agent-card.json\nCabeçalho: Authorization: Bearer ${CHAVE}` } : {}),
  };
}

/* Um bloco de código por linguagem, com abas quando há mais de uma. */
export function trechosHtml(l, id) {
  const nomes = Object.keys(l);
  if (!nomes.length) return "";
  return `<div class="uf-codigo" data-trechos="${id}"><div class="linha entre"><div class="segmento" role="group" aria-label="Linguagem">${nomes.map((n, i) => `<button data-lingua="${esc(n)}" aria-pressed="${!i}">${esc(n)}</button>`).join("")}</div><button class="botao mini-b" data-copia-trecho>${ic("copiar")}Copiar</button></div>${nomes.map((n, i) => `<pre data-de="${esc(n)}" class="${i ? "oculto" : ""}" tabindex="0">${esc(l[n])}</pre>`).join("")}</div>`;
}
export function ligarTrechos(el, chave) {
  $$("[data-trechos]", el).forEach((b) => {
    $$("[data-lingua]", b).forEach((q) => { q.onclick = () => { $$("[data-lingua]", b).forEach((x) => x.setAttribute("aria-pressed", x === q)); $$("[data-de]", b).forEach((p) => p.classList.toggle("oculto", p.dataset.de !== q.dataset.lingua)); }; });
    $("[data-copia-trecho]", b).onclick = () => { const t = $("[data-de]:not(.oculto)", b).textContent, leva = t.includes(CHAVE) && chave; copiar(leva ? t.replaceAll(CHAVE, chave) : t, leva ? "Copiado com a sua chave. Não publique este trecho." : "Copiado."); };
  });
}
