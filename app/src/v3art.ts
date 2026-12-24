// The front page's drawings: one for each box of the matrix, and one for each step of the methodology. They show an idea, never real figures.
import { s } from './v3lib.js';

type Point = [x: number, y: number];
const dot = (cls: string, [cx, cy]: Point, r = 5): SVGElement => s('circle', { class: cls, cx, cy, r });
const path = (cls: string, d: string, width?: number): SVGElement => s('path', { class: cls, d, ...(width ? { 'stroke-width': width } : {}) });
const block = (cls: string, x: number, y: number, width: number, height: number, rx = 2): SVGElement => s('rect', { class: cls, x, y, width, height, rx });
/** A topic: a line between its two ends. */
const topic = (y: number, from: number, to: number): SVGElement[] => [path('l', `M${from} ${y}H${to}`), path('l', `M${from} ${y - 4}V${y + 4}M${to} ${y - 4}V${y + 4}`)];
const ROWS = [10, 30, 50, 70];
/** A chamber: `yes` of its seats are filled. */
const chamber = (yes: number): SVGElement[] => ([[28, 7], [42, 11], [56, 15]] as Point[]).flatMap(([reach, seats]) => Array.from({ length: seats }, (_, i) => {
  const a = Math.PI * (i + 0.5) / seats;
  return dot(i < seats * yes ? 'o' : 'h', [100 - reach * Math.cos(a), 70 - reach * Math.sin(a)], 4.2);
}));
/** Payers, the group in the middle, and those the group pays. */
const PAYERS = [14, 42, 68], PAID = [8, 24, 40, 56, 72];
const DAYS = 'ffgffhfogffgfhffgfffofgffhffgfgfffogffhfgffffgfofhfgffgfhfffgoffgffhfg'; // one letter a day: voted, voted less, no vote, broke with the party
const CROWD: Point[] = [[24, 0], [36, 0], [48, 0], [36, 11], [60, 0], [84, 0], [118, 0], [142, 0], [154, 0], [166, 0], [154, 11], [178, 0], [166, 11], [154, 22]];
/** One topic's bills, in a pile at the end each moves toward. */
const BILLS: Point[] = [[4, 44], [4, 23], [180, 44], [180, 23], [180, 2]];

/** ART[row][column], in the order of the matrix's subjects: politicians, donors, bills, topics. */
const ART: (SVGElement[] | null)[][] = [
  [null, [176, 122, 84, 52, 30].map((w, i) => block(i ? 'f' : 'o', 10, 6 + i * 14, w, 9)),
    [...DAYS].map((c, i) => block(c, 10 + Math.floor(i / 5) * 13, 8 + i % 5 * 13, 10, 10)),
    ROWS.flatMap((y, i) => [...topic(y, 10, 190), dot('o', [[40, 158, 62, 176][i], y])])],
  [[...[8, 23, 38, 53, 68].flatMap((y, i) => [path('l', `M34 38C100 38 100 ${y} 170 ${y}`, [7, 5, 3.5, 2, 1.2][i]), dot('f', [170, y], 6)]), dot('o', [30, 38], 17)],
    [...PAYERS.map((y, i) => path(i ? 'l' : 'lo', `M22 ${y}C56 ${y} 60 40 92 40`)), ...PAID.map(y => path('l', `M108 40C140 40 144 ${y} 178 ${y}`)), ...PAYERS.map((y, i) => dot(i ? 'f' : 'o', [18, y], i ? 7 : 10)), dot('f', [100, 40], 16), ...PAID.map(y => dot('f', [182, y], 5))], null,
    ROWS.flatMap((y, i) => [...topic(y, 10, 190), dot('h', [[92, 108, 84, 100][i], y]), dot('o', [[52, 160, 70, 118][i], y])])],
  [chamber(0.6), null, null,
    [...[12, 40, 68].flatMap((y, i) => [path('l', `M44 40C70 40 66 ${y} 92 ${y}`), ...topic(y, 96, 190), dot('o', [[180, 108, 172][i], y])]), block('f', 12, 22, 32, 36, 3), path('d', 'M19 31H37M19 39H37M19 47H30')]],
  [[...topic(56, 8, 192), ...CROWD.map(([x, up]) => dot('f', [x, 56 - up]))],
    ROWS.flatMap((y, i) => [dot('f', [16, y], [9, 7, 5.5, 4][i]), ...topic(y, 40, 190), dot('o', [[170, 74, 150, 104][i], y])]),
    [...BILLS.flatMap(([x, y]) => [block('f', x, y, 16, 18), path('d', `M${x + 4} ${y + 5}H${x + 12}M${x + 4} ${y + 9}H${x + 12}M${x + 4} ${y + 13}H${x + 9}`, 1.8)]), path('lo', 'M12 72H188'), dot('o', [12, 72]), dot('o', [188, 72])], null],
];
const draw = (kids: SVGElement[]): SVGElement => s('svg', { class: 'art', viewBox: '0 0 200 80', 'aria-hidden': 'true' }, kids);
export const picture = (row: number, column: number): SVGElement => draw(ART[row][column]!.map(el => el.cloneNode(true) as SVGElement));
const person = (cls: string, x: number, y: number, k = 1): SVGElement[] => [dot(cls, [x, y], 7 * k), path(cls, `M${x - 13 * k} ${y + 25 * k}C${x - 13 * k} ${y + 5 * k} ${x + 13 * k} ${y + 5 * k} ${x + 13 * k} ${y + 25 * k}Z`)];
/** What one subject is. Politicians: in office, and outlined those who ran and lost. Donors: a person, a company, a group. Bills: a pile of papers. */
export const meaning = {
  politicians: (): SVGElement => draw([28, 64, 100, 136, 172].flatMap((x, i) => person(i === 2 ? 'o' : i > 2 ? 'h' : 'f', x, 28, 1.15))),
  donors: (): SVGElement => draw([...person('f', 32, 26, 1.3), block('o', 80, 12, 40, 48), path('d', 'M89 23H95M105 23H111M89 34H95M105 34H111M89 45H95M105 45H111', 5), ...person('f', 154, 32, 0.95), ...person('f', 184, 32, 0.95), ...person('f', 169, 22, 1.1)]),
  bills: (): SVGElement => draw([24, 62, 100, 138, 176].flatMap((x, i) => [block(i === 2 ? 'o' : 'f', x - 14, 20, 28, 36, 3), path('d', `M${x - 8} 29H${x + 8}M${x - 8} 37H${x + 8}M${x - 8} 45H${x + 2}`)])),
};

