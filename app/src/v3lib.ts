// Shared pieces of the site (static/index.html): DOM helpers, the data it reads, and the small
// components every page uses. No side effects on import. Wording stays neutral: what was voted, what was given.

// ---- DOM: every string reaches the page as a text node, never as markup ----
import { slot, type PackIndexDTO } from './v3pack.js';
import { countAt, prefs } from './v3settings.js';
import { yearsPicked } from './v3people.js';
export type Kid = Node | string | number | null | false | undefined | Kid[];
export type Attrs = Record<string, unknown> | null;
export const flat = (k: Kid): (Node | string)[] => Array.isArray(k) ? k.flatMap(flat) : k == null || k === false ? [] : [typeof k === 'number' ? String(k) : k];
function make<E extends Element>(node: E, attrs: Attrs, kids: Kid[]): E {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'style') (node as unknown as ElementCSSInlineStyle).style.cssText = String(v); // the server's CSP drops style attributes; the CSSOM is allowed
    else if (typeof v === 'function') node.addEventListener(k.slice(2), v as EventListener);
    else node.setAttribute(k, v === true ? '' : String(v));
  }
  node.append(...flat(kids));
  return node;
}
export const h = (tag: string, attrs: Attrs, ...kids: Kid[]): HTMLElement => make(document.createElement(tag), attrs, kids);
export const s = (tag: string, attrs: Attrs, ...kids: Kid[]): SVGElement => make(document.createElementNS('http://www.w3.org/2000/svg', tag), attrs, kids);

// ---- the record ----
/** A voting body, by its name in names.json: 'House', 'Senate', 'City Council'. */
export type Body = string;
export type Split = Record<string, [number, number]>;
export interface Dir { id: string; name: string; side_1: string; side_2: string }
/** `left`: sat in the session but holds the seat no longer. */
export interface Member { left?: boolean; id: string; body: Body; party: string; district: string; name: string; photo: string | null; dirs: [number, number][];
  raised: number | null; kinds: [number, number, number] | null; top: [string, string, number][]; /** Final votes by how much of the party voted one way: that percent, votes compared, votes against it. */ unity: [percent: number, of: number, broke: number][];
  /** Those two at the cut-off now in force (countBreaks). */ compared: number; breaks: number }
export type FunderRow = [id: string, name: string, kind: string, total: number, members: number, toD: number];
export interface Site { directions: Dir[]; members: Member[]; /** One person who held two ids: the old id, and the one their page is under now. */ joined: Record<string, string>; /** The dates the money covers; null before any filing is loaded. */ period: { from: string; to: string } | null }
export interface TopicCard { id: string; question: string; end_a: string; end_b: string; subject_ids: string[]; parent_id: string | null; bills: Record<string, number>; contested: Record<string, number> }
export interface Topics { subjects: { id: string; name: string }[]; topics: TopicCard[] }
export interface Meta { session: string; retrieved: string; source_name: string; source_url: string; /** Latest first. */ sessions: [code: string, name: string][]; names: NamesDTO }
/** What this government calls things, and where its records are (governments/<id>/names.json). The shared views name nothing themselves. */
export interface BodyDTO { name: Body; /** What its bills and history lines begin with. */ letter: string; /** One of its members, spelled as in `offices`, and the title before a name. */ member: string; short: string; /** The most members one district elects, 1 if not given (build/test_app.py). */ seats?: number }
/** What the shared views call things here: governments/<id>/names.json. `whole`: said of an office everyone votes for. `executive`: who a history line with the letter G is about.
 *  `to_voters`: letters of the measures that can go on the ballot. `unseen`: history lines that hide a vote, with the checklist question that says so. */
export interface NamesDTO { place: string; legislature: string; bodies: BodyDTO[]; offices: string[]; whole: string; executive: string; to_voters: string[]; /** How the votes were read, where the record does not name everyone who voted yes. */ votes_note?: string; unseen?: { letter: string; line: string; gap: string; text: string }; bills_site: string; law: string; elections_office: string; results_from: string; /** {election, YYYY-MM: {office: the day its terms begin}}, from the law or the official list; until then its winners are shown as elected, not in office. */ terms_start?: Record<string, Record<string, string>>; money: { name: string; gifts: string; payments: string; report: string; /** Where outside groups' whole filings are loaded too: what their totals count. The Money web then opens on money to politicians. */ wider?: string }; /** Left out where members' requests for the budget are not loaded: no tab then. */ budget?: { name: string; url: string }; /** Who introduces a measure, where it is not a chief patron with co-patrons. */ patron?: string; news: { since: string; outlets: string[] } }
export type BillRow = [key: string, number: string, title: string, outcome: string | null, patronId: string | null, patronName: string | null,
  topics: string[], house: [number, number] | null, senate: [number, number] | null, introduced: string, session: string, /** The committee it was first sent to, or ''. */ committee: string, /** What kind of routine business it is, '' if not settled, null if it is not routine. */ routine: string | null, /** The end it moves toward on each of its topics, in their order: A, B, or m for both. */ ends: string, /** Its own subjects, if it is on no topic. */ subjects: string[],
  /** The rest are only on a row of v3-measures.json: what it is, its page (ours, or an address), a note for the right edge, and the money raised for yes and for no. */ kind?: 'honor' | 'ballot' | 'order', href?: string, note?: string, raised?: [yes: number, no: number] | null];
export interface MeasuresDTO { rows: BillRow[]; axes: Record<string, [topic: string, endA: 1 | 2, one: string[], two: string[]][]> }
export interface Roll { body: Body; stage: string; date: string; yeas: number; nays: number; url: string; committee: string; /** The count the record prints, when its list of names is one short. */ printed?: [number, number]; votes: Record<'Y' | 'N' | 'O', string[]>; by_party: Split }
export interface BillPage { number: string; subjects: string[]; title: string; lis_url: string; summary: string; summary_kind: string; introduced: string; patron: { id: string | null; name: string } | null;
  outcome: { outcome: string; chamber: string; place: string; date: string; line: string } | null; topics: { id: string; end: string; reason: string; basis: string; centrality: 'main' | 'secondary' }[];
  history: [date: string, chamber: string, text: string, roll: string][]; rolls: Record<string, Roll>; referred: string[]; session: string; routine: string | null; patrons: [member: string, role: string][];
  laws?: [section: string, heading: string, url: string][] | null;
  governor?: [date: string, action: string, chapter: string, name: string][] }
