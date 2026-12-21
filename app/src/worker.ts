// The deployed site's only code: the address lookup, as a Cloudflare Worker. Every other address is a static file
// that Cloudflare serves from app/static without running this (wrangler.jsonc sends only /api/* here first).
// Nothing a visitor typed is logged or stored.
import { lookup, type Roster } from './lookup';

interface Env {
  ASSETS: { fetch(input: Request | string): Promise<Response> };
  LOOKUPS?: { limit(options: { key: string }): Promise<{ success: boolean }> }; // absent when the binding is not configured
}
const json = (status: number, body: object): Response => new Response(JSON.stringify(body), { status, headers: {
  'Content-Type': 'application/json; charset=utf-8', 'Content-Security-Policy': "default-src 'self'", 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store' } });

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    if (url.pathname !== '/api/lookup') return json(404, { error: 'not found' });
    // JSON only: a page on another site cannot send this content type without a preflight we never answer.
    if (req.method !== 'POST' || (req.headers.get('content-type') ?? '').split(';')[0] !== 'application/json') return json(400, { error: 'bad request' });
    // Each lookup calls two public services on the visitor's behalf: keep one address from flooding them.
    const limited = env.LOOKUPS && !(await env.LOOKUPS.limit({ key: req.headers.get('cf-connecting-ip') ?? 'unknown' })).success;
    if (limited) return json(429, { error: 'Too many lookups from this connection. Wait a minute, or pick your members from the members list.' });
    let address: unknown;
    try {
      const text = await req.text();
      if (text.length > 2000) throw new Error('too large');
      address = JSON.parse(text)?.address;
    } catch {
      return json(400, { error: 'bad request' });
    }
    const roster = await (await env.ASSETS.fetch(new URL('/data/us-va/roster.json', url).toString())).json() as Roster;
    return json(...(await lookup(address, roster)));
  },
};
