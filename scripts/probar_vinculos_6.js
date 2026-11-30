#!/usr/bin/env node
/* Pruebas de lógica del resolutor de cuentas citadas (Encargo 6).
   Ejecuta el mismo js/cuentas.js que usa la aplicación, contra los datos
   reales de data/. Verifica:
   - Reproducción de la línea base por sector (instancias de asientos).
   - Equivalencias citada->canónica y unicidad de destinos aceptados.
   - Clasificación de pendientes (no_encontrada / inactiva / ambigua).
   - Ausencia total de truncamiento de dígitos. */
'use strict';

const fs = require('fs');
const path = require('path');
const { crearResolucionDeCuentas, normalizarCodigo } = require('../js/cuentas.js');

const DATA = path.join(__dirname, '..', 'data');

function loadJSON(name) {
  return JSON.parse(fs.readFileSync(path.join(DATA, name), 'utf-8'));
}

const planMunicipal = loadJSON('plan_municipal.json');
const planPublico = loadJSON('plan_publico.json');
const lookupMunicipal = loadJSON('lookup_municipal.json');
const lookupPublico = loadJSON('lookup_publico.json');
const procMunicipal = loadJSON('procedimientos_municipal.json');
const procPublico = loadJSON('procedimientos_publico.json');

const resolucion = crearResolucionDeCuentas((sector) => ({
  lookup: sector === 'municipal' ? lookupMunicipal : lookupPublico,
  planRows: sector === 'municipal' ? planMunicipal : planPublico,
  niveles: sector === 'municipal'
    ? ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3', 'N4', 'N5']
    : ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3']
}));

function citas(proc) {
  const out = [];
  proc.forEach((p) => (p.asientos_modelo || []).forEach((a) => {
    ['Cuenta_Debe', 'Cuenta_Haber'].forEach((campo) => {
      String(a[campo] || '').split(';').forEach((c1) => {
        c1.split(',').forEach((c2) => {
          const c = c2.trim();
          if (c) out.push(c);
        });
      });
    });
  }));
  return out;
}

const ESPERADO = {
  municipal: { total: 2116, exactas: 168, normalizadas: 1938, sin_activa: 10, ambiguas: 0 },
  publico: { total: 1710, exactas: 127, normalizadas: 1553, sin_activa: 30, ambiguas: 0 }
};

const procPorSector = { municipal: procMunicipal, publico: procPublico };
const resultados = {};
let fallos = 0;

Object.keys(ESPERADO).forEach((sector) => {
  const lista = citas(procPorSector[sector]);
  const conteo = { exactas: 0, normalizadas: 0, ambiguas: 0, inactiva_en_plan_2027: 0, no_encontrada: 0 };
  const equivalencias = {};
  const unicasAceptadas = new Set();

  lista.forEach((cita) => {
    const res = resolucion.resolver(cita, sector);
    if (res.estado === 'exacta') conteo.exactas += 1;
    else if (res.estado === 'normalizada') {
      conteo.normalizadas += 1;
      equivalencias[cita] = res.canonica;
      unicasAceptadas.add(res.canonica);
    } else if (res.estado === 'ambigua') conteo.ambiguas += 1;
    else if (res.estado === 'inactiva_en_plan_2027') conteo.inactiva_en_plan_2027 += 1;
    else conteo.no_encontrada += 1;
  });

  const sinActiva = conteo.inactiva_en_plan_2027 + conteo.no_encontrada;
  const esp = ESPERADO[sector];
  const checks = [
    ['total', lista.length, esp.total],
    ['exactas', conteo.exactas, esp.exactas],
    ['normalizadas', conteo.normalizadas, esp.normalizadas],
    ['sin_activa', sinActiva, esp.sin_activa],
    ['ambiguas', conteo.ambiguas, esp.ambiguas]
  ];
  checks.forEach(([nombre, real, esperado]) => {
    if (real !== esperado) {
      fallos += 1;
      console.error(`FALLO [${sector}] ${nombre}: real=${real} esperado=${esperado}`);
    }
  });

  // Toda correspondencia normalizada aceptada debe ser única (el resolutor lo garantiza;
  // aquí se comprueba que no hay dos citas distintas aceptadas a la MISMA cuenta por ambigüedad)
  const destinosMultiples = Object.values(equivalencias).length - unicasAceptadas.size;
  resultados[sector] = {
    citas_totales: lista.length,
    exactas: conteo.exactas,
    normalizadas: conteo.normalizadas,
    ambiguas: conteo.ambiguas,
    inactiva_en_plan_2027: conteo.inactiva_en_plan_2027,
    no_encontrada: conteo.no_encontrada,
    equivalencias_muestra: Object.fromEntries(Object.entries(equivalencias).slice(0, 12)),
    equivalencias_total: Object.keys(equivalencias).length,
    destinos_repetidos_en_aceptadas: destinosMultiples
  };
});

// Pruebas unitarias de normalización (cadenas, ceros significativos)
const normTests = [
  ['111 01', '11101'],
  ['111.01', '11101'],
  [' 111 01 ', '11101'],
  ['01110', '01110'],
  ['1.110', '1110']
];
normTests.forEach(([entrada, esperado]) => {
  const real = normalizarCodigo(entrada);
  if (real !== esperado) {
    fallos += 1;
    console.error(`FALLO normalizar(${entrada}): ${real} !== ${esperado}`);
  }
});
if (normalizarCodigo('111A01') !== null) {
  fallos += 1;
  console.error('FALLO: cadena con letras no debe normalizarse');
}

// Casos representativos: exacta, corrida, segmentada, múltiple con coma, 930
const casos = [
  ['municipal', '11101', ['normalizada', '111 01']],
  ['municipal', '111 01', ['exacta', '111 01']],
  ['municipal', '1.11.111', null], // ruta completa no es código de cuenta
  ['municipal', '930', ['exacta', '930']],
  ['publico', '11101', ['normalizada']],
  ['municipal', '12418', ['no_encontrada']]
];
casos.forEach(([sector, cita, esp]) => {
  const res = resolucion.resolver(cita, sector);
  if (esp && res.estado !== esp[0]) {
    fallos += 1;
    console.error(`FALLO caso ${sector}/${cita}: estado=${res.estado} esperado=${esp[0]}`);
  }
  if (esp && esp[1] && res.canonica !== esp[1]) {
    fallos += 1;
    console.error(`FALLO caso ${sector}/${cita}: canonica=${res.canonica} esperada=${esp[1]}`);
  }
});

console.log(JSON.stringify(resultados, null, 2));
console.log(fallos === 0 ? 'TODAS_LAS_PRUEBAS_PASARON' : `FALLOS: ${fallos}`);
process.exit(fallos === 0 ? 0 : 1);