/** Every committee and subcommittee (v3-committees.json): id -> [name, chamber, parent committee id or '', member ids now, {earlier session: member ids then}]. */
export type Committees = Record<string, [name: string, body: Body, parent: string, members: string[], before: Record<string, string[]>]>;
export interface FunderPage { id: string; name: string; kind: string; industry: { id: string; name: string; behind: string; source: string; /** By rule, from the business written in the filings: we found no page. */ stated?: boolean } | null; about?: { text: string; source: string; decided_by: string } | null; status: string; spellings: string[]; gave_to: { member_id: string; politician_id?: string; name: string; total: number; gifts: number; first_date: string; last_date: string }[] }
export type View = { title: string; body: Kid; wide?: boolean };
/** One government the site has data for (static/governments.json). */
export interface Gov { id: string; name: string; level: string; parent: { id: string; name: string } | null; body: string; session: string; /** the months its money covers */ money: string; download: string;
  /** ids of the pages the front page opens as examples */ examples?: Record<'bill' | 'legislator' | 'topic' | 'politician' | 'funder', string> }

/** A picture that does not come from the legislature's member list (v3-pictures.json): a politician's portrait or an organisation's own logo.
 *  `credit` and `licence` are blank for a logo. */
export type PictureDTO = [file: string, source: string, credit: string, licence: string, licenceUrl: string];
export const db = { pictures: {} as Record<string, PictureDTO>, site: null as unknown as Site, topics: null as unknown as Topics, meta: null as unknown as Meta, bills: [] as BillRow[], funders: [] as FunderRow[],
  member: new Map<string, Member>(), topic: new Map<string, TopicCard>(), bill: new Map<string, BillRow>(), usable: [] as boolean[] };
/** The government being looked at. Every data file, link and photo below is under its id, so one government's data
 *  is only downloaded when that government is opened. */
export const here = { gov: '' };
const cache = new Map<string, Promise<unknown>>();
export function get<X>(path: string): Promise<X> {
  const url = '/data/' + here.gov + '/' + path + '.json';
  if (!cache.has(url)) cache.set(url, fetch(url).then(r => { if (!r.ok) throw new Error(path); return r.json(); }));
  return cache.get(url) as Promise<X>;
}
/** One donor, bill, topic or person, out of the pack that holds it (build/pack.py). Fails when there is none with that id. */
export async function entry<X>(folder: 'network/node' | 'network/pay' | 'funder' | 'v3/bill' | 'money' | 'topic' | 'v2/member' | 'v3/budget' | 'v3/final' | 'v3/said', id: string): Promise<X> {
  const packs = (await get<PackIndexDTO>('pack/index'))[folder], dir = 'pack/' + folder.replace('/', '-') + '/';
  if (packs?.own.includes(id)) return get<X>(dir + 'own/' + id);
  const all = packs ? await get<Record<string, X>>(dir + slot(id, packs.n)) : {};
  if (!Object.hasOwn(all, id)) throw new Error(folder + ' ' + id);
  return all[id];
}
export const ENOUGH = 10; // a direction is shown only when the median member has this many counted votes on it
/** Set every member's votes compared and breaks to the cut-off the reader chose. */
export function countBreaks(): void { for (const m of db.site?.members || []) [m.compared, m.breaks] = countAt(m.unity, prefs.now.cut); }
let loading = { gov: '', done: Promise.resolve() };
/** Make `gov` the government in view and load its summary files; a no-op when it already is. */
export function load(gov: string): Promise<void> {
  if (loading.gov === gov) return loading.done;
  here.gov = gov;
  Object.assign(db, { topics: { topics: [], subjects: [] }, topic: new Map(), bills: [], bill: new Map(), funders: [] });
  const done = Promise.all([get<Site>('v2'), get<Meta>('meta'), get<Record<string, PictureDTO>>('v3-pictures').catch(() => ({}))]).then(([site, meta, pictures]) => {
    if (here.gov !== gov) return; // another government was opened while this one loaded
    Object.assign(db, { site, meta, pictures });
    countBreaks();
    db.member = new Map(site.members.map(m => [m.id, m]));
    db.usable = site.directions.map((_, d) => median(site.members.map(m => m.dirs[d][0] + m.dirs[d][1])) >= ENOUGH);
  });
  loading = { gov, done };
  return done;
}

/** The larger lists, each downloaded by the pages that need it (NEEDS in v3.ts) and by the search box. */
export async function loadTopics(): Promise<void> { const gov = here.gov, topics = await get<Topics>('topics'); if (here.gov === gov) Object.assign(db, { topics, topic: new Map(topics.topics.map(t => [t.id, t])) }); }
export async function loadFunders(): Promise<void> { const gov = here.gov, funders = await get<FunderRow[]>('v3-funders'); if (here.gov === gov) Object.assign(db, { funders }); }
/** What is listed beside the bills. None when this government has no such file. */
export const measures = (): Promise<MeasuresDTO> => get<MeasuresDTO>('v3-measures').catch(() => ({ rows: [], axes: {} }));
export async function loadBills(): Promise<void> { const gov = here.gov, [bills] = await Promise.all([get<BillRow[]>('v3-bills'), loadTopics()]); if (here.gov === gov) Object.assign(db, { bills, bill: new Map(bills.map(b => [b[0], b])) }); }

