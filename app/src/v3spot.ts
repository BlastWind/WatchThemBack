// The arithmetic behind "Who funds whom": blocks sized by dollars, names on an arc, and politicians placed by the donors they share.
// Pure functions, no DOM, so npm test can check them.
import type { Dollars, NodeId } from './v3graph.js';
import type { Pixels } from './v3flow.js';

export interface Rect { x: Pixels; y: Pixels; w: Pixels; h: Pixels }
export interface Tile<T> extends Rect { item: T }
const sum = (xs: number[]): number => xs.reduce((a, b) => a + b, 0);

/** Blocks filling a rectangle, each block's area in proportion to its size, kept as square as can be (Bruls, Huizing and van Wijk, 2000). */
export function treemap<T>(sized: { item: T; size: number }[], box: Rect): Tile<T>[] {
  const all = sized.filter(s => s.size > 0).sort((a, b) => b.size - a.size), per = box.w * box.h / (sum(all.map(s => s.size)) || 1), tiles: Tile<T>[] = [];
  let { x, y, w, h } = box, rest = all.map(s => ({ item: s.item, area: s.size * per }));
  while (rest.length && w > 0 && h > 0) {
    const side = Math.min(w, h), worst = (n: number): number => { const row = rest.slice(0, n).map(r => r.area), t = sum(row); return Math.max(side * side * row[0] / (t * t), t * t / (side * side * row[n - 1])); };
    let n = 1;
    while (n < rest.length && worst(n + 1) <= worst(n)) n++;
    const row = rest.slice(0, n), deep = sum(row.map(r => r.area)) / side;
    let at = 0;
    for (const r of row) { const long = r.area / deep; tiles.push(w >= h ? { item: r.item, x, y: y + at, w: deep, h: long } : { item: r.item, x: x + at, y, w: long, h: deep }); at += long; }
    if (w >= h) { x += deep; w -= deep; } else { y += deep; h -= deep; }
    rest = rest.slice(n);
  }
  return tiles;
}

/** One name on an arc. */
export interface Spot { id: NodeId; name: string; amount: Dollars; group: string }
/** A run of names of one kind. `more` and `moreAmount`: the ones too small to be shown. */
export interface Group { name: string; total: Dollars; shown: Spot[]; more: number; moreAmount: Dollars }
export const OTHER_KINDS = 'Other kinds';
/** The `most` largest names in their groups, largest group first. Groups with nobody large enough become one, so nothing is lost. */
export function grouped(spots: Spot[], most: number): Group[] {
  const sorted = [...spots].sort((a, b) => b.amount - a.amount), named = new Set(sorted.slice(0, most).map(s => s.group));
  const by = sorted.reduce((m, s, i) => { const k = named.has(s.group) ? s.group : OTHER_KINDS; return m.set(k, [...(m.get(k) || []), [s, i < most] as [Spot, boolean]]); }, new Map<string, [Spot, boolean][]>());
  return [...by].map(([name, xs]): Group => { const rest = xs.filter(([, big]) => !big).map(([s]) => s); return { name, total: sum(xs.map(([s]) => s.amount)), shown: xs.filter(([, big]) => big).map(([s]) => s), more: rest.length, moreAmount: sum(rest.map(s => s.amount)) }; })
    .sort((a, b) => Number(a.name === OTHER_KINDS) - Number(b.name === OTHER_KINDS) || b.total - a.total);
}

export const LINE = 25, BETWEEN = 10, LEAST = 42; // a group is never shorter than its two-line label
/** Tops of the lines of every group (its names, then its "more" line), in the middle of `height` if they fit. */
export function stack(groups: Group[], height: Pixels, top: Pixels): { rows: Pixels[][]; height: Pixels } {
  const lines = groups.map(g => g.shown.length + (g.more ? 1 : 0)), room = lines.map(n => Math.max(LEAST, n * LINE)), tall = sum(room) + Math.max(0, groups.length - 1) * BETWEEN, all = Math.max(height, tall + top);
  let y = top + (all - top - tall) / 2;
  return { height: all, rows: lines.map((n, g) => { const from = y + (room[g] - n * LINE) / 2; y += room[g] + BETWEEN; return Array.from({ length: n }, (_, i) => from + i * LINE); }) };
}
/** How far an arc has moved right at height y: nothing at its ends, `bulge` in the middle. */
export const bend = (y: Pixels, height: Pixels, bulge: Pixels): Pixels => { const t = 2 * y / (height || 1) - 1; return bulge * (1 - t * t); };

