// Serve the TrackVA page and its pre-built data from app/static, plus the address lookup.
// Run: npm start [-- port]     (binds to 127.0.0.1 only)
// For one machine only. The public site runs on Cloudflare: static files plus worker.ts (see wrangler.jsonc).
import { createServer, IncomingMessage, ServerResponse } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, resolve, sep } from 'node:path';

const STATIC = resolve(__dirname, '..', 'static');
const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2',
};
import { lookup, type Roster } from './lookup';
export * from './lookup';

/** The file a URL path names inside app/static, or null. Only plain names: no dot files, no climbing out. */
export function staticFile(urlPath: string): string | null {
  if (urlPath === '/') urlPath = '/index.html';
  if (!/^(\/[A-Za-z0-9_-][A-Za-z0-9_.-]*)+$/.test(urlPath) || !(extname(urlPath) in TYPES)) return null;
  const file = join(STATIC, urlPath);
  return file.startsWith(STATIC + sep) ? file : null;
}

function send(res: ServerResponse, status: number, body: Buffer | object, type = TYPES['.json']): void {
  const data = Buffer.isBuffer(body) ? body : Buffer.from(JSON.stringify(body));
  res.writeHead(status, {
    'Content-Type': type, 'Content-Length': data.length, 'Content-Security-Policy': "default-src 'self'",
    'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store',
  });
  res.end(data);
}

async function readBody(req: IncomingMessage, limit: number): Promise<string> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of req) {
    if ((size += chunk.length) > limit) throw new Error('too large');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString('utf8');
}

async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
  const path = (req.url ?? '').split('?')[0];
  if (req.method === 'GET') {
    const file = staticFile(path);
    const data = file && (await readFile(file).catch(() => null));
    return data ? send(res, 200, data, TYPES[extname(file!)]) : send(res, 404, { error: 'not found' });
  }
  // JSON only: a page on another site cannot send this content type without a preflight we never answer.
  if (req.method !== 'POST' || path !== '/api/lookup' || (req.headers['content-type'] ?? '').split(';')[0] !== 'application/json') {
    return send(res, 400, { error: 'bad request' });
  }
  let address: unknown;
  try {
    address = JSON.parse(await readBody(req, 2000))?.address;
  } catch {
    return send(res, 400, { error: 'bad request' });
  }
  const roster: Roster = JSON.parse(await readFile(join(STATIC, 'data', 'us-va', 'roster.json'), 'utf8'));
  send(res, ...(await lookup(address, roster)));
}

if (require.main === module) {
  const port = Number(process.argv[2] ?? 8000);
  createServer((req, res) => {
    // Log method, path without query, status: nothing a visitor typed.
    res.on('finish', () => console.error(req.method, (req.url ?? '').split('?')[0], res.statusCode));
    handle(req, res).catch(() => send(res, 500, { error: 'server error' }));
  }).listen(port, '127.0.0.1', () => console.log(`TrackVA on http://127.0.0.1:${port}/`));
}