// ---- words and numbers ----
export const usd = (n: number): string => '$' + Math.round(n).toLocaleString('en-US');
export const usdK = (n: number): string => n >= 1e6 ? '$' + (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + 'M' : n >= 1e3 ? '$' + Math.round(n / 1e3) + 'k' : '$' + Math.round(n);
export const pct = (x: number): string => Math.round(100 * x) + '%';
export const num = (n: number): string => n.toLocaleString('en-US');
export const times = (n: number): string => n === 1 ? 'once' : n === 2 ? 'twice' : num(n) + ' times';
export const plural = (n: number, one: string, many = one + 's'): string => num(n) + ' ' + (n === 1 ? one : many);
export const cap = (t: string): string => t.charAt(0).toUpperCase() + t.slice(1);
export const median = (v: number[]): number => { const a = [...v].sort((x, y) => x - y); return a.length ? (a[(a.length - 1) >> 1] + a[a.length >> 1]) / 2 : 0; };
export const partyWord = (p: string): string => ({ D: 'Democrat', R: 'Republican', I: 'Independent' } as Record<string, string>)[p] || p;
export const bodies = (): BodyDTO[] => db.meta.names.bodies;
const bodyNamed = (body: Body): BodyDTO => bodies().find(b => b.name === body)!;
export const roleOf = (body: Body): string => bodyNamed(body).member;
/** 'Senator for district 5', or 'Council Member' where nobody has a district. */
export const seatOf = (m: { body: Body; district: string }): string => roleOf(m.body) + (m.district ? ' for district ' + m.district : '');
/** The body a switch shows: the one last picked, if this government has it. */
export const bodyShown = (picked: Body): Body => bodies().some(b => b.name === picked) ? picked : bodies()[0].name;
/** The switch between voting bodies; nothing where there is only one. */
export const bodySwitch = (now: Body, pick: (body: Body) => void): HTMLElement | null => bodies().length > 1 ? seg('Chamber', bodies().map((b): [Body, string] => [b.name, b.name]), now, pick) : null;
export const KIND_WORDS = ['people', 'businesses and groups', 'political committees'];
/** '2026-02-03' as 'Feb 3' (or 'Feb 3, 2026' with the year). Blank stays blank. */
export const day = (iso: string, year = false): string => iso ? new Date(iso + 'T12:00:00').toLocaleDateString('en-US', year ? { month: 'short', day: 'numeric', year: 'numeric' } : { month: 'short', day: 'numeric' }) : '';
/** 'HB19' as 'HB 19', and '2025-HB19', a bill of an earlier session, as 'HB 19 (2025)'. */
export const billName = (key: string): string => key.replace(/^(?:(\d{4})-)?([A-Z]+)(\d+(?:-\d+)?)$/, (_, year, letters, n) => letters + ' ' + n + (year ? ' (' + year + ')' : ''));
/** The way back: a bill's name, or its key, as its key. */
export const billKey = (name: string): string => name.replace(/^([A-Z]+) ?(\d+(?:-\d+)?)(?: ?\((\d{4})\))?$/, (_, letters, n, year) => (year ? year + '-' : '') + letters + n);
console.assert(billName('HB19') === 'HB 19' && billName('2025-HB19') === 'HB 19 (2025)' && ['HB19', '2025-HB19', 'BILL41-26', '2025-ZTA25-02'].every(k => billKey(billName(k)) === k && billKey(k) === k) && day('2026-02-03') === 'Feb 3' && usdK(275000) === '$275k', 'formats');
export const share = (m: Member, d: number): number | null => { const [a, b] = m.dirs[d]; return a + b ? a / (a + b) : null; };
export const shares = (d: number, keep: (m: Member) => boolean): number[] => db.site.members.filter(keep).map(m => share(m, d)).filter((v): v is number => v != null);

// ---- addresses ----
/** An address inside the government in view: govHref('issues') is '/us-va/issues'. */
export const govHref = (path = ''): string => '/' + here.gov + (path ? '/' + path : '');
export const memberHref = (m: { id: string }): string => govHref('politician/' + encodeURIComponent(m.id));
export const topicHref = (id: string): string => govHref('issue/' + encodeURIComponent(id));
export const funderHref = (id: string): string => govHref('donor/' + encodeURIComponent(id));
export const politicianHref = (id: string): string => govHref('politician/' + encodeURIComponent(id));
/** The money web, with one name chosen: a donor, a member, a politician or a network node. */
export const moneyHref = (id = ''): string => govHref(id && 'money/' + encodeURIComponent(id));
export const billHref = (key: string): string => govHref('bill/' + encodeURIComponent(billKey(key)));
/** Open one of the site's own pages without loading the site again; the router in v3.ts listens for popstate. */
export const visit = (href: string): void => { history.pushState(null, '', href); dispatchEvent(new PopStateEvent('popstate')); };
export const link = (href: string, ...kids: Kid[]): HTMLElement => h('a', { href }, kids);
export const safeUrl = (href: unknown): href is string => typeof href === 'string' && /^https?:\/\//i.test(href);
/** A link off the site. Addresses come from data, so anything but http or https stays plain text. */
export const out = (href: string, ...kids: Kid[]): HTMLElement => safeUrl(href) ? h('a', { href, class: 'out', rel: 'noopener' }, kids) : h('span', null, kids);

// ---- icons: one colour, drawn here ----
const ICONS: Record<string, string> = {
  done: 'M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM6.9 10.7 4.4 8.2l1-1 1.5 1.5 3.7-3.7 1 1-4.7 4.7Z',
  fail: 'M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13Zm2.5 8L9.5 10.5 8 9l-1.5 1.5-1-1L7 8 5.5 6.5l1-1L8 7l1.5-1.5 1 1L9 8l1.5 1.5Z',
  muted: 'M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM4.8 7.3h6.4v1.4H4.8V7.3Z',
  vote: 'M3 2.5h10a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Zm3.9 7.9 4.5-4.5-1-1-3.5 3.5-1.5-1.5-1 1 2.5 2.5Z',
  dot: 'M8 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
  ext: 'M9 2.5h4.5V7h-1.4V4.9L7.7 9.3l-1-1 4.4-4.4H9V2.5ZM3.5 4h3v1.4H4.9v5.7h5.7V9.5H12v3H3.5V4Z',
  down: 'M7.3 2h1.4v6.6l2.4-2.4 1 1L8 11.3 3.9 7.2l1-1 2.4 2.4V2ZM3 12.6h10V14H3v-1.4Z',
  info: 'M8 1.5a6.5 6.5 0 1 1 0 13 6.5 6.5 0 0 1 0-13Zm0 1.4a5.1 5.1 0 1 0 0 10.2A5.1 5.1 0 0 0 8 2.9ZM7.3 7h1.4v4H7.3V7Zm0-2.3h1.4v1.4H7.3V4.7Z',
  sliders: 'M2 4h5v1.4H2V4Zm9 0h3v1.4h-3V4ZM8 2.7h2v4H8v-4ZM2 10.6h2V12H2v-1.4Zm6 0h6V12H8v-1.4ZM5 9.3h2v4H5v-4Z',
  theme: 'M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13Zm0 1.5v10A5 5 0 0 1 8 3Z',
  next: 'm5.5 3.5 4.5 4.5-4.5 4.5 1 1L12 8 6.5 2.5l-1 1Z',
  chevron: 'm3.5 5.5 4.5 4.5 4.5-4.5 1 1L8 12 2.5 6.5l1-1Z',
  search: 'M7 2.5a4.5 4.5 0 0 1 3.6 7.2l3 3-1 1-3-3A4.5 4.5 0 1 1 7 2.5Zm0 1.4a3.1 3.1 0 1 0 0 6.2 3.1 3.1 0 0 0 0-6.2Z',
  // The four links on About us, from Bootstrap Icons (MIT, github.com/twbs/icons).
  website: 'M0 8a8 8 0 1 1 16 0A8 8 0 0 1 0 8m7.5-6.923c-.67.204-1.335.82-1.887 1.855A8 8 0 0 0 5.145 4H7.5zM4.09 4a9.3 9.3 0 0 1 .64-1.539 7 7 0 0 1 .597-.933A7.03 7.03 0 0 0 2.255 4zm-.582 3.5c.03-.877.138-1.718.312-2.5H1.674a7 7 0 0 0-.656 2.5zM4.847 5a12.5 12.5 0 0 0-.338 2.5H7.5V5zM8.5 5v2.5h2.99a12.5 12.5 0 0 0-.337-2.5zM4.51 8.5a12.5 12.5 0 0 0 .337 2.5H7.5V8.5zm3.99 0V11h2.653c.187-.765.306-1.608.338-2.5zM5.145 12q.208.58.468 1.068c.552 1.035 1.218 1.65 1.887 1.855V12zm.182 2.472a7 7 0 0 1-.597-.933A9.3 9.3 0 0 1 4.09 12H2.255a7 7 0 0 0 3.072 2.472M3.82 11a13.7 13.7 0 0 1-.312-2.5h-2.49c.062.89.291 1.733.656 2.5zm6.853 3.472A7 7 0 0 0 13.745 12H11.91a9.3 9.3 0 0 1-.64 1.539 7 7 0 0 1-.597.933M8.5 12v2.923c.67-.204 1.335-.82 1.887-1.855q.26-.487.468-1.068zm3.68-1h2.146c.365-.767.594-1.61.656-2.5h-2.49a13.7 13.7 0 0 1-.312 2.5m2.802-3.5a7 7 0 0 0-.656-2.5H12.18c.174.782.282 1.623.312 2.5zM11.27 2.461c.247.464.462.98.64 1.539h1.835a7 7 0 0 0-3.072-2.472c.218.284.418.598.597.933M10.855 4a8 8 0 0 0-.468-1.068C9.835 1.897 9.17 1.282 8.5 1.077V4z',
  x: 'M12.6.75h2.454l-5.36 6.142L16 15.25h-4.937l-3.867-5.07-4.425 5.07H.316l5.733-6.57L0 .75h5.063l3.495 4.633L12.601.75Zm-.86 13.028h1.36L4.323 2.145H2.865z',
  instagram: 'M8 0C5.829 0 5.556.01 4.703.048 3.85.088 3.269.222 2.76.42a3.9 3.9 0 0 0-1.417.923A3.9 3.9 0 0 0 .42 2.76C.222 3.268.087 3.85.048 4.7.01 5.555 0 5.827 0 8.001c0 2.172.01 2.444.048 3.297.04.852.174 1.433.372 1.942.205.526.478.972.923 1.417.444.445.89.719 1.416.923.51.198 1.09.333 1.942.372C5.555 15.99 5.827 16 8 16s2.444-.01 3.298-.048c.851-.04 1.434-.174 1.943-.372a3.9 3.9 0 0 0 1.416-.923c.445-.445.718-.891.923-1.417.197-.509.332-1.09.372-1.942C15.99 10.445 16 10.173 16 8s-.01-2.445-.048-3.299c-.04-.851-.175-1.433-.372-1.941a3.9 3.9 0 0 0-.923-1.417A3.9 3.9 0 0 0 13.24.42c-.51-.198-1.092-.333-1.943-.372C10.443.01 10.172 0 7.998 0zm-.717 1.442h.718c2.136 0 2.389.007 3.232.046.78.035 1.204.166 1.486.275.373.145.64.319.92.599s.453.546.598.92c.11.281.24.705.275 1.485.039.843.047 1.096.047 3.231s-.008 2.389-.047 3.232c-.035.78-.166 1.203-.275 1.485a2.5 2.5 0 0 1-.599.919c-.28.28-.546.453-.92.598-.28.11-.704.24-1.485.276-.843.038-1.096.047-3.232.047s-2.39-.009-3.233-.047c-.78-.036-1.203-.166-1.485-.276a2.5 2.5 0 0 1-.92-.598 2.5 2.5 0 0 1-.6-.92c-.109-.281-.24-.705-.275-1.485-.038-.843-.046-1.096-.046-3.233s.008-2.388.046-3.231c.036-.78.166-1.204.276-1.486.145-.373.319-.64.599-.92s.546-.453.92-.598c.282-.11.705-.24 1.485-.276.738-.034 1.024-.044 2.515-.045zm4.988 1.328a.96.96 0 1 0 0 1.92.96.96 0 0 0 0-1.92m-4.27 1.122a4.109 4.109 0 1 0 0 8.217 4.109 4.109 0 0 0 0-8.217m0 1.441a2.667 2.667 0 1 1 0 5.334 2.667 2.667 0 0 1 0-5.334',
  facebook: 'M16 8.049c0-4.446-3.582-8.05-8-8.05C3.58 0-.002 3.603-.002 8.05c0 4.017 2.926 7.347 6.75 7.951v-5.625h-2.03V8.05H6.75V6.275c0-2.017 1.195-3.131 3.022-3.131.876 0 1.791.157 1.791.157v1.98h-1.009c-.993 0-1.303.621-1.303 1.258v1.51h2.218l-.354 2.326H9.25V16c3.824-.604 6.75-3.934 6.75-7.951',
};
export const icon = (name: string): SVGElement => s('svg', { class: 'ic', viewBox: '0 0 16 16', 'aria-hidden': 'true' }, s('path', { d: ICONS[name], 'fill-rule': 'evenodd' }));
/** Two lists of years, and a button back to the usual ones. `picked` is null while those are shown; `set` also gets the id of the control to focus once the page is redrawn. */
export function yearRange(years: string[], picked: [string, string] | null, usual: [string, string], back: string, set: (picked: [string, string] | null, focus: string) => void): HTMLElement {
  const shown = picked || usual, ids = ['year-from', 'year-to'] as const;
  const end = (i: 0 | 1): HTMLElement => h('span', { class: 'nend' }, h('span', { class: 'npick' }, h('select', { id: ids[i], 'aria-label': i ? 'Last year' : 'First year', onchange: (e: Event) => { const now: [string, string] = [...shown]; now[i] = (e.target as HTMLSelectElement).value; set(yearsPicked(now[0], now[1], !!i, usual), ids[i]); } }, years.map(y => h('option', { value: y, selected: y === shown[i] }, y))), icon('chevron')));
  return h('div', { class: 'nsize nwhen years', role: 'group', 'aria-label': 'Years shown' }, end(0), h('span', null, 'to'), end(1), picked ? h('button', { type: 'button', class: 'btn', onclick: () => set(null, ids[0]) }, back) : null);
}

// ---- members ----
export const title = (m: Member): string => bodyNamed(m.body).short + ' ' + m.name;
export const initials = (name: string): string => name.replace(/"[^"]*"/g, '').split(/[\s-]+/).filter(w => /^[A-Z]/.test(w) && w.length > 2).map(w => w[0]).slice(0, 2).join('');
/** A portrait or logo: the small copy build_v3.py makes (thumbnails()), or the file as it came for the large one on a profile. */
const photo = (folder: 'photos' | 'pictures', file: string, large = false): HTMLElement => h('img', { src: '/data/' + here.gov + '/' + folder + (large ? '/' + file : '/small/' + file + '.webp'), alt: '', loading: 'lazy', decoding: 'async' });
/** What fills a politician's ring: their picture, or their initials when we hold none. */
export const likeness = (p: { id: string; name: string; photo?: string | null }, large = false): HTMLElement =>
  p.photo ? photo('photos', p.photo, large) : db.pictures[p.id] ? photo('pictures', db.pictures[p.id][0], large) : h('span', { 'aria-hidden': 'true' }, initials(p.name));
/** Who took a politician's picture and under what licence, for the profile. Nothing for the legislature's own photos. */
export function photoCredit(p: { id: string; photo?: string | null }): Kid {
  const x = p.photo ? undefined : db.pictures[p.id];
  return x ? h('small', { class: 'credit' }, 'Photo: ', out(x[1], x[2] || 'Wikimedia Commons'), x[3] ? [', ', safeUrl(x[4]) ? out(x[4], x[3]) : x[3]] : null) : null;
}
/** A member's face in a ring of their party's colour. The party letter is always in the text beside or under it. */
export function face(m: Member, opts: { link?: boolean; note?: string; href?: string; large?: boolean } = {}): HTMLElement {
  const label = title(m) + ' (' + m.party + ')' + (opts.note ? ', ' + opts.note : '');
  const inner = likeness(m, opts.large);
  return opts.link === false ? h('span', { class: 'face p' + m.party, role: 'img', 'aria-label': label }, inner)
    : h('a', { class: 'face p' + m.party, href: opts.href || memberHref(m), title: label, 'aria-label': label }, inner);
}
/** A small tag: the party's letter on its colour, then the seat in words. */
export const partyChip = (m: Member): HTMLElement => h('span', { class: 'pchip seat p' + m.party, title: (m.party && partyWord(m.party) + ', ') + m.body + (m.district && ' district ' + m.district) }, h('b', null, m.party), m.body + ' ' + m.district);
/** Short facts in a row, set apart by space alone. */
export const facts = (...kids: Kid[]): HTMLElement => h('span', { class: 'bits' }, kids.filter(k => k != null && k !== false && k !== '').map(k => h('span', null, k)));
/** The name to call someone by: a nickname in quotes, else the first word that is not an initial. */
export const firstName = (name: string): string => name.match(/"([^"]+)"/)?.[1] || name.split(' ').find(w => !w.endsWith('.')) || name;
export const who = (m: Member): HTMLElement => h('a', { class: 'who', href: memberHref(m) }, face(m, { link: false }),
  h('span', null, h('b', null, m.name), h('small', null, (m.party && partyWord(m.party) + ', ') + m.body + ' ' + m.district)));
