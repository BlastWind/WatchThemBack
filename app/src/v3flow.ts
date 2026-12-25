// The arithmetic behind the New Money page: bubbles packed into a space, and faces sized so that all of them fit.
// Pure functions, no DOM, so npm test can check them.
import type { NodeId, Dollars } from './v3graph.js';

/** Whoever has a face on the page: a member's id, or the politician id of someone elected to a statewide office. */
export type MemberId = string;
/** What can be pointed at: 'k:<kind of donor>', 'd:<donor id>', 'p:<politician id>', 'more:<kind>' or 'more:' (more kinds). */
export type Key = string;
export type Pixels = number;
export interface Size { w: Pixels; h: Pixels }
export interface Circle { x: Pixels; y: Pixels; r: Pixels }
/** A bubble to place. `inside`: what an opened one holds. */
export interface Nest { key: Key; amount: Dollars; inside?: Nest[] }

const sum = (xs: Dollars[]): Dollars => xs.reduce((a, b) => a + b, 0);
export const addUp = <K>(pairs: [K, Dollars][]): Map<K, Dollars> => pairs.reduce((m, [k, v]) => m.set(k, (m.get(k) || 0) + v), new Map<K, Dollars>());

/** v3-year-<year>.json and v3-month-<month>.json: what the same donors gave then. `edges`: dollars for each edge of the graph, in its order.
 *  `flow`: to groups, to campaigns, to ballot measures, received. `small`'s count of donors is null in a sum: one donor may give in several months. */
export type Paid = [groups: Dollars, campaigns: Dollars, ballot: Dollars, received: Dollars | null];
export type Pairs = [number, Dollars][];
export interface PeriodDTO { people: MemberId[]; raised: Dollars[]; to: Record<NodeId, Pairs>; flow: Record<NodeId, Paid>; small: Record<string, [donors: number | null, to: Pairs, flow: Paid]>; within: Record<string, Dollars>; edges: Dollars[] }
export type Month = string; // '2024-03'
/** The fewest files that make a range: a whole year where the range covers all we have of it, single months otherwise. */
export function filesFor(months: Month[], from: Month, to: Month): string[] {
  const inside = months.filter(m => m >= from && m <= to), whole = (y: string): boolean => months.filter(m => m.startsWith(y)).every(m => m >= from && m <= to);
  return [...new Set(inside.map(m => whole(m.slice(0, 4)) ? 'v3-year-' + m.slice(0, 4) : 'v3-month-' + m))];
}
const addPaid = (a: Paid, b: Paid): Paid => [a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] == null || a[3] === -1 ? a[3] : a[3] + (b[3] || 0)]; // null and -1 say why there is no figure, the same in every period
/** Several periods as one. A pair refunded in full, or more was returned than given in the range, is not drawn; `raised` holds the net either way. */
export function addPeriods(ps: PeriodDTO[]): PeriodDTO {
  const merge = <T>(of: (p: PeriodDTO) => Record<string, T>, add: (a: T, b: T) => T): Record<string, T> => { const m = new Map<string, T>(); for (const p of ps) for (const [k, v] of Object.entries(of(p))) m.set(k, m.has(k) ? add(m.get(k)!, v) : v); return Object.fromEntries(m); };
  const pairs = (a: Pairs, b: Pairs): Pairs => [...addUp([...a, ...b])], given = (a: Pairs): Pairs => a.filter(([, x]) => x > 0), along = (of: (p: PeriodDTO) => Dollars[]): Dollars[] => of(ps[0]).map((_, i) => sum(ps.map(p => of(p)[i])));
  const to = merge(p => p.to, pairs), small = merge(p => p.small, (a, b): PeriodDTO['small'][string] => [null, pairs(a[1], b[1]), addPaid(a[2], b[2])]);
  return { people: ps[0].people, raised: along(p => p.raised), edges: along(p => p.edges), to: Object.fromEntries(Object.entries(to).map(([k, v]) => [k, given(v)] as const).filter(([, v]) => v.length)), flow: merge(p => p.flow, addPaid), within: merge(p => p.within, (a, b) => a + b),
    small: Object.fromEntries(Object.entries(small).map(([k, [n, v, paid]]) => [k, [n, given(v), paid]])) };
}

const GAP = 4, RIM = 7, TITLE = 22, SHRINK = 0.6; // between bubbles; inside an opened bubble's edge; for its name at the top; how far opening some may shrink the rest
/** Centres for circles that touch but never overlap, largest first, each as near the middle as it fits. `shape`: the space's proportions.
 *  shortcut: tries every pair of placed circles, fine to about 100 in one bubble; use a front chain beyond that. */
