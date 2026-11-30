#!/usr/bin/env node
/* Pruebas reales del lector y del contenido editorial del lote 03
   (Bienes de Uso), sin dependencias externas.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn, spawnSync } = require('child_process');
const { pathToFileURL } = require('url');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const SHOTS = path.join(CONTROLS, 'visuales_9');
const PROFILE = path.join(CONTROLS, '.perfil_edge_9');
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
let browserPort;
let navCounter = 0;

const TOPIC = 'bienes-de-uso';
const P = 'cgr-resolucion-1-2026';
const ID = {
  root: `${P}:acapite:bienes-de-uso`,
  especiales: `${P}:seccion:bienes-de-uso:bienes-de-uso-especiales`,
  vpost: `${P}:seccion:bienes-de-uso:valorizacion-posterior`,
  n80: `${P}:numeral:bienes-de-uso:80`,
  l80e: `${P}:letra:bienes-de-uso:80:e`,
  r80ei: `${P}:romano:bienes-de-uso:80:e:i`,
  r80eii: `${P}:romano:bienes-de-uso:80:e:ii`,
  r80eiii: `${P}:romano:bienes-de-uso:80:e:iii`,
  r80eiv: `${P}:romano:bienes-de-uso:80:e:iv`,
  r80ev: `${P}:romano:bienes-de-uso:80:e:v`,
  r80evi: `${P}:romano:bienes-de-uso:80:e:vi`,
  info: `${P}:seccion:bienes-de-uso:informacion-a-revelar`,
  nota1: `${P}:nota:1`,
  nota2: `${P}:nota:2`,
  n20: `${P}:numeral:bienes-de-uso:20`,
  l47e: `${P}:letra:bienes-de-uso:47:e`,
  n47: `${P}:numeral:bienes-de-uso:47`,
  n87: `${P}:numeral:bienes-de-uso:87`,
  ref: `${P}:seccion:bienes-de-uso:referencia`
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
  screenshots.push({ archivo: `controles/visuales_9/${name}`, bytes });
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
    buAccesible: Boolean(document.querySelector('a.ng-topic-link[href*="/bienes-de-uso"]')),
    contadores: [...document.querySelectorAll('.ng-coverage dd')].map(n => n.textContent)
  }))()`);
  check('mapa_bu_accesible', mapa.grupos === 5 && mapa.buAccesible, mapa);
  check('contadores_6_detalladas_38_pendientes', mapa.contadores.some(t => t.trim() === '6') && mapa.contadores.some(t => t.trim() === '38'), mapa);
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
  check('materia_estado_detallada_y_10_secciones', cabecera.estado === 'Explicación detallada' && cabecera.navLinks === 10 && cabecera.quick, cabecera);
  await screenshot('00_materia_editorial_1440.png');

  await evaluate(`[...document.querySelectorAll('.ng-section-nav a')].find(a => a.dataset.sectionId === 'bu-valorizacion-posterior-y-modelos').click()`);
  await delay(300);
  const modelos = await evaluate(`(() => ({
    activa: document.querySelector('.ng-section-nav a.active')?.dataset.sectionId,
    articulo: document.querySelector('article.ng-section')?.id,
    ejemplos: document.querySelectorAll('article.ng-section .ng-example').length,
    rotulado: document.querySelectorAll('article.ng-section .ng-hypothetical').length,
    tablas: document.querySelectorAll('article.ng-section table').length,
    listas: document.querySelectorAll('article.ng-section ul').length,
    alertas: document.querySelectorAll('article.ng-section .ng-alert').length
  }))()`);
  check('seccion_modelos_con_tabla_comparativa', modelos.activa === 'bu-valorizacion-posterior-y-modelos' && modelos.articulo === modelos.activa && modelos.tablas >= 1 && modelos.alertas >= 1 && modelos.listas >= 1, modelos);
  await screenshot('01_modelos_tabla_1440.png');

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/bu-bienes-especiales-guia-de-aplicabilidad`, `document.querySelector('article.ng-section')`);
  const especiales = await evaluate(`(() => ({
    articulo: document.querySelector('article.ng-section')?.id,
    tablas: document.querySelectorAll('article.ng-section tbody tr').length,
    alertas: document.querySelectorAll('article.ng-section .ng-alert').length,
    totalEnlaces: document.querySelectorAll('article.ng-section .ng-source-link').length,
    enlacesInternos: [...document.querySelectorAll('article.ng-section .ng-source-link')].filter(a => a.getAttribute('href').includes('/bienes-de-uso/oficial/')).length
  }))()`);
  check('seccion_bienes_especiales_guia', especiales.articulo === 'bu-bienes-especiales-guia-de-aplicabilidad' && especiales.tablas >= 5 && especiales.alertas >= 1 && especiales.totalEnlaces > 0 && especiales.enlacesInternos === especiales.totalEnlaces, especiales);
  await screenshot('02_bienes_especiales_1440.png');

  await navigate(`${BASE}/index.html#/normativa/materia/${TOPIC}/seccion/bu-informacion-a-revelar`, `document.querySelector('article.ng-section')`);
  const revelar = await evaluate(`(() => {
    const enlaces = [...document.querySelectorAll('article.ng-section .ng-source-link')];
    return {
      articulo: document.querySelector('article.ng-section')?.id,
      totalEnlaces: enlaces.length,
      enlacesInternos: enlaces.filter(a => a.getAttribute('href').includes('/bienes-de-uso/oficial/')).length,
      filasTabla: document.querySelectorAll('article.ng-section tbody tr').length
    };
  })()`);
  check('seccion_revelar_trazabilidad_completa', revelar.articulo === 'bu-informacion-a-revelar' && revelar.totalEnlaces === 36 && revelar.enlacesInternos === 36 && revelar.filasTabla >= 7, revelar);
  await screenshot('03_revelar_editorial_1440.png');
}

async function runRomanosYJerarquia() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.r80ei)}`, byId(ID.r80ei));
  const deep = await evaluate(`(() => {
    const target = ${byId(ID.r80ei)};
    return {
      mounted: document.querySelectorAll('[data-unit-id]').length,
      infoOpen: ${openState(ID.info)},
      n80Open: ${openState(ID.n80)},
      l80eOpen: ${openState(ID.l80e)},
      romanoIVisible: ${visible(ID.r80ei)},
      romanoIIExists: ${byId(ID.r80eii)} !== null,
      romanoIIOpen: ${openState(ID.r80eii)},
      targetClass: target?.className || '',
      focused: document.activeElement === target,
      texto: target?.querySelector('.ng-official-text')?.textContent || ''
    };
  })()`);
  check('profundo_romano_i_expande_letra_numeral_revelar', deep.infoOpen && deep.n80Open && deep.l80eOpen && deep.romanoIVisible, deep);
  check('profundo_romano_i_resaltado_foco_y_literal', deep.targetClass.includes('ng-deep-target') && deep.focused && deep.texto === units.get(ID.r80ei).texto_extraido, deep);
  check('romano_ii_presente_sin_abrir', deep.romanoIIExists && !deep.romanoIIOpen, deep);
  check('carga_acotada_profundo_romano', deep.mounted < 60, deep);

  await clickUnitButton(ID.r80ei, 'open-ficha');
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
  check('ficha_romano_jerarquia_pdf_y_profundo', ficha.count === 1 && ficha.unit === ID.r80ei && (ficha.jerarquia||'').includes('e)') && (ficha.jerarquia||'').includes('80.') && JSON.stringify(ficha.pdf) === JSON.stringify(units.get(ID.r80ei).paginas_pdf.map(String)) && ficha.deep === route(TOPIC, ID.r80ei) && ficha.lateral, ficha);
  await screenshot('04_romano_ficha_1440.png');
  await evaluate(`document.querySelector('.ng-unit-panel .ng-panel-close').click()`);
  await delay(120);

  for (const romano of [ID.r80eiii, ID.r80eiv, ID.r80ev, ID.r80evi]) {
    await navigate(`${BASE}/index.html${route(TOPIC, romano)}`, byId(romano));
    const datos = await evaluate(`(() => ({
      infoOpen: ${openState(ID.info)},
      n80Open: ${openState(ID.n80)},
      l80eOpen: ${openState(ID.l80e)},
      visible: ${visible(romano)},
      texto: ${byId(romano)}?.querySelector('.ng-official-text')?.textContent || ''
    }))()`);
    check(`profundo_${romano.split(':').pop()}_jerarquia_y_literal`, datos.infoOpen && datos.n80Open && datos.l80eOpen && datos.visible && datos.texto === units.get(romano).texto_extraido, datos);
  }
}

async function runNotasAlPie() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.n20)}`, byId(ID.nota1));
  const nota1 = await evaluate(`(() => {
    const n = ${byId(ID.nota1)};
    const root = ${byId(ID.root)};
    return {
      notaExiste: n !== null,
      tipoNota: n?.dataset.unitType,
      visible: ${visible(ID.nota1)},
      bajoAcapite: (() => { const p = n?.parentElement; return Boolean(p && p.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:bienes-de-uso:valorizacion-inicial"]')); })(),
      topSection: n?.classList.contains('ng-reader-section'),
      texto: n?.querySelector('.ng-reader-section-title')?.textContent.trim() || '',
      esperado: ${JSON.stringify(units.get(ID.nota1).texto_extraido.trim())},
      sinToggle: n?.querySelectorAll('[data-action="toggle-section"]').length === 0,
      sinExpandir: n?.querySelectorAll('[data-action="expand-complete"]').length === 0,
      conFicha: n?.querySelectorAll('[data-action="open-ficha"]').length === 1,
      meta: n?.querySelector('.ng-reader-meta')?.textContent || '',
      duplicadas: document.querySelectorAll('[data-unit-id="${ID.nota1}"]').length
    };
  })()`);
  check('nota_al_pie_1_asociada_al_acapite_tipo_nota_y_literal',
    nota1.notaExiste && nota1.tipoNota === 'nota_al_pie' && nota1.visible && nota1.bajoAcapite && nota1.topSection
    && nota1.texto === nota1.esperado && nota1.sinToggle && nota1.sinExpandir && nota1.conFicha
    && nota1.meta.includes('Página PDF') && nota1.duplicadas === 1, nota1);

  await navigate(`${BASE}/index.html${route(TOPIC, ID.l47e)}`, byId(ID.nota2));
  const nota2 = await evaluate(`(() => {
    const n = ${byId(ID.nota2)};
    return {
      notaExiste: n !== null,
      tipoNota: n?.dataset.unitType,
      visible: ${visible(ID.nota2)},
      bajoAcapite: (() => { const p = n?.parentElement; return Boolean(p && p.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:bienes-de-uso:depreciacion"]')); })(),
      topSection: n?.classList.contains('ng-reader-section'),
      texto: n?.querySelector('.ng-reader-section-title')?.textContent.trim() || '',
      esperado: ${JSON.stringify(units.get(ID.nota2).texto_extraido.trim())},
      sinToggle: n?.querySelectorAll('[data-action="toggle-section"]').length === 0,
      duplicadas: document.querySelectorAll('[data-unit-id="${ID.nota2}"]').length
    };
  })()`);
  check('nota_al_pie_2_asociada_al_acapite_tipo_nota_y_literal',
    nota2.notaExiste && nota2.tipoNota === 'nota_al_pie' && nota2.visible && nota2.bajoAcapite && nota2.topSection
    && nota2.texto === nota2.esperado && nota2.sinToggle && nota2.duplicadas === 1, nota2);
  await screenshot('05_nota_al_pie_1440.png');
}

async function runSeccionesSinDescendientes() {
  await viewport(1440, 1000);
  for (const leaf of [ID.vpost, ID.especiales]) {
    await navigate(`${BASE}/index.html${route(TOPIC, leaf)}`, byId(leaf));
    const datos = await evaluate(`(() => {
      const n = ${byId(leaf)};
      const titulo = n?.querySelector('.ng-reader-section-title')?.textContent.trim();
      return {
        existe: n !== null,
        titulo,
        sinToggle: n?.querySelectorAll('[data-action="toggle-section"]').length === 0,
        sinExpandir: n?.querySelectorAll('[data-action="expand-complete"]').length === 0,
        conFicha: n?.querySelectorAll('[data-action="open-ficha"]').length === 1,
        meta: n?.querySelector('.ng-reader-meta')?.textContent || ''
      };
    })()`);
    check(`seccion_sin_descendientes_${leaf.split(':').pop()}`, datos.existe && datos.titulo === units.get(leaf).texto_extraido.trim() && datos.sinToggle && datos.sinExpandir && datos.conFicha && datos.meta.includes('Página PDF'), datos);
  }
  await screenshot('06_seccion_sin_descendientes_1440.png');
}

async function runInformacionARevelar() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.root)}`, byId(ID.info));
  const inicial = await evaluate(`(() => ({
    infoOpen: ${openState(ID.info)},
    n80Montado: ${byId(ID.n80)} === null,
    mounted: document.querySelectorAll('[data-unit-id]').length
  }))()`);
  check('revelar_contraida_y_sin_montar_descendientes', !inicial.infoOpen && inicial.n80Montado && inicial.mounted <= 40, inicial);

  await clickUnitButton(ID.info, 'toggle-section');
  await delay(250);
  const primerNivel = await evaluate(`(() => {
    const sec = ${byId(ID.info)};
    return {
      infoOpen: ${openState(ID.info)},
      hijosMontados: sec.querySelectorAll(':scope > .ng-reader-section-content > [data-unit-id]').length,
      n80: ${byId(ID.n80)} !== null,
      l80a: ${byId(`${P}:letra:bienes-de-uso:80:a`)} === null,
      otrasAbiertas: [...document.querySelectorAll('.ng-reader-section.ng-reader-open')].filter(n => n.dataset.unitId !== ${JSON.stringify(ID.info)}).length
    };
  })()`);
  check('revelar_primer_nivel_lazy_7_hijos', primerNivel.infoOpen && primerNivel.hijosMontados === 7 && primerNivel.n80 && primerNivel.l80a && primerNivel.otrasAbiertas === 0, primerNivel);

  await clickUnitButton(ID.info, 'expand-complete');
  await delay(400);
  const completa = await evaluate(`(() => {
    const sec = ${byId(ID.info)};
    const dentro = [...sec.querySelectorAll('[data-unit-id]')];
    return {
      total: dentro.length,
      romanos: dentro.filter(n => n.dataset.unitType === 'numeral_romano').length,
      letras: dentro.filter(n => n.dataset.unitType === 'letra').length,
      numerales: dentro.filter(n => n.dataset.unitType === 'numeral').length
    };
  })()`);
  check('revelar_expandir_completa_monta_36_descendientes', completa.total === 36 && completa.romanos === 6 && completa.letras === 23 && completa.numerales === 7, completa);
  await screenshot('07_revelar_expandida_1440.png');

  await clickUnitButton(ID.info, 'toggle-section');
  await delay(250);
  check('contraer_revelar_cierra_descendientes', await evaluate(`!${openState(ID.info)}`), {});
}

async function runFichaYResponsive() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html${route(TOPIC, ID.n87)}`, byId(ID.n87));
  const scroller = `document.getElementById('main-content')`;
  const pos = tag => evaluate(`(() => {
    const p = document.querySelector('.ng-unit-panel');
    const r = p ? p.getBoundingClientRect() : null;
    return { tag: ${JSON.stringify(tag)}, scrollTop: Math.round(${scroller}.scrollTop), panelVisible: r ? (r.top >= 0 && r.bottom <= innerHeight) : null, panelCount: document.querySelectorAll('.ng-unit-panel').length, unitTop: Math.round(${byId(ID.n87)}.getBoundingClientRect().top) };
  })()`);
  await evaluate(`${byId(ID.n87)}.scrollIntoView({ block: 'center' })`);
  await delay(120);
  const inicio = await pos('inicio');
  await clickUnitButton(ID.n87, 'open-ficha');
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
    inline: p ? p.previousElementSibling?.dataset.unitId === ${JSON.stringify(ID.n87)} : false,
    right: r?.right, width: innerWidth,
    menuOpen: document.getElementById('sidebar')?.classList.contains('panel-open')
  }; })()`);
  check('movil_ficha_en_linea_sin_horizontal', !mobile.horizontal && mobile.count === 1 && mobile.inline && mobile.right <= mobile.width + 1 && !mobile.menuOpen, mobile);
  await screenshot('08_movil_375_ficha.png');
}

async function runBusquedaYOffline() {
  await viewport(1440, 1000);
  await navigate(`${BASE}/index.html#/normativa/buscar?q=revaluacion&materia=${TOPIC}&tipo=oficial`, `document.querySelector('a.ng-result')`);
  const oficial = await evaluate(`(() => { const a = document.querySelector('a.ng-result'); return { count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_oficial_bu', oficial.count > 0 && oficial.href.includes(`/${TOPIC}/oficial/`), oficial);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(350);
  check('busqueda_oficial_abre_profundo', await evaluate(`location.hash.includes('/${TOPIC}/oficial/') && document.querySelector('.ng-deep-target') !== null`), {});

  await navigate(`${BASE}/index.html#/normativa/buscar?q=depreciacion&materia=${TOPIC}&tipo=explicacion`, `document.querySelector('a.ng-result')`);
  const editorial = await evaluate(`(() => { const a = document.querySelector('a.ng-result'); return { count: document.querySelectorAll('a.ng-result').length, href: a?.getAttribute('href') }; })()`);
  check('busqueda_editorial_bu', editorial.count > 0 && editorial.href.includes(`/${TOPIC}/seccion/`), editorial);
  await evaluate(`document.querySelector('a.ng-result').click()`);
  await delay(300);
  check('busqueda_editorial_abre_seccion_unica', await evaluate(`document.querySelectorAll('article.ng-section').length === 1 && document.querySelectorAll('.ng-section-nav a').length === 10`), {});

  await viewport(1366, 900);
  await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  const fileUrl = pathToFileURL(path.join(APP, 'index.html')).href + route(TOPIC, ID.r80evi);
  await navigate(fileUrl, byId(ID.r80evi));
  check('offline_file_profundo_romano_vi', await evaluate(`${openState(ID.info)} && ${openState(ID.n80)} && ${openState(ID.l80e)} && ${byId(ID.r80evi)}?.querySelector('.ng-official-text')?.textContent === ${JSON.stringify(units.get(ID.r80evi).texto_extraido)}`), {});
  await clickUnitButton(ID.r80evi, 'open-ficha');
  const offlinePdf = await evaluate(`document.querySelector('.ng-unit-panel [data-pdf-page="65"]')?.getAttribute('href')`);
  check('offline_file_pdf_local', offlinePdf === 'data_sources/NICSP%202026.pdf#page=65', { href: offlinePdf });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

async function main() {
  await startBrowser();
  try {
    await runPortada();
    await runMateriaEditorial();
    await runRomanosYJerarquia();
    await runNotasAlPie();
    await runSeccionesSinDescendientes();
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
    fs.writeFileSync(path.join(CONTROLS, 'navegador_lote_03_bienes_de_uso.json'), JSON.stringify(report, null, 2) + '\n');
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
