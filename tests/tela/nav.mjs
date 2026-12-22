/* Chrome sem janela, controlado pelo protocolo de depuração. Só para testes de tela. */
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const RAIZ = resolve(import.meta.dirname, "../.."), CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
export const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const linha = (p, re) => new Promise((ok, nao) => { let t = ""; const f = (d) => { t += d; const m = re.exec(t); if (m) ok(m); }; p.stdout?.on("data", f); p.stderr.on("data", f); p.on("exit", () => nao(new Error(t))); });

export async function abrir({ tema = "light", w = 1440, h = 900, url, servidor = "servir.py", fotos = process.env.FOTOS || join(tmpdir(), "arqueia-fotos") } = {}) {
  mkdirSync(fotos, { recursive: true });
  const pasta = mkdtempSync(join(tmpdir(), "arqueia-tela-")); let srv = null;
  if (!url) { srv = spawn(join(RAIZ, ".venv/Scripts/python.exe"), [join(RAIZ, "tests/tela", servidor), join(pasta, "dados")], { cwd: RAIZ }); [url] = await linha(srv, /http:\S+/); srv.stderr.on("data", (d) => { registro.push(String(d)); }); }
  const registro = [], chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${join(pasta, "perfil")}`, "--no-first-run", "--hide-scrollbars", "about:blank"]);
  const [, porta] = await linha(chrome, /127\.0\.0\.1:(\d+)\//);
  let alvo; while (!(alvo = (await (await fetch(`http://127.0.0.1:${porta}/json`)).json()).find((t) => t.type === "page"))) await espera(50);
  const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; });
  let n = 0; const pend = {}, erros = [];
  ws.onmessage = (m) => { const d = JSON.parse(m.data), p = d.params; if (d.id) pend[d.id](d); if (d.method === "Runtime.exceptionThrown") erros.push(p.exceptionDetails.exception?.description || p.exceptionDetails.text); if (d.method === "Log.entryAdded" && p.entry.level === "error") erros.push(`${p.entry.text} ${p.entry.url || ""}`); if (d.method === "Runtime.consoleAPICalled" && p.type === "error") erros.push(p.args.map((a) => a.description || a.value).join(" ")); };
  const cdp = (method, params = {}) => new Promise((r) => { const id = ++n; pend[id] = r; ws.send(JSON.stringify({ id, method, params })); });
  const js = async (expression) => { const r = await cdp("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }); if (r.result.exceptionDetails) erros.push(`[teste] ${expression.slice(0, 160)}: ${r.result.exceptionDetails.exception?.description}`); return r.result.result?.value; };
  let falhas = 0;
  const t = {
    cdp, js, erros, registro, espera, url,
    ate: async (e, ms = 20000) => { for (let i = 0; i < ms / 60; i++) { if (await js(e)) return true; await espera(60); } return false; },
    ok: (nome, c, extra = "") => { if (!c) falhas++; console.log(`${c ? "ok   " : "FALHA"} ${nome} ${extra}`); },
    foto: async (nome) => { const r = await cdp("Page.captureScreenshot", { format: "png" }); writeFileSync(join(fotos, `${nome}.png`), Buffer.from(r.result.data, "base64")); },
    clica: (s) => js(`(()=>{const b=document.querySelector(${JSON.stringify(s)}); if(!b) throw new Error("não achei"); b.click();})()`),
    texto: (s) => js(`document.querySelector(${JSON.stringify(s)})?.textContent||""`),
    poe: (s, v) => js(`(()=>{const i=document.querySelector(${JSON.stringify(s)});i.value=${JSON.stringify(v)};i.dispatchEvent(new Event("input",{bubbles:true}));i.dispatchEvent(new Event("change",{bubbles:true}));})()`),
    mouse: (type, x, y) => cdp("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: type === "mouseReleased" ? 0 : 1, clickCount: 1 }),
    centro: (s) => js(`(()=>{const r=document.querySelector(${JSON.stringify(s)}).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`),
    arrasta: async (a, b) => { await t.mouse("mousePressed", ...a); for (let i = 1; i <= 8; i++) await t.mouse("mouseMoved", a[0] + ((b[0] - a[0]) * i) / 8, a[1] + ((b[1] - a[1]) * i) / 8); await t.mouse("mouseReleased", ...b); await espera(80); },
    tecla: async (key, mod = 0) => { const c = { key, modifiers: mod, windowsVirtualKeyCode: { Delete: 46, Escape: 27, Enter: 13, F1: 112, F11: 122, ArrowRight: 39, ArrowLeft: 37 }[key] || key.toUpperCase().charCodeAt(0) }; await cdp("Input.dispatchKeyEvent", { type: "keyDown", ...c }); await cdp("Input.dispatchKeyEvent", { type: "keyUp", ...c }); },
    tela: (a, b) => cdp("Emulation.setDeviceMetricsOverride", { width: a, height: b, deviceScaleFactor: 1, mobile: false }),
    exemplo: async (id) => { const r = await js(`(async()=>{const {abrirProjeto,P0}=await import("/js/estado.js");const {api}=await import("/js/base.js");const p=await api("/projetos",{corpo:{exemplo:"${id}"}});await abrirProjeto(p.id);return p.id})()`); await espera(250); return r; },
    cap: (familia) => js(`(async()=>{const {P}=await import("/js/projeto.js");return P.capsulas().find(c=>P.familia(c)==="${familia}")?.id})()`),
    explorar: async (cap, peca) => { await js(`(async()=>{const {A}=await import("/js/canvas.js");A.explorar("${cap}",${JSON.stringify(peca || null)}||undefined)})()`); await t.ate(`document.querySelector(".ex-miolo")?.children.length`); await espera(500); },
    fim: () => { console.log(`falhas: ${falhas}; erros: ${erros.length}`); [...new Set(erros)].slice(0, 15).forEach((e) => console.log("  ", e.slice(0, 500))); if (registro.length) console.log(registro.join("").slice(-1500)); ws.close(); chrome.kill(); srv?.kill(); process.exit(falhas || erros.length ? 1 : 0); },
  };
  for (const d of ["Runtime", "Log", "Page"]) await cdp(`${d}.enable`);
  await t.tela(w, h); await cdp("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: tema }] });
  await cdp("Page.navigate", { url });
  t.pronto = await t.ate(`document.body?.dataset.pronto==="1"`, 25000);
  return t;
}
