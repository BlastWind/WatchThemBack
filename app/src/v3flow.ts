// The arithmetic behind the New Money page: which names a picture shows, and where its boxes and bands go.
// Pure functions, no DOM, so npm test can check them. Every band is one reported payment total between two names.
// Nothing here carries a donor's dollars through a committee, because money mixes there.
import type { Net, NodeId, Dollars } from './v3graph.js';

/** Whoever has a face on the page: a member's id, or the politician id of someone who ran for a statewide office. */
export type MemberId = string;
/** A box on the page: 'me' (the centre), '<column>:<name id>', 'm:<member id>' (a face) or 'g:<chamber>-<party>'. */
export type Key = string;
export type Pixels = number;
export interface Payment { id: NodeId; name: string; note: string; amount: Dollars }
export interface Row extends Payment { key: Key; kind: 'name' | 'rest' }
/** ownScale: its dollars are drawn on a scale of their own, because they dwarf the rest of the picture. */
export interface Col { id: string; title: string; rows: Row[]; ownScale?: boolean }
export interface Link { from: Key; to: Key; amount: Dollars }
/** lit: members the centre paid. via: members paid by a committee the centre paid, which is not the same money. */
export interface Scene { cols: Col[]; links: Link[]; lit: Map<MemberId, Dollars>; via: Map<MemberId, Dollars> }
export interface Box { y: Pixels; h: Pixels }
export interface Band { from: Key; to: Key; amount: Dollars; y1: Pixels; h1: Pixels; y2: Pixels; h2: Pixels }

const sum = (xs: Dollars[]): Dollars => xs.reduce((a, b) => a + b, 0);
export const addUp = <K>(pairs: [K, Dollars][]): Map<K, Dollars> => pairs.reduce((m, [k, v]) => m.set(k, (m.get(k) || 0) + v), new Map<K, Dollars>());
export const faceKey = (m: MemberId): Key => 'm:' + m;

/** One row for each name: a politician may have several committees, and one donor may pay them all. */
export const byName = <R extends { id: NodeId; total: Dollars; gifts: number }>(rows: R[]): R[] =>
  [...rows.reduce((m, r) => { const had = m.get(r.id); return m.set(r.id, had ? { ...had, total: had.total + r.total, gifts: had.gifts + r.gifts } : r); }, new Map<NodeId, R>()).values()];

/** The largest `first` payments as rows, then one row for everyone else. */
export function top(col: string, payments: Payment[], first: number): Row[] {
  const all = [...payments].sort((a, b) => b.amount - a.amount), cut = all.length <= first + 1 ? all.length : first, rest = all.slice(cut);
  const rows = all.slice(0, cut).map((p, i): Row => ({ ...p, kind: 'name', key: col + ':' + (p.id || i) }));
  return rest.length ? [...rows, { key: col + ':rest', kind: 'rest', id: '', name: rest.length.toLocaleString('en-US') + ' more', note: 'show more', amount: sum(rest.map(p => p.amount)) }] : rows;
}

export interface Centre { ids: NodeId[]; name: string; note: string; paidIn: Payment[]; paidOut: Payment[]; politician: boolean }
/** One name in the middle. A funder: who paid it, it, the committees it paid, the members. A politician: who paid the payers, the payers, them. */
export function around(net: Net, c: Centre, members: Set<MemberId>, first: (col: string) => number): Scene {
  const nodes = net.graph.nodes, own = new Set(c.ids), at = (id: NodeId): number => net.byId.get(id) ?? -1;
  const memberOf = (id: NodeId): MemberId => { const n = nodes[at(id)], m = n?.member_id || n?.politician_id || ''; return members.has(m) ? m : ''; };
  const others = (ps: Payment[]): Payment[] => ps.filter(p => !own.has(p.id)); // between a politician's own committees: moved, not given
  const paidIn = others(c.paidIn), paidOut = others(c.paidOut), payers = top('in', paidIn, first('in'));
  const me: Row = { key: 'me', kind: 'name', id: c.ids[0], name: c.name, note: c.note, amount: Math.max(sum(paidIn.map(p => p.amount)), sum(paidOut.map(p => p.amount))) };
  const lit = addUp(paidOut.filter(p => memberOf(p.id)).map(p => [memberOf(p.id), p.amount]));
  const near: Link[] = [...payers.map(r => ({ from: r.key, to: 'me', amount: r.amount })), ...[...lit].map(([m, amount]) => ({ from: 'me', to: faceKey(m), amount }))];
  const inCol: Col = { id: 'in', title: 'Who paid ' + (c.politician ? 'them' : 'it'), rows: payers }, meCol: Col = { id: 'me', title: 'In the centre', rows: [me] };
  if (c.politician) {
    const steps = payers.flatMap(r => [...(net.got[at(r.id)]?.values() || [])].filter(e => !own.has(nodes[e[0]].id)).map(e => ({ payer: nodes[e[0]], to: r.key, amount: e[2] })));
    const rows = top('before', [...addUp(steps.map(x => [x.payer.id, x.amount]))].map(([id, amount]) => ({ id, name: nodes[at(id)].name, note: '', amount })), first('before'));
    const keyOf = new Map(rows.map(r => [r.id, r.key])), pairs = addUp(steps.map(x => [(keyOf.get(x.payer.id) || 'before:rest') + '\n' + x.to, x.amount]));
    const far = [...pairs].map(([k, amount]): Link => { const [from, to] = k.split('\n'); return { from, to, amount }; });
    return { cols: [{ id: 'before', title: 'Who paid the payers', rows, ownScale: true }, inCol, meCol], links: [...far, ...near], lit, via: new Map() };
  }
  const payees = top('out', paidOut.filter(p => !memberOf(p.id)), first('out'));
  const far = payees.flatMap(r => [...(net.paid[at(r.id)]?.values() || [])].map(e => ({ from: r.key, m: memberOf(nodes[e[1]].id), amount: e[2] })).filter(x => x.m));
  const pairs = addUp(far.map(x => [x.from + '\n' + faceKey(x.m), x.amount]));
  return { cols: [inCol, meCol, { id: 'out', title: 'Committees it paid', rows: payees }], lit, via: addUp(far.map(x => [x.m, x.amount])),
    links: [...near, ...payees.map(r => ({ from: 'me', to: r.key, amount: r.amount })), ...[...pairs].map(([k, amount]): Link => { const [from, to] = k.split('\n'); return { from, to, amount }; })] };
}

