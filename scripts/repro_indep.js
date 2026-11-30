// Reproducción puntual: independencia ING/GAS del Clasificador (Encargo 6, alcance 1).
// Uso: node scripts/repro_indep.js  (requiere servidor en 127.0.0.1:7316)
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const APP = path.resolve(__dirname, '..');
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
].find(p => fs.existsSync(p));
const PROFILE = path.join(APP, 'controles', '.perfil_edge_repro');
fs.rmSync(PROFILE, { recursive: true, force: true });
fs.mkdirSync(PROFILE, { recursive: true });

const url = 'http://127.0.0.1:7316/scripts/visuales_6_harness.html?route=%23/clasificador&accion=test-indep';
const out = execFileSync(EDGE, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
  '--disable-background-networking', `--user-data-dir=${PROFILE}`,
  '--virtual-time-budget=10000', '--window-size=1366,900', '--dump-dom', url,
], { encoding: 'utf8', timeout: 120000 });

const cands = [...out.matchAll(/TESTSTATES:[^\n<]*/g)].map(x => x[0]);
const m = cands.find(c => !c.includes("' +")) || null;
console.log(m ? m : 'TESTSTATES NO ENCONTRADO');
if (!m) {
  const probe = out.match(/<pre id="probe">([\s\S]*?)<\/pre>/);
  console.log(probe ? probe[1].replace(/&amp;/g, '&') : '(sin <pre id=probe>)');
}
fs.rmSync(PROFILE, { recursive: true, force: true });