/** A funder's mark: its initials in a square, or its own logo when the caller gives the ids it may be filed under. Never a party colour. */
export const mark = (name: string, ...ids: (string | null | undefined)[]): HTMLElement => {
  const logo = ids.map(i => i && db.pictures[i]).find(Boolean);
  return h('span', { class: 'mark', 'aria-hidden': 'true' }, logo ? photo('pictures', logo[0]) : initials(name) || name.slice(0, 1).toUpperCase());
};

// ---- bars ----
/** 'Democrats 5 yes, 1 no; Republicans 0 yes, 4 no'. '' when nobody who voted is listed under a party. */
export const splitText = (split: Split): string => Object.entries(split).sort().some(([p]) => p) ? Object.entries(split).sort().map(([p, [y, n]]) => (p ? partyWord(p) + 's ' : 'No party given: ') + y + ' yes, ' + n + ' no').join('; ') : '';
/** A roll call as one bar: yes votes solid from the left, no votes striped on the right, each coloured by party. */
export function tallyBar(t: { yeas: number; nays: number; by_party: Split }): HTMLElement {
  const parts = Object.entries(t.by_party).sort();
  return h('span', { class: 'tbar', role: 'img', 'aria-label': splitText(t.by_party) || t.yeas + ' yes, ' + t.nays + ' no' },
    parts.map(([p, [y]]) => y ? h('i', { class: 'yes p' + p, style: 'flex:' + y }) : null), h('i', { class: 'gap' }),
    parts.map(([p, [, n]]) => n ? h('i', { class: 'no p' + p, style: 'flex:' + n }) : null));
}
export const bar = (value: number, max: number, cls = ''): HTMLElement => h('span', { class: 'bar ' + cls }, h('i', { style: 'width:' + (100 * value / (max || 1)).toFixed(1) + '%' }));
/** Money by kind of giver as one bar with its key underneath. */
/** The three kinds of giver as one bar. */
export const kindsStrip = (kinds: number[], total: number): HTMLElement => h('span', { class: 'kbar', role: 'img', 'aria-label': kinds.map((k, i) => pct(k / total) + ' from ' + KIND_WORDS[i]).join(', ') }, kinds.map((k, i) => h('i', { class: 'k' + i, style: 'flex:' + Math.max(k, total * 0.005) })));
export function kindsBar(kinds: number[], total: number): Kid {
  return [kindsStrip(kinds, total),
    h('ul', { class: 'klegend' }, kinds.map((k, i) => h('li', null, h('i', { class: 'key k' + i }), KIND_WORDS[i] + ' ', h('b', { class: 'mono' }, pct(k / total)))))];
}
export interface FundedPart { id: string; name: string; total: number }
/** What a committee's direct givers are, by dollars. It says nothing about who paid those givers or who runs the committee. */
export function fundedBy(parts: FundedPart[], total: number): Kid {
  if (total <= 0) return h('p', { class: 'blank' }, 'Donors not found by us.');
  const row = (p: FundedPart): HTMLElement => h('li', { class: p.id === 'unlabelled' ? 'none' : '' }, h('span', { class: 'line' }, h('span', null, p.name), h('span', { class: 'mono' }, p.total / total < 0.01 ? 'under 1%' : pct(p.total / total))),
    bar(p.total, total), h('small', null, usd(p.total)));
  const some = parts.filter(p => p.total > 0), known = some.filter(p => p.id !== 'unlabelled');
  return [h('ol', { class: 'funded' }, fold(known.map(row), 6, 'kinds of donor')), known.length < some.length ? h('ul', { class: 'funded' }, some.filter(p => p.id === 'unlabelled').map(row)) : null, // the gap is never folded away
    h('p', { class: 'sub' }, 'Direct donors only, one step back, from its own filings. A committee that gave to it is counted as what that committee is, not as who paid it.')];
}
interface Families { families: Record<string, { name: string; members: { id: string; name: string; page: boolean }[] }>; of: Record<string, string> }
const families = (): Promise<Families | null> => get<Families>('network/families').catch(() => null);
/** Whether two ids are in one family: tied, but never "the same group". */
export async function related(a: string): Promise<(b: string) => boolean> {
  const all = await families();
  return b => !!all?.of[a] && all.of[a] === all.of[b];
}
/** "Part of: X groups" with the other members, for an id in a family. A family is a label: nothing is added up for it.
 *  counted: committees whose gifts an earlier merge already counts under this id; the line says so. */
