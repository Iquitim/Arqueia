/* Vem antes de tudo, e bloqueia de propósito: a página já nasce na cor certa, sem clarão. */
(() => {
  let t = null;
  try { t = JSON.parse(localStorage.getItem("arqueia.tema")); } catch { /* sem lembrança, vale o do Windows */ }
  document.documentElement.dataset.tema = t === "claro" || t === "escuro" ? t : matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
})();