// The methodology: the same 24 records in every step. A dashed one is not published, and stays missing to the end.
const GRID = Array.from({ length: 24 }, (_, i) => ({ x: 14 + i % 6 * 30, y: 12 + Math.floor(i / 6) * 28, gone: [4, 15, 21].includes(i), unsettled: [8, 17].includes(i), dx: i * 37 % 13 - 6, dy: i * 53 % 11 - 5, turn: i * 71 % 41 - 20 }));
const TIES = [[0, 7], [7, 14], [14, 9], [9, 3], [14, 20], [9, 17], [17, 23], [12, 19]];
const record = (cls: string, { x, y, dx, dy, turn }: typeof GRID[number], loose = false): SVGElement => s('rect', { class: cls, x, y, width: 20, height: 18, rx: 3, ...(loose ? { transform: `translate(${dx} ${dy}) rotate(${turn} ${x + 10} ${y + 9})` } : {}) });
const grid = (look: (r: typeof GRID[number]) => string, loose = false): SVGElement[] => GRID.map(r => r.gone ? record('m', r) : record(look(r), r, loose));
const middle = (i: number): string => `${GRID[i].x + 10 + GRID[i].dx} ${GRID[i].y + 9 + GRID[i].dy}`;
const arrow = (x: number, from: number, to: number): SVGElement => { const back = to + (to < from ? 7 : -7); return path('lo', `M${x} ${from}V${to}M${x - 6} ${back}L${x} ${to}L${x + 6} ${back}`); };
/** A government with the shared list's new entry among its own. */
const government = (x: number): SVGElement[] => [block('h', x, 78, 52, 40, 5), ...Array.from({ length: 6 }, (_, i) => block(i ? 'f' : 'o', x + 7 + i % 3 * 14, 85 + Math.floor(i / 3) * 15, 10, 11))];
const STAGES: (() => SVGElement[])[] = [
  () => grid(() => 'u'), // what is published, and what is not
  () => grid(() => 'f', true), // in hand, each in its own shape
  () => [path('lo', TIES.map(([a, b]) => `M${middle(a)}L${middle(b)}`).join('')), ...grid(() => 'f', true)], // linked by what the filings and the news say
  () => grid(r => r.unsettled ? 'q' : 'f'), // in order, but for the two the raters disagree on
  () => grid(r => r.unsettled ? 'o' : 'f'),
  () => [block('h', 10, 6, 180, 34, 5), ...[24, 58, 92, 126, 160].map((x, i) => block(i ? 'f' : 'o', x, 14, 20, 18, 3)), arrow(34, 72, 47), arrow(100, 47, 72), arrow(166, 47, 72), ...government(8), ...government(74), ...government(140)], // one adds to the shared list, the others get it
];
export const stage = (i: number): SVGElement => s('svg', { class: 'stage', viewBox: '0 0 200 124', 'aria-hidden': 'true' }, STAGES[i]());