export async function familyLine(id: string, counted: string[] = []): Promise<Kid> {
  const all = await families(), f = all?.families[all.of[id] || ''], others = f?.members.filter(m => m.id !== id) || [], mixed = others.filter(m => counted.includes(m.id));
  return f && others.length ? h('p', { class: 'sub family' }, 'Part of: ', h('b', null, f.name), mixed.length ? '. Tied but separate groups: ' : '. Separate groups, each with its own money: ',
    others.map((m, i) => [i ? ', ' : '', m.page ? link(moneyHref(m.id), m.name) : m.name]), '.', mixed.length ? ' The totals on this page still count gifts filed under the name of ' + mixed.map(m => m.name).join(' and ') + '.' : null) : null;
}
/** What the marks on a member's tracks are. */
/** The two parties' medians on an axis in one body; none for a party nobody there is listed under, as on a nonpartisan council. */
const medians = (i: number, body: Body): [party: string, at: number][] => ['D', 'R'].map((p): [string, number[]] => [p, shares(i, m => m.body === body && m.party === p)]).filter(([, v]) => v.length).map(([p, v]) => [p, median(v)]);
export const partyTicks = (i: number, body: Body): [cls: string, at: number][] => medians(i, body).map(([p, at]) => ['tick p' + p, at]);
/** 'Median Democrat 60%, median Republican 20%', for the track's label. */
export const ticksSaid = (i: number, body: Body): string => cap(medians(i, body).map(([p, at]) => 'median ' + partyWord(p) + ' ' + pct(at)).join(', '));
export const tickKey = (body: Body): Kid => db.site.members.some(m => m.body === body && /^[DR]$/.test(m.party)) ? ['The ticks are the median ', h('i', { class: 'key tick pD' }), 'Democrat and the median ', h('i', { class: 'key tick pR' }), 'Republican in the ' + body + '.'] : 'Members of the ' + body + ' are not listed by party.';
export const leanKey = (m: Member): HTMLElement => h('p', { class: 'sub' }, 'The dot is ' + firstName(m.name) + '. ', tickKey(m.body));
/** A direction as a track: side 2 on the left, side 1 on the right, with marks placed on it. */
export function track(label: string, marks: [cls: string, at: number][], d: Dir): Kid {
  return [h('span', { class: 'track', role: 'img', 'aria-label': label }, marks.map(([cls, at]) => h('i', { class: cls, style: 'left:' + (100 * at).toFixed(1) + '%' }))),
    h('span', { class: 'poles' }, h('small', null, d.side_2), h('small', null, d.side_1))];
}

