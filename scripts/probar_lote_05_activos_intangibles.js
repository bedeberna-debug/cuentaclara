#!/usr/bin/env node
/* Pruebas reales en Edge del lote 05: Activos Intangibles.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn, spawnSync } = require('child_process');
const { pathToFileURL } = require('url');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_11');
const PROFILE = path.join(CONTROLS, '.perfil_edge_11');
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

const TOPIC = 'activos-intangibles';
const P = 'cgr-resolucion-1-2026';
const ID = {
  root: `${P}:acapite:${TOPIC}`,
  alcance: `${P}:seccion:${TOPIC}:alcance`,
  generacion: `${P}:seccion:${TOPIC}:activos-intangibles-generados-internamente`,
  valorizacion: `${P}:seccion:${TOPIC}:valorizacion-inicial`,
  parrafo: `${P}:parrafo:${TOPIC}:001`,
  info: `${P}:seccion:${TOPIC}:informacion-a-revelar`,
  n57: `${P}:numeral:${TOPIC}:57`,
  n73: `${P}:numeral:${TOPIC}:73`,
  n74: `${P}:numeral:${TOPIC}:74`,
  l74d: `${P}:letra:${TOPIC}:74:d`,
  n75: `${P}:numeral:${TOPIC}:75`,
  l75c: `${P}:letra:${TOPIC}:75:c`,
  principales: `${P}:seccion:${TOPIC}:principales-tipos-de-intangibles`
};
const ROMANS = [
  ...['i', 'ii', 'iii', 'iv'].map(value => ({
    id: `${P}:romano:${TOPIC}:74:d:${value}`, numeral: ID.n74, letra: ID.l74d
  })),
  ...['i', 'ii'].map(value => ({
    id: `${P}:romano:${TOPIC}:75:c:${value}`, numeral: ID.n75, letra: ID.l75c
  }))
];
const EXAMPLES = [
  'ai-adquisicion-y-generacion-interna',
  'ai-valorizacion-inicial',
  'ai-deterioro-y-disminuciones',
  'ai-sitios-web'
];
const EXPECTED_TYPES = { acapite: 1, seccion: 21, numeral: 77, letra: 54, parrafo: 1, numeral_romano: 6 };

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
  screenshots.push({ archivo: `controles/visuales_11/${name}`, bytes });
  check(`captura_${name}`, bytes > 10000, { bytes });
}
const byId = id => `document.querySelector('[data-unit-id="${id}"]')`;
const visible = id => `(() => { const n=${byId(id)}; return Boolean(n && !n.closest('[hidden]')); })()`;
const openState = id => `Boolean(${byId(id)}?.classList.contains('ng-reader-open'))`;
async function clickUnitButton(id, action) {
  return evaluate(`(() => { const n=${byId(id)}; const b=n?.querySelector('[data-action="${action}"]'); if(!b) return false; b.click(); return true; })()`);
}

async function runPortada() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa`, `document.querySelectorAll('.ng-group').length>0`);
  const data = await evaluate(`(() => ({
    grupos: document.querySelectorAll('.ng-group').length,
    acceso: Boolean(document.querySelector('a.ng-topic-link[href*="/${TOPIC}"]')),
    contadores: [...document.querySelectorAll('.ng-coverage dd')].map(n => n.textContent.trim())
  }))()`);
  check('portada_activos_intangibles_10_34', data.grupos === 5 && data.acceso
    && data.contadores.includes('10') && data.contadores.includes('34'), data);
  await screenshot('00_portada_10_34_1440.png');
}

async function runEditorial() {
  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}`, `document.querySelector('.ng-section-nav a')`);
  const data = await evaluate(`(() => ({
    estado: document.querySelector('.ng-topic-header .ng-status')?.textContent.trim(),
    enlaces: [...document.querySelectorAll('.ng-section-nav a')].map(a => a.dataset.sectionId),
    resumen: document.querySelector('.ng-topic-header .ng-lead, .ng-topic-header p')?.textContent || '',
    oficial: Boolean(document.querySelector('.ng-topic-header .ng-official-quick')),
    articulos: document.querySelectorAll('article.ng-section').length
  }))()`);
  const expected = guided.materias[TOPIC].secciones.map(section => section.seccion_id);
  check('editorial_estado_indice_12_secciones_orden', data.estado === 'Explicación detallada'
    && JSON.stringify(data.enlaces) === JSON.stringify(expected) && data.enlaces.length === 12
    && data.resumen.length > 100 && data.oficial && data.articulos === 1, data);
  await screenshot('01_materia_editorial_1440.png');

  for (const section of EXAMPLES) {
    await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/${section}`, `document.querySelector('article.ng-section .ng-example')`);
    const example = await evaluate(`(() => ({
      articulo: document.querySelector('article.ng-section')?.id,
      ejemplos: document.querySelectorAll('article.ng-section .ng-example').length,
      rotulo: document.querySelector('article.ng-section .ng-hypothetical')?.textContent.trim(),
      fuentes: document.querySelectorAll('article.ng-section .ng-example .ng-source-link').length,
      supuestos: document.querySelectorAll('article.ng-section .ng-example h4')[0]?.textContent,
      desarrollo: document.querySelectorAll('article.ng-section .ng-example h4')[1]?.textContent,
      pregunta: document.querySelector('article.ng-section .ng-example')?.textContent.includes('Pregunta:'),
      resultado: document.querySelector('article.ng-section .ng-example-result')?.textContent.trim() || ''
    }))()`);
    check(`ejemplo_hipotetico_${section}`, example.articulo === section && example.ejemplos === 1
      && example.rotulo === 'Caso hipotético e ilustrativo' && example.fuentes > 0
      && example.supuestos === 'Supuestos' && example.desarrollo === 'Desarrollo'
      && example.pregunta && example.resultado.length > 80, example);
  }
  await evaluate(`document.querySelector('article.ng-section .ng-example')?.scrollIntoView({ block: 'start' })`);
  await screenshot('02_caso_sitios_web_1440.png');

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/ai-valorizacion-posterior-y-amortizacion`, `document.querySelector('article.ng-section table')`);
  const table = await evaluate(`(() => ({
    articulo: document.querySelector('article.ng-section')?.id,
    columnas: [...document.querySelectorAll('article.ng-section thead th')].map(n => n.textContent.trim()),
    filas: document.querySelectorAll('article.ng-section tbody tr').length,
    fuentes: document.querySelectorAll('article.ng-section .ng-source-link').length,
    texto: document.querySelector('article.ng-section')?.textContent || ''
  }))()`);
  check('recurso_comparativo_vida_finita_indefinida', table.articulo === 'ai-valorizacion-posterior-y-amortizacion'
    && table.columnas.includes('Vida útil finita') && table.columnas.includes('Vida útil indefinida')
    && table.filas === 6 && table.fuentes > 0 && table.texto.includes('numeral 46') && table.texto.includes('numeral 47'), table);
  await evaluate(`document.querySelector('article.ng-section table')?.scrollIntoView({ block: 'center' })`);
  await screenshot('03_tabla_vida_util_1440.png');
}

async function runSeccionesYUnidades() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.root));
  const initial = await evaluate(`(() => ({
    secciones: [...document.querySelectorAll('[data-unit-type="seccion"]')].map(n => n.dataset.unitId),
    acapites: document.querySelectorAll('[data-unit-type="acapite"]').length,
    montados: document.querySelectorAll('[data-unit-id]').length,
    infoAbierta: ${openState(ID.info)}
  }))()`);
  const expected = normativa.unidades.filter(unit => unit.padre_id === ID.root && unit.tipo === 'seccion')
    .sort((a, b) => a.orden_lectura - b.orden_lectura).map(unit => unit.id);
  check('oficial_21_secciones_orden_carga_acotada', JSON.stringify(initial.secciones) === JSON.stringify(expected)
    && initial.acapites === 1 && initial.montados === 22 && !initial.infoAbierta, initial);
  for (const section of expected) {
    await clickUnitButton(section, 'expand-complete');
    await delay(35);
  }
  const composition = await evaluate(`(() => {
    const all = [...document.querySelectorAll('[data-unit-id]')];
    return {
      total: all.length,
      tipos: all.reduce((acc, n) => { acc[n.dataset.unitType] = (acc[n.dataset.unitType] || 0) + 1; return acc; }, {}),
      duplicados: all.length - new Set(all.map(n => n.dataset.unitId)).size,
      generadosInternamente: ${byId(ID.generacion)}.querySelectorAll('[data-unit-id]').length,
      revelar: ${byId(ID.info)}.querySelectorAll('[data-unit-id]').length
    };
  })()`);
  check('oficial_160_unidades_tipos_sin_duplicados', composition.total === 160
    && JSON.stringify(composition.tipos) === JSON.stringify(EXPECTED_TYPES) && composition.duplicados === 0, composition);
  check('generacion_interna_31_y_revelar_23_descendientes', composition.generadosInternamente === 31 && composition.revelar === 23, composition);
}

async function runParrafo() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.parrafo)}`, byId(ID.parrafo));
  const data = await evaluate(`(() => {
    const n = ${byId(ID.parrafo)};
    return {
      tipo: n?.dataset.unitType,
      padre: n?.parentElement.closest('[data-unit-id]')?.dataset.unitId,
      seccionAbierta: ${openState(ID.valorizacion)},
      visible: ${visible(ID.parrafo)},
      foco: document.activeElement === n,
      destino: n?.classList.contains('ng-deep-target'),
      texto: n?.querySelector('.ng-official-text')?.textContent || '',
      ficha: n?.querySelectorAll('[data-action="open-ficha"]').length,
      duplicados: document.querySelectorAll('[data-unit-id="${ID.parrafo}"]').length
    };
  })()`);
  check('parrafo_valorizacion_ubicacion_tipo_foco_literal', data.tipo === 'parrafo' && data.padre === ID.valorizacion
    && data.seccionAbierta && data.visible && data.foco && data.destino && data.ficha === 1 && data.duplicados === 1
    && data.texto === 'Los desembolsos que no están directamente relacionados se consideran gastos.', data);
  await screenshot('04_parrafo_valorizacion_1440.png');
}

async function runRomanos() {
  for (const item of ROMANS) {
    await navigate(`${BASE}/index.html${route(TOPIC, item.id)}`, byId(item.id));
    const data = await evaluate(`(() => {
      const n = ${byId(item.id)};
      return {
        tipo: n?.dataset.unitType,
        padre: n?.parentElement.closest('[data-unit-id]')?.dataset.unitId,
        infoAbierta: ${openState(ID.info)},
        numeralAbierto: ${openState(item.numeral)},
        letraAbierta: ${openState(item.letra)},
        visible: ${visible(item.id)},
        foco: document.activeElement === n,
        destino: n?.classList.contains('ng-deep-target'),
        texto: n?.querySelector('.ng-official-text')?.textContent || '',
        ficha: n?.querySelectorAll('[data-action="open-ficha"]').length,
        montados: document.querySelectorAll('[data-unit-id]').length
      };
    })()`);
    check(`profundo_${item.id.split(':').slice(-3).join('_')}_ancestros_foco_literal`, data.tipo === 'numeral_romano'
      && data.padre === item.letra && data.infoAbierta && data.numeralAbierto && data.letraAbierta
      && data.visible && data.foco && data.destino && data.ficha === 1 && data.montados < 60
      && data.texto === units.get(item.id).texto_extraido, data);
  }
  const first = ROMANS[0].id;
  await navigate(`${BASE}/index.html${route(TOPIC, first)}`, byId(first));
  await clickUnitButton(first, 'open-ficha');
  const panel = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    return {
      unidad: p?.dataset.unitPanel,
      pdf: [...(p?.querySelectorAll('[data-pdf-page]') || [])].map(a => a.dataset.pdfPage),
      profundo: p?.querySelector('.ng-unit-deep-link')?.getAttribute('href'),
      lateral: p?.parentElement.classList.contains('ng-unit-panel-host')
    };
  })()`);
  check('ficha_romano_pdf_77_enlace_y_carril', panel.unidad === first && JSON.stringify(panel.pdf) === JSON.stringify(['77'])
    && panel.profundo === route(TOPIC, first) && panel.lateral, panel);
  await screenshot('05_romano_ficha_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close')?.click()`);
}

async function runRevelarYHoja() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.info));
  const initial = await evaluate(`({ abierta: ${openState(ID.info)}, n73Montado: ${byId(ID.n73)} !== null })`);
  check('revelar_inicialmente_contraida', !initial.abierta && !initial.n73Montado, initial);
  await clickUnitButton(ID.info, 'toggle-section');
  await delay(180);
  const first = await evaluate(`(() => ({
    abierta: ${openState(ID.info)},
    hijos: ${byId(ID.info)}.querySelectorAll(':scope > .ng-reader-section-content > [data-unit-id]').length,
    letrasMontadas: ${byId(ID.l74d)} !== null
  }))()`);
  check('revelar_primer_nivel_lazy_4_numerales', first.abierta && first.hijos === 4 && !first.letrasMontadas, first);
  await clickUnitButton(ID.info, 'expand-complete');
  await delay(300);
  const full = await evaluate(`(() => {
    const all = [...${byId(ID.info)}.querySelectorAll('[data-unit-id]')];
    return { total: all.length, tipos: all.reduce((a,n) => { a[n.dataset.unitType]=(a[n.dataset.unitType]||0)+1; return a; }, {}) };
  })()`);
  check('revelar_23_descendientes_navegables', full.total === 23
    && JSON.stringify(full.tipos) === JSON.stringify({ numeral: 4, letra: 13, numeral_romano: 6 }), full);
  await evaluate(`${byId(ID.info)}?.scrollIntoView({ block: 'start' })`);
  await screenshot('06_revelar_expandida_1440.png');

  await navigate(`${BASE}/index.html${route(TOPIC, ID.principales)}`, byId(ID.principales));
  const leaf = await evaluate(`(() => {
    const n = ${byId(ID.principales)};
    return {
      titulo: n?.querySelector('.ng-reader-section-title')?.textContent.trim(),
      descendientes: n?.querySelectorAll('[data-unit-id]').length,
      toggle: n?.querySelectorAll('[data-action="toggle-section"]').length,
      expandir: n?.querySelectorAll('[data-action="expand-complete"]').length,
      ficha: n?.querySelectorAll('[data-action="open-ficha"]').length
    };
  })()`);
  check('principales_tipos_rotulo_sin_controles_vacios', leaf.titulo === 'Principales tipos de Intangibles'
    && leaf.descendientes === 0 && leaf.toggle === 0 && leaf.expandir === 0 && leaf.ficha === 1, leaf);
  await screenshot('07_seccion_sin_descendientes_1440.png');
}

async function runIndependencia() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.info));
  await clickUnitButton(ID.info, 'toggle-section');
  await delay(100);
  const data = await evaluate(`({ info: ${openState(ID.info)}, alcance: ${openState(ID.alcance)} })`);
  check('expansion_independiente_por_id_canonico', data.info && !data.alcance, data);
  await navigate(`${BASE}/index.html#/normativa/materia/existencias/oficial/${P}:acapite:existencias`, byId(`${P}:acapite:existencias`));
  check('expansion_sin_estado_cruzado_entre_materias', await evaluate(`${byId(ID.info)} === null && document.querySelectorAll('.ng-reader-open').length === 0`), {});
}

async function runReferenciasFichaResponsive() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.n57)}`, byId(ID.n57));
  const scroller = `document.getElementById('main-content')`;
  const pos = tag => evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const r = p ? p.getBoundingClientRect() : null;
    return { tag: ${JSON.stringify(tag)}, scrollTop: Math.round(${scroller}.scrollTop),
      unitTop: Math.round(${byId(ID.n57)}.getBoundingClientRect().top),
      panelVisible: r ? r.top >= 0 && r.bottom <= innerHeight : null,
      panelCount: document.querySelectorAll('.ng-unit-panel').length };
  })()`);
  await evaluate(`${byId(ID.n57)}.scrollIntoView({ block: 'center' })`);
  await delay(120);
  const inicio = await pos('inicio');
  await clickUnitButton(ID.n57, 'open-ficha');
  await delay(180);
  const abierta = await pos('abierta');
  check('ficha_escritorio_sin_salto', Math.abs(abierta.scrollTop - inicio.scrollTop) <= 4
    && Math.abs(abierta.unitTop - inicio.unitTop) <= 4 && abierta.panelCount === 1 && abierta.panelVisible, { inicio, abierta });
  const panel = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const ref = p?.querySelector('[data-reference-id="REF-00054"]');
    return {
      unidad: p?.dataset.unitPanel,
      pdf: [...(p?.querySelectorAll('[data-pdf-page]') || [])].map(a => a.getAttribute('href')),
      ref: ref?.getAttribute('href'), lateral: p?.parentElement.classList.contains('ng-unit-panel-host')
    };
  })()`);
  const expectedRef = route('deterioro-de-activos-generadores-y-no-generadores-de-efectivo', `${P}:acapite:deterioro-de-activos-generadores-y-no-generadores-de-efectivo`);
  check('ficha_pdf_74_y_REF_00054_deterioro', panel.unidad === ID.n57
    && JSON.stringify(panel.pdf) === JSON.stringify(['data_sources/NICSP%202026.pdf#page=74'])
    && panel.ref === expectedRef && panel.lateral, panel);
  await screenshot('08_ficha_referencia_escritorio.png');
  await viewport(375, 812);
  await delay(250);
  await evaluate(`(() => { const t=document.getElementById('sidebar-toggle'); if(t && t.getAttribute('aria-expanded') === 'true') t.click(); })()`);
  await delay(150);
  const mobile = await evaluate(`(() => { const p=document.querySelector('.ng-unit-panel'); const r=p?.getBoundingClientRect(); return {
    horizontal: document.documentElement.scrollWidth > innerWidth,
    count: document.querySelectorAll('.ng-unit-panel').length,
    inline: p ? p.previousElementSibling?.dataset.unitId === ${JSON.stringify(ID.n57)} : false,
    right: r?.right, width: innerWidth,
    menuOpen: document.getElementById('sidebar')?.classList.contains('panel-open')
  }; })()`);
  check('movil_375_ficha_inline_sin_horizontal', !mobile.horizontal && mobile.count === 1 && mobile.inline
    && mobile.right <= mobile.width + 1 && !mobile.menuOpen, mobile);
  await evaluate(`document.querySelector('.ng-unit-panel')?.scrollIntoView({ block: 'center' })`);
  await delay(150);
  await screenshot('09_movil_375_ficha_inline.png');
}

async function runBusquedas() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/buscar?q=aprovechamiento&materia=${TOPIC}&tipo=oficial`, `document.querySelector('a.ng-result')`);
  const official = await evaluate(`(() => { const a=document.querySelector('a.ng-result'); return {
    count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_oficial_activos_intangibles', official.count > 0 && official.href.includes(`/${TOPIC}/oficial/`), official);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(350);
  check('busqueda_oficial_abre_unidad', await evaluate(`location.hash.includes('/${TOPIC}/oficial/') && document.querySelector('.ng-deep-target') !== null`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=identificabilidad&materia=${TOPIC}&tipo=explicacion`, `document.querySelector('a.ng-result')`);
  const editorial = await evaluate(`(() => ({ count: document.querySelectorAll('a.ng-result').length,
    destinos: [...document.querySelectorAll('a.ng-result')].map(a => a.getAttribute('href')) }))()`);
  check('busqueda_editorial_activos_intangibles', editorial.count > 0 && editorial.destinos.every(href => href.includes(`/${TOPIC}/seccion/`)), editorial);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(300);
  check('busqueda_editorial_abre_seccion_unica', await evaluate(`document.querySelectorAll('article.ng-section').length === 1 && document.querySelectorAll('.ng-section-nav a').length === 12`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=hipoteticos&materia=${TOPIC}&tipo=ejemplo`, `document.querySelector('a.ng-result')`);
  const examples = await evaluate(`(() => ({ count: document.querySelectorAll('a.ng-result').length,
    destinos: [...document.querySelectorAll('a.ng-result')].map(a => a.getAttribute('href')) }))()`);
  check('busqueda_cuatro_ejemplos_hipoteticos', examples.count === 4 && examples.destinos.every(href => href.includes(`/${TOPIC}/seccion/`)), examples);
}

async function runOffline() {
  await viewport(1366, 900);
  await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  const fileBase = pathToFileURL(path.join(APP, 'index.html')).href;
  const target = ROMANS[3].id;
  await navigate(fileBase + route(TOPIC, target), byId(target));
  const data = await evaluate(`(() => ({
    visible: ${visible(target)}, info: ${openState(ID.info)}, numeral: ${openState(ID.n74)}, letra: ${openState(ID.l74d)},
    texto: ${byId(target)}?.querySelector('.ng-official-text')?.textContent || ''
  }))()`);
  check('offline_file_romano_ancestros_y_literal', data.visible && data.info && data.numeral && data.letra
    && data.texto === units.get(target).texto_extraido, data);
  await clickUnitButton(target, 'open-ficha');
  const pdf = await evaluate(`document.querySelector('.ng-unit-panel [data-pdf-page="77"]')?.getAttribute('href')`);
  check('offline_file_pdf_local_77', pdf === 'data_sources/NICSP%202026.pdf#page=77', { href: pdf });
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close')?.click()`);
  await navigate(`${fileBase}#/normativa/materia/${TOPIC}/seccion/ai-sitios-web`, `document.querySelector('article.ng-section .ng-example')`);
  check('offline_file_ejemplo_editorial', await evaluate(`document.querySelectorAll('.ng-hypothetical').length === 1 && document.querySelectorAll('.ng-example .ng-source-link').length > 0`), {});
  await evaluate(`document.querySelector('article.ng-section .ng-example')?.scrollIntoView({ block: 'start' })`);
  await screenshot('10_offline_file_ejemplo.png');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

async function main() {
  await startBrowser();
  try {
    await runPortada();
    await runEditorial();
    await runSeccionesYUnidades();
    await runParrafo();
    await runRomanos();
    await runRevelarYHoja();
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
      materia: TOPIC,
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
    fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_05_activos_intangibles.json'), JSON.stringify(report, null, 2) + '\n');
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
