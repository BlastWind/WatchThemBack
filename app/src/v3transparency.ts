// The Transparency tab (/<government>/transparency): the pages of the site on top, and under them the data they are built from, each kind
// written once with a mark for every page that uses it. It is one address: picking a page's data or opening a record changes the page, never the address (the user, 2026-12-24).
// Every government is measured over the same years, 2000 to now unless the reader picks others, never from its own first year: one with only 2026 online must not look complete.
// One design for every government. The answers come from governments/<id>/transparency.json, checked by build/transparency.py.
import { day, get, govHref, h, out, plural, s, type Kid, yearRange, type View } from './v3lib.js';
import { ABSENT, covered, lacking, publishedIn, standing, yearsBy, type Published, type Short, type Standing, type Status, type Year, type Years } from './v3years.js';

type ItemId = string;
type PageId = 'money' | 'politicians' | 'topics' | 'committees' | 'laws';
/** `here`: the years on this site. `state`: the years the government has online. `short`: what is missing from it, which can differ by year. `provided`: how it is published, and for which years. `outside`: by someone other than the government. `access`: that a site turns programs away, how, and for which part when not all of it. */
interface Kind { id: ItemId; name: string; answer: string; pages?: PageId[]; here?: Years; state?: Years; short?: string | Short[]; /** Years do not apply to it. */ timeless?: true; /** Shown as part of this record, not on a row of its own. */ in?: ItemId; /** We have not looked for the years outside `here` and `state`. */ unsearched?: true }
interface RecordDTO extends Kind { status: Status; provided?: Published[]; outside?: true; access?: ['closed', string, string?]; sources: [label: string, url: string][] }
interface GapDTO { items: ItemId[]; fix: string }
/** `labels`: what we added ourselves. It is not part of the public record, so it is listed apart and never counted with it. */
interface TransparencyDTO { name: string; checked: string; groups: { name: string; items: RecordDTO[] }[]; gaps: GapDTO[]; labels?: Kind[] }

const PAGES: [id: PageId, name: string, path: string][] = [['money', 'Money web', ''], ['politicians', 'Politicians', 'politician/…'], ['topics', 'Issues', 'issues'], ['committees', 'Committees', 'committees'], ['laws', 'Laws', 'laws']];
const HAVE: Record<Standing, string> = { missing: 'Missing', waiting: 'Not yet', partial: 'Partial', held: 'Yes' };
const MODE: Record<Published[0], string> = { bulk: 'Bulk file', pages: 'Web pages or PDFs (needs scraping)' };
/** Shown on pointing at the tag (the user, 2026-12-25). `who` publishes it: the government, or '' for anyone else. */
const HOW: Record<Published[0], (who: string) => string> = { bulk: who => who ? who + ' publishes these as a bulk file.' : 'Published as a bulk file.', pages: who => who ? who + ' publishes these, and they require scraping.' : 'Published on web pages, which require scraping.' };
/** Shown on pointing at the label. True of every site here: raters/pages.py and governments/<id>/fetch/ say they are "research-client" and take a refusal as final. */
const WHY = 'The site rejects AI agents. This is easy to bypass, but we do not pretend to be a normal user to get in.';
const ORDER: Standing[] = ['missing', 'waiting', 'partial', 'held'], GAPS = ORDER.slice(0, 3);
const START: Year = '2000';
/** The years the reader picked; null is START to the year of the check. */
let picked: Years | null = null;
const isPage = (x: string): x is PageId => PAGES.some(([id]) => id === x);
/** A site that turns programs away matters only while it covers some of the years shown. */
const barrier = (r: Partial<RecordDTO>, shown: Years): RecordDTO['access'] => !r.access ? undefined
  : /\d/.test(r.access[2] || '') && covered(r.here, shown) === covered(shown, shown) ? undefined : r.access;
