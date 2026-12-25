// Two ways into the bills beside topics: the direction a bill moves in (more rules on businesses, more disclosure), and the section of the law it changed.
// A direction is put on a topic, never on a single bill, so a bill always shows it under the topic it came through. Data: build/views.py.
import { bodyShown, bodySwitch, billName, billRow, box, cap, db, entry, ENOUGH, facts, filterBox, fold, get, govHref, h, icon, label, leanKey, link, median, memberHref, num, out, pageHead, pct, plural, seg, share, shares, sourceTopics, sourceVotes, spectrum, title, billHref, topicHref, track,
  type BillRow, type Body, type Dir, type Kid, type Member, type View } from './v3lib.js';
import { billsOn, SIDES, toward, votesToward, type BillKey, type FinalVotesDTO, type Placed, type Side } from './v3sums.js';

export type DirectionsDTO = Record<string, Placed[]>;
interface LawsDTO { total: number; titles: [number: string, name: string][]; sections: SectionDTO[] }
type SectionDTO = [section: string, heading: string, title: number, chapter: string, url: string, bills: BillKey[]];

// ---- political axes ("directions" in the code and the data) ----
export const sideOf = (d: Dir, s: Side): string => s === 1 ? d.side_1 : d.side_2;
export const BY_AXIS = 'axes';
const AXES: [text: string, href: string][] = [['Issues', govHref('issues')], ['Political axes', govHref('issues/' + BY_AXIS)]];
/** An axis on the Issues page, or one member's votes on it. */
export const directionHref = (d: Dir, m?: Member): string => govHref(m ? 'axis/' + d.id + '/' + encodeURIComponent(m.id) : 'issues/' + BY_AXIS + '-' + d.id);
export const standsHref = (d: Dir): string => govHref('axis/' + d.id);
export const placements = (): Promise<DirectionsDTO> => get<DirectionsDTO>('v3-directions');
const rowsOf = (keys: Iterable<BillKey>): BillRow[] => [...keys].map(k => db.bill.get(k)).filter((b): b is BillRow => !!b);
type Tag = { d: Dir; side: Side };
const tag = ({ d, side }: Tag): HTMLElement => label(cap(sideOf(d, side)), directionHref(d));
const tagsBy = (pick: (p: Placed) => Side | null): Promise<Tag[]> => placements().then(all => db.site.directions.flatMap((d): Tag[] => { const side = (all[d.id] || []).map(pick).find(s => s); return side ? [{ d, side }] : []; }), () => []);
/** The directions one end of a topic stands for, as labels. */
export const topicTags = async (topic: string): Promise<Record<'A' | 'B', HTMLElement[]>> => { const tags = await tagsBy(p => p[0] === topic ? p[1] : null); return { A: tags.map(tag), B: tags.map(({ d, side }) => tag({ d, side: side === 1 ? 2 : 1 })) }; };
/** The directions a bill moves in, by way of its topics. */
export const billTags = async (bill: BillKey): Promise<HTMLElement[]> => (await tagsBy(p => SIDES.find(s => toward(p, s).includes(bill)) ?? null)).map(tag);

let chamber: Body = '';
/** A box whose content is one voting body's, with the switch between them. */
function byChamber(heading: Kid, draw: (body: Body) => Kid): HTMLElement {
  chamber = bodyShown(chamber);
  const el = h('div', { class: 'swap' }), show = (): void => el.replaceChildren(box([h('b', null, heading), bodySwitch(chamber, v => { chamber = v; show(); })], draw(chamber)));
  show();
  return el;
}
const middle = (i: number, body: Body, party: string): number => median(shares(i, m => m.body === body && m.party === party));

/** Every axis as a track, with the median of each party on it. */
export function axesOverview(all: DirectionsDTO): HTMLElement {
  const rows = db.site.directions.map((d, i) => ({ d, i, topics: (all[d.id] || []).length, bills: SIDES.reduce((a, s) => a + billsOn(all[d.id] || [], s).size, 0) })).sort((a, b) => b.bills - a.bills);
  const row = (body: Body) => ({ d, i, topics, bills }: typeof rows[number]): HTMLElement => {
    const [D, R] = ['D', 'R'].map(p => middle(i, body, p));
    return h('li', null, h('span', { class: 'line' }, link(directionHref(d), h('b', null, d.name)), h('small', null, facts(plural(topics, 'issue'), plural(bills, 'bill')))),
      db.usable[i] ? track('Median Democrat ' + pct(D) + ' toward ' + d.side_1 + ', median Republican ' + pct(R), [['tick pD', D], ['tick pR', R]], d)
        : [h('span', { class: 'track' }), h('span', { class: 'poles' }, h('small', null, d.side_2), h('small', null, d.side_1)), h('small', null, bills ? 'Too few votes to place the parties.' : 'No bill is on this axis yet.')]);
  };
  return byChamber('Where the parties stand', body => [h('p', { class: 'sub' }, 'The ticks are the median ', h('i', { class: 'key tick pD' }), 'Democrat and the median ', h('i', { class: 'key tick pR' }), 'Republican in the ' + body + '.'), h('ul', { class: 'leanings two' }, rows.map(row(body)))]);
}

