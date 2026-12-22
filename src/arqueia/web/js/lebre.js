/* A nota sobre a LEBRE: o que é, de onde vem, quando ajuda e até onde vai. Usada em Detalhes, em Explorar e no Manual. */
import { cat } from "./projeto.js";

const fora = (url, t) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${t}</a>`;
const curta = "A LEBRE é um método de previsão feito para séries que mudam com o tempo. Ela prevê, vê o que aconteceu, aprende e segue. Só muda a própria estrutura quando as provas a favor se acumulam, e guarda o registro de cada decisão.";
export const LIMITES = [
  "Foi feita para prever <b>um período à frente</b>. Para ir além, a Arqueia repete a previsão dela, e isso não faz parte do método original.",
  "Não promete ser a mais precisa. O forte dela é custar pouco e mostrar por que mudou.",
  "Precisa de séries longas. Para adotar uma memória nova, costuma levar centenas de períodos ou mais.",
  "Relações entre colunas são tratadas como quase retas. O tamanho do ciclo é você quem diz.",
  "Adotar uma coluna quer dizer que ela <b>melhorou a previsão</b>. Não prova que ela é a causa.",
];
export const notaCurta = () => `<div class="nota-lebre"><b>Sobre a LEBRE</b><p>${curta}</p><p class="sec">Um período à frente, melhor em séries longas. <button class="elo" data-sobre-lebre>Saber mais</button></p></div>`;
export const notaInteira = () => `<p>${curta}</p>
  <h4>Quando vale a pena</h4><ul><li>A série é longa e o comportamento dela muda.</li><li>Outras colunas podem ajudar, e você quer saber quais, e desde quando.</li><li>É preciso explicar por que o modelo mudou.</li></ul>
  <h4>Até onde ela vai</h4><ul>${LIMITES.map((t) => `<li>${t}</li>`).join("")}</ul>
  <h4>Como a Arqueia a usa</h4><p>O cálculo é o do pacote publicado, sem adaptação. Cada período é previsto antes de o valor dele ser conhecido, e as outras colunas entram sempre com o valor do período anterior. O <b>Copo de provas</b> é outro método, mais simples, só inspirado nessa ideia.</p>
  <h4>De onde vem</h4><p>Criada por Silvano Lima e publicada como código aberto, com licença Apache 2.0. Aqui roda a versão ${cat.lebre}. Os testes, os resultados e a especificação estão no registro da pesquisa.</p>
  <p class="linha">${fora("https://github.com/Iquitim/lebre", "Código")}${fora("https://doi.org/10.5281/zenodo.23443154", "Pesquisa (DOI)")}${fora("https://pypi.org/project/lebre/", "Pacote Python")}</p>`;
