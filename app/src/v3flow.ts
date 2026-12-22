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

/** One row for each name: a politician may have several committees, and one donor may pay them all. */
export const byName = <R extends { id: NodeId; total: Dollars; gifts: number }>(rows: R[]): R[] =>
  [...rows.reduce((m, r) => { const had = m.get(r.id); return m.set(r.id, had ? { ...had, total: had.total + r.total, gifts: had.gifts + r.gifts } : r); }, new Map<NodeId, R>()).values()];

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