/** Red: it stops us from having any of the record in the years shown. Otherwise yellow, and the words say which part. */
const blocked = (r: Partial<RecordDTO>, shown: Years): boolean => !r.access![2] || /\d/.test(r.access![2]) && !covered(r.here, shown);
const whyNot = ([, text, part]: ['closed', string, string?]): string => { const why = [text, WHY].filter(Boolean).join('. '); return part ? part + ': ' + (text ? why : why.replace(/^./, c => c.toLowerCase())) : why; };
/** What to show on the next drawing: a page's data, a record, 'all', or '' for the page as it opens. Read once, so a later visit starts afresh. */
let next: PageId | ItemId = '';
/** Whether a page is empty because of us: records it needs are published, and none is on this site yet. */
export const notLoaded = async (page: PageId): Promise<boolean> => { const d = await get<TransparencyDTO>('v3-transparency').catch(() => null); return !!d && d.groups.some(g => g.items.some(r => r.pages?.includes(page) && standing(r, [START, d.checked.slice(0, 4)]) === 'waiting')); };
/** A link from another page to one record here. */
export const gapLink = (id: ItemId, text: string): HTMLElement => h('a', { href: govHref('transparency'), onclick: (e: MouseEvent) => { if (!e.button && !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) next = id; } }, text);
const placeOf = (id: ItemId): string => 'record-' + id;
const mark = (look: Standing): HTMLElement => h('i', { class: 'tmark ' + look, 'aria-hidden': 'true' });
const say = (x: Years): string => x[0] === x[1] ? x[0] : x[0] + ' to ' + x[1];

// ---- the pages, each drawn small ----
const box = (x: number, y: number, w: number, tall: number, c: string): SVGElement => s('rect', { x, y, width: w, height: tall, rx: 1.5, class: c });
const dot = (cx: number, cy: number, r: number, c: string): SVGElement => s('circle', { cx, cy, r, class: c });
const line = (x1: number, y1: number, x2: number, y2: number): SVGElement => s('line', { x1, y1, x2, y2 });
const WEB = [[24, 16, 7], [20, 58, 5], [52, 74, 4], [104, 12, 5], [136, 30, 8], [118, 68, 6], [44, 34, 3]] as const;
const SKETCH: Record<PageId, () => SVGElement[]> = {
  money: () => [...WEB.map(([x, y]) => line(80, 42, x, y)), dot(80, 42, 12, 'a'), ...WEB.map(([x, y, r]) => dot(x, y, r, 'm'))],
  politicians: () => ([[14, 50, 30], [42, 42, 14], [70, 56, 24]] as const).flatMap(([y, w, f]) => [dot(20, y, 8, 'm'), box(36, y - 6, w, 5, 'd'), box(36, y + 3, w / 1.6, 3, 'l'), box(112, y - 4, 36, 7, 'l'), box(112, y - 4, f, 7, 'a')]),
  topics: () => [box(30, 10, 100, 6, 'd'), line(16, 42, 144, 42), dot(16, 42, 6, 'a'), dot(144, 42, 6, 'a'), ...[38, 50, 59, 98, 112, 122].map(x => dot(x, 42, 3.5, 'd')), box(6, 62, 40, 4, 'l'), box(114, 62, 40, 4, 'l')],
  committees: () => [box(8, 8, 144, 12, 'l'), ...([[28, 56, 24], [45, 46, 14], [62, 60, 20]] as const).flatMap(([y, w, f]) => [box(8, y, w, 5, 'd'), box(84, y, 24, 5, 'm'), box(124, y, f, 5, 'a'), line(8, y + 10, 152, y + 10)])],
  laws: () => ([[12, 0, 74], [28, 12, 56], [44, 12, 66], [60, 0, 60], [75, 12, 48]] as const).flatMap(([y, x, w], i) => [box(8, y - 2, 5, 7, 'm'), box(22 + x, y - 1, w, 5, x ? 'm' : 'd'), box(130, y - 1, 20, 6, i % 2 ? 'l' : 'a')]),
};
const pageCard = ([id, name, path]: typeof PAGES[number], records: RecordDTO[], chosen: string, shown: Years, pick: (id: string) => void): HTMLElement => {
  const mine = records.filter(r => r.pages?.includes(id)), n = (look: Standing): number => mine.filter(r => standing(r, shown) === look).length;
  return h('article', { class: chosen === id ? 'on' : '' },
    h('button', { type: 'button', class: 'tpick', 'aria-pressed': String(chosen === id), onclick: () => pick(chosen === id ? 'all' : id) },
      h('span', { class: 'twin', 'aria-hidden': 'true' }, h('i', null), h('i', null), h('i', null), h('span', null, govHref(path))), s('svg', { viewBox: '0 0 160 84', 'aria-hidden': 'true' }, SKETCH[id]()),
      h('b', null, name), h('small', null, plural(mine.length, 'item') + ' required'), GAPS.filter(n).map(look => h('span', { class: 'thave ' + look }, mark(look), n(look) + ' ' + HAVE[look].toLowerCase()))));
};