/** One chamber's members in ten columns, by how far each stands from the left pole (0) to the right one (1). */
export function spectrum(placed: { m: Member; at: number; note: string; href?: string }[], poles: [left: string, middle: string, right: string], sub: string, none: string, cls = ''): Kid {
  const bins: typeof placed[] = Array.from({ length: 10 }, () => []);
  for (const o of placed) bins[Math.min(9, Math.floor(o.at * 10))].push(o);
  return placed.length ? [h('div', { class: 'spectrum ' + cls, role: 'group', 'aria-label': 'Members from ' + poles[0] + ' on the left to ' + poles[2] + ' on the right' },
      bins.map(bin => h('div', null, bin.sort((x, y) => x.m.party.localeCompare(y.m.party) || x.m.name.localeCompare(y.m.name)).map(o => face(o.m, { note: o.note, href: o.href }))))),
    h('div', { class: 'poles wide' }, poles.map(p => h('small', null, p))), h('p', { class: 'sub' }, sub)] : h('p', { class: 'blank' }, none);
}

// ---- bills ----
const TONE: Record<string, string> = { 'became law': 'done', 'agreed to': 'done', 'approved by voters': 'done', signed: 'done', 'rejected by voters': 'fail', 'approved by voters, then struck down in court': 'fail', vetoed: 'fail', 'died without a final vote': 'fail', 'defeated on the floor': 'fail', 'died in committee': 'fail', 'died in conference': 'fail' };
export const tone = (outcome: string | null): string => outcome ? TONE[outcome] || 'muted' : 'muted';
export const statePill = (outcome: string | null): HTMLElement => h('span', { class: 'state ' + tone(outcome) }, icon(tone(outcome)), cap(outcome || 'no outcome found'));
export const label = (text: Kid, href?: string, cls = ''): HTMLElement => h(href ? 'a' : 'span', { class: 'label ' + cls, href }, text);
/** One bill as a row of a list, in the manner of an issue list. `tagged`: name its topics, for lists that are not already under one. */
/** Routine business: bills with no two ends. A label, never a topic. The kinds are the raters' words, for every government. */
const ROUTINE: Record<string, string> = { study: 'orders a study or report', honor: 'names, honors or marks a day', appointment: 'elects a judge or confirms an official', procedure: 'its own rules and schedule', budget: 'the budget or bonds',
  charter: 'one place\'s charter or boundary', 'one-person': 'a claim or relief for one person or body', wording: 'changes wording only', emergency: 'declares, extends or ends an emergency', duties: 'moves an office or a duty within the government', statement: 'states a view, or asks Congress to act', '': 'kind not settled' };
