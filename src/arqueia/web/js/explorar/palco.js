/* Área de desenho com zoom e arraste, usada pela árvore e pela rede. */
import { $, ic } from "../base.js";

export class Palco {
  constructor(el, rotulo) {
    el.innerHTML = `<div class="zp"><svg role="group" aria-label="${rotulo}"><g></g></svg><div class="zp-botoes"><button class="icone mini-i" data-z="menos" aria-label="Afastar">${ic("menos")}</button><button class="icone mini-i" data-z="mais" aria-label="Aproximar">${ic("mais")}</button><button class="icone mini-i" data-z="tudo" aria-label="Ver tudo" data-dica="Ver tudo">${ic("ajustar")}</button></div></div>`;
    this.el = $(".zp", el); this.svg = $("svg", this.el); this.g = $("g", this.svg); this.v = { x: 0, y: 0, z: 1 }; this.tam = [1, 1];
    this.svg.onwheel = (e) => { e.preventDefault(); this.zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12, e.offsetX, e.offsetY); };
    this.svg.onpointerdown = (e) => {
      if (e.button) return;
      const { x, y } = this.v, x0 = e.clientX, y0 = e.clientY; this.andou = false;
      const anda = (ev) => { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) > 4) this.andou = true; if (this.andou) { this.v.x = x + ev.clientX - x0; this.v.y = y + ev.clientY - y0; this.aplicar(); } }, solta = () => { removeEventListener("pointermove", anda); removeEventListener("pointerup", solta); };
      addEventListener("pointermove", anda); addEventListener("pointerup", solta);
    };
    $("[data-z=mais]", this.el).onclick = () => this.zoom(1.25); $("[data-z=menos]", this.el).onclick = () => this.zoom(0.8); $("[data-z=tudo]", this.el).onclick = () => this.ajustar();
  }
  aplicar() { this.g.setAttribute("transform", `translate(${this.v.x} ${this.v.y}) scale(${this.v.z})`); }
  zoom(f, px = this.svg.clientWidth / 2, py = this.svg.clientHeight / 2) { const z = Math.max(0.08, Math.min(3, this.v.z * f)); this.v.x = px - (px - this.v.x) * (z / this.v.z); this.v.y = py - (py - this.v.y) * (z / this.v.z); this.v.z = z; this.aplicar(); }
  por(html, l, a) { this.g.innerHTML = html; this.tam = [l, a]; }
  ajustar(max = 1.1) { const [l, a] = this.tam, W = this.svg.clientWidth, H = this.svg.clientHeight, z = Math.max(0.08, Math.min(max, (W - 40) / l, (H - 40) / a)); this.v = { z, x: (W - l * z) / 2, y: Math.max(16, (H - a * z) / 2) }; this.aplicar(); }
}