// ---- the data ----
/** What each part of the bar is, in words. */
const partsOf = (r: Kind & Partial<RecordDTO>, shown: Years): [look: string, text: string][] => {
  const y = yearsBy(r, shown), closed = r.access && (!r.access[2] || /\d/.test(r.access[2]));
  return ([['on', 'We have', y.ours], ['off', 'Not added yet', y.theirs],
    ['', !r.sources ? 'Not labelled' : closed ? 'Bots not allowed' : r.unsearched ? 'We have not looked' : 'We can\'t find', y.none]] as const).filter(([, , years]) => years).map(([look, name, years]) => [look, name + ': ' + years]);
};
/** A bar and one count, so every row looks the same; the exact years are in the tip and in the opened row. */
const yearsOf = (r: Kind & Partial<RecordDTO>, shown: Years, absent: boolean): Kid => {
  if (r.timeless || !r.here && !absent) return h('span', { class: 'tna' }, 'N/A');
  const [from, to] = shown.map(Number), all = covered(shown, shown), share = (n: number): string => Math.max(0, n) / all * 100 + '%';
  const at = (x: Years | undefined, c: string): Kid => x && covered(x, shown) ? h('i', { class: c, style: `left:${share(Number(x[0]) - from)};right:${share(to - Number(x[1]))}` }) : null;
  return [h('span', { class: 'tspan', 'aria-hidden': 'true' }, at(r.state, 'off'), at(r.here, 'on'), h('span', { class: 'tip' }, partsOf(r, shown).map(([look, text]) => h('span', null, h('i', { class: look }), text)))), h('b', null, covered(r.here, shown) + ' of ' + all, h('span', { class: 'hide' }, ' years'))];
};
/** How it is published, as tags; without one, why there is nothing to tag. */
const provided = (r: Kind & Partial<RecordDTO>, shown: Years, who: string): Kid => {
  const access = barrier(r, shown), modes = publishedIn(r.provided, shown), several = (r.provided || []).length > 1;
  const tag = (id: string, look: string, name: string, tip: string): HTMLElement => h('span', { class: 'taccess ' + look, tabindex: 0, 'aria-describedby': `${id}-${r.id}` }, h('b', null, name), h('span', { class: 'tip', role: 'tooltip', id: `${id}-${r.id}` }, tip));
  const tags = [...modes.map(([mode, years]) => tag(mode, mode, MODE[mode], (several && years ? say(years) + ': ' : '') + HOW[mode](r.outside ? '' : who))), access ? tag('why', blocked(r, shown) ? 'all' : 'some', 'Bots not allowed', whyNot(access)) : null].filter(Boolean);
  return tags.length ? tags : !r.sources ? 'N/A' : r.status && ABSENT[r.status] || (r.unsearched ? 'We have not looked' : 'Not found by us');
};
const row = (r: Kind & Partial<RecordDTO>, who: string, chosen: string, shown: Years, pick: (id: string) => void, fix?: string): HTMLElement => {
  const look = standing(r, shown), absent = r.status && ABSENT[r.status],
    lack = look === 'held' ? '' : absent || (look === 'missing' ? 'Nothing we can read in these years' : look === 'waiting' ? r.status ? covered(r.state, shown) ? 'Online, not on this site yet' : 'We have not looked for these years' : 'Not labelled for these years' : 'Missing: ' + lacking(r, shown)), [first, ...others] = r.sources || [];
  return h('details', { class: look, open: r.id === chosen },
    h('summary', { id: placeOf(r.id) }, h('span', { class: 'tname' }, h('b', null, r.name)), h('span', { class: 'tprovided' }, provided(r, shown, who)),
      h('span', { class: 'tyears' }, yearsOf(r, shown, !!absent), h('span', { class: 'thave ' + look, ...(lack ? { tabindex: 0, 'aria-describedby': 'lack-' + r.id } : {}) }, mark(look), HAVE[look], lack ? h('span', { class: 'tip', role: 'tooltip', id: 'lack-' + r.id }, lack) : null)), h('span', { class: 'tsource' }, first ? out(first[1], first[0]) : 'Our own work'),
      h('span', { class: 'tuse' }, PAGES.filter(([id]) => r.pages?.includes(id)).map(([id, name]) => h('button', { type: 'button', class: chosen === id ? 'on' : '', onclick: () => pick(id) }, name)))),
    h('div', null, lack ? h('p', { class: 'tlack' }, lack + '.') : null, h('p', null, r.answer), r.here ? h('p', { class: 'source' }, partsOf(r, shown).map(([, text]) => text).join('. ') + '.') : null, fix ? h('p', null, h('b', null, 'What would fix it: '), fix) : null, others.length ? h('p', { class: 'source' }, 'Sources: ', r.sources!.map(([label, url], i) => [i ? ', ' : '', out(url, label)])) : null));
};