export function pack(radii: Pixels[], shape: Size): Circle[] {
  const order = [...radii.keys()].sort((a, b) => radii[b] - radii[a]), placed: Circle[] = [], out: Circle[] = [];
  const away = (x: number, y: number): number => (x / shape.w) ** 2 + (y / shape.h) ** 2;
  for (const i of order) {
    const r = radii[i] + GAP / 2, free = (c: Circle): boolean => placed.every(p => Math.hypot(p.x - c.x, p.y - c.y) >= p.r + r - 1e-6);
    const beside = placed.flatMap((p): Circle[] => [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dx, dy]) => ({ x: p.x + dx * (p.r + r), y: p.y + dy * (p.r + r), r })));
    const between = placed.flatMap((a, n) => placed.slice(n + 1).flatMap((b): Circle[] => {
      const A = a.r + r, B = b.r + r, dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
      if (!d || d > A + B) return [];
      const t = (A * A - B * B + d * d) / (2 * d), up = Math.sqrt(Math.max(0, A * A - t * t)), x = a.x + t * dx / d, y = a.y + t * dy / d;
      return [{ x: x + up * dy / d, y: y - up * dx / d, r }, { x: x - up * dy / d, y: y + up * dx / d, r }];
    }));
    const best = placed.length ? [...beside, ...between].map(c => ({ c, far: away(c.x, c.y) })).sort((a, b) => a.far - b.far).find(o => free(o.c))!.c : { x: 0, y: 0, r };
    placed.push(best); out[i] = { ...best, r: radii[i] };
  }
  return out;
}
const edges = (cs: Circle[]): { x: Pixels; y: Pixels } & Size => {
  const x = Math.min(...cs.map(c => c.x - c.r)), y = Math.min(...cs.map(c => c.y - c.r));
  return { x, y, w: Math.max(...cs.map(c => c.x + c.r)) - x, h: Math.max(...cs.map(c => c.y + c.r)) - y };
};
/** Every bubble's place. Area follows dollars on one scale, except that none is smaller than `least` and an opened one is as big as what it holds.
 *  The space grows downward when the bubbles would otherwise be too small to compare. */
export function nest(items: Nest[], space: Size, least: Pixels): { circles: Map<Key, Circle>; height: Pixels; scale: number } {
  if (!items.length) return { circles: new Map(), height: space.h, scale: 0 };
  const radius = (amount: Dollars, scale: number): Pixels => Math.max(least, scale * Math.sqrt(Math.max(0, amount)));
  const at = (scale: number, shape: Size): { circles: Map<Key, Circle>; box: Size } => {
    const held = items.map(n => { const cs = n.inside?.length ? pack(n.inside.map(x => radius(x.amount, scale)), { w: 1, h: 1 }) : [], e = cs.length ? edges(cs) : null, mid = e ? { x: e.x + e.w / 2, y: e.y + e.h / 2 } : { x: 0, y: 0 };
      return { cs, mid, r: cs.length ? RIM + TITLE / 2 + Math.max(...cs.map(c => Math.hypot(c.x - mid.x, c.y - mid.y) + c.r)) : radius(n.amount, scale) }; });
    const outer = pack(held.map(x => x.r), shape), box = edges(outer), dx = shape.w / 2 - box.x - box.w / 2, dy = shape.h / 2 - box.y - box.h / 2;
    return { box, circles: new Map(items.flatMap((n, i): [Key, Circle][] => { const o = { x: outer[i].x + dx, y: outer[i].y + dy, r: outer[i].r };
      return [[n.key, o], ...held[i].cs.map((c, j): [Key, Circle] => [n.inside![j].key, { x: o.x + c.x - held[i].mid.x, y: o.y + TITLE / 2 + c.y - held[i].mid.y, r: c.r }])]; })) };
  };
  const fits = (b: Size, s: Size): boolean => b.w <= s.w && b.h <= s.h;
  const enough = items.some(n => n.inside) ? SHRINK * nest(items.map(({ key, amount }) => ({ key, amount })), space, least).scale : 0;
  let shape = space;
  for (let i = 0; i < 20 && !fits(at(enough, shape).box, shape); i++) shape = { ...shape, h: shape.h * 1.12 };
  let lo = enough, hi = Math.sqrt(shape.w * shape.h / (Math.PI * (sum(items.map(n => n.amount)) || 1)));
  for (let i = 0; i < 12; i++) { const mid = (lo + hi) / 2; if (fits(at(mid, shape).box, shape)) lo = mid; else hi = mid; }
  const done = at(lo, shape);
  return { circles: done.circles, height: Math.max(shape.h, done.box.h), scale: lo };
}

/** The widest cell at which every face of every group fits the space. `head`: what each group needs besides its faces. `words`: room under a face once cells are wide enough for it. */
export function fitCell(counts: number[], space: Size, head: Pixels, words: (cell: Pixels) => Pixels): Pixels {
  const tall = (cell: Pixels): Pixels => sum(counts.map(n => head + Math.ceil(n / Math.max(1, Math.floor(space.w / cell))) * (cell + words(cell))));
  for (let cell = 64; cell > 20; cell--) if (tall(cell) <= space.h) return cell;
  return 20;
}