export const BASE = 38, GAP = 6, HEAD = 30; // a row's height before its dollars, the space between rows, a column's title
/** The height a scene needs, so every row keeps its name readable and some room is left to show dollars. */
export const heightFor = (cols: Col[], room: Pixels): Pixels => Math.max(room, ...cols.map(c => HEAD + c.rows.length * (BASE + GAP) + 120));
export type Scale = (from: Key) => number; // pixels per dollar of the bands leaving a box
/** Boxes for every row, on one scale for the whole picture so band widths can be compared across it; a column with ownScale has its own. */
export function place(cols: Col[], height: Pixels): { boxes: Map<Key, Box>; scale: Scale } {
  const spare = (c: Col): Pixels => Math.max(0, height - HEAD - c.rows.length * BASE - (c.rows.length - 1) * GAP);
  const fit = (cs: Col[]): number => { const all = cs.map(c => spare(c) / sum(c.rows.map(r => r.amount))).filter(Number.isFinite); return all.length ? Math.min(...all) : 0; };
  const shared = fit(cols.filter(c => !c.ownScale)), of = new Map(cols.flatMap(c => { const k = c.ownScale ? fit([c]) : shared; return c.rows.map((r): [Key, number] => [r.key, k]); }));
  const scale: Scale = key => of.get(key) || 0, tall = (r: Row): Pixels => BASE + r.amount * scale(r.key);
  const boxes = cols.flatMap(c => {
    const start = HEAD + (height - HEAD - sum(c.rows.map(tall)) - (c.rows.length - 1) * GAP) / 2;
    return c.rows.map((r, i): [Key, Box] => [r.key, { y: start + sum(c.rows.slice(0, i).map(tall)) + i * GAP, h: tall(r) }]);
  });
  return { boxes: new Map(boxes), scale };
}
/** Bands stacked inside the boxes they join, in the order of what they join, so they cross as little as they can. */
export function bands(links: Link[], boxes: Map<Key, Box>, scale: Scale): Band[] {
  const known = links.filter(l => boxes.has(l.from) && boxes.has(l.to)), mid = (k: Key): Pixels => { const b = boxes.get(k)!; return b.y + b.h / 2; };
  const stack = (end: 'from' | 'to', far: 'from' | 'to'): Map<Link, Box> => {
    const by = known.reduce((m, l) => m.set(l[end], [...(m.get(l[end]) || []), l]), new Map<Key, Link[]>());
    return new Map([...by].flatMap(([k, ls]) => {
      const total = sum(ls.map(l => l.amount * scale(l.from))), fit = Math.min(1, boxes.get(k)!.h / (total || 1)); // a face is smaller than its money: bands narrow to it
      let y = mid(k) - total * fit / 2;
      return ls.sort((a, b) => mid(a[far]) - mid(b[far])).map((l): [Link, Box] => { const h = l.amount * scale(l.from) * fit, box = { y, h }; y += h; return [l, box]; });
    }));
  };
  const out = stack('from', 'to'), into = stack('to', 'from');
  return known.map(l => ({ ...l, y1: out.get(l)!.y, h1: out.get(l)!.h, y2: into.get(l)!.y, h2: into.get(l)!.h }));
}
