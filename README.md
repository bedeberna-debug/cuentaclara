# CuentaClara

**Consultor interactivo de la normativa contable del Sector Público y Municipal de Chile**, construido sobre la **Resolución N°1 de 2026** de la Contraloría General de la República (NICSP 2026).

> La normativa y los planes de cuentas resultantes tienen **aplicación obligatoria desde el 1 de enero de 2027**.

## Versión

**v1.0.0 · beta pública** — esta versión se publica para revisión y comentarios de un círculo cercano de evaluadores antes de continuar el desarrollo.

## Acceder a la aplicación

La aplicación es 100 % estática y funciona sin conexión:

- **En línea:** GitHub Pages → https://bedeberna-debug.github.io/cuentaclara/
- **En local:** ejecutar `npm run dev` (Node.js 18+) y abrir `http://127.0.0.1:7100/`, o bien abrir `index.html` directamente en el navegador.

## Módulos

| Módulo | Contenido |
|---|---|
| **Normativa** | Resolución completa en lectura oficial jerárquica (234 páginas, 3.005 unidades), consulta guiada por materias con explicaciones de estudio, buscador y referencias enlazadas al PDF oficial. |
| **Clasificador Presupuestario** | Ingresos y Gastos según Decreto 854, en árbol jerárquico e índice plano con búsqueda. |
| **Plan de Cuentas Municipal** | Títulos, Grupos, Subgrupos y 5 niveles de desagregación (hasta 13 dígitos). |
| **Plan de Cuentas Público** | Títulos, Grupos, Subgrupos y 3 niveles de desagregación (hasta 9 dígitos). |
| **Procedimientos Contables Municipal** | Fichas con asientos modelo, notas, documentos de respaldo y variantes condicionales. |
| **Procedimientos Contables Público** | Fichas con navegación cruzada al Plan de Cuentas Público. |

Todos los módulos con archivos disponen de menú **Descargas** (PDF oficial, JSON canónico, XLSX/CSV/PDF de consulta) con procedencia y hashes SHA-256.

## Descargo de responsabilidad

- Las explicaciones, ejemplos y procedimientos son **material de estudio elaborado para esta aplicación**; no constituyen interpretación oficial de la Contraloría General de la República ni validación jurídica. **Ante cualquier diferencia, prevalece siempre el documento oficial.**
- Esta es una **beta**: puede contener errores, y la cobertura de explicaciones detalladas sigue en desarrollo.

## Autoría

**Bernardo Alfredo Silva Quezada** — Estudiante de pregrado, Departamento de Administración Pública y Ciencia Política, Facultad de Ciencias Jurídicas y Sociales, Universidad de Concepción (Chile).

*Proyecto personal e independiente: no cuenta con respaldo, financiamiento ni validación institucional o de la Contraloría General de la República.*

## Comentarios y seguimiento

- **[Comentarios y propuestas](https://forms.gle/p1CiFuzaTZPGDMKv5)** — formulario de Google Forms.
- **[GitHub Issues](https://github.com/bedeberna-debug/cuentaclara/issues)** — reportes de errores y sugerencias técnicas.
- **[¿Qué hay de nuevo?](LEEME.md)** — bitácora de desarrollo y estado documental.

## Técnica

Sin dependencias npm externas ni frameworks: HTML, CSS y JavaScript vanilla, con los datos empaquetados en `js/data.js` para uso offline. La documentación interna de arquitectura, controles y trazabilidad está en [`LEEME.md`](LEEME.md).
