/* ============================================================
   RESOLUCIÓN DE CUENTAS CITADAS — Encargo 6
   Función compartida por Procedimientos Municipal y Público.
   Orden de resolución:
     1. Coincidencia exacta con la clave canónica del lookup activo.
     2. Normalización (elimina separadores de presentación: puntos
        y espacios) y comparación con numeración segmentada.
     3. Se acepta solo si la clave normalizada conduce a UNA sola
        cuenta activa (estado "normalizada").
     4. Si hay varios destinos: "ambigua" (no se enlaza).
     5. Si no hay destino activo, se contrasta con el resultado
        total para distinguir "inactiva_en_plan_2027" de
        "no_encontrada".
   Los códigos se tratan siempre como cadenas: no se convierten a
   número ni se eliminan ceros significativos. No existe truncamiento
   progresivo de dígitos.
   Compatible con navegador (window.Cuentas) y Node (module.exports).
   ============================================================ */
(function (global) {
  'use strict';

  var SEPARADORES = /[.\s]+/g;
  var NIVELES_PLAN = {
    municipal: ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3', 'N4', 'N5'],
    publico: ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3']
  };

  function normalizarCodigo(codigo) {
    var limpio = String(codigo == null ? '' : codigo).trim();
    if (!limpio) return null;
    // Solo códigos estrictamente numéricos (con separadores de presentación)
    // son normalizables; cadenas con letras no se tocan sin validación propia.
    if (!/^[0-9.\s]+$/.test(limpio)) return null;
    return limpio.replace(SEPARADORES, '');
  }

  function crearResolucionDeCuentas(accesoDatos) {
    var cache = {};

    function datosSector(sector) {
      var d = accesoDatos(sector) || {};
      return {
        lookup: d.lookup || {},
        planRows: d.planRows || [],
        niveles: d.niveles || NIVELES_PLAN[sector] || []
      };
    }

    function indice(sector) {
      if (!cache[sector]) {
        var datos = datosSector(sector);
        var norm = new Map();
        Object.keys(datos.lookup).forEach(function (clave) {
          var n = String(clave).replace(SEPARADORES, '');
          if (!norm.has(n)) norm.set(n, []);
          norm.get(n).push(clave);
        });
        var total = new Set();
        datos.planRows.forEach(function (fila) {
          datos.niveles.forEach(function (nivel) {
            var v = fila[nivel + '_COD'];
            if (v != null && String(v).trim() !== '') {
              total.add(String(v).replace(SEPARADORES, ''));
            }
          });
          var ruta = fila['RUTA_JERARQUICA'] || fila['ruta_jerarquica'] || '';
          String(ruta).split('.').forEach(function (parte) {
            if (parte.trim() !== '') total.add(parte.replace(SEPARADORES, ''));
          });
        });
        cache[sector] = { norm: norm, total: total };
      }
      return cache[sector];
    }

    function resolver(citada, sector) {
      var lookup = datosSector(sector).lookup;
      var cita = String(citada == null ? '' : citada).trim();
      if (Object.prototype.hasOwnProperty.call(lookup, cita)) {
        return { estado: 'exacta', citada: cita, canonica: cita, info: lookup[cita] };
      }
      var norm = normalizarCodigo(cita);
      if (norm === null) {
        return { estado: 'no_encontrada', citada: cita, razon: 'codigo_no_numerico_sin_validacion' };
      }
      var idx = indice(sector);
      var destinos = idx.norm.get(norm) || [];
      if (destinos.length === 1) {
        var canonica = destinos[0];
        return { estado: 'normalizada', citada: cita, canonica: canonica, info: lookup[canonica] };
      }
      if (destinos.length > 1) {
        return { estado: 'ambigua', citada: cita, destinos: destinos };
      }
      if (idx.total.has(norm)) {
        return { estado: 'inactiva_en_plan_2027', citada: cita };
      }
      return { estado: 'no_encontrada', citada: cita };
    }

    function limpiarCache() { cache = {}; }

    return { resolver: resolver, normalizarCodigo: normalizarCodigo, limpiarCache: limpiarCache };
  }

  var api = { normalizarCodigo: normalizarCodigo, crearResolucionDeCuentas: crearResolucionDeCuentas, NIVELES_PLAN: NIVELES_PLAN };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else {
    global.Cuentas = api;
  }
})(typeof window !== 'undefined' ? window : globalThis);
