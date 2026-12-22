/* Desfazer e refazer dentro de uma janela. Cada passo sabe ir e voltar. */
export function historia(mudou) {
  let feitos = [], desfeitos = [];
  return {
    fazer(ir, voltar) { ir(); feitos.push([ir, voltar]); desfeitos = []; if (feitos.length > 300) feitos.shift(); mudou(); },
    desfazer() { const p = feitos.pop(); if (p) { p[1](); desfeitos.push(p); mudou(); } },
    refazer() { const p = desfeitos.pop(); if (p) { p[0](); feitos.push(p); mudou(); } },
    pode: () => ({ desfazer: feitos.length > 0, refazer: desfeitos.length > 0 }),
    limpar() { feitos = []; desfeitos = []; },
  };
}
