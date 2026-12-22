/* Salvar e abrir sem janela, os campos de condições e regras, e os exemplos novos na tela. Uso: blocos.mjs [claro|escuro] */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] === "escuro" ? "dark" : "light", w: 1600, h: 900 });
const P = (e) => t.js(`(async()=>{const {P}=await import("/js/projeto.js");const {S}=await import("/js/estado.js");const {A}=await import("/js/canvas.js");return (${e})})()`);
const no = (tipo) => P(`P.nos.find(n=>n.tipo==="${tipo}").id`), ir = async (id) => { await P(`A.ir("${id}")`); await t.espera(250); };
const roda = async () => { await t.clica("[data-acao=executar]"); await t.espera(150); await t.ate(`!document.querySelector("[data-acao=executar]").disabled`); await t.espera(300); };
await t.js(`document.querySelector("#dialogo").close()`);
for (const ex of ["clientes", "combinar"]) {
  await t.exemplo(ex); await roda();
  t.ok(`${ex}: tudo terminou`, await P(`Object.values(S.saidas).length>0&&Object.values(S.saidas).every(e=>!e.falta)`), await P(`JSON.stringify(Object.values(S.saidas).filter(e=>e.falta))`));
  await t.foto(`b-${ex}`);
  for (const id of await P(`P.nos.filter(n=>P.comSaida(n)).map(n=>n.id)`)) { await t.js(`(async()=>{const d=await import("/js/doca.js");d.mostrar("resultado","${id}")})()`); await ir(id); await t.foto(`b-${ex}-${await P(`P.no("${id}").tipo`)}`); }
}
/* filtro: condição nova, resultado novo, desfazer */
const f = await no("filtrar"); await ir(f);
const linhas = () => P(`S.saidas["${f}"]?.tabela?.n`), antes = await linhas();
await t.clica("[data-soma]"); await t.espera(200);
t.ok("condição nova nasce com uma coluna", await P(`!!P.no("${f}").params.condicoes[1].coluna`));
t.ok("com duas condições, pergunta se valem juntas", await t.js(`!!document.querySelector('[data-opcao="juntar"]')`));
await t.poe('[data-linha="1"] [data-parte="coluna"]', "fornecedor"); await t.espera(400);
t.ok("coluna de texto não oferece maior ou menor", await t.js(`![...document.querySelectorAll('[data-linha="1"] [data-parte="op"] option')].some(o=>o.value===">=")`));
const quem = await P(`S.saidas["${f}"].tabela.linhas[0][S.saidas["${f}"].tabela.nomes.indexOf("fornecedor")]`);
await t.poe('[data-linha="1"] [data-parte="valor"]', quem); await t.espera(400); await roda();
t.ok("a condição filtra de verdade", (await linhas()) < antes && (await linhas()) > 0, `${antes} → ${await linhas()}`);
await ir(f); await t.clica('[data-tira="1"]'); await t.espera(300); t.ok("remover condição", (await P(`P.no("${f}").params.condicoes.length`)) === 1);
await t.tecla("z", 2); await t.espera(300); t.ok("Ctrl+Z traz de volta", (await P(`P.no("${f}").params.condicoes.length`)) === 2);
/* escolher: os campos mudam com o objetivo */
const e = await no("escolher"); await ir(e);
t.ok("gastar menos pede a meta", await t.js(`!!document.querySelector("#c-minimo")&&!document.querySelector("#c-limite")`));
await t.clica('[data-opcao="objetivo"][data-valor="max"]'); await t.espera(300); t.ok("render mais pede o limite", await t.js(`!document.querySelector("#c-minimo")&&!!document.querySelector("#c-limite")`));
/* regras do zero, ligadas sozinhas à tabela escolhida */
const tab = await no("tabela"); await ir(tab); await P(`A.acrescentar("regras")`); await t.espera(400);
const r = await no("regras"); t.ok("regra nova já nasce ligada", await P(`P.ligados("${r}").length===1`));
await t.clica("[data-soma]"); await t.espera(200); await t.poe('[data-parte="valor"]', "5"); await t.poe('[data-parte="resposta"]', "comprar"); await t.espera(300); await roda();
t.ok("regra decide", await P(`S.saidas["${r}"].corpo.contagem[0][0]==="comprar"`), await P(`S.saidas["${r}"].linha`));
await ir(r); await t.clica("[data-soma]"); await t.espera(200); await t.clica('[data-sobe="1"]'); await t.espera(200); t.ok("subir troca a ordem", await P(`P.no("${r}").params.regras[1].resposta==="comprar"`));
await t.foto("b-regras");
/* arquivo, sem a janela do programa */
await t.js(`window.__baixou=null; const c=HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click=function(){window.__baixou=this.href}`);
await t.tecla("s", 2); await t.ate(`window.__baixou`, 4000); t.ok("Ctrl+S salva o pacote", (await t.js(`window.__baixou||""`)).endsWith("/pacote"));
await t.clica("[data-acao=menu_arquivo]"); t.ok("menu com Salvar como e Abrir", /Salvar como.*Abrir arquivo/.test(await t.texto(".menu"))); await t.foto("b-menu"); await t.tecla("Escape");
const nome = await P("P.nome"), id = await P("P.id");
await t.js(`(async()=>{const b=await (await fetch(window.__baixou)).blob();const a=await import("/js/arquivo.js");const {abrirProjeto}=await import("/js/estado.js");await abrirProjeto(await a.enviarProjeto(new File([b],"x.arqueia")))})()`); await t.espera(500);
t.ok("o pacote abre como outro projeto igual", (await P("P.nome")) === nome && (await P("P.id")) !== id);
t.ok("estado do arquivo no topo", /guardado na Arqueia/.test(await t.texto("#salvo")), await t.texto("#salvo"));
await t.fim();
