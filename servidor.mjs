import http from 'node:http';
import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
let host = '127.0.0.1';
let port = 7100;

for (let index = 0; index < args.length; index += 1) {
  const arg = args[index];
  if (arg === '--host' && args[index + 1]) host = args[++index];
  else if (arg.startsWith('--host=')) host = arg.slice('--host='.length);
  else if (arg === '--port' && args[index + 1]) port = Number(args[++index]);
  else if (arg.startsWith('--port=')) port = Number(arg.slice('--port='.length));
  else {
    console.error(`Argumento no reconocido: ${arg}`);
    process.exit(2);
  }
}

if (!Number.isInteger(port) || port < 1 || port > 65535) {
  console.error('El puerto debe ser un entero entre 1 y 65535.');
  process.exit(2);
}

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jsonl': 'application/x-ndjson; charset=utf-8',
  '.csv': 'text/csv; charset=utf-8',
  '.pdf': 'application/pdf',
  '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.md': 'text/markdown; charset=utf-8'
};

function sendText(response, status, text) {
  response.writeHead(status, {
    'Content-Type': 'text/plain; charset=utf-8',
    'X-Content-Type-Options': 'nosniff'
  });
  response.end(text);
}

const server = http.createServer(async (request, response) => {
  try {
    if (!['GET', 'HEAD'].includes(request.method)) {
      sendText(response, 405, 'Método no permitido');
      return;
    }
    const url = new URL(request.url, `http://${request.headers.host || 'localhost'}`);
    let pathname;
    try {
      pathname = decodeURIComponent(url.pathname);
    } catch {
      sendText(response, 400, 'Ruta mal codificada');
      return;
    }
    if (pathname.includes('\0') || pathname.includes('\\')) {
      sendText(response, 400, 'Ruta inválida');
      return;
    }
    const relative = pathname === '/' ? 'index.html' : pathname.replace(/^\/+/, '');
    const target = path.resolve(root, relative);
    if (target !== root && !target.startsWith(root + path.sep)) {
      sendText(response, 403, 'Acceso fuera de la raíz denegado');
      return;
    }
    let info;
    try {
      info = await stat(target);
    } catch {
      sendText(response, 404, 'Archivo no encontrado');
      return;
    }
    if (!info.isFile()) {
      sendText(response, 404, 'Archivo no encontrado');
      return;
    }
    const headers = {
      'Content-Type': mimeTypes[path.extname(target).toLowerCase()] || 'application/octet-stream',
      'Content-Length': info.size,
      'X-Content-Type-Options': 'nosniff',
      'Cache-Control': 'no-cache'
    };
    response.writeHead(200, headers);
    if (request.method === 'HEAD') response.end();
    else createReadStream(target).pipe(response);
  } catch (error) {
    console.error(error);
    if (!response.headersSent) sendText(response, 500, 'Error interno del servidor');
    else response.destroy();
  }
});

server.on('error', (error) => {
  console.error(`No se pudo iniciar el servidor: ${error.message}`);
  process.exitCode = 1;
});

server.listen(port, host, () => {
  console.log(`Aplicación Normativa Contable disponible en http://${host}:${port}/`);
  console.log('Presione Ctrl+C para detener el servidor.');
});

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => server.close(() => process.exit(0)));
}