/** How alike two politicians' donors are, 0 to 1 (cosine). A donor who gives to nearly everyone says little, so it counts for little. */
export function closeness(gifts: [who: number, amount: Dollars][][], people: number): number[][] {
  const v = Array.from({ length: people }, () => new Map<number, number>());
  gifts.forEach((to, d) => { const rare = Math.log(people / (to.length || 1)); if (rare > 0) for (const [p, x] of to) if (x > 0) v[p].set(d, Math.log1p(x) * rare); });
  const size = v.map(m => Math.sqrt(sum([...m.values()].map(x => x * x))));
  return v.map((a, i) => v.map((b, j) => { if (i === j) return 1; let dot = 0; for (const [d, x] of a) dot += x * (b.get(d) || 0); return dot / (size[i] * size[j] || 1); }));
}
/** Places in a rectangle, near for the alike and far for the rest (classical scaling), then pushed apart until no two are closer than `gap`. */
export function spread(alike: number[][], box: { w: Pixels; h: Pixels }, gap: { x: Pixels; y: Pixels }): { x: Pixels; y: Pixels }[] {
  const n = alike.length, d2 = alike.map(r => r.map(s => (1 - s) ** 2)), mean = d2.map(r => sum(r) / n), all = sum(mean) / n;
  const b = d2.map((r, i) => r.map((d, j) => -0.5 * (d - mean[i] - mean[j] + all))), axes: number[][] = [];
  for (let k = 0; k < 2; k++) {
    let v = Array.from({ length: n }, (_, i) => Math.sin((i + 1) * (k + 1) * 1.7));
    for (let t = 0; t < 150; t++) {
      const w = b.map(r => { let s = 0; for (let j = 0; j < n; j++) s += r[j] * v[j]; return s; });
      for (const a of axes) { const p = sum(w.map((x, i) => x * a[i])); w.forEach((_, i) => { w[i] -= p * a[i]; }); }
      const len = Math.sqrt(sum(w.map(x => x * x))) || 1;
      v = w.map(x => x / len);
    }
    axes.push(v);
  }
  // Half by value, half by rank: a few unusual people would otherwise squeeze everyone else into a corner.
  const fit = (v: number[], room: Pixels): Pixels[] => { const lo = Math.min(...v), hi = Math.max(...v), rank = new Map([...v.keys()].sort((i, j) => v[i] - v[j]).map((i, r) => [i, r / Math.max(1, n - 1)])); return v.map((x, i) => room * (0.5 * (x - lo) / (hi - lo || 1) + 0.5 * rank.get(i)!)); };
  const xs = fit(axes[0], box.w), ys = fit(axes[1], box.h), keep = (x: number, most: number): number => Math.min(most, Math.max(0, x));
  for (let t = 0; t < 400; t++) {
    let moved = false;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const dx = xs[j] - xs[i], dy = ys[j] - ys[i], over = { x: gap.x - Math.abs(dx), y: gap.y - Math.abs(dy) };
      if (over.x <= 0.5 || over.y <= 0.5) continue;
      moved = true;
      if (over.x / gap.x < over.y / gap.y) { const p = (dx < 0 ? -1 : 1) * over.x / 2; xs[i] = keep(xs[i] - p, box.w); xs[j] = keep(xs[j] + p, box.w); }
      else { const p = (dy < 0 ? -1 : 1) * over.y / 2; ys[i] = keep(ys[i] - p, box.h); ys[j] = keep(ys[j] + p, box.h); }
    }
    if (!moved) break;
  }
  return xs.map((x, i) => ({ x, y: ys[i] }));
}
