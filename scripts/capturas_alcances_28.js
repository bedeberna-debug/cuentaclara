// Capturas de evidencia de los alcances del 28-11-2026.
// Uso: node scripts/capturas_alcances_28.js  (servidor en 127.0.0.1:7316)
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const APP = path.resolve(__dirname, '..');
const SHOTS = path.join(APP, 'controles', 'visuales_6');
const EDGE = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
].find(p => fs.existsSync(p));
const PROFILE = path.join(APP, 'controles', '.perfil_edge_alc28_shots');
fs.rmSync(PROFILE, { recursive: true, force: true });
fs.mkdirSync(PROFILE, { recursive: true });

const specs = [
  ['#/clasificador', 'expandir-ing', '16_clasificador_independencia_ing.png', 8000],
  ['#/procedimientos-municipal', 'expandir-todos-proc', '17_procedimientos_todas_las_fichas.png', 10000],
  ['#/plan-municipal', 'none', '18_tarjeta_superior_modulo.png', 6000],
];

for (const [route, accion, name, budget] of specs) {
  const q = new URLSearchParams({ route, accion }).toString();
  const url = `http://127.0.0.1:7316/scripts/visuales_6_harness.html?${q}`;
  const out = path.join(SHOTS, name);
  execFileSync(EDGE, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions',
    '--disable-background-networking', `--user-data-dir=${PROFILE}`,
    `--virtual-time-budget=${budget}`, '--window-size=1366,1100', `--screenshot=${out}`, url,
  ], { encoding: 'utf8', timeout: 120000 });
  console.log(name, fs.statSync(out).size, 'bytes');
}

fs.rmSync(PROFILE, { recursive: true, force: true });
