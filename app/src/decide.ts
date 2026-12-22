// The decision page: shows the questions that wait for the user's ruling and saves each answer to a file.
// Run: npm run decide -- <folder> [port]     (binds to 127.0.0.1 only; never deployed)
// <folder> holds queues/*.json, written by an agent (format: app/decide/README.md). Each answer is written to
// <folder>/answers.json as it is given. When the user presses "I am done" the server writes <folder>/submitted.json
// and exits, which is how an agent that started it in the background learns the answers are ready.
import { createServer, IncomingMessage, ServerResponse } from 'node:http';
import { readdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

export type Option = { value: string; label: string; sub?: string };
export type Item = { id: string; lines?: { k: string; v: string; num?: string; url?: string }[]; options: Option[] };
export type Queue = { order?: number; title: string; about?: string; stack?: boolean; items: Item[] };
export type Answer = { value: string; note: string; at: string };

const PAGE = resolve(__dirname, '..', 'decide');
const FILES: Record<string, [string, string]> = {
  '/': ['page.html', 'text/html; charset=utf-8'],
  '/page.css': ['page.css', 'text/css; charset=utf-8'],
  '/decide_page.js': ['decide_page.js', 'text/javascript; charset=utf-8'],
};

/** What a request may store, or null: a known question, one of its own answers (or none), a short note. */
export function checkAnswer(body: unknown, items: Map<string, Item>): { id: string; value: string; note: string } | null {
  if (typeof body !== 'object' || body === null) return null;
  const { id, value, note } = body as Record<string, unknown>;
  if (typeof id !== 'string' || typeof value !== 'string' || typeof note !== 'string' || note.length > 2000) return null;
  const item = items.get(id);
  if (!item || (value !== '' && !item.options.some((o) => o.value === value))) return null;
  return { id, value, note: note.trim() };
}

function send(res: ServerResponse, status: number, body: Buffer | object, type = 'application/json; charset=utf-8'): void {
  const data = Buffer.isBuffer(body) ? body : Buffer.from(JSON.stringify(body));
  res.writeHead(status, {
    'Content-Type': type, 'Content-Length': data.length, 'Content-Security-Policy': "default-src 'self'",
    'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store',
  });
  res.end(data);
}

async function readJson(req: IncomingMessage, limit: number): Promise<unknown> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of req) {
    if ((size += chunk.length) > limit) throw new Error('too large');
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

/** Write through a temporary file, so a crash never leaves half an answers file. */
async function save(file: string, data: unknown): Promise<void> {
  await writeFile(file + '.tmp', JSON.stringify(data, null, 1) + '\n');
  await rename(file + '.tmp', file);
}

async function main(folder: string, port: number): Promise<void> {
  // retired.json lists sections that later ones replaced: kept on disk with their answers, no longer asked.
  const retired: string[] = JSON.parse(await readFile(join(folder, 'retired.json'), 'utf8').catch(() => '[]'));
  const names = (await readdir(join(folder, 'queues'))).filter((n) => n.endsWith('.json') && !retired.includes(n)).sort();
  const queues: Queue[] = [];
  for (const n of names) queues.push(JSON.parse(await readFile(join(folder, 'queues', n), 'utf8')));
  queues.sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
  const items = new Map(queues.flatMap((q) => q.items.map((i) => [i.id, i] as [string, Item])));
  const answers = new Map<string, Answer>(Object.entries(
    JSON.parse(await readFile(join(folder, 'answers.json'), 'utf8').catch(() => '{}')) as Record<string, Answer>));
  const answered = () => [...answers].filter(([id, a]) => a.value && items.has(id)).length;
  let writing = Promise.resolve(); // one write to the file at a time

  const server = createServer((req, res) => {
    res.on('finish', () => console.error(req.method, (req.url ?? '').split('?')[0], res.statusCode));
    handle(req, res).catch(() => send(res, 500, { error: 'server error' }));
  });

  async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
    const path = (req.url ?? '').split('?')[0];
    if (req.method === 'GET') {
      if (path === '/api/state') return send(res, 200, { queues, answers: Object.fromEntries(answers) });
      const file = Object.hasOwn(FILES, path) ? FILES[path] : null;
      const data = file && (await readFile(join(PAGE, file[0])).catch(() => null));
      return data ? send(res, 200, data, file![1]) : send(res, 404, { error: 'not found' });
    }
    // JSON only: a page on another site cannot send this content type without a preflight we never answer.
    if (req.method !== 'POST' || (req.headers['content-type'] ?? '').split(';')[0] !== 'application/json') {
      return send(res, 400, { error: 'bad request' });
    }
    if (path === '/api/answer') {
      const ok = checkAnswer(await readJson(req, 8000).catch(() => null), items);
      if (!ok) return send(res, 400, { error: 'bad request' });
      if (ok.value || ok.note) answers.set(ok.id, { value: ok.value, note: ok.note, at: new Date().toISOString() });
      else answers.delete(ok.id);
      await (writing = writing.then(() => save(join(folder, 'answers.json'), Object.fromEntries(answers))));
      return send(res, 200, { ok: true });
    }
    if (path === '/api/done') {
      await writing;
      const done = { at: new Date().toISOString(), answered: answered(), of: items.size };
      await save(join(folder, 'submitted.json'), done);
      send(res, 200, done);
      console.log(`done: ${done.answered} of ${done.of} answered; answers in ${join(folder, 'answers.json')}`);
      server.close();
      setTimeout(() => process.exit(0), 200).unref();
      return;
    }
    send(res, 400, { error: 'bad request' });
  }

  server.listen(port, '127.0.0.1', () =>
    console.log(`${items.size} questions (${answered()} already answered) on http://127.0.0.1:${port}/`));
}

if (require.main === module) {
  const [folder, port] = process.argv.slice(2);
  if (!folder) throw new Error('usage: npm run decide -- <folder> [port]');
  main(resolve(folder), Number(port ?? 8010)).catch((e) => { console.error(String(e)); process.exit(1); });
}
