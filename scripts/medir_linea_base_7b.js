#!/usr/bin/env node
/* Medición de línea base del Anexo 7B: salto al inicio al cambiar de sección
   explicativa desde el recuadro «En esta materia», antes de editar.
   Requiere: node servidor.mjs --host 127.0.0.1 --port 7319 */
'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const { spawn } = require('child_process');

const APP = path.resolve(__dirname, '..');
const CONTROLS = path.join(APP, 'controles');
const PROFILE = path.join(CONTROLS, '.perfil_edge_7b_base');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:7319';
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'
].find(file => fs.existsSync(file));

const results = {};
let browser;
let cdp;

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
    const api = {
      send(method, params = {}) {
        return new Promise((resolveSend, rejectSend) => {
          const id = nextId++;
          pending.set(id, { resolve: resolveSend, reject: rejectSend });
          socket.send(JSON.stringify({ id, method, params }));
        });
      },
      close() { socket.close(); }
    };
    socket.addEventListener('open', () => resolve(api));
    socket.addEventListener('error', reject);
    socket.addEventListener('message', event => {
      const message = JSON.parse(event.data);
      if (!message.id) return;
      const request = pending.get(message.id);
      if (!request) return;
      pending.delete(message.id);
      if (message.error) request.reject(new Error(JSON.stringify(message.error)));
      else request.resolve(message.result);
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
  const browserPort = Number(new URL(wsUrl).port);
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
    const activa = document.querySelector('.ng-section-nav a.active');
    const articulo = document.querySelector('article.ng-section');
    return {
      scrollTop: Math.round(scroller ? scroller.scrollTop : -1),
      seccionActiva: activa ? activa.dataset.sectionId : null,
      hash: location.hash,
      articuloId: articulo ? articulo.id : null,
      enlacesNav: document.querySelectorAll('.ng-section-nav a').length,
      quickHeader: Boolean(document.querySelector('.ng-official-quick')),
      enlacesOficial: document.querySelectorAll('.ng-source-link').length,
      desplegables: document.querySelectorAll('.ng-official-sources details').length
    };
  })()`);
  results[tag] = data;
  console.log(tag, JSON.stringify(data));
  return data;
}

async function main() {
  await startBrowser();
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await navigate(`${BASE}/index.html#/normativa/materia/marco-conceptual`, `document.querySelector('.ng-section-nav a')`);
  const hrefs = await evaluate(`[...document.querySelectorAll('.ng-section-nav a')].map(a => a.getAttribute('href'))`);
  results.rutasNav = hrefs;
  await evaluate(`document.getElementById('main-content').scrollTo(0, 600)`);
  await delay(200);
  await snapshot('referenciaBaja');

  // Cambiar de sección desde el recuadro «En esta materia».
  await evaluate(`document.querySelectorAll('.ng-section-nav a')[1].click()`);
  await delay(400);
  await snapshot('trasCambiarSeccion');

  results.hallazgos = [
    `Cambiar de sección explicativa reinicia el scroll: scrollTop 600 -> ${results.trasCambiarSeccion.scrollTop}.`,
    'La navegación completa vuelve a renderizar toda la vista (router fija scrollTop=0), aunque solo cambia el panel central.',
    results.trasCambiarSeccion.desplegables === 0
      ? 'Las conexiones al texto oficial se listan siempre visibles (sin desplegable).'
      : 'Las conexiones ya usan desplegable.',
  ];
  fs.mkdirSync(CONTROLS, { recursive: true });
  fs.writeFileSync(path.join(CONTROLS, 'linea_base_7b_pre.json'), JSON.stringify(results, null, 2));
  console.log('OK linea_base_7b_pre.json');
}

main().catch(error => { console.error('FALLO:', error.message); process.exitCode = 1; })
  .finally(() => { if (cdp) cdp.close(); if (browser) browser.kill(); });