export async function directionView(id: string, member: string): Promise<View> {
  const i = db.site.directions.findIndex(d => d.id === id), d = db.site.directions[i], m = db.member.get(member);
  if (!d || (member && !m)) throw new Error('no direction ' + id);
  const placed = (await placements())[id] || [];
  return m ? memberOn(d, i, placed, m) : wholeDirection(d, i);
}
/** Every bill that moves in a direction, latest first, each marked with its side. The arrows point as on the track: side 2 left, side 1 right. */
export function billsIn(d: Dir, placed: Placed[], from: BillRow[]): HTMLElement {
  const on = { 1: billsOn(placed, 1), 2: billsOn(placed, 2) }, el = h('div', { class: 'swap' }), all = from.filter(b => on[1].has(b[0]) || on[2].has(b[0]));
  const lean = (s: Side): HTMLElement => h('span', { class: 'label lean' }, s === 1 ? [cap(d.side_1), ' →'] : ['← ', cap(d.side_2)]);
  const show = (pick: string): void => {
    const rows = all.filter(b => !pick || on[Number(pick) as Side].has(b[0])).map(b => billRow(b, true, lean(on[1].has(b[0]) ? 1 : 2)));
    el.replaceChildren(box([seg('Side', [['', 'All bills ' + num(all.length)], ...([2, 1] as Side[]).map((s): [string, string] => [String(s), cap(sideOf(d, s)) + ' ' + num(on[s].size)])], pick, show), filterBox('Find a bill', () => rows)],
      rows.length ? h('ul', { class: 'list' }, fold(rows, 15, 'bills')) : h('p', { class: 'sub' }, 'No bill leans this way.')));
  };
  show('');
  return el;
}
/** Where each member stands on an axis. Its issues and bills are on the Issues page. */
function wholeDirection(d: Dir, i: number): View {
  return { title: d.name, body: [
    pageHead(d.name, [link(directionHref(d), 'See its issues and bills')], ...AXES, [d.name]),
    byChamber('Where each member stands', body => spectrum(db.site.members.filter(m => m.body === body && m.dirs[i][0] + m.dirs[i][1] >= ENOUGH).map(m => { const v = share(m, i)!, n = m.dirs[i][0] + m.dirs[i][1]; return { m, at: v, note: pct(Math.max(v, 1 - v)) + ' of ' + n + ' votes toward: ' + sideOf(d, v >= 0.5 ? 1 : 2), href: directionHref(d, m) }; }),
      [cap(d.side_2), 'Split', cap(d.side_1)], 'Members with at least ' + ENOUGH + ' final votes here. Pick one to see those votes.', 'No ' + body + ' member has ' + ENOUGH + ' final votes here.')),
    sourceVotes(), sourceTopics()] };
}
/** The bills behind one member's dot. */
async function memberOn(d: Dir, i: number, placed: Placed[], m: Member): Promise<View> {
  const votes = await entry<FinalVotesDTO>('v3/final', m.id).catch((): FinalVotesDTO => ({ Y: [], N: [] })), cast = votesToward(placed, votes), via = new Map(placed.flatMap(p => [...p[2], ...p[3]].map(k => [k, p[0]] as const)));
  const list = h('div', { class: 'swap' });
  const show = (s: Side): void => {
    const rows = cast[s].map(({ bill, yes, side }) => ({ b: db.bill.get(bill), yes, side })).filter((x): x is typeof x & { b: BillRow } => !!x.b).map(({ b, yes, side }) => { const t = db.topic.get(via.get(b[0])!);
      return h('li', null, h('p', null, label('Voted ' + (yes ? 'yes' : 'no'), undefined, yes ? 'yes' : 'no'), ' ', yes ? null : [label('Bill: ' + sideOf(d, side)), ' '], link(billHref(b[0]), h('b', null, billName(b[0]))), ' ', b[2]),
        t ? h('small', null, link(topicHref(t.id), t.question)) : null); });
    list.replaceChildren(box([seg('Votes toward', SIDES.map(x => [String(x), cap(sideOf(d, x)) + ' ' + num(cast[x].length)]), String(s), v => show(Number(v) as Side)), filterBox('Find a bill or issue', () => rows)],
      rows.length ? h('ul', { class: 'list' }, fold(rows, 20, 'votes')) : h('p', { class: 'sub' }, 'No vote toward this side.')));
  };
  const v = share(m, i), most: Side = cast[2].length > cast[1].length ? 2 : 1, all = cast[1].length + cast[2].length;
  show(most);
  const marks = ['D', 'R'].map((p): [string, number] => ['tick p' + p, middle(i, m.body, p)]);
  return { title: m.name + ', ' + d.name.toLowerCase(), body: [
    pageHead(d.name, all ? ['How ', link(memberHref(m), title(m)), ' voted. A no on a bill counts toward the opposite side.'] : [link(memberHref(m), title(m)), ' has no final vote here.'], ...AXES, [d.name, directionHref(d)], [m.name]),
    v == null ? null : box(null, leanKey(m), h('div', { class: 'leanings' }, track(pct(v) + ' toward ' + d.side_1, [...(db.usable[i] ? marks : []), ['at', v]], d))),
    all ? list : null, sourceVotes(), sourceTopics()] };
}
// ---- laws ----
export const lawHref = (section: string): string => govHref('law/' + encodeURIComponent(section));
const lawRow = ([section, heading, , , , bills]: SectionDTO): HTMLElement => h('li', null, h('span', { class: 'line' }, h('span', null, link(lawHref(section), h('b', null, '§ ' + section), ' ' + heading)), h('small', null, plural(bills.length, 'bill'))));
export async function lawsView(open: string): Promise<View> {
  const d = await get<LawsDTO>('v3-laws'), sessions = new Set(d.sections.flatMap(s => s[5]).map(k => db.bill.get(k)?.[10])), late = db.meta.sessions.slice(0, db.meta.sessions.findIndex(([s]) => sessions.has(s))); // sessions newer than any the law cites
  const titles = d.titles.map(([n, name], i) => { const sections = d.sections.filter(s => s[2] === i); return { n, name, sections, bills: new Set(sections.flatMap(s => s[5])).size }; }).sort((a, b) => b.bills - a.bills);
  const list = h('div', { class: 'box flush' }), row = ({ n, name, sections, bills }: typeof titles[number]): HTMLElement => {
    const inside = h('div', { class: 'tbills' }), fill = (): void => { if (!inside.childNodes.length) inside.append(h('ul', { class: 'list tight' }, fold([...sections].sort((a, b) => b[5].length - a[5].length).map(lawRow), 15, 'sections'))); };
    if (n === open) fill();
    return h('details', { class: 'trow', open: n === open, ontoggle: fill }, h('summary', null, h('span', null, h('b', null, name), h('small', null, facts('Title ' + n, plural(sections.length, 'section') + ' changed'))), h('span', { class: 'count' }, plural(bills, 'bill'))), inside);
  };
  const rows = titles.map(row), find = (e?: Event): void => {
    const q = e ? (e.target as HTMLInputElement).value.trim().toLowerCase().replace('§', ' ').split(/\s+/).filter(Boolean) : [];
    const hits = q.length ? d.sections.filter(s => { const text = (s[0] + ' ' + s[1] + ' ' + d.titles[s[2]][1] + ' ' + s[3]).toLowerCase(); return q.every(w => text.includes(w)); }) : [];
    list.replaceChildren(...(!q.length ? rows : hits.length ? [h('ul', { class: 'list tight' }, fold(hits.map(lawRow), 40, 'sections'))] : [h('p', { class: 'blank' }, 'No section we list matches. It may exist, and no bill here changed it.')]));
  };
  find();
  return { title: 'Laws', body: [
    pageHead('Laws', num(d.sections.length) + ' of the ' + num(d.total) + ' sections of ' + db.meta.names.law + ' were changed by a bill we list.'
      + (late.length ? ' Laws of the ' + late.map(([, name]) => name).join(' and the ') + ' are not here yet: ' + db.meta.names.law + ' online does not cite them so far.' : '')),
    h('label', { class: 'filter lawfind' }, icon('search'), h('span', { class: 'hide' }, 'Find a section'), h('input', { type: 'search', placeholder: 'Find a section by number or word', oninput: find })), list] };
}
export async function lawView(section: string): Promise<View> {
  const d = await get<LawsDTO>('v3-laws'), s = d.sections.find(x => x[0] === section);
  if (!s) throw new Error('no section ' + section);
  const [, heading, t, chapter, url, bills] = s, [n, name] = d.titles[t], rows = rowsOf(bills).map(b => billRow(b));
  return { title: '§ ' + section, body: [
    pageHead(heading, facts(cap(db.meta.names.law) + ', § ' + section, chapter && chapter !== name ? chapter : null, out(url, 'Read the section', icon('ext'))), ['Laws', govHref('laws')], [name, govHref('laws/' + encodeURIComponent(n))], ['§ ' + section]),
    box(h('b', null, 'Bills that changed it ', h('span', { class: 'count' }, rows.length)), h('ul', { class: 'list' }, fold(rows, 15, 'bills'))),
    h('p', { class: 'source' }, 'From the section\'s own history, which cites the acts that changed it, and the legislature\'s list of sections each bill amends.')] };
}