export const routineName = (kind: string): string => 'Routine: ' + ROUTINE[kind];
export const ROUTINE_ID = 'routine', routineHref = (): string => govHref('issues/' + ROUTINE_ID);
/** Each kind as a card the Topics page can list bills under. */
export const routineCards: TopicCard[] = Object.keys(ROUTINE).map(k => ({ id: ROUTINE_ID + '-' + k, question: cap(ROUTINE[k]), end_a: '', end_b: '', subject_ids: [ROUTINE_ID], parent_id: null, bills: {}, contested: {} }));
/** A subject by its id, as a label that leads to its bills. */
export const subjectLabel = (id: string): HTMLElement => label(db.topics.subjects.find(s => s.id === id)?.name || id, govHref('issues/' + encodeURIComponent(id)));
export function billRow(b: BillRow, tagged = true, lead: Kid = null): HTMLElement {
  const patron = b[4] ? db.member.get(b[4]) : null, topics = b[6].map(id => db.topic.get(id)).filter((t): t is TopicCard => !!t);
  return h('li', { class: 'brow', 'data-text': b[0] + ' ' + b[1] + ' ' + billName(b[0]) + ' ' + b[2] + ' ' + (b[5] || '') },
    h('span', { class: 'st ' + tone(b[3]), title: cap(b[3] || '') }, icon(tone(b[3]))),
    h('div', null,
      /^http/.test(b[16] || '') ? h('a', { class: 'btitle', href: b[16], target: '_blank', rel: 'noopener' }, b[2], ' ', icon('ext')) : h('a', { class: 'btitle', href: b[16] ? govHref(b[16]) : billHref(b[0]) }, b[2]),
      h('p', null, facts(h('span', { class: 'mono' }, b[15] ? b[1] : billName(b[0])), b[15] === 'order' ? '' : cap(b[3] || 'no outcome found'), [b[9] ? (b[15] === 'order' ? 'Signed ' : b[15] === 'ballot' ? 'voted on ' : 'introduced ') + day(b[9], true) : '',
        patron ? [b[9] ? ' by ' : 'by ', link(memberHref(patron), title(patron))] : b[5] ? ' by ' + b[5] : ''], b[18] ? 'raised ' + usdK(b[18][0]) + ' for yes, ' + usdK(b[18][1]) + ' for no' : '')),
      !tagged ? lead && h('p', { class: 'labels' }, lead) : topics.length ? h('p', { class: 'labels' }, lead, topics.slice(0, 2).map(t => label(t.question, topicHref(t.id))), topics.length > 2 ? h('small', null, '+' + (topics.length - 2)) : null) : b[12] != null ? h('p', { class: 'labels' }, label(routineName(b[12]), routineHref()), b[14].map(subjectLabel)) : b[14].length ? h('p', { class: 'labels' }, b[14].map(subjectLabel)) : null),
    h('span', { class: 'bvotes mono' }, b[17] ? h('span', null, b[17]) : null, [b[7], b[8]].map((v, i) => v ? h('span', null, (bodies().length > 1 ? bodies()[i].name + ' ' : '') + v[0] + '–' + v[1]) : null)));
}

