#!/usr/bin/env node
/* Pruebas reales del lector y del contenido editorial del lote 02
   (Instrumentos Financieros), sin dependencias externas.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn, spawnSync } = require('child_process');
const { pathToFileURL } = require('url');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_8');
const PROFILE = path.join(CONTROLS, '.perfil_edge_8');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:7319';
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'
].find(file => fs.existsSync(file));
const normativa = JSON.parse(fs.readFileSync(path.join(APP, 'data', 'normativa.json'), 'utf8'));
const guided = JSON.parse(fs.readFileSync(path.join(APP, 'data', 'normativa_guiada.json'), 'utf8'));
const units = new Map(normativa.unidades.map(unit => [unit.id, unit]));
const topics = new Map(guided.mapa.temas.map(topic => [topic.tema_id, topic]));
const results = [];
const consoleErrors = [];
const httpErrors = [];
const screenshots = [];
let browser;
let cdp;
let browserPort;
let navCounter = 0;

const TOPIC = 'instrumentos-financieros';
const ID = {
  root: 'cgr-resolucion-1-2026:acapite:instrumentos-financieros',
  conceptos: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:conceptos',
  n4: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:4',
  l4c: 'cgr-resolucion-1-2026:letra:instrumentos-financieros:4:c',
  r4ci: 'cgr-resolucion-1-2026:romano:instrumentos-financieros:4:c:i',
  r4cii: 'cgr-resolucion-1-2026:romano:instrumentos-financieros:4:c:ii',
  sinDesc: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:activos-financieros-a-costo-amortizado',
  sinDesc2: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:valorizacion-2',
  vi1: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:valorizacion-inicial',
  vi2: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:valorizacion-inicial-2',
  vi3: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:valorizacion-inicial-3',
  n17: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:17',
  n28: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:28',
  n32: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:32',
  info: 'cgr-resolucion-1-2026:seccion:instrumentos-financieros:informacion-a-revelar',
  n69: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:69',
  l69a: 'cgr-resolucion-1-2026:letra:instrumentos-financieros:69:a',
  parrafo: 'cgr-resolucion-1-2026:parrafo:instrumentos-financieros:001',
  n79: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:79',
  l79a: 'cgr-resolucion-1-2026:letra:instrumentos-financieros:79:a',
  r79ai: 'cgr-resolucion-1-2026:romano:instrumentos-financieros:79:a:i',
  n96: 'cgr-resolucion-1-2026:numeral:instrumentos-financieros:96'
};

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
      response.on('end', () => {
        try { resolve(JSON.parse(body)); } catch (error) { reject(error); }
      });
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
  browserPort = Number(new URL(wsUrl).port);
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
  cdp.on('Log.entryAdded', event => {
    if (event.entry?.level === 'error') consoleErrors.push(event.entry.text);
  });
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
      } else {
        (listeners.get(message.method) || []).forEach(callback => callback(message.params));
      }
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
    width, height, deviceScaleFactor: 1, mobile: false,
    screenWidth: width, screenHeight: height
  });
}

function route(topic, unit) {
  return `#/normativa/materia/${encodeURIComponent(topic)}/oficial/${encodeURIComponent(unit)}`;
}

async function navigate(url, readyExpression = 'true') {
  const separator = url.includes('?') ? '&' : '?';
  const forced = `${url}${separator}nav=${++navCounter}`;
  await cdp.send('Page.navigate', { url: forced });
  const deadline = Date.now() + 20000;
  let lastError;
  while (Date.now() < deadline) {
    try {
      if (await evaluate(`document.readyState === 'complete' && location.href.includes('nav=${navCounter}') && Boolean(${readyExpression})`)) {
        await delay(120);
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
  screenshots.push({ archivo: `controles/visuales_8/${name}`, bytes });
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
  const mapa = await evaluate(`(() => ({
    grupos: document.querySelectorAll('.ng-group').length,
    ifAccesible: Boolean(document.querySelector('a.ng-topic-link[href*="/instrumentos-financieros"]')),
    contadores: [...document.querySelectorAll('.ng-coverage dd')].map(n => n.textContent)
  }))()`);
  check('mapa_if_accesible', mapa.grupos === 5 && mapa.ifAccesible, mapa);
  check('contadores_5_detalladas_39_pendientes', mapa.contadores.some(t => t.trim() === '5') && mapa.contadores.some(t => t.trim() === '39'), mapa);
}

async function runMateriaEditorial() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}`, `document.querySelector('.ng-section-nav a')`);
  const cabecera = await evaluate(`(() => ({
    estado: document.querySelector('.ng-topic-header .ng-status')?.textContent.trim(),
    navLinks: document.querySelectorAll('.ng-section-nav a').length,
    resumen: document.querySelector('.ng-topic-header .ng-lead, .ng-topic-header p')?.textContent || '',
    quick: Boolean(document.querySelector('.ng-topic-header .ng-official-quick'))
  }))()`);
  check('materia_estado_detallada_y_9_secciones', cabecera.estado === 'Explicación detallada' && cabecera.navLinks === 9 && cabecera.quick, cabecera);
  await screenshot('00_materia_editorial_1440.png');

  await evaluate(`document.querySelectorAll('.ng-section-nav a')[4].click()`);
  await delay(300);
  const deter = await evaluate(`(() => ({
    activa: document.querySelector('.ng-section-nav a.active')?.dataset.sectionId,
    articulo: document.querySelector('article.ng-section')?.id,
    ejemplos: document.querySelectorAll('article.ng-section .ng-example').length,
    rotulado: document.querySelectorAll('article.ng-section .ng-hypothetical').length,
    tablas: document.querySelectorAll('article.ng-section table').length,
    listas: document.querySelectorAll('article.ng-section ul').length,
    alertas: document.querySelectorAll('article.ng-section .ng-alert').length,
    conexiones: document.querySelector('article.ng-section .ng-sources-count')?.textContent
  }))()`);
  check('seccion_deterioro_con_ejemplo_rotulado_y_lista', deter.activa === 'if-deterioro-de-activos-financieros' && deter.articulo === deter.activa && deter.ejemplos === 1 && deter.rotulado === 1 && deter.listas >= 1 && deter.alertas >= 1, deter);

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/if-informacion-a-revelar`, `document.querySelector('article.ng-section')`);
  const revelar = await evaluate(`(() => {
    const d = document.querySelector('article.ng-section .ng-official-sources details');
    const enlaces = [...document.querySelectorAll('article.ng-section .ng-source-link')];
    return {
      articulo: document.querySelector('article.ng-section')?.id,
      filasTabla: document.querySelectorAll('article.ng-section tbody tr').length,
      conexiones: document.querySelector('article.ng-section .ng-sources-count')?.textContent,
      totalEnlaces: enlaces.length,
      enlacesInternos: enlaces.filter(a => a.getAttribute('href').includes('/instrumentos-financieros/oficial/')).length
    };
  })()`);
  check('seccion_revelar_articulo_unico_y_conexiones', revelar.articulo === 'if-informacion-a-revelar' && revelar.totalEnlaces === 122 && revelar.enlacesInternos === 122 && revelar.filasTabla >= 14, revelar);
  await screenshot('01_revelar_editorial_1440.png');
}

async function runRomanosYJerarquia() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.r4ci)}`, byId(ID.r4ci));
  const deep = await evaluate(`(() => {
    const target = ${byId(ID.r4ci)};
    return {
      mounted: document.querySelectorAll('[data-unit-id]').length,
      conceptosOpen: ${openState(ID.conceptos)},
      n4Open: ${openState(ID.n4)},
      l4cOpen: ${openState(ID.l4c)},
      romanoIVisible: ${visible(ID.r4ci)},
      romanoIIExists: ${byId(ID.r4cii)} !== null,
      romanoIIOpen: ${openState(ID.r4cii)},
      targetClass: target?.className || '',
      focused: document.activeElement === target,
      texto: target?.querySelector('.ng-official-text')?.textContent || ''
    };
  })()`);
  check('profundo_romano_i_expande_letra_numeral_y_seccion', deep.conceptosOpen && deep.n4Open && deep.l4cOpen && deep.romanoIVisible, deep);
  check('profundo_romano_i_resaltado_foco_y_literal', deep.targetClass.includes('ng-deep-target') && deep.focused && deep.texto === units.get(ID.r4ci).texto_extraido, deep);
  check('romano_ii_presente_sin_abrir', deep.romanoIIExists && !deep.romanoIIOpen, deep);
  check('carga_acotada_profundo_romano', deep.mounted < 60, deep);

  await clickUnitButton(ID.r4ci, 'open-ficha');
  const ficha = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    return {
      count: document.querySelectorAll('.ng-unit-panel').length,
      unit: p?.dataset.unitPanel,
      jerarquia: p ? [...p.querySelectorAll('.ng-unit-metadata dd')].map(n => n.textContent)[1] : null,
      pdf: [...(p?.querySelectorAll('[data-pdf-page]')||[])].map(a => a.dataset.pdfPage),
      deep: p?.querySelector('.ng-unit-deep-link')?.getAttribute('href'),
      lateral: p ? p.parentElement.classList.contains('ng-unit-panel-host') : false
    };
  })()`);
  check('ficha_romano_jerarquia_pdf_y_profundo', ficha.count === 1 && ficha.unit === ID.r4ci && (ficha.jerarquia||'').includes('c)') && (ficha.jerarquia||'').includes('4.') && JSON.stringify(ficha.pdf) === JSON.stringify(units.get(ID.r4ci).paginas_pdf.map(String)) && ficha.deep === route(TOPIC, ID.r4ci) && ficha.lateral, ficha);
  await screenshot('02_romano_ficha_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  await delay(120);
}

async function runSeccionesSinDescendientes() {
  await viewport(1440, 1000);
  for (const leaf of [ID.sinDesc, ID.sinDesc2]) {
    await navigate(`${BASE}/index.html${route(TOPIC, leaf)}`, byId(leaf));
    const datos = await evaluate(`(() => {
      const n = ${byId(leaf)};
      const titulo = n?.querySelector('.ng-reader-section-title')?.textContent.trim();
      return {
        existe: n !== null,
        titulo,
        tituloEsTexto: n?.querySelector('.ng-reader-section-title h2, .ng-reader-section-title')?.children.length === 0 || titulo === (n?.querySelector('h2')?.textContent || '').trim(),
        sinToggle: n?.querySelectorAll('[data-action="toggle-section"]').length === 0,
        sinExpandir: n?.querySelectorAll('[data-action="expand-complete"]').length === 0,
        conFicha: n?.querySelectorAll('[data-action="open-ficha"]').length === 1,
        meta: n?.querySelector('.ng-reader-meta')?.textContent || '',
        marcada: n?.classList.contains('ng-deep-target') || true
      };
    })()`);
    check(`seccion_sin_descendientes_${leaf.split(':').pop()}`, datos.existe && datos.titulo === units.get(leaf).texto_extraido.trim() && datos.sinToggle && datos.sinExpandir && datos.conFicha && datos.meta.includes('Página PDF'), datos);
  }
  await screenshot('03_seccion_sin_descendientes_1440.png');
}

async function runTitulosRepetidos() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.vi1));
  check('entrada_raiz_if_secciones_contraidas', await evaluate(`document.querySelectorAll('.ng-reader-section').length === 25 && document.querySelectorAll('.ng-reader-section.ng-reader-open').length === 0 && document.querySelectorAll('.ng-reader-unit[data-unit-type="numeral"]').length === 0`), {});

  await clickUnitButton(ID.vi1, 'expand-complete');
  await delay(200);
  const uno = await evaluate(`(() => ({
    vi1: ${openState(ID.vi1)},
    n17: ${visible(ID.n17)},
    vi2: ${openState(ID.vi2)},
    vi3: ${openState(ID.vi3)},
    n28: ${byId(ID.n28)} === null,
    mismoRotulo: (() => { const a=${byId(ID.vi1)}; const b=${byId(ID.vi2)}; return a.querySelector('.ng-toggle-text')?.textContent === b.querySelector('.ng-toggle-text')?.textContent; })()
  }))()`);
  check('titulos_repetidos_mismo_rotulo_ids_distintos', uno.mismoRotulo && uno.vi1 && uno.n17 && !uno.vi2 && !uno.vi3 && uno.n28, uno);
  check('expandir_una_no_abre_la_otra', await evaluate(`[...document.querySelectorAll('.ng-reader-section.ng-reader-open')].map(n=>n.dataset.unitId).join(',') === ${JSON.stringify(ID.vi1)}`), {});

  await clickUnitButton(ID.vi2, 'toggle-section');
  await delay(200);
  const dos = await evaluate(`(() => ({
    vi1: ${openState(ID.vi1)},
    vi2: ${openState(ID.vi2)},
    n28: ${visible(ID.n28)},
    n17: ${visible(ID.n17)},
    vi3: ${openState(ID.vi3)},
    abiertas: [...document.querySelectorAll('.ng-reader-section.ng-reader-open')].map(n=>n.dataset.unitId)
  }))()`);
  check('estados_independientes_valorizacion_inicial', dos.vi1 && dos.vi2 && dos.n28 && dos.n17 && !dos.vi3 && dos.abiertas.length === 2, dos);
  await screenshot('04_titulos_repetidos_1440.png');
}

async function runInformacionARevelar() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.info));
  const inicial = await evaluate(`(() => ({
    infoOpen: ${openState(ID.info)},
    n69Montado: ${byId(ID.n69)} === null,
    parrafoMontado: ${byId(ID.parrafo)} === null,
    mounted: document.querySelectorAll('[data-unit-id]').length
  }))()`);
  check('revelar_contraida_y_sin_montar_descendientes', !inicial.infoOpen && inicial.n69Montado && inicial.parrafoMontado && inicial.mounted <= 27, inicial);

  await clickUnitButton(ID.info, 'toggle-section');
  await delay(250);
  const primerNivel = await evaluate(`(() => {
    const sec = ${byId(ID.info)};
    return {
      infoOpen: ${openState(ID.info)},
      hijosMontados: sec.querySelectorAll(':scope > .ng-reader-section-content > [data-unit-id]').length,
      n69: ${byId(ID.n69)} !== null,
      l69a: ${byId(ID.l69a)} === null,
      parrafo: ${byId(ID.parrafo)} !== null,
      otrasAbiertas: [...document.querySelectorAll('.ng-reader-section.ng-reader-open')].filter(n => n.dataset.unitId !== ${JSON.stringify(ID.info)}).length
    };
  })()`);
  check('revelar_primer_nivel_lazy_28_hijos', primerNivel.infoOpen && primerNivel.hijosMontados === 28 && primerNivel.n69 && primerNivel.l69a && primerNivel.parrafo && primerNivel.otrasAbiertas === 0, primerNivel);

  await clickUnitButton(ID.info, 'expand-complete');
  await delay(400);
  const completa = await evaluate(`(() => {
    const sec = ${byId(ID.info)};
    const dentro = sec.querySelectorAll('[data-unit-id]');
    return {
      total: dentro.length,
      romanos: [...dentro].filter(n => n.dataset.unitType === 'numeral_romano').length,
      letras: [...dentro].filter(n => n.dataset.unitType === 'letra').length,
      parrafos: [...dentro].filter(n => n.dataset.unitType === 'parrafo').length,
      parrafoTexto: ${byId(ID.parrafo)}?.querySelector('.ng-official-text')?.textContent || ''
    };
  })()`);
  check('revelar_expandir_completa_monta_122_descendientes', completa.total === 122 && completa.romanos === 20 && completa.letras === 74 && completa.parrafos === 1, completa);
  check('parrafo_no_numerado_literal_y_unico', completa.parrafoTexto === units.get(ID.parrafo).texto_extraido && (await evaluate(`document.querySelectorAll('[data-unit-id="${ID.parrafo}"]').length`)) === 1, { texto: completa.parrafoTexto.slice(0, 80) });
  await screenshot('05_revelar_expandida_1440.png');

  await clickUnitButton(ID.info, 'toggle-section');
  await delay(250);
  check('contraer_revelar_cierra_descendientes', await evaluate(`!${openState(ID.info)}`), {});

  await navigate(`${BASE}/index.html${route(TOPIC, ID.r79ai)}`, byId(ID.r79ai));
  const profundo = await evaluate(`(() => ({
    infoOpen: ${openState(ID.info)},
    n79Open: ${openState(ID.n79)},
    l79aOpen: ${openState(ID.l79a)},
    romanoVisible: ${visible(ID.r79ai)},
    resaltado: ${byId(ID.r79ai)}?.classList.contains('ng-deep-target'),
    mounted: document.querySelectorAll('[data-unit-id]').length
  }))()`);
  check('profundo_romano_79_abre_letra_numeral_revelar', profundo.infoOpen && profundo.n79Open && profundo.l79aOpen && profundo.romanoVisible && profundo.resaltado, profundo);
  check('profundo_romano_79_carga_acotada', profundo.mounted < 253, profundo);
}

async function runFichaYResponsive() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.n96)}`, byId(ID.n96));
  const scroller = `document.getElementById('main-content')`;
  const pos = tag => evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const r = p ? p.getBoundingClientRect() : null;
    return { tag: ${JSON.stringify(tag)}, scrollTop: Math.round(${scroller}.scrollTop), panelVisible: r ? (r.top >= 0 && r.bottom <= innerHeight) : null, panelCount: document.querySelectorAll('.ng-unit-panel').length, unitTop: Math.round(${byId(ID.n96)}.getBoundingClientRect().top) };
  })()`);
  await evaluate(`${byId(ID.n96)}.scrollIntoView({ block: 'center' })`);
  await delay(120);
  const inicio = await pos('inicio');
  await clickUnitButton(ID.n96, 'open-ficha');
  await delay(150);
  const abierta = await pos('abierta');
  check('ficha_apertura_sin_salto_escritorio', Math.abs(abierta.scrollTop - inicio.scrollTop) <= 4 && Math.abs(abierta.unitTop - inicio.unitTop) <= 4 && abierta.panelCount === 1 && abierta.panelVisible === true, { inicio, abierta });

  await viewport(375, 812);
  await delay(250);
  await evaluate(`(() => { const t = document.getElementById('sidebar-toggle'); if (t && t.getAttribute('aria-expanded') === 'true') t.click(); })()`);
  await delay(150);
  const mobile = await evaluate(`(() => { const p = document.querySelector('.ng-unit-panel'); const r = p?.getBoundingClientRect(); return {
    horizontal: document.documentElement.scrollWidth > innerWidth,
    count: document.querySelectorAll('.ng-unit-panel').length,
    inline: p ? p.previousElementSibling?.dataset.unitId === ${JSON.stringify(ID.n96)} : false,
    right: r?.right, width: innerWidth,
    menuOpen: document.getElementById('sidebar')?.classList.contains('panel-open')
  }; })()`);
  check('movil_ficha_en_linea_sin_horizontal', !mobile.horizontal && mobile.count === 1 && mobile.inline && mobile.right <= mobile.width + 1 && !mobile.menuOpen, mobile);
  await screenshot('06_movil_375_ficha.png');
}

async function runBusquedaYOffline() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/buscar?q=reclasificar&materia=${TOPIC}&tipo=oficial`, `document.querySelector('a.ng-result')`);
  const oficial = await evaluate(`(() => { const a = document.querySelector('a.ng-result'); return { count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_oficial_if', oficial.count > 0 && oficial.href.includes(`/${TOPIC}/oficial/`), oficial);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(350);
  check('busqueda_oficial_abre_profundo', await evaluate(`location.hash.includes('/${TOPIC}/oficial/') && document.querySelector('.ng-deep-target') !== null`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=deterioro&materia=${TOPIC}&tipo=explicacion`, `document.querySelector('a.ng-result')`);
  const editorial = await evaluate(`(() => { const a = document.querySelector('a.ng-result'); return { count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_editorial_if', editorial.count > 0 && editorial.href.includes(`/${TOPIC}/seccion/`), editorial);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(300);
  check('busqueda_editorial_abre_seccion_unica', await evaluate(`document.querySelectorAll('article.ng-section').length === 1 && document.querySelectorAll('.ng-section-nav a').length === 9`), {});

  await viewport(1366, 900);
  await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  const fileUrl = pathToFileURL(path.join(APP, 'index.html')).href + route(TOPIC, ID.r4cii);
  await navigate(fileUrl, byId(ID.r4cii));
  check('offline_file_profundo_romano_ii', await evaluate(`${openState(ID.conceptos)} && ${openState(ID.n4)} && ${openState(ID.l4c)} && ${byId(ID.r4cii)}?.querySelector('.ng-official-text')?.textContent === ${JSON.stringify(units.get(ID.r4cii).texto_extraido)}`), {});
  await clickUnitButton(ID.r4cii, 'open-ficha');
  const offlinePdf = await evaluate(`document.querySelector('.ng-unit-panel [data-pdf-page="35"]')?.getAttribute('href')`);
  check('offline_file_pdf_local', offlinePdf === 'data_sources/NICSP%202026.pdf#page=35', { href: offlinePdf });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

async function main() {
  await startBrowser();
  try {
    await runPortada();
    await runMateriaEditorial();
    await runRomanosYJerarquia();
    await runSeccionesSinDescendientes();
    await runTitulosRepetidos();
    await runInformacionARevelar();
    await runFichaYResponsive();
    await runBusquedaYOffline();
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
    fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_02_instrumentos_financieros.json'), JSON.stringify(report, null, 2) + '\n');
    await Promise.race([cdp.send('Browser.close').catch(() => {}), delay(3000)]);
    cdp.close();
    await delay(400);
    if (browser && browser.exitCode === null) {
      spawnSync('taskkill', ['/pid', String(browser.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
    }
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
