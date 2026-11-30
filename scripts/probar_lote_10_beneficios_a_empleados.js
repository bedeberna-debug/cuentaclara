#!/usr/bin/env node
/* Pruebas reales en Edge del lote 10: Beneficios a los Empleados.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn } = require('child_process');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_12');
const PROFILE = path.join(CONTROLS, '.perfil_edge_12');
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

const TOPIC = 'beneficios-a-los-empleados';
const P = 'cgr-resolucion-1-2026';
const ID = {
  root: `${P}:acapite:${TOPIC}`,
  info: `${P}:seccion:${TOPIC}:informacion-a-revelar`,
  definidos: `${P}:seccion:${TOPIC}:reconocimiento-y-valorizacion-de-los-planes-de-beneficios-definidos`,
  n17: `${P}:numeral:${TOPIC}:17`,
  l17h: `${P}:letra:${TOPIC}:17:h`,
  n32: `${P}:numeral:${TOPIC}:32`,
  l32a: `${P}:letra:${TOPIC}:32:a`,
  n34: `${P}:numeral:${TOPIC}:34`,
  l34c: `${P}:letra:${TOPIC}:34:c`
};
const ROMANS = [
  { id: `${P}:romano:${TOPIC}:32:a:iii`, numeral: ID.n32, letra: ID.l32a, info: true },
  { id: `${P}:romano:${TOPIC}:34:c:iv`, numeral: ID.n34, letra: ID.l34c, info: true }
];
const EXAMPLES = [
  'be-corto-plazo',
  'be-contribuciones-definidas',
  'be-beneficios-definidos',
  'be-termino-anticipado'
];
const EXPECTED_TYPES = { acapite: 1, seccion: 14, numeral: 41, letra: 62, numeral_romano: 10 };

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
    browser.once('exit', code => { clearTimeout(timer); reject(new Error(`Edge terminó antes de CDP (${code})`)); });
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
  screenshots.push({ archivo: `controles/visuales_12/${name}`, bytes });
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
  check('portada_acceso_contadores_27_17', data.grupos === 5 && data.acceso
    && data.contadores.includes('27') && data.contadores.includes('17'), data);
  await screenshot('00_portada_27_17_1440.png');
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
  check('editorial_estado_indice_10_secciones_orden', data.estado === 'Explicación detallada'
    && JSON.stringify(data.enlaces) === JSON.stringify(expected) && data.enlaces.length === 10
    && data.resumen.length > 100 && data.oficial && data.articulos === 1, data);

  for (const section of EXAMPLES) {
    await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/${section}`, `document.querySelector('article.ng-section .ng-example')`);
    const example = await evaluate(`(() => ({
      articulo: document.querySelector('article.ng-section')?.id,
      rotulo: document.querySelector('article.ng-section .ng-hypothetical')?.textContent.trim(),
      fuentes: document.querySelectorAll('article.ng-section .ng-example .ng-source-link').length,
      pregunta: document.querySelector('article.ng-section .ng-example')?.textContent.includes('Pregunta:'),
      resultado: document.querySelector('article.ng-section .ng-example-result')?.textContent.trim() || ''
    }))()`);
    check(`ejemplo_hipotetico_${section}`, example.articulo === section
      && example.rotulo === 'Caso hipotético e ilustrativo' && example.fuentes > 0
      && example.pregunta && example.resultado.length > 80, example);
  }
  await evaluate(`document.querySelector('article.ng-section .ng-example')?.scrollIntoView({ block: 'start' })`);
  await screenshot('01_ejemplo_termino_anticipado_1440.png');

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/be-post-empleo-y-tipos-de-plan`, `document.querySelector('article.ng-section table')`);
  const table = await evaluate(`(() => ({
    articulo: document.querySelector('article.ng-section')?.id,
    columnas: [...document.querySelectorAll('article.ng-section thead th')].map(n => n.textContent.trim()),
    filas: document.querySelectorAll('article.ng-section tbody tr').length,
    fuentes: document.querySelectorAll('article.ng-section .ng-source-link').length
  }))()`);
  check('tabla_comparativa_contribuciones_vs_beneficios_definidos', table.articulo === 'be-post-empleo-y-tipos-de-plan'
    && table.columnas.includes('Planes de contribuciones definidas') && table.columnas.includes('Planes de beneficios definidos')
    && table.filas === 4 && table.fuentes > 0, table);

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/be-beneficios-definidos`, `document.querySelector('article.ng-section ol')`);
  const steps = await evaluate(`(() => ({
    pasos: document.querySelectorAll('article.ng-section ol').length,
    items: document.querySelectorAll('article.ng-section ol li').length
  }))()`);
  check('pasos_medicion_actuarial_4_unidades', steps.pasos >= 1 && steps.items >= 4, steps);

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/be-otros-beneficios-a-largo-plazo`, `document.querySelector('article.ng-section')`);
  const alerta = await evaluate(`(() => ({
    articulo: document.querySelector('article.ng-section')?.id,
    alertas: document.querySelectorAll('article.ng-section .ng-alert').length
  }))()`);
  check('alerta_editorial_nuevas_mediciones_resultado', alerta.articulo === 'be-otros-beneficios-a-largo-plazo' && alerta.alertas >= 1, alerta);
  await screenshot('02_beneficios_definidos_1440.png');
}

async function runOficial() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.root));
  const initial = await evaluate(`(() => ({
    secciones: [...document.querySelectorAll('[data-unit-type="seccion"]')].map(n => n.dataset.unitId),
    acapites: document.querySelectorAll('[data-unit-type="acapite"]').length,
    montados: document.querySelectorAll('[data-unit-id]').length,
    infoAbierta: ${openState(ID.info)}
  }))()`);
  const expected = normativa.unidades.filter(unit => unit.padre_id === ID.root && unit.tipo === 'seccion')
    .sort((a, b) => a.orden_lectura - b.orden_lectura).map(unit => unit.id);
  check('oficial_14_secciones_orden_carga_acotada', JSON.stringify(initial.secciones) === JSON.stringify(expected)
    && initial.acapites === 1 && initial.montados === 15 && !initial.infoAbierta, initial);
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
  check('oficial_128_unidades_tipos_sin_duplicados', composition.total === 128
    && JSON.stringify(composition.tipos) === JSON.stringify(EXPECTED_TYPES) && composition.duplicados === 0, composition);
}

async function runProfundoLetra() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.l17h)}`, byId(ID.l17h));
  const data = await evaluate(`(() => {
    const n = ${byId(ID.l17h)};
    return {
      tipo: n?.dataset.unitType,
      padre: n?.parentElement.closest('[data-unit-id]')?.dataset.unitId,
      numeralAbierto: ${openState(ID.n17)},
      definidosAbierta: ${openState(ID.definidos)},
      visible: ${visible(ID.l17h)},
      foco: document.activeElement === n,
      destino: n?.classList.contains('ng-deep-target'),
      texto: n?.querySelector('.ng-official-text')?.textContent || '',
      ficha: n?.querySelectorAll('[data-action="open-ficha"]').length,
      duplicados: document.querySelectorAll('[data-unit-id="${ID.l17h}"]').length
    };
  })()`);
  check('profunda_letra_17h_ancestros_foco_literal', data.tipo === 'letra' && data.padre === ID.n17
    && data.numeralAbierto && data.definidosAbierta && data.visible && data.foco && data.destino
    && data.ficha === 1 && data.duplicados === 1
    && data.texto === units.get(ID.l17h).texto_extraido, data);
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
    const suffix = item.id.split(':').slice(-3).join('_');
    check(`profunda_romano_${suffix}_jerarquia_foco_literal`, data.tipo === 'numeral_romano'
      && data.padre === item.letra && data.infoAbierta === item.info && data.numeralAbierto && data.letraAbierta
      && data.visible && data.foco && data.destino && data.ficha === 1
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
  check('ficha_romano_pdf_119_enlace_y_carril', panel.unidad === first && JSON.stringify(panel.pdf) === JSON.stringify(['119'])
    && panel.profundo === route(TOPIC, first) && panel.lateral, panel);
  await screenshot('03_ficha_romano_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close')?.click()`);
}

async function runRevelar() {
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.info));
  const initial = await evaluate(`({ abierta: ${openState(ID.info)}, n30Montado: ${byId(`${P}:numeral:${TOPIC}:30`)} !== null })`);
  check('revelar_inicialmente_contraida', !initial.abierta && !initial.n30Montado, initial);
  await clickUnitButton(ID.info, 'toggle-section');
  await delay(180);
  const first = await evaluate(`(() => ({
    abierta: ${openState(ID.info)},
    hijos: ${byId(ID.info)}.querySelectorAll(':scope > .ng-reader-section-content > [data-unit-id]').length
  }))()`);
  check('revelar_primer_nivel_lazy_11_numerales', first.abierta && first.hijos === 11, first);
  await clickUnitButton(ID.info, 'expand-complete');
  await delay(300);
  const full = await evaluate(`(() => {
    const all = [...${byId(ID.info)}.querySelectorAll('[data-unit-id]')];
    return { total: all.length, tipos: all.reduce((a,n) => { a[n.dataset.unitType]=(a[n.dataset.unitType]||0)+1; return a; }, {}) };
  })()`);
  check('revelar_54_descendientes_navegables', full.total === 54
    && JSON.stringify(full.tipos) === JSON.stringify({ numeral: 11, letra: 33, numeral_romano: 10 }), full);
  await evaluate(`${byId(ID.info)}?.scrollIntoView({ block: 'start' })`);
  await screenshot('04_revelar_expandida_1440.png');
}

async function runLimpiezaErrores() {
  check('sin_errores_consola', consoleErrors.length === 0, { errores: consoleErrors.slice(0, 5) });
  check('sin_errores_http', httpErrors.length === 0, { errores: httpErrors.slice(0, 5) });
}

async function main() {
  await startBrowser();
  let inesperado = null;
  try {
    await runPortada();
    await runEditorial();
    await runOficial();
    await runProfundoLetra();
    await runRomanos();
    await runRevelar();
  } catch (error) {
    inesperado = error.message || String(error);
  } finally {
    try { await runLimpiezaErrores(); } catch (error) { consoleErrors.push('limpieza: ' + (error.message || error)); }
    if (cdp) cdp.close();
    if (browser) { try { browser.kill(); } catch (error) {} }
    await delay(400);
    for (let intento = 0; intento < 5; intento++) {
      try { fs.rmSync(PROFILE, { recursive: true, force: true }); break; }
      catch (error) { await delay(400); }
    }
  }
  if (inesperado) console.error('AVISO DE RECORRIDO:', inesperado);
  const fallidas = results.filter(result => result.resultado === 'fallido').length;
  const informe = {
    estado: fallidas === 0 ? 'superado' : 'fallido',
    resultado_general: fallidas === 0 ? 'superado' : 'fallido',
    materia: TOPIC,
    base_http: BASE,
    navegador: 'Microsoft Edge headless (CDP)',
    fecha: '2026-11-30',
    pruebas: results,
    total: results.length,
    superados: results.length - fallidas,
    fallidos: fallidas,
    errores_consola: consoleErrors,
    errores_http: httpErrors,
    capturas: screenshots,
    viewports: [{ ancho: 1440, alto: 1000, dispositivo: 'escritorio' }]
  };
  fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_10_beneficios_a_empleados.json'),
    JSON.stringify(informe, null, 2) + '\n', 'utf8');
  console.log(`\n${informe.superados}/${informe.total} superadas -> controles/navegador_lote_10_beneficios_a_empleados.json`);
  process.exit(fallidas === 0 ? 0 : 1);
}

main().catch(error => {
  console.error('ERROR INESPERADO:', error);
  if (cdp) cdp.close();
  if (browser) browser.kill();
  process.exit(1);
});