// ---- page furniture ----
export const crumbsOf = (...path: [text: string, href?: string][]): HTMLElement => h('nav', { class: 'crumbs', 'aria-label': 'You are here' }, path.map(([text, href], i) => [i ? h('span', { 'aria-hidden': 'true' }, '/') : null, h(href ? 'a' : 'b', { href, title: text }, text)]));
export function tabs(base: string, current: string, names: [id: string, text: string, count?: number][]): HTMLElement {
  return h('nav', { class: 'tabs', 'aria-label': 'Views' }, names.map(([id, text, count]) =>
    h('a', { href: base + (id ? '/' + id : ''), 'aria-current': id === current ? 'page' : null }, text, count == null ? null : h('span', { class: 'count' }, num(count)))));
}
/** A text box that hides the rows that do not contain what was typed. */
export function filterBox(placeholder: string, rows: () => HTMLElement[], after?: () => void): HTMLElement {
  return h('label', { class: 'filter' }, icon('search'), h('span', { class: 'hide' }, placeholder), h('input', { type: 'search', placeholder, oninput: (e: Event) => {
    const q = (e.target as HTMLInputElement).value.trim().toLowerCase().split(/\s+/);
    for (const r of rows()) r.hidden = !q.every(w => (r.dataset.text || r.textContent || '').toLowerCase().includes(w));
    after?.();
  } }));
}
/** The first few of a list, with one button to show the rest. */
export function fold(items: HTMLElement[], first: number, noun: string): Kid {
  if (items.length <= first) return items;
  items.slice(first).forEach(i => { i.hidden = true; });
  const more = h('button', { type: 'button', class: 'btn more', onclick: () => { items.forEach(i => { i.hidden = false; }); more.remove(); } }, 'Show all ' + num(items.length) + ' ' + noun);
  return [items, more];
}
/** A long list, made a part at a time: some hold thousands of rows. */
export function parts(count: number, row: (i: number) => HTMLElement, noun: string, step = 60): HTMLElement[] {
  const more = h('li', { class: 'morerow' }), next = (from: number): HTMLElement[] => {
    const made = Array.from({ length: Math.min(step, count - from) }, (_, i) => row(from + i)), at = from + made.length;
    if (at < count) more.replaceChildren(h('button', { type: 'button', class: 'btn', onclick: () => { more.before(...next(at)); if (!more.childNodes.length) more.remove(); } }, 'Show more of ' + num(count) + ' ' + noun)); else more.replaceChildren();
    return made;
  };
  const first = next(0);
  return count > step ? [...first, more] : first;
}
/** A group of buttons of which one is pressed. */
export function seg<T extends string>(name: string, options: [T, string][], current: T, pick: (v: T) => void): HTMLElement {
  return h('div', { class: 'seg', role: 'group', 'aria-label': name }, options.map(([v, text]) =>
    h('button', { type: 'button', 'aria-pressed': String(v === current), onclick: () => pick(v) }, text)));
}
/** A button that opens a small panel under it. Escape or a click anywhere else closes it (v3.ts). */
export function drop(id: string, label: string, face: Kid, ...kids: Kid[]): HTMLElement {
  const el: HTMLElement = h('details', { id, class: 'drop', onkeydown: (e: KeyboardEvent) => { if (e.key === 'Escape') { el.removeAttribute('open'); el.querySelector('summary')!.focus(); } } },
    h('summary', { class: 'btn', title: label, 'aria-label': label }, face), h('div', { class: 'menu' }, kids));
  return el;
}
export const pageHead = (heading: string, lede: Kid, ...path: [string, string?][]): HTMLElement => h('header', { class: 'head' }, path.length ? crumbsOf(...path) : null, h('h1', { tabindex: -1 }, heading), lede ? h('p', { class: 'lede' }, lede) : null);
export const box = (heading: Kid, ...kids: Kid[]): HTMLElement => h('section', { class: 'box' }, heading ? h('header', null, heading) : null, kids);
export const month = (date: string): string => new Date(date.slice(0, 7) + '-01T00:00Z').toLocaleDateString('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' });
export const patronWord = (): string => db.meta.names.patron || 'chief patron';
/** 'Jan 2024 – Dec 2026': the months the money covers, said beside every total. */
export const moneyDates = (): string => db.site.period ? month(db.site.period.from) + ' – ' + month(db.site.period.to) : '';
/** The money is dated from later than the campaign that won someone their seat (missedWin). */
export const missedNote = (cycle: string | null): Kid => cycle ? h('p', { class: 'sub' }, 'Not included: the campaign that elected them in ' + month(cycle) + '. Our money data starts in ' + month(db.site.period!.from) + '.') : null;
export const sourceVotes = (): HTMLElement => h('p', { class: 'source' }, 'Votes: roll calls of the ' + db.meta.session + ', from the ', out(db.meta.source_url, db.meta.source_name), ', retrieved ' + db.meta.retrieved + '.', db.meta.names.votes_note ? ' ' + db.meta.names.votes_note : null);
export const sourceMoney = (): HTMLElement => h('p', { class: 'source' }, 'Money: itemised contributions reported to the ', out(db.meta.names.money.gifts, db.meta.names.money.name),
  ', ' + db.site.period!.from + ' to ' + db.site.period!.to + '. Donor names were matched by rule and have not been checked by a person.');
/** One news item: date, outlet, headline, address, about (subject or mentioned), the sentence that names the entity, who judged it. */
export type NewsItem = [date: string, outlet: string, headline: string, url: string, about: string, quote: string, who: string, summary?: string];
export interface Claim { text: string; url: string; outlet: string; date: string }
export interface Evidence extends Partial<Record<'who' | 'stake' | 'did' | 'dispute' | 'own_case' | 'other_side', Claim[]>> { checked_by?: string; date?: string }
/** The news and the research about one politician or donor (build/views.py, said()). `known` is missing for someone not researched. */
export const saidOf = (id: string): Promise<{ news: NewsItem[]; known?: Evidence }> => entry<{ news: NewsItem[]; known?: Evidence }>('v3/said', id).catch(() => ({ news: [] }));
export const newsList = (items: NewsItem[], name: string): Kid => items.length ? [h('ul', { class: 'list' }, items.map(([date, outlet, headline, url, about, quote, , summary]) =>
    h('li', null, h('span', { class: 'line' }, out(url, headline), h('small', null, facts(outlet, date))), h('small', null, (about === 'subject' ? 'About ' + name + '. ' : 'Names ' + name + '. ') + (quote ? '“' + quote + '”' : ''), summary != null ? 'Wider search. ' + (summary && 'Our summary: ' + summary) : '')))),
  items.some(x => x[7] != null) ? h('p', { class: 'source' }, 'Articles marked “Wider search” were found by a separate web search over more outlets. The note below is about the others.') : null, sourceNews()] : [h('p', { class: 'blank' }, 'No article found by us in the outlets we read.'), sourceNews()];
export const sourceNews = (): HTMLElement => h('p', { class: 'source' }, 'News: articles since ' + db.meta.names.news.since + ' from ' + new Intl.ListFormat('en-GB').format(db.meta.names.news.outlets) + ' that name this person or group, found through each site\'s own search. Two AI raters agreed that each is about this one and not a namesake; nobody has checked them yet. Other outlets were not searched, so this is not all the coverage.');
export const sourceTopics = (): HTMLElement => h('p', { class: 'source' }, 'Issue wording, which end a bill moves toward, the political axis of each issue and the subjects of bills on no issue were agreed by two AI raters, or two of three, and have not been checked by a person.');
