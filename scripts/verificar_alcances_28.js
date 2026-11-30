// Verificación de los alcances del 28-11-2026:
// 1) independencia ING/GAS (test-indep), 2) expandir-todos-proc con contenido,
// 3) tarjeta superior de módulo (HERO) en las 5 rutas.
// Uso: node scripts/verificar_alcances_28.js  (servidor en 127.0.0.1:7316)
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const APP = path.resolve(__dirname, '..');
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
].find(p => fs.existsSync(p));
const PROFILE = path.join(APP, 'controles', '.perfil_edge_alc28');
fs.rmSync(PROFILE, { recursive: true, force: true });
fs.mkdirSync(PROFILE, { recursive: true });

function run(route, accion, budget = 10000) {
  const q = new URLSearchParams({ route, accion }).toString();
  const url = `http://127.0.0.1:7316/scripts/visuales_6_harness.html?${q}`;
  const out = execFileSync(EDGE, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
    '--disable-background-networking', `--user-data-dir=${PROFILE}`,
    `--virtual-time-budget=${budget}`, '--window-size=1366,900', '--dump-dom', url,
  ], { encoding: 'utf8', timeout: 120000 });
  const probe = out.match(/<pre id="probe">([\s\S]*?)<\/pre>/);
  return probe ? probe[1].replace(/&amp;/g, '&') : '(sin probe)';
}

// 1) Independencia ING/GAS
const t = run('#/clasificador', 'test-indep');
const states = (t.match(/TESTSTATES:(.*)/) || [])[1] || '';
const parts = states.split(' ; ');
const raiz = (s) => {
  const m = s.match(/\[(.*)\]/);
  if (!m) return null;
  const kv = {};
  m[1].split(',').forEach(p => { const [k, v] = p.split('='); kv[k] = v; });
  return kv;
};
const ini = raiz(parts[0] || ''), trasIng = raiz(parts[1] || ''), trasGas = raiz(parts[2] || '');
console.log('== ING/GAS ==');
console.log('inicial   ING=%s GAS=%s', ini && ini.ING, ini && ini.GAS);
console.log('tras-ING  ING=%s GAS=%s', trasIng && trasIng.ING, trasIng && trasIng.GAS);
console.log('tras-GAS  ING=%s GAS=%s', trasGas && trasGas.ING, trasGas && trasGas.GAS);
const indepOk = ini && trasIng && trasGas && ini.ING === 'false' && ini.GAS === 'false'
  && trasIng.ING === 'true' && trasIng.GAS === 'false'
  && trasGas.ING === 'true' && trasGas.GAS === 'true';
console.log('INDEPENDENCIA:', indepOk ? 'SUPERADO' : 'FALLADO');

// 2) Expandir todos los procedimientos
for (const [ruta, nombre] of [['#/procedimientos-municipal', 'municipal'], ['#/procedimientos-publico', 'publico']]) {
  const p = run(ruta, 'expandir-todos-proc');
  const m = p.match(/PROCOPEN:(\d+),(\d+)/);
  console.log('== Procedimientos %s: PROCOPEN abiertas=%s con-contenido=%s -> %s',
    nombre, m && m[1], m && m[2], (m && m[1] === m[2] && +m[1] > 0) ? 'SUPERADO' : 'FALLADO');
}

// 3) Tarjeta superior en las 5 rutas
for (const [ruta, esperado] of [
  ['#/clasificador', 'Clasificador Presupuestario'],
  ['#/plan-municipal', 'Plan de Cuentas Municipal'],
  ['#/plan-publico', 'Plan de Cuentas Público'],
  ['#/procedimientos-municipal', 'Procedimientos Contables Municipal'],
  ['#/procedimientos-publico', 'Procedimientos Contables Público'],
]) {
  const p = run(ruta, 'none', 6000);
  const m = p.match(/HERO:1:(.*)/);
  const ok = m && m[1].trim() === esperado;
  console.log('== HERO %s: "%s" -> %s', ruta, m ? m[1].trim() : '(sin hero)', ok ? 'SUPERADO' : 'FALLADO');
}

fs.rmSync(PROFILE, { recursive: true, force: true });
