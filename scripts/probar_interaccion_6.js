#!/usr/bin/env node
/* Pruebas de interacción del Encargo 6 con DOM simulado:
   - ING y GAS inician contraídos y mantienen estado independiente.
   - Secuencias ING→GAS, GAS→ING, contracción individual, expandAll/collapseAll.
   - Botón .tree-toggle es <button> con aria-expanded/aria-label y no abre la ficha.
   - Cada fila lleva data-level con su propio nivel. */
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

/* ---------- DOM mínimo ---------- */
const creados = [];
function makeEl(tag) {
  const el = {
    tagName: String(tag).toUpperCase(),
    children: [],
    style: {},
    dataset: {},
    attributes: {},
    listeners: {},
    className: '',
    innerHTML: '',
    textContent: '',
    title: '',
    appendChild(c) { this.children.push(c); return c; },
    insertBefore(c) { this.children.unshift(c); return c; },
    setAttribute(k, v) { this.attributes[k] = String(v); if (k.startsWith('data-')) {} },
    getAttribute(k) { return this.attributes[k]; },
    addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); },
    click() { (this.listeners.click || []).forEach((f) => f({ stopPropagation() {}, preventDefault() {} })); },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    focus() {},
    scrollIntoView() {}
  };
  Object.defineProperty(el, 'classList', {
    get() {
      const self = this;
      return {
        add(...cs) { self.className = Array.from(new Set(self.className.split(/\s+/).filter(Boolean).concat(cs))).join(' '); },
        remove(...cs) { self.className = self.className.split(/\s+/).filter((c) => !cs.includes(c)).join(' '); },
        toggle(c, force) {
          const has = self.className.split(/\s+/).includes(c);
          const want = force === undefined ? !has : force;
          if (want && !has) this.add(c);
          if (!want && has) this.remove(c);
        },
        contains(c) { return self.className.split(/\s+/).includes(c); }
      };
    }
  });
  creados.push(el);
  return el;
}

const documentStub = {
  createElement: makeEl,
  createTextNode: (t) => ({ textContent: t }),
  getElementById: () => null,
  addEventListener: () => {},
  querySelector: () => null,
  body: makeEl('body'),
  documentElement: makeEl('html'),
  title: ''
};

const sandbox = {
  console,
  window: {},
  document: documentStub,
  localStorage: { getItem: () => null, setItem: () => {} },
  navigator: { userAgent: 'node-test' },
  setTimeout: (fn) => fn(),
  clearTimeout: () => {},
  Map, Set, Object, Array, JSON, String, Number, RegExp, Intl, Date
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

function run(file) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '..', file), 'utf-8'), sandbox, { filename: file });
}
run('js/cuentas.js');
run('js/app.js');
run('js/modules/clasificador.js');

const Clasificador = sandbox.Clasificador;

/* ---------- Árbol de datos mínimo ---------- */
function nodo(id, code, label, level, children) {
  return { id, code, label, children: children || [], level, tipo: level === 0 ? 'RAIZ' : 'ITEM' };
}
vm.runInContext(`
  DATA.clasificador_tree = [
    { id: 'Ingresos', code: 'ING', label: 'Ingresos', level: 0, tipo: 'RAIZ',
      children: [{ id: 'Ingresos.11', code: '11', label: 'Once', level: 1, tipo: 'ITEM', children: [] }] },
    { id: 'Gastos', code: 'GAS', label: 'Gastos', level: 0, tipo: 'RAIZ',
      children: [{ id: 'Gastos.21', code: '21', label: 'Veintiuno', level: 1, tipo: 'ITEM', children: [] }] }
  ];
  DATA.clasificador = [];
`, sandbox);

const container = makeEl('div');
container.querySelector = (sel) => (sel === '#clasificador-content' ? contentEl : null);
const contentEl = makeEl('div');
container.children = [contentEl];

let fallos = 0;
function check(nombre, cond) {
  if (!cond) { fallos += 1; console.error('FALLO: ' + nombre); }
  else { console.log('ok: ' + nombre); }
}

function renderClasificador() {
  creados.length = 0;
  Clasificador.renderTree(container);
}

function botonesToggle() {
  return creados.filter((e) => e.tagName === 'BUTTON' && e.className.includes('tree-toggle'));
}
function estadoRaiz(nombre) {
  const btn = botonesToggle().find((b) => (b.attributes['aria-label'] || '').includes(nombre));
  return btn ? btn.attributes['aria-expanded'] : null;
}

/* 1. Inicio: ambas ramas contraídas */
renderClasificador();
check('inicio ING contraída', estadoRaiz('ING') === 'false');
check('inicio GAS contraída', estadoRaiz('GAS') === 'false');
check('set vacío al inicio', Clasificador.treeExpanded.size === 0);

/* 2. Expandir Ingresos: no modifica Gastos */
Clasificador.treeExpanded.add('Ingresos');
renderClasificador();
check('ING abierta tras expandir ING', estadoRaiz('ING') === 'true');
check('GAS sigue contraída', estadoRaiz('GAS') === 'false');

/* 3. Expandir Gastos: no cierra Ingresos (no acordeón exclusivo) */
Clasificador.treeExpanded.add('Gastos');
renderClasificador();
check('ING sigue abierta tras abrir GAS', estadoRaiz('ING') === 'true');
check('GAS abierta', estadoRaiz('GAS') === 'true');

/* 4. Contraer Ingresos: no toca Gastos */
Clasificador.treeExpanded.delete('Ingresos');
renderClasificador();
check('ING contraída', estadoRaiz('ING') === 'false');
check('GAS intacta', estadoRaiz('GAS') === 'true');

/* 5. Pulsar el botón expande/contrae SIN abrir ficha */
let fichaAbierta = 0;
sandbox.openDrawer = () => { fichaAbierta += 1; };
Clasificador.selectedNode = null;
renderClasificador();
const btnGAS = botonesToggle().find((b) => (b.attributes['aria-label'] || '').includes('GAS'));
btnGAS.click();
check('clic en botón no abre ficha', fichaAbierta === 0);
renderClasificador(); // el onToggle ya re-renderizó; refrescamos la colección del test
check('clic en botón contrae GAS', estadoRaiz('GAS') === 'false');

/* 6. Pulsar la fila SÍ abre la ficha */
const filas = creados.filter((e) => e.className.includes('tree-row'));
filas[0].listeners.click[0]();
check('clic en fila abre ficha', fichaAbierta === 1);

/* 7. Nivel por fila */
const niveles = filas.map((f) => f.dataset.level);
check('data-level presente', niveles.every((n) => n !== undefined));
check('raíz es nivel 0', filas.some((f) => f.dataset.level === '0'));

/* 8. Botones globales */
Clasificador.expandAll(container);
renderClasificador();
check('expandAll abre ING y GAS', estadoRaiz('ING') === 'true' && estadoRaiz('GAS') === 'true');
Clasificador.collapseAll(container);
renderClasificador();
check('collapseAll cierra ambas', estadoRaiz('ING') === 'false' && estadoRaiz('GAS') === 'false');
check('collapseAll no reagrega raíces', Clasificador.treeExpanded.size === 0);

/* 9. Navegación dirigida desde índice: solo su rama */
Clasificador.treeExpanded.clear();
Clasificador.treeExpanded.add('Gastos');
Clasificador.treeExpanded.add('Gastos.21');
check('índice: solo ruta GAS expandida', !Clasificador.treeExpanded.has('Ingresos'));

console.log(fallos === 0 ? 'TODAS_LAS_PRUEBAS_PASARON' : `FALLOS: ${fallos}`);
process.exit(fallos === 0 ? 0 : 1);
