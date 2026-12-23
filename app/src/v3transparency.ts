// The Transparency tab (/<government>/transparency): what the public record holds and, louder, what is missing from it; and, under
// /transparency/built, what the site shows of it so far. One design for every government. The answers come from
// governments/<id>/transparency.json, checked by build/transparency.py.
import { box, day, get, govHref, h, link, out, plural, tabs, type Kid, type View } from './v3lib.js';

type ItemId = string;
type Year = string;
type Years = [from: Year, to: Year];
type Status = 'file' | 'pages' | 'choice' | 'partial' | 'not-found' | 'unreachable' | 'not-recorded' | 'not-kept';
type Whose = 'government' | 'ours' | 'outlets';
interface RecordDTO { id: ItemId; name: string; status: Status; /** how it is partial, or what we chose */ note?: string; answer: string; sources: [label: string, url: string][] }
/** `items`: the records it explains, the main one first. */
interface GapDTO { items: ItemId[]; title: string; cannot: string; holder: string; whose: Whose; fix: string }
/** complete: everything published is in it. some: the view works, on part of the data. blocked: a record it needs is missing. */
type Progress = 'complete' | 'some' | 'not-built' | 'blocked';
interface ViewDTO { id: string; name: string; status: Progress; needs: ItemId[]; shows: string; missing?: string; published?: Years; loaded?: Years; /** the loaded years are not whole */ part?: boolean; /** where to see it, inside the government; '' is the money web */ page?: string }
interface Group<X> { name: string; items: X[] }
interface TransparencyDTO { name: string; checked: string; verdict: string; summary: string; groups: Group<RecordDTO>[]; gaps: GapDTO[]; views: Group<ViewDTO>[] }

const WORDS: Record<Status, string> = { 'not-recorded': 'Not recorded', 'not-kept': 'Not kept', unreachable: 'Recorded, out of reach', 'not-found': 'Not found by us', partial: 'Partial', file: 'Data file', pages: 'Web pages', choice: 'Our choice' };
/** What each look of a tile means: the three published kinds share the quiet one. */
const KEY: [Status, string][] = [['not-recorded', 'The government does not record it'], ['not-kept', 'It was not kept'], ['not-found', 'We have not found it'], ['unreachable', 'Recorded, but out of reach'], ['partial', 'Partial'], ['file', 'In hand: published, and we can get it']];
const WHOSE: Record<Whose, string> = { government: 'The government\'s: it does not publish this in a usable form.', ours: 'Ours, until someone finds a source or the office confirms it does not exist.', outlets: 'Neither: each outlet decides who may read its site.' };
const PROGRESS: Record<Progress, string> = { complete: 'Complete', some: 'Built, part of the data', 'not-built': 'Not built', blocked: 'Cannot be built yet' };
const BUILT = 'built', NARROW = '(max-width: 900px)';
const have = (r: RecordDTO): boolean => r.status === 'file' || r.status === 'pages' || r.status === 'choice';
const words = (r: RecordDTO): string => WORDS[r.status] + (r.note ? ': ' + r.note : '');
const count = <X extends { status: string }>(xs: X[], status: X['status']): number => xs.filter(x => x.status === status).length;
export const gapHref = (id: ItemId): string => govHref('transparency/' + encodeURIComponent(id));
const placeOf = (id: ItemId): string => 'record-' + id;
const sources = (r: RecordDTO): Kid => r.sources.map(([label, url], i) => [i ? ' · ' : '', out(url, label)]);
const chip = (look: string, text: string): HTMLElement => h('span', { class: 'rtile chip ' + look }, text);
const facts = (rows: [string, Kid][]): HTMLElement => h('dl', { class: 'rgap' }, rows.map(([k, v]) => h('div', null, h('dt', null, k), h('dd', null, v))));
const gapFacts = (g: GapDTO): HTMLElement => facts([['You cannot find out', h('b', null, g.cannot)], ['Who holds it', g.holder], ['What would fix it', g.fix], ['Whose gap', WHOSE[g.whose]]]);

/** Everything about one record, for the panel beside the map. */
const details = (r: RecordDTO, gap: GapDTO | undefined): Kid[] => [h('header', null, h('h3', null, r.name), chip(r.status, words(r))), h('p', null, r.answer), gap ? gapFacts(gap) : null, h('p', { class: 'source' }, 'Source: ', sources(r))];

