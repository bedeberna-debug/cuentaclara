#!/usr/bin/env node
/* Pruebas reales del lector jerárquico del lote 01, sin dependencias externas.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7317 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn, spawnSync } = require('child_process');
const { pathToFileURL } = require('url');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_7');
const PROFILE = path.join(CONTROLS, '.perfil_edge_7');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:7317';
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

const ID = {
  root: 'cgr-resolucion-1-2026:acapite:marco-conceptual',
  alcance: 'cgr-resolucion-1-2026:seccion:marco-conceptual:alcance',
  objetivo: 'cgr-resolucion-1-2026:seccion:marco-conceptual:objetivo-de-la-informacion-financiera',
  n1: 'cgr-resolucion-1-2026:numeral:marco-conceptual:1',
  n7: 'cgr-resolucion-1-2026:numeral:marco-conceptual:7',
  k7: 'cgr-resolucion-1-2026:letra:marco-conceptual:7:k'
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
  await cdp.send('Page.navigate', { url });
  const deadline = Date.now() + 20000;
  let lastError;
  while (Date.now() < deadline) {
    try {
      if (await evaluate(`document.readyState === 'complete' && Boolean(${readyExpression})`)) {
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
  screenshots.push({ archivo: `controles/visuales_7/${name}`, bytes });
  check(`captura_${name}`, bytes > 10000, { bytes });
}

const byId = id => `document.querySelector('[data-unit-id="${id}"]')`;
const visible = id => `(() => { const n=${byId(id)}; return Boolean(n && !n.closest('[hidden]')); })()`;
const openState = id => `Boolean(${byId(id)}?.classList.contains('ng-reader-open'))`;

async function clickUnitButton(id, action) {
  return evaluate(`(() => { const n=${byId(id)}; const b=n?.querySelector('[data-action="${action}"]'); if(!b) return false; b.click(); return true; })()`);
}

async function runMapa7A() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa`, `document.querySelectorAll('.ng-group').length>0`);
  const mapa = await evaluate(`(() => ({
    grupos: document.querySelectorAll('.ng-group').length,
    orientacionAusente: !document.getElementById('grupo-orientacion') && !document.querySelector('.ng-groups').textContent.includes('Orientación y documento'),
    sinAccesoEstructural: !document.body.textContent.includes('Abrir acceso estructural'),
    sinPrimeraUnidad: !document.body.textContent.includes('Abrir la primera unidad oficial'),
    marcoAccesible: Boolean(document.querySelector('a.ng-topic-link[href*="/marco-conceptual"]')),
    contadores: [...document.querySelectorAll('.ng-coverage dd')].map(n => n.textContent)
  }))()`);
  check('mapa_orientacion_ausente', mapa.grupos === 5 && mapa.orientacionAusente, mapa);
  check('mapa_sin_accesos_estructurales', mapa.sinAccesoEstructural && mapa.sinPrimeraUnidad, mapa);
  check('mapa_marco_conceptual_accesible', mapa.marcoAccesible, mapa);
  await screenshot('00_mapa_1440.png');

  await navigate(`${BASE}/index.html#/normativa/materia/capitulo-1`, `document.querySelector('.ng-group-index')`);
  const idx = await evaluate(`(() => ({
    titulo: document.querySelector('h1')?.textContent || '',
    indice: document.querySelectorAll('.ng-group-index .ng-topic-link').length,
    sinFichaMateria: !document.querySelector('.ng-pending-panel') && !document.body.textContent.includes('Abrir la primera unidad oficial') && !document.body.textContent.includes('Explicación pendiente'),
    sinUnidadFicticia: !document.querySelector('[data-unit-id]')
  }))()`);
  check('capitulo_indice_sin_materia_ficticia', idx.indice >= 1 && idx.titulo.includes('Capítulo I') && idx.sinFichaMateria && idx.sinUnidadFicticia, idx);
  await evaluate(`document.querySelector('.ng-group-index a.ng-topic-link').click()`);
  await delay(300);
  check('capitulo_indice_navega_a_materia_real', await evaluate(`location.hash === '#/normativa/materia/marco-conceptual' && document.querySelector('.ng-topic-header') !== null`), {});

  await navigate(`${BASE}/index.html#/normativa/materia/capitulo-1/oficial/${encodeURIComponent('cgr-resolucion-1-2026:capitulo:1')}`, `document.querySelector('.ng-group-index')`);
  check('ruta_antigua_primera_unidad_a_indice', await evaluate(`!document.querySelector('[data-unit-id]') && !document.querySelector('.ng-official-reader') && document.body.textContent.includes('encabezado estructural')`), {});

  await navigate(`${BASE}/index.html#/normativa/materia/capitulo-2`, `document.querySelector('.ng-group-index')`);
  check('capitulo_2_lista_materias_reales', await evaluate(`document.querySelectorAll('.ng-group-index .ng-topic-link').length >= 25`), {});

  await navigate(`${BASE}/index.html#/normativa/materia/orientacion-documento`, `location.hash === '#/normativa'`);
  check('orientacion_redirige_al_mapa', await evaluate(`location.hash === '#/normativa' && document.querySelectorAll('.ng-group').length === 5`), {});

  await navigate(`${BASE}/index.html#/normativa/materia/orientacion-documento/oficial/${encodeURIComponent('cgr-resolucion-1-2026:componente:resolucion')}`, `document.querySelector('.ng-official-reader')`);
  const prel = await evaluate(`(() => ({
    eyebrow: document.querySelector('.ng-eyebrow')?.textContent || '',
    sinEstadoMateria: !document.querySelector('.ng-topic-header .ng-status'),
    lector: document.querySelectorAll('.ng-official-reader').length,
    unidadMarcada: document.querySelector('.ng-deep-target') !== null
  }))()`);
  check('preliminar_lector_sin_materia_ficticia', prel.lector === 1 && prel.sinEstadoMateria && prel.eyebrow.includes('Documento preliminar') && prel.unidadMarcada, prel);
}

async function runLector7A() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route('marco-conceptual', ID.k7)}`, byId(ID.k7));
  const ruido = await evaluate(`(() => ({
    paginas: document.querySelectorAll('.ng-reader-page').length,
    badgesEnUnidades: document.querySelectorAll('.ng-reader-unit .ng-kind, .ng-reader-section .ng-kind').length,
    badgeGeneral: document.querySelectorAll('.ng-reader-header .ng-kind').length
  }))()`);
  check('lector_sin_leyenda_repetida_texto_oficial', ruido.badgesEnUnidades === 0 && ruido.badgeGeneral === 1, ruido);
  check('lector_sin_paginas_debajo_del_texto', ruido.paginas === 0, ruido);
  const leyenda = await evaluate(`(() => {const l = document.querySelector('.ng-reader-legend');return { presente: Boolean(l), items: l ? l.querySelectorAll('.ng-reader-legend-item').length : 0, visible: l ? Boolean(l.offsetParent) : false };})()`);
  check('lector_leyenda_superior_accesible', leyenda.presente && leyenda.items === 3 && leyenda.visible, leyenda);
  const iconos = await evaluate(`(() => {
    const bad = [];
    document.querySelectorAll('[data-action="open-ficha"],[data-action="expand-complete"],[data-action="toggle-children"]').forEach(b => {
      if (!b.querySelector('svg.ng-icon')) bad.push('sin-svg:' + b.dataset.action);
      if (!b.getAttribute('aria-label')) bad.push('sin-aria-label:' + b.dataset.action);
      if (!b.getAttribute('title')) bad.push('sin-title:' + b.dataset.action);
      if (b.textContent.trim() && b.dataset.action !== 'toggle-children') bad.push('texto-visible:' + b.dataset.action);
    });
    return bad;
  })()`);
  check('lector_controles_iconos_accesibles', iconos.length === 0, { problemas: iconos });
  const rail = await evaluate(`(() => {
    const unidad = ${byId(ID.n7)};
    const fila = unidad?.querySelector(':scope > .ng-reader-unit-row');
    const carril = fila?.querySelector(':scope > .ng-reader-rail');
    return { fila: Boolean(fila), carril: Boolean(carril), textoPrincipal: fila ? fila.querySelector(':scope > .ng-official-text') !== null : false };
  })()`);
  check('lector_unidades_con_carril_lateral', rail.fila && rail.carril && rail.textoPrincipal, rail);
  const caja = await evaluate(`(() => {
    const t = ${byId(ID.alcance)}.querySelector('[data-action="toggle-section"] .ng-toggle-box');
    const r = t?.getBoundingClientRect();
    const glyph = t ? getComputedStyle(t, '::after').content : '';
    return { caja: Boolean(t), w: Math.round(r?.width || 0), h: Math.round(r?.height || 0), glyph };
  })()`);
  check('selector_seccion_recuadro_mas', caja.caja && caja.w >= 20 && caja.w <= 30 && caja.h >= 20 && caja.h <= 30 && caja.glyph.includes('+'), caja);
  await clickUnitButton(ID.alcance, 'toggle-section');
  const glyphAbierto = await evaluate(`getComputedStyle(${byId(ID.alcance)}.querySelector('.ng-toggle-box'), '::after').content`);
  check('selector_abierto_muestra_menos', glyphAbierto.includes('\u2212'), { glyph: glyphAbierto });
  await clickUnitButton(ID.alcance, 'toggle-section');
  const botonMateria = await evaluate(`(() => {
    const a = document.querySelector('aside .ng-index-official');
    const cs = a ? getComputedStyle(a) : null;
    return { presente: Boolean(a), borde: cs ? cs.borderTopWidth : '0', ancho: Math.round(a?.getBoundingClientRect().width || 0) };
  })()`);
  check('volver_a_la_materia_en_recuadro', botonMateria.presente && botonMateria.borde !== '0px' && botonMateria.ancho > 200, botonMateria);
}

async function runFicha7A() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route('marco-conceptual', ID.root)}`, byId(ID.alcance));
  await clickUnitButton(ID.objetivo, 'toggle-section');
  await clickUnitButton(ID.objetivo, 'expand-complete');
  await delay(150);
  const scroller = `document.getElementById('main-content')`;
  const pos = tag => evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const r = p ? p.getBoundingClientRect() : null;
    return { tag: ${'`'}${tag}${'`'}, scrollTop: Math.round(${scroller}.scrollTop), panelTop: r ? Math.round(r.top) : null, panelBottom: r ? Math.round(r.bottom) : null, panelVisible: r ? (r.top >= 0 && r.bottom <= innerHeight) : null, panelCount: document.querySelectorAll('.ng-unit-panel').length, unitTop: Math.round(${byId(ID.n7)}.getBoundingClientRect().top) };
  })()`);

  await evaluate(`${byId(ID.alcance)}.scrollIntoView({ block: 'center' })`);
  await delay(120);
  const inicio = await pos('inicio');
  await clickUnitButton(ID.alcance, 'open-ficha');
  await delay(150);
  const abierta = await pos('abierta');
  check('ficha_apertura_conserva_posicion', Math.abs(abierta.scrollTop - inicio.scrollTop) <= 4 && Math.abs(abierta.unitTop - inicio.unitTop) <= 4, { inicio, abierta });
  check('ficha_panel_visible_y_unico', abierta.panelCount === 1 && abierta.panelVisible === true, abierta);

  await evaluate(`${scroller}.scrollBy(0, 600)`);
  await delay(120);
  const baja = await pos('baja');
  check('ficha_acompana_scroll_sticky', Math.abs(baja.scrollTop - (inicio.scrollTop + 600)) <= 6 && baja.panelVisible === true, baja);

  await clickUnitButton(ID.n7, 'open-ficha');
  await delay(150);
  const cambio = await pos('cambio');
  check('ficha_cambio_sin_salto', Math.abs(cambio.scrollTop - baja.scrollTop) <= 4 && cambio.panelCount === 1 && cambio.panelVisible === true, { baja, cambio });

  const inObjetivo = id => {
    let current = units.get(id);
    while (current) {
      if (current.id === ID.objetivo) return true;
      current = units.get(current.padre_id);
    }
    return false;
  };
  const refUnit = (() => {
    let best = null;
    let bestCount = -1;
    for (const id of topics.get('marco-conceptual').unidades_oficiales) {
      if (!inObjetivo(id)) continue;
      const c = normativa.referencias_internas.filter(r => r.unidad_origen_id === id || r.unidad_destino_id === id).length;
      if (c > bestCount) { bestCount = c; best = id; }
    }
    return best || ID.n7;
  })();
  await viewport(1440, 520);
  await delay(200);
  await clickUnitButton(refUnit, 'open-ficha');
  await delay(150);
  const overflow = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const cs = p ? getComputedStyle(p) : null;
    const puedeDesplazar = p ? (p.scrollTop = 20, p.scrollTop === 20) : false;
    return { overflowY: cs ? cs.overflowY : null, scrollInterno: p ? p.scrollHeight > p.clientHeight : false, desplaza: puedeDesplazar, altoPanel: p ? Math.round(p.getBoundingClientRect().height) : 0, altoViewport: innerHeight };
  })()`);
  check('ficha_scroll_interno_escritorio', overflow.overflowY === 'auto' && overflow.scrollInterno && overflow.desplaza && overflow.altoPanel <= overflow.altoViewport - 20, overflow);
  await viewport(1440, 1000);
  await delay(200);

  const preCierre = await pos('preCierre');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  await delay(150);
  const cerrada = await pos('cerrada');
  check('ficha_cierre_conserva_posicion_aprox', Math.abs(cerrada.scrollTop - preCierre.scrollTop) <= 80 && cerrada.panelCount === 0, { preCierre, cerrada });
  check('ficha_cierre_devuelve_foco_al_opener', await evaluate(`document.activeElement === ${byId(refUnit)}?.querySelector('[data-action="open-ficha"]')`), {});

  await clickUnitButton(ID.n7, 'open-ficha');
  await delay(120);
  await viewport(1000, 900);
  await delay(250);
  const estrecho = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const cs = p ? getComputedStyle(p) : null;
    return { count: document.querySelectorAll('.ng-unit-panel').length, inline: p ? p.previousElementSibling?.dataset.unitId === ${JSON.stringify(ID.n7)} : false, position: cs ? cs.position : null, scrollTop: Math.round(${scroller}.scrollTop) };
  })()`);
  check('resize_a_estrecho_conserva_ficha_unica_inline', estrecho.count === 1 && estrecho.inline && estrecho.position === 'static', estrecho);
  await viewport(1440, 1000);
  await delay(250);
  const vuelta = await evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    return { count: document.querySelectorAll('.ng-unit-panel').length, lateral: p ? p.parentElement.classList.contains('ng-unit-panel-host') : false, position: p ? getComputedStyle(p).position : null, scrollTop: Math.round(${scroller}.scrollTop) };
  })()`);
  check('resize_a_escritorio_vuelve_a_lateral', vuelta.count === 1 && vuelta.lateral && vuelta.position === 'sticky', vuelta);
  await screenshot('06_ficha_secuencia_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  await delay(120);
}

async function runSecciones7B() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/materia/marco-conceptual`, `document.querySelector('.ng-section-nav a')`);

  const quick = await evaluate(`(() => {
    const q = document.querySelector('.ng-topic-header .ng-official-quick');
    const titulo = document.querySelector('.ng-topic-header h1');
    const qr = q ? q.getBoundingClientRect() : null;
    const tr = titulo ? titulo.getBoundingClientRect() : null;
    return {
      presente: Boolean(q),
      href: q ? q.getAttribute('href') : null,
      texto: q ? q.textContent.trim() : null,
      enAside: Boolean(document.querySelector('.ng-topic-layout aside a[href*="/oficial/"]')),
      alCostadoTitulo: Boolean(qr && tr && qr.top < tr.bottom && qr.left >= tr.left)
    };
  })()`);
  check('mapa_selector_oficial_al_costado_del_titulo', quick.presente && quick.texto === 'Lectura oficial segmentada' && (quick.href || '').includes('/oficial/') && !quick.enAside && quick.alCostadoTitulo, quick);

  const historyBefore = await evaluate('history.length');
  await evaluate(`document.getElementById('main-content').scrollTo(0, 600)`);
  await delay(150);
  const antes = await evaluate(`(() => ({ scrollTop: Math.round(document.getElementById('main-content').scrollTop), activa: document.querySelector('.ng-section-nav a.active')?.dataset.sectionId, articulo: document.querySelector('article.ng-section')?.id, secciones: document.querySelectorAll('article.ng-section').length }))()`);
  await evaluate(`document.querySelectorAll('.ng-section-nav a')[2].click()`);
  await delay(300);
  const despues = await evaluate(`(() => ({ scrollTop: Math.round(document.getElementById('main-content').scrollTop), activa: document.querySelector('.ng-section-nav a.active')?.dataset.sectionId, articulo: document.querySelector('article.ng-section')?.id, secciones: document.querySelectorAll('article.ng-section').length, hash: location.hash, hashActualizado: location.hash.includes('/seccion/'), historial: history.length, ariaCurrent: document.querySelector('.ng-section-nav a[aria-current]')?.dataset.sectionId, enlaceOpuesto: document.querySelector('.ng-section-nav a.active')?.getAttribute('href') }))()`);
  check('seccion_cambio_sin_salto', Math.abs(despues.scrollTop - antes.scrollTop) <= 4 && despues.activa !== antes.activa && despues.articulo === despues.activa && despues.secciones === 1 && (despues.enlaceOpuesto || '').includes(despues.activa), { antes, despues });
  check('seccion_hash_e_historial', despues.hashActualizado && despues.historial === historyBefore + 1 && despues.ariaCurrent === despues.activa, despues);

  await evaluate(`document.querySelectorAll('.ng-section-nav a')[4].click()`);
  await delay(300);
  const tercera = await evaluate(`(() => {
    const scroller = document.getElementById('main-content');
    const maxScroll = Math.round(scroller.scrollHeight - scroller.clientHeight);
    return { scrollTop: Math.round(scroller.scrollTop), esperado: Math.min(600, maxScroll), maxScroll, activa: document.querySelector('.ng-section-nav a.active')?.dataset.sectionId, articulo: document.querySelector('article.ng-section')?.id };
  })()`);
  check('seccion_navegacion_continua', Math.abs(tercera.scrollTop - tercera.esperado) <= 4 && tercera.activa !== despues.activa && tercera.articulo === tercera.activa, { despues, tercera });

  const desp = await evaluate(`(() => {
    const detalles = [...document.querySelectorAll('article.ng-section .ng-official-sources details')];
    const primer = detalles[0] || null;
    return {
      total: detalles.length,
      cerrados: detalles.filter(d => !d.open).length,
      resumen: primer ? primer.querySelector('.ng-sources-summary h3')?.textContent : null,
      cuenta: primer ? primer.querySelector('.ng-sources-count')?.textContent : null,
      enlaces: primer ? primer.querySelectorAll('.ng-source-link').length : 0,
      visiblesCerrado: primer ? [...primer.querySelectorAll('.ng-source-link')].every(a => typeof a.checkVisibility === 'function' ? !a.checkVisibility() : a.offsetParent === null) : false
    };
  })()`);
  check('seccion_conexiones_en_desplegable', desp.total >= 1 && desp.cerrados === desp.total && Boolean(desp.resumen) && desp.enlaces > 0 && desp.visiblesCerrado, desp);

  await evaluate(`document.querySelector('article.ng-section .ng-official-sources summary').click()`);
  await delay(200);
  check('seccion_desplegable_abre_conexiones', await evaluate(`(() => { const d = document.querySelector('article.ng-section .ng-official-sources details'); return d.open && d.querySelectorAll('.ng-source-link').length > 0 && [...d.querySelectorAll('.ng-source-link')].some(a => a.getClientRects().length > 0); })()`), {});

  await screenshot('07_secciones_desplegable_1440.png');
}

async function runHttp() {
  await cdp.send('Page.navigate', { url: 'about:blank' });
  await delay(250);
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route('marco-conceptual', ID.k7)}`, byId(ID.k7));
  const deep = await evaluate(`(() => {
    const sections=[...document.querySelectorAll('.ng-reader-section')];
    const openSections=sections.filter(n=>n.classList.contains('ng-reader-open'));
    const target=${byId(ID.k7)};
    return {
      totalSections:sections.length,
      openSections:openSections.map(n=>n.dataset.unitId),
      mounted:document.querySelectorAll('[data-unit-id]').length,
      targetExists:Boolean(target), targetClass:target?.className || '',
      focused:document.activeElement===target,
      targetText:target?.querySelector('.ng-official-text')?.textContent || '',
      numeral7Open:${openState(ID.n7)},
      objectiveOpen:${openState(ID.objetivo)},
      otherOpenNumerals:[...document.querySelectorAll('.ng-reader-unit[data-unit-type="numeral"].ng-reader-open')].map(n=>n.dataset.unitId).filter(id=>id!==${JSON.stringify(ID.n7)}),
      selector:document.querySelectorAll('.ng-unit-select').length,
      contextButtons:${byId(ID.root)}?.querySelectorAll('[data-action="toggle-children"], .ng-reader-children').length,
      letterCount:[...document.querySelectorAll('[data-unit-type="letra"]')].filter(n=>n.dataset.unitId.includes(':7:')).length
    };
  })()`);
  check('profundo_k_abre_solo_ancestros', deep.targetExists && deep.objectiveOpen && deep.numeral7Open && deep.openSections.length === 1 && deep.openSections[0] === ID.objetivo && deep.otherOpenNumerals.length === 0, deep);
  check('profundo_k_resaltado_y_foco', deep.targetClass.includes('ng-deep-target') && deep.focused, deep);
  check('profundo_k_texto_literal', deep.targetText === units.get(ID.k7).texto_extraido, { esperado: units.get(ID.k7).texto_extraido, visible: deep.targetText });
  check('jerarquia_letras_a_k', deep.letterCount === 11, { letras: deep.letterCount });
  check('sin_selector_unitario_y_sin_raiz_desplegable', deep.selector === 0 && deep.contextButtons === 0, deep);
  check('carga_acotada_materia', deep.mounted < topics.get('marco-conceptual').unidades_oficiales.length && deep.mounted < 201, deep);

  const historyBefore = await evaluate('history.length');
  await clickUnitButton(ID.alcance, 'toggle-section');
  check('expandir_seccion_muestra_numerales', await evaluate(`${visible(ID.n1)} && ${openState(ID.alcance)} && ${openState(ID.objetivo)}`), {});
  check('numeral_sin_hijos_sin_boton_vacio', await evaluate(`${byId(ID.n1)}?.querySelectorAll('[data-action="toggle-children"]').length === 0`), {});
  check('texto_numeral_1_literal', await evaluate(`${byId(ID.n1)}?.querySelector('.ng-official-text')?.textContent === ${JSON.stringify(units.get(ID.n1).texto_extraido)}`), {});
  check('abrir_alcance_no_abre_otras_secciones', (await evaluate(`[...document.querySelectorAll('.ng-reader-section.ng-reader-open')].map(n=>n.dataset.unitId)`)).length === 2, {});

  await clickUnitButton(ID.objetivo, 'toggle-section');
  await clickUnitButton(ID.objetivo, 'expand-complete');
  const complete = await evaluate(`(() => {
    const section=${byId(ID.objetivo)};
    const parents=[...section.querySelectorAll('[data-unit-type="numeral"]')].filter(n=>n.querySelector('.ng-reader-children'));
    return { total:parents.length, open:parents.filter(n=>n.classList.contains('ng-reader-open')).length, letters:section.querySelectorAll('[data-unit-type="letra"]').length };
  })()`);
  check('expandir_seccion_completa', complete.total > 0 && complete.total === complete.open && complete.letters >= 11, complete);
  await clickUnitButton(ID.objetivo, 'toggle-section');
  check('contraer_seccion_cierra_descendientes', await evaluate(`!${openState(ID.objetivo)} && !${openState(ID.n7)}`), {});
  await clickUnitButton(ID.objetivo, 'toggle-section');
  check('reapertura_estado_limpio', await evaluate(`${openState(ID.objetivo)} && !${openState(ID.n7)}`), {});
  await clickUnitButton(ID.n7, 'toggle-children');
  check('expandir_solo_letras_numeral_7', await evaluate(`${openState(ID.n7)} && ${openState(ID.objetivo)} && ${openState(ID.alcance)} && [...document.querySelectorAll('.ng-reader-unit[data-unit-type="numeral"].ng-reader-open')].every(n=>n.dataset.unitId===${JSON.stringify(ID.n7)})`), {});
  await clickUnitButton(ID.n7, 'toggle-children');
  check('contraer_solo_letras_numeral_7', await evaluate(`!${openState(ID.n7)} && ${openState(ID.objetivo)}`), {});
  await clickUnitButton(ID.n7, 'toggle-children');

  const beforePanel = await evaluate(`({objetivo:${openState(ID.objetivo)},n7:${openState(ID.n7)},alcance:${openState(ID.alcance)}})`);
  await clickUnitButton(ID.n7, 'open-ficha');
  const panel = await evaluate(`(() => {
    const p=document.querySelector('.ng-unit-panel');
    return { count:document.querySelectorAll('.ng-unit-panel').length, unit:p?.dataset.unitPanel,
      pdf:[...p?.querySelectorAll('[data-pdf-page]')||[]].map(a=>({href:a.getAttribute('href'),page:a.dataset.pdfPage})),
      deep:p?.querySelector('.ng-unit-deep-link')?.getAttribute('href'),
      refs:Boolean(p?.querySelector('.ng-references')), focus:p?.contains(document.activeElement),
      state:{objetivo:${openState(ID.objetivo)},n7:${openState(ID.n7)},alcance:${openState(ID.alcance)}} };
  })()`);
  const expectedPdf = units.get(ID.n7).paginas_pdf.map(page => `data_sources/NICSP%202026.pdf#page=${page}`);
  check('ficha_unidad_correcta_y_unica', panel.count === 1 && panel.unit === ID.n7 && panel.refs && panel.focus, panel);
  check('ficha_pdf_y_profundo', JSON.stringify(panel.pdf.map(item => item.href)) === JSON.stringify(expectedPdf) && panel.deep === route('marco-conceptual', ID.n7), panel);
  check('ficha_no_altera_expansiones', JSON.stringify(panel.state) === JSON.stringify(beforePanel), { antes: beforePanel, despues: panel.state });
  check('panel_lateral_en_escritorio_1440', await evaluate(`document.querySelector('.ng-unit-panel')?.parentElement?.classList.contains('ng-unit-panel-host')`), {});
  await screenshot('01_profundo_ficha_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  check('cerrar_ficha_devuelve_foco', await evaluate(`document.activeElement===${byId(ID.n7)}?.querySelector('[data-action="open-ficha"]') && document.querySelectorAll('.ng-unit-panel').length===0`), {});
  check('expansiones_sin_historial', await evaluate(`history.length === ${historyBefore}`), { antes: historyBefore, despues: await evaluate('history.length') });

  await viewport(1024, 900);
  await clickUnitButton(ID.n7, 'open-ficha');
  check('redimension_conserva_estados_y_ficha', await evaluate(`${openState(ID.objetivo)} && ${openState(ID.n7)} && document.querySelectorAll('.ng-unit-panel').length===1`), {});
  check('panel_en_linea_en_1024', await evaluate(`document.querySelector('.ng-unit-panel')?.previousElementSibling?.dataset.unitId===${JSON.stringify(ID.n7)} && document.querySelector('.ng-official-reader').getBoundingClientRect().width>500`), {});
  await screenshot('02_ficha_1024.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);

  await evaluate(`${byId(ID.alcance)}?.querySelector('[data-action="toggle-section"]').focus()`);
  const alcanceWasOpen = await evaluate(openState(ID.alcance));
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', text: '\r', unmodifiedText: '\r', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
  await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
  await delay(100);
  check('teclado_enter_alterna_seccion', await evaluate(openState(ID.alcance)) === !alcanceWasOpen, {});
  check('foco_visible_en_control_teclado', await evaluate(`document.activeElement===${byId(ID.alcance)}?.querySelector('[data-action="toggle-section"]') && document.activeElement.matches(':focus-visible')`), {});
  const sizes = await evaluate(`[...document.querySelectorAll('.ng-reader-section-toggle,.ng-reader-action,[data-action="expand-complete"],[data-action="toggle-children"]')].filter(b=>b.getClientRects().length).map(b=>({name:b.getAttribute('aria-label')||b.textContent.trim(),w:b.getBoundingClientRect().width,h:b.getBoundingClientRect().height}))`);
  check('objetivos_tactiles_44', sizes.length > 0 && sizes.every(x => x.w >= 20 && x.h >= 20), { insuficientes: sizes.filter(x => x.w < 20 || x.h < 20) });
  const compactos = await evaluate(`[...document.querySelectorAll('.ng-reader-action,.ng-toggle-box')].filter(b=>b.getClientRects().length).map(b=>Math.round(b.getBoundingClientRect().width))`);
  check('lector_controles_compactos', compactos.length > 0 && [...new Set(compactos)].every(w => w >= 20 && w <= 34), { tamanos: [...new Set(compactos)] });
  await evaluate(`document.querySelector('[data-action="collapse-all"]').click()`);
  check('contraer_todo', await evaluate(`[...document.querySelectorAll('.ng-reader-open')].length===0`), {});
  check('contraer_todo_sin_historial', await evaluate(`history.length === ${historyBefore}`), {});

  await navigate(`${BASE}/index.html${route('marco-conceptual', ID.root)}`, byId(ID.alcance));
  check('entrada_raiz_secciones_contraidas', await evaluate(`document.querySelectorAll('.ng-reader-section').length>0 && document.querySelectorAll('.ng-reader-section.ng-reader-open').length===0 && document.querySelectorAll('.ng-reader-unit[data-unit-type="numeral"]').length===0`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=devengo&materia=marco-conceptual&tipo=oficial`, `document.querySelector('a.ng-result')`);
  const search = await evaluate(`(() => {const a=document.querySelector('a.ng-result');return {count:document.querySelectorAll('a.ng-result').length,href:a?.getAttribute('href')};})()`);
  check('busqueda_oficial_marco', search.count > 0 && search.href?.includes('/marco-conceptual/oficial/'), search);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(350);
  check('busqueda_abre_destino_oficial', await evaluate(`location.hash.includes('/marco-conceptual/oficial/') && document.querySelectorAll('.ng-reader-section.ng-reader-open').length===1 && document.querySelector('.ng-deep-target')!==null`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=devengo&materia=marco-conceptual&tipo=explicacion`, `document.querySelector('a.ng-result')`);
  check('busqueda_editorial_marco', await evaluate(`document.querySelectorAll('a.ng-result').length>0 && document.querySelector('a.ng-result').getAttribute('href').includes('/marco-conceptual/seccion/')`), {});
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(250);
  check('navegacion_secciones_explicativas', await evaluate(`document.querySelectorAll('[data-section-id]').length===13 && document.querySelectorAll('article.ng-section').length===1`), {});

  const ref = normativa.referencias_internas.find(item => item.id === 'REF-00189');
  await navigate(`${BASE}/index.html${route('impuestos', ref.unidad_origen_id)}`, byId(ref.unidad_origen_id));
  await clickUnitButton(ref.unidad_origen_id, 'open-ficha');
  check('referencia_interna_disponible_en_ficha', await evaluate(`document.querySelector('[data-reference-id="REF-00189"]')!==null`), {});
  await evaluate(`document.querySelector('[data-reference-id="REF-00189"]').click()`);
  await delay(350);
  check('referencia_entre_materias_destino_exacto', await evaluate(`location.hash===${JSON.stringify(route('estimaciones-contables', ref.unidad_destino_id))} && ${byId(ref.unidad_destino_id)}!==null && document.querySelector('.ng-deep-target')!==null`), {});

  for (const pilot of ['errores', 'estimaciones-contables', 'politicas-contables']) {
    const unitId = topics.get(pilot).unidades_oficiales.find(id => units.get(id).tipo === 'numeral');
    await navigate(`${BASE}/index.html${route(pilot, unitId)}`, byId(unitId));
    check(`piloto_lector_${pilot}`, await evaluate(`${byId(unitId)}?.querySelector('.ng-official-text')?.textContent === ${JSON.stringify(units.get(unitId).texto_extraido)} && document.querySelectorAll('.ng-unit-select').length===0`), {});
  }

  await viewport(375, 812);
  await evaluate(`(() => {const t=document.getElementById('sidebar-toggle');if(t.getAttribute('aria-expanded')==='true')t.click();})()`);
  await navigate(`${BASE}/index.html${route('marco-conceptual', ID.k7)}`, byId(ID.k7));
  await clickUnitButton(ID.n7, 'open-ficha');
  const mobile = await evaluate(`(() => {const p=document.querySelector('.ng-unit-panel');const r=p?.getBoundingClientRect();return {
    horizontal:document.documentElement.scrollWidth>innerWidth, count:document.querySelectorAll('.ng-unit-panel').length,
    inline:p?.previousElementSibling?.dataset.unitId===${JSON.stringify(ID.n7)}, right:r?.right, width:innerWidth,
    menuOpen:document.getElementById('sidebar').classList.contains('panel-open'),
    nested:[...document.querySelectorAll('.ng-reader-section-content,.ng-reader-children,.ng-unit-panel')].filter(n=>['auto','scroll'].includes(getComputedStyle(n).overflowY)).length
  };})()`);
  check('movil_375_sin_horizontal_ni_scroll_anidado', !mobile.horizontal && !mobile.menuOpen && mobile.nested === 0, mobile);
  check('movil_ficha_en_linea', mobile.count === 1 && mobile.inline && mobile.right <= mobile.width + 1, mobile);
  await screenshot('03_movil_375_ficha.png');
  await viewport(768, 900);
  check('estrecho_768_conserva_ficha_y_estados', await evaluate(`document.documentElement.scrollWidth<=innerWidth && ${openState(ID.n7)} && document.querySelectorAll('.ng-unit-panel').length===1`), {});
  await screenshot('04_estrecho_768_ficha.png');
  await viewport(1440, 1000);
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  await screenshot('05_lectura_1440.png');
}

async function runFileOffline() {
  await viewport(1366, 900);
  await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  const fileUrl = pathToFileURL(path.join(APP, 'index.html')).href + route('marco-conceptual', ID.k7);
  await navigate(fileUrl, byId(ID.k7));
  check('offline_file_profundo', await evaluate(`${openState(ID.objetivo)} && ${openState(ID.n7)} && ${byId(ID.k7)}?.querySelector('.ng-official-text')?.textContent===${JSON.stringify(units.get(ID.k7).texto_extraido)}`), {});
  await clickUnitButton(ID.n7, 'open-ficha');
  const offlinePdf = await evaluate(`document.querySelector('.ng-unit-panel [data-pdf-page="17"]')?.getAttribute('href')`);
  check('offline_file_pdf_local', offlinePdf === 'data_sources/NICSP%202026.pdf#page=17', { href: offlinePdf });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

async function main() {
  await startBrowser();
  try {
    await runMapa7A();
    await runLector7A();
    await runSecciones7B();
    await runHttp();
    await runFicha7A();
    await runFileOffline();
  } finally {
    const resources = await evaluate(`performance.getEntriesByType('resource').length`).catch(() => 0);
    check('consola_sin_errores', consoleErrors.length === 0, { errores: consoleErrors });
    check('recursos_sin_404', httpErrors.length === 0, { errores: httpErrors });
    const report = {
      estado: results.every(item => item.resultado === 'superado') ? 'superado' : 'fallido',
      resultado_general: results.every(item => item.resultado === 'superado') ? 'superado' : 'fallido',
      base_http: BASE,
      navegador: 'Microsoft Edge headless mediante Chrome DevTools Protocol',
      pruebas: results,
      total: results.length,
      superados: results.filter(item => item.resultado === 'superado').length,
      fallidos: results.filter(item => item.resultado === 'fallido').length,
      errores_consola: consoleErrors,
      errores_http: httpErrors,
      capturas: screenshots,
      recursos_ultima_pagina: resources,
      viewports: [375, 768, 1024, 1440]
    };
    fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_01_marco_conceptual.json'), JSON.stringify(report, null, 2) + '\n');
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
