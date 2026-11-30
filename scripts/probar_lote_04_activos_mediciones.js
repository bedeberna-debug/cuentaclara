#!/usr/bin/env node
/* Pruebas reales en Edge del lote 04, sin dependencias externas.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn, spawnSync } = require('child_process');
const { pathToFileURL } = require('url');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_10');
const PROFILE = path.join(CONTROLS, '.perfil_edge_10');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:7319';
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'
].find(file => fs.existsSync(file));
const normativa = JSON.parse(fs.readFileSync(path.join(APP, 'data', 'normativa.json'), 'utf8'));
const guided = JSON.parse(fs.readFileSync(path.join(APP, 'data', 'normativa_guiada.json'), 'utf8'));
const units = new Map(normativa.unidades.map(unit => [unit.id, unit]));
const results = [];
const consoleErrors = [];
const httpErrors = [];
const screenshots = [];
let browser;
let cdp;
let navCounter = 0;

const P = 'cgr-resolucion-1-2026';
const TOPICS = {
  'existencias': { units: 59, sections: 8, types: { acapite: 1, seccion: 8, numeral: 30, letra: 20 } },
  'propiedades-de-inversion': { units: 61, sections: 11, types: { acapite: 1, seccion: 11, numeral: 31, letra: 17, nota_al_pie: 1 } },
  'costo-de-estudios-proyectos-y-programas-de-inversion': { units: 36, sections: 6, types: { acapite: 1, seccion: 6, numeral: 24, letra: 5 } }
};
const ID = {
  exRoot: `${P}:acapite:existencias`,
  exInfo: `${P}:seccion:existencias:informacion-a-revelar`,
  exN29: `${P}:numeral:existencias:29`,
  exL29g: `${P}:letra:existencias:29:g`,
  exN11: `${P}:numeral:existencias:11`,
  piRoot: `${P}:acapite:propiedades-de-inversion`,
  piN21: `${P}:numeral:propiedades-de-inversion:21`,
  piNote3: `${P}:nota:3`,
  piN19: `${P}:numeral:propiedades-de-inversion:19`,
  ceRoot: `${P}:acapite:costo-de-estudios-proyectos-y-programas-de-inversion`,
  ceRecognition: `${P}:seccion:costo-de-estudios-proyectos-y-programas-de-inversion:reconocimiento-y-valorizacion`,
  ceN12: `${P}:numeral:costo-de-estudios-proyectos-y-programas-de-inversion:12`,
  ceL12b: `${P}:letra:costo-de-estudios-proyectos-y-programas-de-inversion:12:b`,
  ceN16: `${P}:numeral:costo-de-estudios-proyectos-y-programas-de-inversion:16`
};
const EXAMPLES = [
  ['existencias', 'ex-reconocimiento-gasto'],
  ['propiedades-de-inversion', 'pi-reconocimiento'],
  ['propiedades-de-inversion', 'pi-reclasificacion'],
  ['costo-de-estudios-proyectos-y-programas-de-inversion', 'ce-reconocimiento-valorizacion']
];

function check(id, condition, detail = {}) {
  results.push({ id, resultado: condition ? 'superado' : 'fallido', detalle: detail });
  console.log(`[${condition ? 'ok' : 'FALLO'}] ${id}`);
}
function delay(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }
function getJson(port, route) {
  return new Promise((resolve, reject) => {
    const request = http.get({ host: '127.0.0.1', port, path: route, timeout: 5000 }, response => {
      let body = '';
      response.setEncoding('utf8');
      response.on('data', chunk => { body += chunk; });
      response.on('end', () => { try { resolve(JSON.parse(body)); } catch (error) { reject(error); } });
    });
    request.on('error', reject);
    request.on('timeout', () => request.destroy(new Error('Tiempo de espera CDP agotado')));
  });
}
async function startBrowser() {
  if (!EDGE) throw new Error('Microsoft Edge no está instalado en las rutas conocidas.');
  fs.rmSync(PROFILE, { recursive: true, force: true });
  fs.mkdirSync(PROFILE, { recursive: true });
  fs.mkdirSync(SHOTS, { recursive: true });
  browser = spawn(EDGE, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
    '--disable-background-networking', '--remote-debugging-port=0',
    `--user-data-dir=${PROFILE}`, '--window-size=1440,1000', 'about:blank'
  ], { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
  const wsUrl = await new Promise((resolve, reject) => {
    let stderr = '';
    const timer = setTimeout(() => reject(new Error(`Edge no publicó CDP: ${stderr.slice(-1200)}`)), 20000);
    browser.stderr.on('data', chunk => {
      stderr += chunk.toString();
      const match = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (match) { clearTimeout(timer); resolve(match[1]); }
    });
    browser.once('error', error => { clearTimeout(timer); reject(error); });
    browser.once('exit', code => { clearTimeout(timer); reject(new Error(`Edge terminó antes de CDP (${code}): ${stderr.slice(-1200)}`)); });
  });
  const browserPort = Number(new URL(wsUrl).port);
  await delay(250);
  const targets = await getJson(browserPort, '/json/list');
  const page = targets.find(target => target.type === 'page');
  if (!page) throw new Error('No se encontró una página CDP.');
  cdp = await connect(page.webSocketDebuggerUrl);
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Network.enable');
  await cdp.send('Log.enable');
  cdp.on('Runtime.exceptionThrown', event => {
    const detail = event.exceptionDetails || {};
    consoleErrors.push(detail.exception?.description || detail.text || 'Excepción no identificada');
  });
  cdp.on('Log.entryAdded', event => { if (event.entry?.level === 'error') consoleErrors.push(event.entry.text); });
  cdp.on('Network.responseReceived', event => {
    if (event.response.status >= 400) httpErrors.push({ url: event.response.url, estado: event.response.status });
  });
}
function connect(url) {
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(url);
    let nextId = 1;
    const pending = new Map();
    const listeners = new Map();
    const api = {
      send(method, params = {}) {
        return new Promise((resolveSend, rejectSend) => {
          const id = nextId++;
          pending.set(id, { resolve: resolveSend, reject: rejectSend });
          socket.send(JSON.stringify({ id, method, params }));
        });
      },
      on(method, callback) {
        if (!listeners.has(method)) listeners.set(method, []);
        listeners.get(method).push(callback);
      },
      close() { socket.close(); }
    };
    socket.addEventListener('open', () => resolve(api));
    socket.addEventListener('error', reject);
    socket.addEventListener('message', event => {
      const message = JSON.parse(event.data);
      if (message.id) {
        const request = pending.get(message.id);
        if (!request) return;
        pending.delete(message.id);
        if (message.error) request.reject(new Error(JSON.stringify(message.error)));
        else request.resolve(message.result);
      } else (listeners.get(message.method) || []).forEach(callback => callback(message.params));
    });
  });
}
async function evaluate(expression) {
  const response = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (response.exceptionDetails) throw new Error(response.exceptionDetails.exception?.description || response.exceptionDetails.text);
  return response.result.value;
}
async function viewport(width, height = 1000) {
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: false, screenWidth: width, screenHeight: height
  });
}
function route(topic, unit) { return `#/normativa/materia/${encodeURIComponent(topic)}/oficial/${encodeURIComponent(unit)}`; }
async function navigate(url, readyExpression = 'true') {
  const separator = url.includes('?') ? '&' : '?';
  const forced = `${url}${separator}nav=${++navCounter}`;
  await cdp.send('Page.navigate', { url: forced });
  const deadline = Date.now() + 20000;
  let lastError;
  while (Date.now() < deadline) {
    try {
      if (await evaluate(`document.readyState === 'complete' && location.href.includes('nav=${navCounter}') && Boolean(${readyExpression})`)) {
        await delay(140);
        return;
      }
    } catch (error) { lastError = error; }
    await delay(80);
  }
  throw new Error(`La página no quedó lista: ${url}; ${lastError || readyExpression}`);
}
async function screenshot(name) {
  await delay(150);
  const capture = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  const file = path.join(SHOTS, name);
  fs.writeFileSync(file, Buffer.from(capture.data, 'base64'));
  const bytes = fs.statSync(file).size;
  screenshots.push({ archivo: `controles/visuales_10/${name}`, bytes });
  check(`captura_${name}`, bytes > 10000, { bytes });
}
const byId = id => `document.querySelector('[data-unit-id="${id}"]')`;
const visible = id => `(() => { const n=${byId(id)}; return Boolean(n && !n.closest('[hidden]')); })()`;
const openState = id => `Boolean(${byId(id)}?.classList.contains('ng-reader-open'))`;
async function clickUnitButton(id, action) {
  return evaluate(`(() => { const n=${byId(id)}; const b=n?.querySelector('[data-action="${action}"]'); if(!b) return false; b.click(); return true; })()`);
}
function rootOf(topic) { return `${P}:acapite:${topic}`; }

async function runPortada() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa`, `document.querySelectorAll('.ng-group').length>0`);
  const data = await evaluate(`(() => ({
    grupos: document.querySelectorAll('.ng-group').length,
    accesos: ${JSON.stringify(Object.keys(TOPICS))}.map(t => Boolean(document.querySelector('a.ng-topic-link[href*="/'+t+'"]'))),
    contadores: [...document.querySelectorAll('.ng-coverage dd')].map(n => n.textContent.trim())
  }))()`);
  check('portada_tres_materias_y_9_35', data.grupos === 5 && data.accesos.every(Boolean)
    && data.contadores.includes('9') && data.contadores.includes('35'), data);
  await screenshot('00_portada_9_35_1440.png');
}

async function runMateriasEditoriales() {
  for (const [topic, settings] of Object.entries(TOPICS)) {
    await navigate(`${BASE}/index.html#/normativa/materia/${topic}`, `document.querySelector('.ng-section-nav a')`);
    const data = await evaluate(`(() => ({
      estado: document.querySelector('.ng-topic-header .ng-status')?.textContent.trim(),
      enlaces: [...document.querySelectorAll('.ng-section-nav a')].map(a => a.dataset.sectionId),
      resumen: document.querySelector('.ng-topic-header .ng-lead, .ng-topic-header p')?.textContent || '',
      oficial: Boolean(document.querySelector('.ng-topic-header .ng-official-quick')),
      articulos: document.querySelectorAll('article.ng-section').length
    }))()`);
    const expected = guided.materias[topic].secciones.map(section => section.seccion_id);
    check(`editorial_${topic}_estado_indice_y_orden`, data.estado === 'Explicación detallada'
      && JSON.stringify(data.enlaces) === JSON.stringify(expected) && data.enlaces.length === settings.sections
      && data.resumen.length > 100 && data.oficial && data.articulos === 1, data);
    await screenshot(`editorial_${topic}_1440.png`);
  }
}

async function runEjemplos() {
  for (const [topic, section] of EXAMPLES) {
    await navigate(`${BASE}/index.html#/normativa/materia/${topic}/seccion/${section}`, `document.querySelector('article.ng-section .ng-example')`);
    const data = await evaluate(`(() => ({
      articulo: document.querySelector('article.ng-section')?.id,
      ejemplos: document.querySelectorAll('article.ng-section .ng-example').length,
      rotulos: [...document.querySelectorAll('article.ng-section .ng-hypothetical')].map(n => n.textContent.trim()),
      fuentes: document.querySelectorAll('article.ng-section .ng-example .ng-source-link').length,
      texto: document.querySelector('article.ng-section .ng-example')?.textContent || ''
    }))()`);
    check(`ejemplo_hipotetico_${topic}_${section}`, data.articulo === section && data.ejemplos === 1
      && data.rotulos.includes('Caso hipotético e ilustrativo') && data.fuentes > 0
      && data.texto.includes('Pregunta:') && data.texto.includes('ilustrativ'), data);
  }
  await screenshot('04_casos_hipoteticos_1440.png');
  await navigate(`${BASE}/index.html#/normativa/materia/propiedades-de-inversion/seccion/pi-ejemplos-oficiales`, `document.querySelector('article.ng-section')`);
  const official = await evaluate(`(() => ({
    articulo: document.querySelector('article.ng-section')?.id,
    ejemplosNuevos: document.querySelectorAll('article.ng-section .ng-example').length,
    texto: document.querySelector('article.ng-section')?.textContent || '',
    fuentes: [...document.querySelectorAll('article.ng-section .ng-source-link')].map(a => a.getAttribute('href'))
  }))()`);
  check('ejemplos_oficiales_no_son_casos_nuevos', official.articulo === 'pi-ejemplos-oficiales'
    && official.ejemplosNuevos === 0 && official.texto.includes('ejemplos oficiales')
    && official.texto.includes('numeral 24') && official.fuentes.length === 4
    && official.fuentes.every(href => href.includes('/propiedades-de-inversion/oficial/')), official);
  await screenshot('05_ejemplos_oficiales_1440.png');
}

async function runSeccionesYUnidades() {
  for (const [topic, settings] of Object.entries(TOPICS)) {
    const root = rootOf(topic);
    await navigate(`${BASE}/index.html${route(topic, root)}`, byId(root));
    const order = await evaluate(`(() => ({
      secciones: [...document.querySelectorAll('[data-unit-type="seccion"]')].map(n => n.dataset.unitId),
      acapites: document.querySelectorAll('[data-unit-type="acapite"]').length,
      montados: document.querySelectorAll('[data-unit-id]').length
    }))()`);
    const expected = normativa.unidades.filter(unit => unit.padre_id === root && unit.tipo === 'seccion')
      .sort((a, b) => a.orden_lectura - b.orden_lectura).map(unit => unit.id);
    check(`oficial_${topic}_${settings.sections}_secciones_orden`, JSON.stringify(order.secciones) === JSON.stringify(expected)
      && order.acapites === 1 && order.montados <= settings.sections + 2, order);
    for (const section of expected) {
      await clickUnitButton(section, 'expand-complete');
      await delay(35);
    }
    const composition = await evaluate(`(() => {
      const all = [...document.querySelectorAll('[data-unit-id]')];
      return {
        total: all.length,
        tipos: all.reduce((acc, n) => { acc[n.dataset.unitType] = (acc[n.dataset.unitType] || 0) + 1; return acc; }, {}),
        duplicados: all.length - new Set(all.map(n => n.dataset.unitId)).size
      };
    })()`);
    check(`oficial_${topic}_${settings.units}_unidades_y_tipos`, composition.total === settings.units
      && JSON.stringify(composition.tipos) === JSON.stringify(settings.types) && composition.duplicados === 0, composition);
  }
}

async function runNota3() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route('propiedades-de-inversion', ID.piNote3)}`, byId(ID.piNote3));
  const note = await evaluate(`(() => {
    const n = ${byId(ID.piNote3)};
    return {
      existe: n !== null,
      tipo: n?.dataset.unitType,
      visible: ${visible(ID.piNote3)},
      bajoAcapite: n?.parentElement?.querySelector('[data-unit-id="${P}:seccion:propiedades-de-inversion:deterioro"]') !== null && ${byId(ID.piRoot)}?.classList.contains('ng-reader-context'),
      texto: n?.querySelector('.ng-reader-section-title')?.textContent.trim() || '',
      esperado: ${JSON.stringify(units.get(ID.piNote3).texto_extraido.trim())},
      toggle: n?.querySelectorAll('[data-action="toggle-section"]').length,
      ficha: n?.querySelectorAll('[data-action="open-ficha"]').length,
      duplicadas: document.querySelectorAll('[data-unit-id="${ID.piNote3}"]').length
    };
  })()`);
  check('nota_3_asociada_acapite_sin_convertir_en_numeral', note.existe && note.tipo === 'nota_al_pie'
    && note.visible && note.bajoAcapite && note.texto === note.esperado && note.toggle === 0
    && note.ficha === 1 && note.duplicadas === 1, note);
  await screenshot('06_nota_3_propiedades_1440.png');
}

async function runProfundos() {
  const cases = [
    ['existencias', ID.exL29g, ID.exInfo, ID.exN29],
    ['costo-de-estudios-proyectos-y-programas-de-inversion', ID.ceL12b, ID.ceRecognition, ID.ceN12]
  ];
  for (const [topic, target, section, parent] of cases) {
    await navigate(`${BASE}/index.html${route(topic, target)}`, byId(target));
    const data = await evaluate(`(() => {
      const n = ${byId(target)};
      return {
        seccionAbierta: ${openState(section)},
        padreAbierto: ${openState(parent)},
        visible: ${visible(target)},
        foco: document.activeElement === n,
        destino: n?.classList.contains('ng-deep-target'),
        texto: n?.querySelector('.ng-official-text')?.textContent || '',
        montados: document.querySelectorAll('[data-unit-id]').length
      };
    })()`);
    check(`profundo_${target}_ancestros_foco_literal`, data.seccionAbierta && data.padreAbierto && data.visible
      && data.foco && data.destino && data.texto === units.get(target).texto_extraido && data.montados < 60, data);
  }
}

async function runIndependencia() {
  await navigate(`${BASE}/index.html${route('existencias', ID.exRoot)}`, byId(ID.exInfo));
  await clickUnitButton(ID.exInfo, 'toggle-section');
  await delay(100);
  const ex = await evaluate(`({ info: ${openState(ID.exInfo)}, alcance: ${openState(`${P}:seccion:existencias:alcance`)} })`);
  check('expansion_independiente_dentro_existencias', ex.info && !ex.alcance, ex);
  await navigate(`${BASE}/index.html${route('propiedades-de-inversion', ID.piRoot)}`, byId(ID.piRoot));
  const pi = await evaluate(`(() => ({
    abiertas: [...document.querySelectorAll('[data-unit-type="seccion"].ng-reader-open')].map(n => n.dataset.unitId),
    infoExistencias: ${byId(ID.exInfo)} !== null
  }))()`);
  check('expansion_sin_estados_cruzados_entre_materias', pi.abiertas.length === 0 && !pi.infoExistencias, pi);
}

async function runReferenciasFichaResponsive() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route('propiedades-de-inversion', ID.piN19)}`, byId(ID.piN19));
  const scroller = `document.getElementById('main-content')`;
  const pos = tag => evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const r = p ? p.getBoundingClientRect() : null;
    return { tag: ${JSON.stringify(tag)}, scrollTop: Math.round(${scroller}.scrollTop),
      unitTop: Math.round(${byId(ID.piN19)}.getBoundingClientRect().top),
      panelVisible: r ? r.top >= 0 && r.bottom <= innerHeight : null,
      panelCount: document.querySelectorAll('.ng-unit-panel').length };
  })()`);
  await evaluate(`${byId(ID.piN19)}.scrollIntoView({ block: 'center' })`);
  await delay(120);
  const inicio = await pos('inicio');
  await clickUnitButton(ID.piN19, 'open-ficha');
  await delay(180);
  const abierta = await pos('abierta');
  check('ficha_escritorio_sin_salto', Math.abs(abierta.scrollTop - inicio.scrollTop) <= 4
    && Math.abs(abierta.unitTop - inicio.unitTop) <= 4 && abierta.panelCount === 1 && abierta.panelVisible, { inicio, abierta });
  const panel = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const ref = p?.querySelector('[data-reference-id="REF-00060"]');
    return {
      unidad: p?.dataset.unitPanel,
      pdf: [...(p?.querySelectorAll('[data-pdf-page]') || [])].map(a => a.getAttribute('href')),
      ref: ref?.getAttribute('href'),
      lateral: p?.parentElement.classList.contains('ng-unit-panel-host')
    };
  })()`);
  check('ficha_pdf_local_y_referencia_resuelta', panel.unidad === ID.piN19
    && JSON.stringify(panel.pdf) === JSON.stringify(units.get(ID.piN19).paginas_pdf.map(page => `data_sources/NICSP%202026.pdf#page=${page}`))
    && panel.ref === route('instrumentos-financieros', `${P}:acapite:instrumentos-financieros`) && panel.lateral, panel);
  await screenshot('07_ficha_referencia_escritorio.png');
  await viewport(375, 812);
  await delay(250);
  await evaluate(`(() => { const t=document.getElementById('sidebar-toggle'); if(t && t.getAttribute('aria-expanded') === 'true') t.click(); })()`);
  await delay(150);
  const mobile = await evaluate(`(() => { const p=document.querySelector('.ng-unit-panel'); const r=p?.getBoundingClientRect(); return {
    horizontal: document.documentElement.scrollWidth > innerWidth,
    count: document.querySelectorAll('.ng-unit-panel').length,
    inline: p ? p.previousElementSibling?.dataset.unitId === ${JSON.stringify(ID.piN19)} : false,
    right: r?.right, width: innerWidth,
    menuOpen: document.getElementById('sidebar')?.classList.contains('panel-open')
  }; })()`);
  check('movil_ficha_inline_sin_horizontal', !mobile.horizontal && mobile.count === 1 && mobile.inline
    && mobile.right <= mobile.width + 1 && !mobile.menuOpen, mobile);
  await screenshot('08_movil_375_ficha_inline.png');
}

async function runBusquedas() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/buscar?q=${encodeURIComponent('valor realizable neto')}&materia=existencias&tipo=oficial`, `document.querySelector('a.ng-result')`);
  const official = await evaluate(`(() => { const a=document.querySelector('a.ng-result'); return {
    count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_oficial_existencias', official.count > 0 && official.href.includes('/existencias/oficial/'), official);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(350);
  check('busqueda_oficial_abre_unidad', await evaluate(`location.hash.includes('/existencias/oficial/') && document.querySelector('.ng-deep-target') !== null`), {});
  for (const [topic, expected] of [['existencias', 1], ['propiedades-de-inversion', 2], ['costo-de-estudios-proyectos-y-programas-de-inversion', 1]]) {
    await navigate(`${BASE}/index.html#/normativa/buscar?q=hipoteticos&materia=${topic}&tipo=ejemplo`, `document.querySelector('a.ng-result')`);
    const data = await evaluate(`(() => ({
      count: document.querySelectorAll('a.ng-result').length,
      destinos: [...document.querySelectorAll('a.ng-result')].map(a => a.getAttribute('href'))
    }))()`);
    check(`busqueda_ejemplos_${topic}`, data.count === expected && data.destinos.every(href => href.includes(`/${topic}/seccion/`)), data);
  }
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(300);
  check('busqueda_editorial_abre_seccion_unica', await evaluate(`document.querySelectorAll('article.ng-section').length === 1 && document.querySelectorAll('.ng-section-nav a').length === 6`), {});
}

async function runOffline() {
  await viewport(1366, 900);
  await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  const fileBase = pathToFileURL(path.join(APP, 'index.html')).href;
  const cases = [
    ['existencias', ID.exL29g, '54'],
    ['propiedades-de-inversion', ID.piNote3, '80'],
    ['costo-de-estudios-proyectos-y-programas-de-inversion', ID.ceL12b, '83']
  ];
  for (const [topic, target, page] of cases) {
    await navigate(fileBase + route(topic, target), byId(target));
    const data = await evaluate(`(() => ({
      visible: ${visible(target)},
      texto: (${byId(target)}?.querySelector('.ng-official-text') || ${byId(target)}?.querySelector('.ng-reader-section-title'))?.textContent || ''
    }))()`);
    const expectedText = units.get(target).texto_extraido;
    check(`offline_file_${topic}_destino`, data.visible && data.texto.trim() === expectedText.trim(), data);
    await clickUnitButton(target, 'open-ficha');
    const pdf = await evaluate(`document.querySelector('.ng-unit-panel [data-pdf-page="${page}"]')?.getAttribute('href')`);
    check(`offline_file_${topic}_pdf_local`, pdf === `data_sources/NICSP%202026.pdf#page=${page}`, { href: pdf });
    await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close')?.click()`);
  }
  await navigate(`${fileBase}#/normativa/materia/propiedades-de-inversion/seccion/pi-reclasificacion`, `document.querySelector('article.ng-section .ng-example')`);
  check('offline_file_ejemplo_editorial', await evaluate(`document.querySelectorAll('.ng-hypothetical').length === 1`), {});
  await screenshot('09_offline_file_propiedades.png');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

async function main() {
  await startBrowser();
  try {
    await runPortada();
    await runMateriasEditoriales();
    await runEjemplos();
    await runSeccionesYUnidades();
    await runNota3();
    await runProfundos();
    await runIndependencia();
    await runReferenciasFichaResponsive();
    await runBusquedas();
    await runOffline();
  } finally {
    const resources = await evaluate(`performance.getEntriesByType('resource').length`).catch(() => 0);
    check('consola_sin_errores', consoleErrors.length === 0, { errores: consoleErrors });
    check('recursos_sin_404', httpErrors.length === 0, { errores: httpErrors });
    const report = {
      estado: results.every(item => item.resultado === 'superado') ? 'superado' : 'fallido',
      resultado_general: results.every(item => item.resultado === 'superado') ? 'superado' : 'fallido',
      base_http: BASE,
      navegador: 'Microsoft Edge headless mediante Chrome DevTools Protocol',
      materias: Object.keys(TOPICS),
      pruebas: results,
      total: results.length,
      superados: results.filter(item => item.resultado === 'superado').length,
      fallidos: results.filter(item => item.resultado === 'fallido').length,
      errores_consola: consoleErrors,
      errores_http: httpErrors,
      capturas: screenshots,
      recursos_ultima_pagina: resources,
      viewports: [375, 1366, 1440]
    };
    fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_04_activos_mediciones.json'), JSON.stringify(report, null, 2) + '\n');
    await Promise.race([cdp.send('Browser.close').catch(() => {}), delay(3000)]);
    cdp.close();
    await delay(400);
    if (browser && browser.exitCode === null) spawnSync('taskkill', ['/pid', String(browser.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
    fs.rmSync(PROFILE, { recursive: true, force: true });
    console.log(`Resumen: ${report.superados} superados, ${report.fallidos} fallidos.`);
    process.exitCode = report.fallidos ? 1 : 0;
  }
}
main().catch(async error => {
  console.error(error.stack || error);
  if (cdp) await cdp.send('Browser.close').catch(() => {});
  if (browser && browser.exitCode === null) spawnSync('taskkill', ['/pid', String(browser.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
  fs.rmSync(PROFILE, { recursive: true, force: true });
  process.exitCode = 1;
});
