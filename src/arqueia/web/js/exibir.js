/* O menu Exibir: tudo o que muda a tela sem mudar o projeto. Também cuida do aviso de que um treino terminou. */
import { api, ouvir, semMovimento } from "./base.js";
import { P } from "./projeto.js";
import { E, preferir } from "./preferencias.js";
import * as paineis from "./paineis.js";

const NOMES = { fios: { retos: "Retos", curvos: "Curvos" }, minimapa: { auto: "Automático", sempre: "Sempre", nunca: "Nunca" } };
const escolha = (k, nome, ic) => ({ nome, ic, valor: () => NOMES[k][E[k]], sub: Object.entries(NOMES[k]).map(([v, t]) => ({ nome: t, marca: () => E[k] === v, faz: () => preferir(k, v) })) });
const chave = (k, nome, dica) => ({ nome, dica, liga: () => E[k], faz: () => preferir(k, !E[k]) });
const CHAVES = [["grade", "Grade de fundo"], ["tempos", "Tempo em cada bloco", "O que cada bloco levou na última execução, e o treino de cada SLM"], ["parametros", "Parâmetros dos SLMs", "Quantos números cada SLM ajustou no treino"], ["tokens", "Contador de tokens do agente", "Quanto cada pedido ocupou do que o núcleo consegue ler"], ["avisar", "Avisar ao terminar um treino", "Se você estiver em outro programa, a Arqueia pisca na barra de tarefas"]];
/* ``x``: o que é de outras partes: organizar e tamanho. O tema já tem o sol e a lua no alto. */
export function abrirMenu(ancora, x) {
  const [grade, ...resto] = CHAVES.map(([k, nome, dica]) => chave(k, nome, dica));
  paineis.menu(ancora, [
    escolha("fios", "Fios", "caminhos"), escolha("minimapa", "Minimapa", "imagem"), grade, { nome: "Organizar o fluxo", ic: "arrumar", faz: x.organizar }, null,
    ...resto, null,
    { nome: "Painéis", ic: "janela", sub: paineis.itensGerais() }, { nome: "Foco no canvas", ic: "foco", tecla: "F11", faz: paineis.alternarFoco },
    { nome: "Tamanho da interface", ic: "ajustar", sub: x.tamanhos },
  ]);
}
/* As mesmas escolhas, para a busca. */
export const acoes = () => [
  { nome: E.fios === "retos" ? "Fios curvos" : "Fios retos", ic: "caminhos", faz: () => preferir("fios", E.fios === "retos" ? "curvos" : "retos") },
  ...CHAVES.map(([k, nome]) => ({ nome: `${E[k] ? "Desligar" : "Ligar"}: ${nome.toLowerCase()}`, ic: "janela", faz: () => preferir(k, !E[k]) })),
];

/* ---------------------------------------------------------------- treino terminado, com a pessoa em outro lugar */
const TITULO = document.title;
const chamar = (nome, estado) => {
  if (!E.avisar || !["concluído", "falhou"].includes(estado) || (document.hasFocus() && !document.hidden)) return;
  document.title = estado === "falhou" ? `! ${nome} parou` : `✓ ${nome} terminou`;
  if (!semMovimento()) api("/janela/chamar", { method: "POST" }).catch(() => {});
  addEventListener("focus", () => { document.title = TITULO; }, { once: true });
};
ouvir("treino", (cap, _, fim) => { if (fim) chamar(P.nomeDe(P.no(cap)), fim.estado); });
ouvir("terminou", chamar); /* de outra aba */
