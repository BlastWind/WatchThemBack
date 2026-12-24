// Serve the WatchThemBack page and its pre-built data from app/static.
// Run: npm start [-- port]     (binds to 127.0.0.1 only)
// For one machine only. The public site runs on Cloudflare: static files only (see wrangler.jsonc).
import { createServer, IncomingMessage, ServerResponse } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, resolve, sep } from 'node:path';

const STATIC = resolve(__dirname, '..', 'static');
const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.png': 'image/png', '.woff2': 'font/woff2',
  '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json',
};

/** The file a URL path names inside app/static, or null. Only plain names: no dot files, no climbing out. */
export function staticFile(urlPath: string): string | null {
  if (urlPath === '/') urlPath = '/index.html';
  if (!/^(\/[A-Za-z0-9_-][A-Za-z0-9_.-]*)+$/.test(urlPath) || !(extname(urlPath) in TYPES)) return null;
  const file = join(STATIC, urlPath);
  return file.startsWith(STATIC + sep) ? file : null;
}

/** A page's address, such as /us-va/politicians or /us-va/law/40.1-28.6: answered with index.html, which draws it. The public host does the same (wrangler.jsonc). */
export const isPage = (urlPath: string): boolean => /^(\/([^/.]|\.\d)+)+\/?$/.test(urlPath) && !urlPath.startsWith('/data/');

export function send(res: ServerResponse, status: number, body: Buffer | object, type = TYPES['.json']): void {
  const data = Buffer.isBuffer(body) ? body : Buffer.from(JSON.stringify(body));
  res.writeHead(status, {
    'Content-Type': type, 'Content-Length': data.length, 'Content-Security-Policy': "default-src 'self'; frame-src https://www.youtube-nocookie.com",
    'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store',
  });
  res.end(data);
}

export async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
  const path = (req.url ?? '').split('?')[0];
  if (req.method === 'GET') {
    const file = staticFile(isPage(path) ? '/' : path);
    const data = file && (await readFile(file).catch(() => null));
    return data ? send(res, 200, data, TYPES[extname(file!)]) : send(res, 404, { error: 'not found' });
  }
  send(res, 405, { error: 'method not allowed' });
}

if (require.main === module) {
  const port = Number(process.argv[2] ?? 8000);
  createServer((req, res) => {
    // Log method, path without query, status: nothing a visitor typed.
    res.on('finish', () => console.error(req.method, (req.url ?? '').split('?')[0], res.statusCode));
    handle(req, res).catch(() => send(res, 500, { error: 'server error' }));
  }).listen(port, '127.0.0.1', () => console.log(`WatchThemBack on http://127.0.0.1:${port}/`));
}