/** The map: a tile for every record. Pointing at one shows its details beside the map; choosing it keeps them there, and in the address. */
function recordMap(d: TransparencyDTO, chosen: ItemId): HTMLElement {
  const records = d.groups.flatMap(g => g.items), gapOf = new Map(d.gaps.flatMap(g => g.items.map((i): [ItemId, GapDTO] => [i, g])));
  const panel = h('aside', { class: 'box rpanel', id: 'record-details', 'aria-live': 'polite' }), side = h('div', { class: 'rside' }, panel), slot = h('li', { class: 'rslot' });
  let kept = chosen;
  const show = (id: ItemId): void => {
    const r = records.find(x => x.id === id);
    panel.replaceChildren(...(r ? details(r, gapOf.get(id)) : [h('p', { class: 'sub' }, 'Point at a tile to see its details. Choose it to keep them open.')]).filter((k): k is Node => k instanceof Node));
  };
  /** Beside the map on a wide window, right under the chosen tile on a narrow one. */
  const settle = (): void => {
    tiles.forEach((b, id) => b.setAttribute('aria-pressed', String(id === kept)));
    const at = tiles.get(kept);
    if (matchMedia(NARROW).matches && at) { slot.replaceChildren(panel); at.parentElement!.after(slot); } else { slot.remove(); side.replaceChildren(panel); }
    show(kept);
  };
  const keep = (id: ItemId): void => { kept = kept === id ? '' : id; history.replaceState(null, '', kept ? gapHref(kept) : govHref('transparency')); settle(); };
  const peek = (id: ItemId) => (e: PointerEvent): void => { if (e.pointerType === 'mouse' && !matchMedia(NARROW).matches) show(id); };
  const tiles = new Map(records.map((r): [ItemId, HTMLElement] => [r.id, h('button', { type: 'button', class: 'rtile ' + r.status, id: placeOf(r.id), 'aria-controls': 'record-details', onclick: () => keep(r.id), onpointerenter: peek(r.id) },
    h('b', null, r.name), h('small', null, words(r)))]));
  const grid = h('div', { class: 'rgroups', onpointerleave: () => show(kept) }, d.groups.map(g => h('section', null, h('h3', null, g.name), h('ul', { class: 'rtiles' }, g.items.map(r => h('li', null, tiles.get(r.id)!))))));
  settle();
  const partial = count(records, 'partial'), hand = records.filter(have).length, missing = records.length - partial - hand;
  return h('section', { class: 'rmap' }, h('h2', null, d.name + ': ' + plural(missing, 'record') + ' missing, ' + partial + ' partial, ' + hand + ' in hand'),
    h('ul', { class: 'rkey', 'aria-label': 'What the tiles mean' }, KEY.filter(([s]) => records.some(r => r.status === s)).map(([s, text]) => h('li', null, h('i', { class: 'rtile ' + s, 'aria-hidden': 'true' }), text))),
    h('div', { class: 'rboard' }, grid, side));
}
function gapBox(g: GapDTO, of: (id: ItemId) => RecordDTO): HTMLElement {
  const main = of(g.items[0]);
  return box([h('h3', null, g.title), chip(main.status, words(main))], gapFacts(g), g.items.map(of).map(r => h('p', { class: 'sub' }, r.answer, ' ', sources(r))));
}
const recordTab = (d: TransparencyDTO, id: ItemId): Kid => {
  const byId = new Map(d.groups.flatMap(g => g.items).map(r => [r.id, r]));
  return [recordMap(d, id),
    h('section', { class: 'rgaps' }, h('h2', null, 'What is missing, most important first'), h('p', { class: 'sub' }, 'Some of these are not published. Others we have not found yet.'), d.gaps.map(g => gapBox(g, x => byId.get(x)!))),
    h('p', { class: 'source' }, 'Checked by an AI agent on ' + day(d.checked, true) + '. A second agent answered five of the main questions without seeing the first answers, and agreed on all five. No person has checked every record.')];
};

