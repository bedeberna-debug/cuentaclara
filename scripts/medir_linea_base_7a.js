#!/usr/bin/env node
/* Medición de línea base del Anexo 7A: comportamiento de la ficha lateral
   antes de editar. Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn } = require('child_process');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const PROFILE = path.join(CONTROLS, '.perfil_edge_7a_base');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:7319';
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'
].find(file => fs.existsSync(file));

const results = {};
let browser;
let cdp;
let browserPort;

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

async function startBrowser() {
  if (!EDGE) throw new Error('Microsoft Edge no está instalado en las rutas conocidas.');
  fs.rmSync(PROFILE, { recursive: true, force: true });
  fs.mkdirSync(PROFILE, { recursive: true });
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
    browser.once('exit', code => { clearTimeout(timer); reject(new Error(`Edge terminó antes de CDP (${code})`)); });
  });
  browserPort = Number(new URL(wsUrl).port);
  await delay(250);
  const targets = await getJson(browserPort, '/json/list');
  const page = targets.find(target => target.type === 'page');
  if (!page) throw new Error('No se encontró una página CDP.');
  cdp = await connect(page.webSocketDebuggerUrl);
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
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

async function snapshot(tag) {
  const data = await evaluate(`(() => {
    const scroller = document.getElementById('main-content');
    const panel = document.querySelector('.ng-unit-panel');
    const host = document.querySelector('.ng-unit-panel-host');
    const rect = panel ? panel.getBoundingClientRect() : null;
    const hostRect = host ? host.getBoundingClientRect() : null;
    const mid = window.innerHeight / 2;
    const atCenter = document.elementFromPoint(500, mid);
    const unit = atCenter ? (atCenter.closest('[data-unit-id]') || null) : null;
    return {
      scrollTop: Math.round(scroller ? scroller.scrollTop : -1),
      scrollY: Math.round(window.scrollY),
      panelPresent: Boolean(panel),
      panelTop: rect ? Math.round(rect.top) : null,
      panelBottom: rect ? Math.round(rect.bottom) : null,
      panelVisible: rect ? (rect.top < window.innerHeight && rect.bottom > 0) : null,
      hostTop: hostRect ? Math.round(hostRect.top) : null,
      unitAtCenter: unit ? unit.dataset.unitId : null,
      activeElement: document.activeElement ? (document.activeElement.className || document.activeElement.tagName) : null
    };
  })()`);
  results[tag] = data;
  console.log(tag, JSON.stringify(data));
  return data;
}

async function main() {
  await startBrowser();
  await viewport(1440, 1000);
  const route = `#/normativa/materia/marco-conceptual/oficial/${encodeURIComponent('cgr-resolucion-1-2026:acapite:marco-conceptual')}`;
  await navigate(`${BASE}/index.html${route}`, `document.querySelector('[data-unit-id="cgr-resolucion-1-2026:acapite:marco-conceptual"]')`);
  results.alInicio = { scrollTop: await evaluate(`Math.round(document.getElementById('main-content').scrollTop)`), scrollY: await evaluate('Math.round(window.scrollY)') };

  // Expandir la sección "Alcance" (larga) y situarla a media altura.
  await evaluate(`(() => {
    const sec = document.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:marco-conceptual:alcance"]');
    sec.querySelector('[data-action="toggle-section"]').click();
  })()`);
  await delay(200);
  await evaluate(`document.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:marco-conceptual:alcance"]').scrollIntoView({block:'center'})`);
  await delay(200);
  await snapshot('referenciaMedia');

  // Abrir ficha desde esa posición.
  await evaluate(`document.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:marco-conceptual:alcance"] [data-action="open-ficha"]').click()`);
  await delay(250);
  await snapshot('trasAbrirFicha');

  // Desplazarse por la materia con la ficha abierta.
  await evaluate(`document.getElementById('main-content').scrollBy(0, 500)`);
  await delay(200);
  await snapshot('trasScroll500');

  // Abrir otra ficha sin cerrar.
  await evaluate(`document.querySelector('[data-unit-id="cgr-resolucion-1-2026:seccion:marco-conceptual:objetivo-de-la-informacion-financiera"] [data-action="open-ficha"]').click()`);
  await delay(250);
  await snapshot('trasCambiarFicha');

  // Cerrar la ficha.
  await evaluate(`document.querySelector('.ng-unit-panel button').click()`);
  await delay(250);
  await snapshot('trasCerrarFicha');

  fs.mkdirSync(CONTROLS, { recursive: true });
  fs.writeFileSync(path.join(CONTROLS, 'linea_base_7a.json'), JSON.stringify(results, null, 2));
  console.log('OK linea_base_7a.json');
}

main().catch(error => { console.error('FALLO:', error.message); process.exitCode = 1; })
  .finally(() => { if (cdp) cdp.close(); if (browser) browser.kill(); });
