// Edit mode: the real site on this computer, where text can be retyped on the page. Each change is saved to app/edits.json
// (address, old text, new text) for an agent to carry into the source. Run: npm run edit [-- port]     (127.0.0.1 only; never deployed)
import { createServer, IncomingMessage, ServerResponse } from 'node:http';
import { readFile, rename, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { handle as site, isPage, send, staticFile } from './server';

export type EditDTO = { page: string; was: string; now: string };
type Saved = EditDTO & { at: string };
const FILE = resolve(__dirname, '..', 'edits.json'), SCRIPT = resolve(__dirname, '..', 'decide', 'edit_page.js'), LIMIT = 40_000;

/** What a request may store, or null: an address and two texts. */
export function checkEdit(x: unknown): EditDTO | null {
  const { page, was, now } = (x ?? {}) as Record<string, unknown>;
  return typeof page === 'string' && page.startsWith('/') && page.length < 500 && typeof was === 'string' && was !== '' && typeof now === 'string' ? { page, was, now } : null;
}
/** The list with this edit in it: the latest text for a place replaces the one before, and text put back as it was leaves the list. */
export const withEdit = <E extends EditDTO>(all: E[], e: E): E[] => [...all.filter(o => o.page !== e.page || o.was !== e.was), ...(e.was === e.now ? [] : [e])];

async function body(req: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const c of req) { if ((size += c.length) > LIMIT) throw new Error('too large'); chunks.push(c); }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}
const read = async (): Promise<Saved[]> => { const t = await readFile(FILE, 'utf8').catch(() => '[]'); return JSON.parse(t) as Saved[]; };

if (require.main === module) {
  const port = Number(process.argv[2] ?? 8200);
  let writing: Promise<unknown> = Promise.resolve(); // one change to the file at a time
  const store = async (e: EditDTO): Promise<number> => {
    const all = withEdit(await read(), { ...e, at: new Date().toISOString() });
    await writeFile(FILE + '.tmp', JSON.stringify(all, null, 1) + '\n');
    await rename(FILE + '.tmp', FILE);
    return all.length;
  };
  const answer = async (req: IncomingMessage, res: ServerResponse): Promise<void> => {
    const path = (req.url ?? '').split('?')[0];
    // Only this computer's own address: another site's page can neither pose as it nor send JSON here without being asked first.
    if (!['127.0.0.1:' + port, 'localhost:' + port].includes(req.headers.host ?? '')) return send(res, 403, { error: 'not here' });
    if (req.method === 'GET' && path === '/edit_page.js') return send(res, 200, await readFile(SCRIPT), 'text/javascript; charset=utf-8');
    if (req.method === 'GET' && path === '/edits') { const edits = await read(); return send(res, 200, { count: edits.length, edits }); }
    if (req.method === 'GET' && (path === '/' || isPage(path))) {
      const page = (await readFile(staticFile('/')!, 'utf8')).replace('</body>', '<script type="module" src="/edit_page.js"></script>\n</body>');
      return send(res, 200, Buffer.from(page), 'text/html; charset=utf-8');
    }
    if (req.method !== 'POST') return site(req, res);
    const e = path === '/edits' && req.headers['content-type'] === 'application/json' ? checkEdit(await body(req).catch(() => null)) : null;
    if (!e) return send(res, 400, { error: 'bad request' });
    const count = writing.then(() => store(e));
    writing = count.catch(() => 0);
    send(res, 200, { count: await count });
  };
  createServer((req, res) => { answer(req, res).catch(() => send(res, 500, { error: 'server error' })); })
    .listen(port, '127.0.0.1', () => console.log(`Edit the site's text at http://127.0.0.1:${port}/ — changes are saved to app/edits.json`));
}
