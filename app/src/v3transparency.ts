// The Transparency tab (/<government>/transparency): what the public record holds and, louder, what is missing from it.
// One design for every government. The answers come from governments/<id>/transparency.json, checked by build/transparency.py.
import { box, day, db, get, govHref, h, moneyDates, out, plural, type Kid, type View } from './v3lib.js';

type ItemId = string;
type Status = 'file' | 'pages' | 'partial' | 'not-found' | 'unreachable' | 'not-recorded' | 'not-kept';
type Whose = 'government' | 'ours' | 'outlets';
interface RecordDTO { id: ItemId; name: string; status: Status; /** how it is partial */ note?: string; answer: string; sources: [label: string, url: string][] }
/** `items`: the records it explains, the main one first. */
interface GapDTO { items: ItemId[]; title: string; cannot: string; holder: string; whose: Whose; fix: string }
interface TransparencyDTO { checked: string; verdict: string; summary: string; groups: { name: string; items: RecordDTO[] }[]; gaps: GapDTO[] }

const WORDS: Record<Status, string> = { 'not-recorded': 'Not recorded', 'not-kept': 'Not kept', unreachable: 'Recorded, not reachable', 'not-found': 'Not found by us', partial: 'Partial', file: 'Published as a file', pages: 'Published on web pages' };
const WHOSE: Record<Whose, string> = { government: 'The government\'s: it does not publish this in a usable form.', ours: 'Ours, until someone finds a source or the office confirms it does not exist.', outlets: 'Neither: each outlet decides who may read its site.' };
const have = (r: RecordDTO): boolean => r.status === 'file' || r.status === 'pages';
const words = (r: RecordDTO): string => WORDS[r.status] + (r.note ? ': ' + r.note : '');
export const gapHref = (id: ItemId): string => govHref('transparency/' + encodeURIComponent(id));
/** Where on the page a gap is, so an address that names one can move there. */
export const gapPlace = (g: GapDTO): string => 'gap-' + g.items[0];

const tile = (r: RecordDTO): HTMLElement => h('li', null, h(have(r) ? 'span' : 'a', { class: 'rtile ' + r.status, href: have(r) ? null : gapHref(r.id) }, h('b', null, r.name), h('small', null, words(r))));
const legend = (records: RecordDTO[]): HTMLElement => h('ul', { class: 'rkey', 'aria-label': 'What the tiles mean' }, (Object.keys(WORDS) as Status[]).filter(s => records.some(r => r.status === s)).map(s => h('li', null, h('i', { class: 'rtile ' + s, 'aria-hidden': 'true' }), WORDS[s])));
const sources = (r: RecordDTO): Kid => r.sources.map(([label, url], i) => [i ? ' · ' : '', out(url, label)]);

function gapBox(g: GapDTO, of: (id: ItemId) => RecordDTO): HTMLElement {
  const el = box([h('h3', null, g.title), h('span', { class: 'rtile ' + of(g.items[0]).status }, words(of(g.items[0])))],
    h('dl', { class: 'rgap' }, ([['You cannot find out', g.cannot], ['Who holds it', g.holder], ['What would fix it', g.fix], ['Whose gap', WHOSE[g.whose]]] as const).map(([k, v]) => h('div', null, h('dt', null, k), h('dd', null, v)))),
    g.items.map(of).map(r => h('p', { class: 'sub' }, r.answer, ' ', sources(r))));
  el.id = gapPlace(g); el.tabIndex = -1;
  return el;
}

/** The page, and the place on it the address names, if it names one. Fails when there is no such gap. */
export async function transparency(id: ItemId): Promise<{ view: View; place: string }> {
  const d = await get<TransparencyDTO>('v3-transparency').catch(() => null);
  if (!d) return { place: '', view: { title: 'Transparency', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Transparency'), h('p', { class: 'lede' }, 'We have not checked this government\'s public record yet.')) } };
  const records = d.groups.flatMap(g => g.items), byId = new Map(records.map(r => [r.id, r])), of = (x: ItemId): RecordDTO => byId.get(x)!;
  const named = id ? d.gaps.find(g => g.items.includes(id)) : undefined;
  if (id && !named) throw new Error('no gap ' + id);
  const partial = records.filter(r => r.status === 'partial').length, published = records.filter(have).length, missing = records.length - partial - published;
  return { place: named ? gapPlace(named) : '', view: { title: 'Transparency', body: [
    h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Transparency: ' + d.verdict.charAt(0).toLowerCase() + d.verdict.slice(1)), h('p', { class: 'lede' }, d.summary)),
    h('section', { class: 'rmap' },
      h('h2', null, plural(missing, 'record') + ' missing, ' + partial + ' partial, ' + published + ' published'),
      h('p', { class: 'sub' }, 'We looked for ' + records.length + ' kinds of public record. Some of the missing ones are not published. Others we have not found yet. Choose one to see why.'),
      legend(records),
      d.groups.map(g => h('section', null, h('h3', null, g.name), h('ul', { class: 'rtiles' }, g.items.map(tile))))),
    h('section', { class: 'rgaps' }, h('h2', null, 'What is missing, most important first'), d.gaps.map(g => gapBox(g, of))),
    h('p', { class: 'sub' }, '“Published” means the record exists, not that this site shows all of it. So far we have loaded votes from the ' + db.meta.session + ' and money from ' + moneyDates() + '.'),
    h('details', { class: 'box' }, h('summary', null, h('b', null, 'How we checked'), h('small', null, 'every record, with its source')),
      h('p', { class: 'sub' }, 'Checked by an AI agent on ' + day(d.checked, true) + '. A second agent answered five of the main questions without seeing the first answers, and agreed on all five. No person has checked every row.'),
      d.groups.map(g => h('section', { class: 'rlist' }, h('h3', null, g.name), h('ul', null, g.items.map(r => h('li', null, h('b', null, r.name), ' ', h('span', { class: 'sub' }, words(r)), h('p', null, r.answer), h('p', { class: 'source' }, sources(r))))))))] } };
}