// ---- what we have built ----
const FIRST = 2012, LAST = 2026, YEARS = Array.from({ length: LAST - FIRST + 1 }, (_, i) => FIRST + i); // shortcut: Virginia's span; work it out from the views when a second government has its own
const within = (y: number, span?: Years): boolean => !!span && y >= Number(span[0]) && y <= Number(span[1]);
const span = (x: Years): string => x[0] === x[1] ? x[0] : x[0] + ' to ' + x[1];
/** One cell for each year: loaded, published but not loaded, or neither. The words under it say the same. */
const yearBar = (v: ViewDTO): HTMLElement => v.published || v.loaded ? h('div', { class: 'ryears' },
  h('div', { 'aria-hidden': 'true' }, YEARS.map(y => h('i', { class: within(y, v.loaded) ? 'on ' + (v.part ? 'in-part' : v.status) : within(y, v.published) ? 'off' : '', title: String(y) }))),
  h('small', null, v.loaded ? 'Loaded ' + (v.part ? 'part of ' : '') + span(v.loaded) : 'None loaded', v.published ? '. Published ' + span(v.published) : '')) : h('div', { class: 'ryears' }, h('small', null, 'No range of years'));
const viewRow = (v: ViewDTO, records: Map<ItemId, RecordDTO>): HTMLElement => h('li', null,
  h('div', null, h('b', null, v.page == null ? v.name : link(govHref(v.page), v.name)), chip(v.status, PROGRESS[v.status])),
  yearBar(v),
  h('div', null, h('p', null, v.shows), v.missing ? h('p', { class: 'rmiss' }, h('b', null, 'Missing: '), v.missing) : null,
    h('p', { class: 'source' }, 'Needs: ', v.needs.map((n, i) => [i ? ', ' : '', link(gapHref(n), records.get(n)!.name)]))));
const builtTab = (d: TransparencyDTO): Kid => {
  const views = d.views.flatMap(g => g.items), records = new Map(d.groups.flatMap(g => g.items).map(r => [r.id, r]));
  return [h('section', { class: 'rmap' },
      h('h2', null, plural(views.length, 'view') + ': ' + count(views, 'complete') + ' complete, ' + count(views, 'some') + ' built on part of the data, ' + count(views, 'not-built') + ' not built, ' + count(views, 'blocked') + ' out of reach'),
      h('p', { class: 'sub' }, 'Having the data is not the same as showing it. Each row says what the site shows today, which years are loaded, and what is still missing.'),
      h('ul', { class: 'rkey ryears', 'aria-label': 'What the years mean' }, h('li', null, h('i', { class: 'on complete' }), 'Loaded, and nothing more is published'), h('li', null, h('i', { class: 'on some' }), 'Loaded'), h('li', null, h('i', { class: 'on in-part' }), 'Loaded in part'), h('li', null, h('i', { class: 'off' }), 'Published, not loaded'), h('li', null, h('i', null), 'No file published'), h('li', null, 'Each bar runs from ' + FIRST + ' to ' + LAST + '.'))),
    d.views.map(g => h('section', { class: 'box flush rviews' }, h('header', null, h('h3', null, g.name), h('small', null, (Object.keys(PROGRESS) as Progress[]).filter(s => count(g.items, s)).map(s => count(g.items, s) + ' ' + PROGRESS[s].toLowerCase()).join(' · '))), h('ul', null, g.items.map(v => viewRow(v, records))))),
    h('p', { class: 'source' }, 'Counted from the site\'s own data and code on ' + day(d.checked, true) + '.')];
};

/** The page, and the place on it the address names, if it names one. Fails when there is no such record. */
export async function transparency(arg: ItemId | typeof BUILT): Promise<{ view: View; place: string }> {
  const d = await get<TransparencyDTO>('v3-transparency').catch(() => null), top = (lede: string, ...kids: Kid[]): View => ({ title: 'Transparency', body: [h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Transparency'), h('p', { class: 'lede' }, lede)), kids] });
  if (!d) return { place: '', view: top('We have not checked this government\'s public record yet.') };
  const record = arg !== BUILT && !!arg;
  if (record && !d.groups.some(g => g.items.some(r => r.id === arg))) throw new Error('no record ' + arg);
  return { place: record ? placeOf(arg) : '', view: top(d.verdict + '. ' + d.summary, tabs(govHref('transparency'), arg === BUILT ? BUILT : '', [['', 'The public record'], [BUILT, 'What we have built']]), arg === BUILT ? builtTab(d) : recordTab(d, arg)) };
}