/** `redraw`: draws the page again after the reader picked years or a page's data, and focuses the control with that id.
 *  Gives the page, and the place on it to go to, if one was picked. */
export async function transparency(redraw: (focus: string) => void): Promise<{ view: View; place: string }> {
  const arg = next, pick = (id: string): void => { next = id; redraw(''); };
  next = '';
  const d = await get<TransparencyDTO>('v3-transparency').catch(() => null), top = (...kids: Kid[]): View => ({ title: 'Transparency', body: [h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Transparency'), d ? h('p', null, 'We encourage citizens to surface this report to their legislators and ask for missing data. ', h('a', { href: '/disclaimer' }, 'Disclaimer')) : null), kids] });
  if (!d) return { place: '', view: top(h('p', { class: 'blank' }, 'We have not checked this government\'s public record yet.')) };
  const all = d.groups.flatMap(g => g.items).filter(r => !r.in), used = all.filter(r => r.pages), labels = d.labels || [], page = isPage(arg) ? PAGES.find(([id]) => id === arg)! : null, record = [...all, ...labels].some(r => r.id === arg);
  const mine = <X extends Kind>(xs: X[]): X[] => xs.filter(r => r.pages && (!page || r.pages.includes(page[0]))), fix = new Map(d.gaps.flatMap(g => g.items.map(i => [i, g.fix] as const)));
  const years = [...used, ...labels].flatMap(r => [...(r.here || []), ...(r.state || [])]).map(Number), last = d.checked.slice(0, 4), usual: Years = [START, last], shown = picked || usual, first = Math.min(Number(START), ...years);
  // On a phone the whole list is very long, so each group starts folded and its line says what is missing inside.
  const folded = !page && matchMedia('(max-width: 640px)').matches, group = (name: string, rows: (Kind & Partial<RecordDTO>)[]): Kid => rows.length ? h('details', { class: 'tgroup', open: !folded || rows.some(r => r.id === arg) },
    h('summary', null, h('h3', null, name), GAPS.map(look => [look, rows.filter(r => standing(r, shown) === look).length] as const).filter(([, n]) => n).map(([look, n]) => h('span', { class: 'thave ' + look }, mark(look), n + ' ' + HAVE[look].toLowerCase()))),
    [...rows].sort((a, b) => ORDER.indexOf(standing(a, shown)) - ORDER.indexOf(standing(b, shown))).map(r => row(r, d.name, arg, shown, pick, standing(r, shown) === 'held' ? '' : fix.get(r.id)))) : null;
  const count = mine(used).length;
  return { place: record ? placeOf(arg) : page || arg === 'all' ? 'data' : '', view: top(h('div', { class: 'transp' }, h('div', null,
    yearRange(Array.from({ length: Number(last) - first + 1 }, (_, i) => String(first + i)), picked, usual, 'Reset', (range, focus) => { picked = range; next = arg; redraw(focus); }),
    h('section', { class: 'tpages', 'aria-label': 'Pages' }, h('div', null, PAGES.filter(([id]) => used.some(r => r.pages!.includes(id))).map(p => pageCard(p, used, arg, shown, pick))))),
    h('section', { class: 'tdata' }, h('header', null, h('h2', { id: 'data', tabindex: -1 }, page ? 'Data required for ' + page[1] : 'Data required'), h('span', null, page ? count + ' of ' + plural(used.length, 'item') : plural(count, 'item')), page ? h('button', { type: 'button', class: 'aslink', onclick: () => pick('all') }, 'Show all the data') : null),
      h('div', { class: 'tcols', 'aria-hidden': 'true' }, ['Data', 'Provided?', 'On this site, ' + say(shown), 'Source', 'Pages that use it'].map(x => h('span', null, x))),
      d.groups.map(g => group(g.name, mine(g.items))), mine(labels).length ? h('h2', null, 'Labels we added') : null, group('Our own work, not public data', mine(labels))),
    h('div', { class: 'tfoot source' }, all.filter(r => !r.pages).map(r => h('p', { id: placeOf(r.id), tabindex: -1 }, h('b', null, r.name + ': '), r.answer, ' ', r.sources.map(([label, url], i) => [i ? ', ' : '', out(url, label)]))),
      h('p', null, 'Checked by an AI agent on ' + day(d.checked, true) + '. A second agent answered five of the main questions without seeing the first answers, and agreed on all five. No person has checked every record.')))) };
}
