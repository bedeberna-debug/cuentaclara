# Resultados de pruebas de humo

## Resultado general: superado

- El comando `npm run dev -- --host 127.0.0.1 --port 7100` inició correctamente.
- Los 15 controles HTTP pasaron: HTML, JavaScript, JSON, CSS y PDF respondieron con estado y tipo MIME correctos; las rutas inexistentes y de traversía fueron rechazadas.
- Las rutas Inicio, Normativa, Clasificador, Plan Municipal, Plan Público, Procedimientos Municipal y Procedimientos Público cargaron contenido.
- No se observaron errores de consola durante el recorrido ni solicitudes a dominios externos. Las 11 solicitudes de la carga inicial respondieron HTTP 200.
- La carga local observada transfirió 18.113.658 bytes y alcanzó `DOMContentLoaded` en 844 ms; estas cifras son una medición puntual, no un objetivo de rendimiento.

## Normativa

La búsqueda «de acuerdo con la norma de Cambios en las Estimaciones» produjo un resultado. Su apertura mostró la unidad exacta `cgr-resolucion-1-2026:numeral:impuestos:10`, con el texto literal y sus saltos de línea. Se accionó el enlace de descarga del documento oficial; además, el PDF respondió HTTP 200 como `application/pdf`, con 7.881.136 bytes y el hash oficial verificado.

## Planes de cuentas

En ambos sectores se comprobaron árbol, índice, búsqueda por código y denominación, apertura de detalle y lookup regenerado. La cuenta 930 abrió su detalle y presentó ruta `9.930`, bajo el contenedor documental 9. No se creó el nodo 93 ni se reasignó 930 a 92. La jerarquía fue revisada también en una captura del Plan Público.

## Tema y offline

El cambio de tema claro → oscuro → claro funcionó sin romper la navegación. La apertura directa de `index.html` mediante `file://` fue comprobada en Edge headless, sin servidor: el inicio y los datos embebidos cargaron correctamente. El detalle está en `offline.json`.

## Cierre y alcance

El servidor temporal fue detenido y se comprobó que la URL local dejó de responder. Estas pruebas son controles básicos de integración, no una revisión exhaustiva de contenido, validación jurídica ni certificación de producción.
