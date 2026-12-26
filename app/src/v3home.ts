// The front page (/): what the site is, the map that opens a government, what is collected and how it links, how it is made,
// what the record leaves out, and how to help. Its Virginia examples are named in static/governments.json.
import { drop, icon, flat, h, out, s, type Gov, type Kid, type View } from './v3lib.js';
import { meaning, picture, stage } from './v3art.js';

const REPO = 'https://github.com/BlastWind/WatchThemBack';
type YouTubeId = string;
/** The two videos. Paste the part of a YouTube address after "v=" as `id`; until then the page shows a labelled empty frame. */
const VIDEOS: Record<'demo' | 'contribute', { id: YouTubeId; name: string }> = {
  demo: { id: '', name: 'A tour of the site' },
  contribute: { id: '', name: 'How to contribute' },
};
const video = ({ id, name }: { id: YouTubeId; name: string }): HTMLElement => id
  ? h('iframe', { class: 'video', src: 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id), title: name, loading: 'lazy', allow: 'fullscreen; picture-in-picture', referrerpolicy: 'strict-origin-when-cross-origin' })
  : h('div', { class: 'video soon' }, s('svg', { viewBox: '0 0 60 60', 'aria-hidden': 'true' }, s('path', { d: 'M18 10 L50 30 L18 50 Z' })), h('b', null, name), h('span', null, 'Video coming soon'));

// ---- the map: click a state to see which of its governments can be opened ----
interface StateDTO { id: Gov['id']; name: string; d: string }
/** What a list of governments calls one: "Virginia General Assembly", "Fairfax County". */
export const govName = (g: Gov): string => g.level === 'state' ? g.name + ' ' + g.body : g.name;
/** Every government under its state, states by name, the state's own first (the user, 2026-12-26). `row` draws one: a link in the bar, a choice on the front page. */
export function byState(govs: Gov[], row: (g: Gov, ...text: Kid[]) => HTMLElement): HTMLElement[] {
  const states = new Map<string, Gov[]>();
  for (const g of govs) { const id = g.id.split('-').slice(0, 2).join('-'); states.set(id, [...states.get(id) || [], g]); } // 'us-va' for 'us-va-fairfax-county'
  return [...states].map(([id, of]) => ({ of, name: of.find(g => g.id === id)?.name ?? of[0].parent?.name ?? id })).sort((a, b) => a.name.localeCompare(b.name))
    .map(({ name, of }) => h('div', { class: 'under', role: 'group', 'aria-label': name }, h('b', { 'aria-hidden': 'true' }, name),
      of.sort((a, b) => a.id.split('-').length - b.id.split('-').length || a.name.localeCompare(b.name)).map(g => row(g, h('span', null, govName(g)), h('small', null, g.level === 'state' ? 'State government' : g.body)))));
}
/** What the map is zoomed to: one state, or nothing. */
type Place = StateDTO | null;
const SHEET = { w: 1100, h: 610 }, MAX_ZOOM = 9;
function map(states: StateDTO[], govs: Gov[]): Kid {
  if (!states.length) return null;
  const within = (id: string): Gov[] => govs.filter(g => g.id === id || g.id.startsWith(id + '-')); // 'us-va' and, one day, 'us-va-fairfax-county'
  const help = (): HTMLElement => h('a', { href: '#contribute' }, 'Help add it');
  const ready = (g: Gov, name: string): HTMLElement => h('li', null, h('span', null, h('b', null, name), h('small', null, g.body)), h('a', { class: 'enter', href: '/' + g.id, 'aria-label': 'Open ' + name }, 'Open'));
  const missing = (name: string): HTMLElement => h('li', { class: 'none' }, h('span', null, h('b', null, name), h('small', null, 'Not analyzed yet')), help());
  const listOf = (place: StateDTO): Kid => {
    const found = within(place.id), state = found.find(g => g.id === place.id), title = place.name + (place.id === 'us-dc' ? ' government' : ' state government');
    return [state ? ready(state, title) : missing(title), found.filter(g => g !== state).map(g => ready(g, g.name)), place.id === 'us-dc' ? null : missing(found.length > (state ? 1 : 0) ? 'Other counties, cities and towns' : 'Counties, cities and towns')];
  };
  let at: Place = null;
  const toggle = (to: Place): void => zoom(to === at ? null : to); // choosing what is already chosen goes back to the whole map
  const shapes = new Map<string, SVGGraphicsElement>(), panel = h('div', { class: 'mpanel', role: 'status' });
  const draw = (x: StateDTO): SVGElement => {
    const loaded = within(x.id).length > 0, go = (): void => toggle(x);
    const keys = (e: KeyboardEvent): void => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
    const path = s('path', { d: x.d }, s('title', null, x.name)) as SVGGraphicsElement; // only loaded states are stops for the Tab key: the others have nothing to open
    shapes.set(x.id, path);
    return s('g', { class: loaded ? 'state loaded' : 'state', onclick: go, ...(loaded ? { role: 'button', tabindex: 0, 'aria-label': x.name, 'aria-pressed': 'false', onkeydown: keys } : {}) }, path);
  };
  const byLoaded = [...states].sort((a, b) => within(a.id).length - within(b.id).length); // loaded ones last, so their names are drawn on top
  const world = s('g', { class: 'world' }, byLoaded.map(draw));
  const root = h('div', { class: 'map', onkeydown: (e: KeyboardEvent) => { if (e.key === 'Escape') zoom(null); } },
    s('svg', { viewBox: `0 0 ${SHEET.w} ${SHEET.h}`, role: 'group', 'aria-label': 'Map of the United States', onclick: (e: Event) => { if (e.target === e.currentTarget) zoom(null); } }, world), panel);
  function zoom(state: Place): void {
    const path = state && shapes.get(state.id)!;
    root.dataset.view = state ? 'state' : 'all';
    at = state;
    for (const [id, el] of shapes) { const g = el.parentElement!, on = id === state?.id; g.classList.toggle('on', on); if (g.hasAttribute('role')) g.setAttribute('aria-pressed', String(on)); }
    if (path) {
      const b = path.getBBox(), k = Math.min(0.88 * SHEET.w / b.width, 0.86 * SHEET.h / b.height, MAX_ZOOM);
      world.style.transform = `translate(${SHEET.w / 2 - k * (b.x + b.width / 2)}px, ${SHEET.h / 2 - k * (b.y + b.height / 2)}px) scale(${k})`;
    } else world.style.transform = '';
    panel.replaceChildren(...flat(state ? [h('h2', null, state.name), h('ul', null, listOf(state))] : h('p', null, 'Highlighted areas are jurisdictions we have analyzed. Click to open.')));
  }
  zoom(null);
  return root;
}
/** "[Virginia]'s Report, Go": opens on the first government of the list. */
function chooser(govs: Gov[]): Kid {
  if (!govs.length) return null;
  const name = h('span', null), go = h('a', { class: 'go' }, 'Go', s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d: 'M4 12h15M13 5.5 19.5 12 13 18.5' })));
  const rows = new Map<Gov, HTMLElement>(), list = byState(govs, (g, ...text) => { const el = h('button', { type: 'button', onclick: () => { choose(g); menu.removeAttribute('open'); menu.querySelector('summary')!.focus(); } }, text); rows.set(g, el); return el; });
  const menu = drop('choose', '', [name, icon('chevron')], list);
  menu.classList.add('govlist');
  const choose = (to: Gov): void => {
    name.textContent = to.name; go.setAttribute('href', '/' + to.id); go.setAttribute('aria-label', 'Go to ' + to.name + '\'s report');
    menu.querySelector('summary')!.setAttribute('aria-label', to.name + '. Choose a government');
    for (const [g, el] of rows) el.setAttribute('aria-pressed', String(g === to));
  };
  choose(govs[0]);
  return h('div', { class: 'opens' }, h('span', { class: 'whose' }, menu, '\'s Report'), go);
}

// ---- the matrix: the same four subjects down the side and across the top; each box and each subject explains itself beside the grid ----
type Example = NonNullable<Gov['examples']>;
/** What two subjects show together. `to`: the page of the example government that shows it. */
interface Pair { text: string; more: string; to: (x: Example) => string }
/** `to`: where the open government lists them all. */
interface Subject { name: string; one: string; text: string; to: string; show: () => Kid }
const p = (text: string): HTMLElement => h('p', null, text);
/** One bill at each end of the example topic, as the site files them. */
const END = (end: string, bill: string, name: string, does: string): HTMLElement => h('div', null, h('b', null, end), h('a', { class: 'ebill', href: '/us-va/bill/' + bill }, h('small', null, name), does));
const SUBJECTS: Subject[] = [
  { name: 'Politicians', one: 'a politician', text: 'Anyone who holds elected office, or ran for one.', to: '', show: () => meaning.politicians() },
  { name: 'Donors', one: 'a donor', text: 'A person or organization (company, group) that gave money to anything political. We categorize orgs. Companies are tagged with their industry. Groups are tagged with their cause.', to: '', show: () => meaning.donors() },
  { name: 'Bills', one: 'a bill', text: 'A proposed law, a resolution, a constitutional amendment, or the budget. Ballot questions and executive orders are filed beside them.', to: 'issues', show: () => meaning.bills() }, // bills are listed by topic
  { name: 'Issues', one: 'an issue', text: 'An issue is a question to file bills under. An issue usually comes with two ends.', to: 'issues', show: () => h('div', { class: 'twoends' }, h('p', null, 'Minimum wage and overtime pay'),
    END('Raises the wage, or covers more workers', 'HB1', 'House Bill 1, 2026', 'Raises the minimum wage to $15 an hour by 2028'), END('Lowers the wage, or exempts more workers', '2023-HB1669', 'House Bill 1669, 2023', 'Sets a $9 minimum for workers under 18, below the $12 for others')) },
];
const person = (tab = '') => (x: Example): string => 'politician/' + x.politician + tab, legislator = (tab = '') => (x: Example): string => 'politician/' + x.legislator + tab;
const donor = (tab = '') => (x: Example): string => 'donor/' + x.funder + tab, bill = (tab = '') => (x: Example): string => 'bill/' + x.bill + tab, onTopic = (part = '') => (x: Example): string => 'issue/' + x.topic + part;
/** A row is one politician, donor, bill or topic; a column is all of them. So a box and its mirror ask different things, and open different pages. */
const PAIRS: (Pair | null)[][] = [
  [null, { text: 'Which donors backed a politician', more: '', to: person('/money') },
    { text: 'How a politician voted on all bills', more: '', to: legislator() },
    { text: 'How a politician stood on all issues', more: 'Which end of each issue their final floor votes moved toward.', to: legislator('#issues') }],
  [{ text: 'Which politicians a donor backed', more: 'Every politician, party and PAC it paid, largest first.', to: donor() },
    { text: 'The donor to donor network', more: 'Who paid whom. A company can fund a group with a pleasant-sounding name, and that group funds campaigns. You only see the company when you look more than one level back.', to: x => 'money/' + x.funder }, null,
    { text: 'How the politicians a donor backed voted on overall issues', more: 'Especially when compared to members of their own party.', to: donor('/issues') }],
  [{ text: 'How politicians voted on a bill', more: 'Every committee and floor vote on record, by name.', to: bill('/votes') }, null, null,
    { text: 'Which issue(s) a bill belongs to', more: 'A bill can belong to several issues. Each is marked with the end the bill moves toward.', to: bill('/issues') }],
  [{ text: 'How politicians stood on an issue', more: 'Everyone lined up by their final floor votes on one issue.', to: onTopic() },
    // shortcut: no page compares every donor on one topic, so this opens one donor's topics; point it at the topic when that view exists
    { text: 'How politicians comparatively voted on issues', more: '', to: donor('/issues') },
    { text: 'Bills filed under an issue', more: 'An issue usually comes with two ends. We file bills accordingly and label their political axes. Most bills are filed toward one end. For omnibuses, they might be "mixed".', to: onTopic('#bills') }, null],
];
console.assert(PAIRS.length === SUBJECTS.length && PAIRS.every(row => row.length === SUBJECTS.length), 'a cell for every pair');
/** The grid, and beside it the explanation of the box last pressed. The two headings that meet in that box light up. */
function matrix(g: Gov, x: Example): Kid {
  const pane = h('div', { class: 'reader', role: 'region', tabindex: 0, 'aria-live': 'polite', 'aria-label': 'What the chosen box shows' }), one = (i: number): string => { const w = SUBJECTS[i].one.replace(/^a /, ''); return w[0].toUpperCase() + w.slice(1); };
  const show = (on: HTMLElement[], kicker: string, heading: string, ...kids: Kid[]): void => {
    for (const b of table.querySelectorAll('button')) { const now = b === on[0]; b.setAttribute('aria-pressed', String(now)); b.classList.toggle('lit', on.includes(b)); }
    pane.replaceChildren(...flat([kicker ? h('p', { class: 'kick' }, kicker) : null, h('h3', null, heading), kids])); pane.scrollTop = 0;
  };
  const see = (to: string): HTMLElement => h('a', { class: 'enter', href: '/' + g.id + (to && '/' + to) }, 'See ' + g.name + '\'s');
  const subject = (i: number, name: string): HTMLElement => { const it = SUBJECTS[i], b: HTMLElement = h('button', { type: 'button', onclick: () => show([b], '', it.name, it.show(), p(it.text), see(it.to)) }, name, h('i', { 'aria-hidden': 'true' }, '?')); return b; };
  const rows = SUBJECTS.map((_, i) => subject(i, one(i))), cols = SUBJECTS.map((it, i) => subject(i, it.name));
  const cell = (c: Pair, row: number, col: number): HTMLElement => { const both = one(row) + ' × ' + SUBJECTS[col].name; // on a phone each box carries this, since the columns are gone
    const b: HTMLElement = h('button', { type: 'button', 'data-l': both, onclick: () => show([b, rows[row], cols[col]], both, c.text, picture(row, col), c.more ? p(c.more) : null, see(c.to(x))) }, c.text); return b; };
  const table = h('table', { class: 'matrix' }, h('thead', null, h('tr', null, h('td', null), cols.map(b => h('th', { scope: 'col' }, b)))),
    h('tbody', null, PAIRS.map((row, i) => h('tr', null, h('th', { scope: 'row' }, rows[i]), row.map((c, j) => c ? h('td', null, cell(c, i, j)) : h('td', { class: 'na' }, 'N/A'))))));
  table.querySelector<HTMLElement>('td button')!.click(); // it opens on the first box, so the pane is never empty
  return h('div', { class: 'report' }, h('div', { class: 'scroll', tabindex: 0, role: 'region', 'aria-label': 'What each pair of subjects shows' }, table), pane);
}

// ---- examples from the transparency check: one record in hand, and three with something missing (FINDINGS.md). A gap is 'not found by us' until the office confirms it; never say a thing is not recorded without proof ----
type Finding = 'Found' | 'Not found by us' | 'Out of reach' | 'Incomplete';
const FINDINGS: Record<Finding, string> = {
  'Found': 'It is published, in a form a program can read.',
  'Not found by us': 'We looked and couldn\'t find it. It may exist, and the office that keeps it can point us to it.',
  'Out of reach': 'The government has it, but keeps it where a program can\'t read it, so nobody can study all of it at once.',
  'Incomplete': 'Some of it is published, without the piece that would answer the question.',
};
/** `record`: its id on Virginia's Transparency tab; build/test_app.py checks it is there, and in hand or missing as said here. */
const CHECKS: { record: string; what: string; found: Finding; where: string; fix: string }[] = [
  { record: 'C4-house', what: 'Who voted to advance or stop a bill in a House subcommittee', found: 'Found', where: 'Legislative Information System', fix: 'N/A' },
  { record: 'C4-senate', what: 'Who voted to advance or stop a bill in a Senate subcommittee', found: 'Not found by us', where: 'Clerk of the Senate', fix: 'List these votes in the legislature\'s files, as the House does.' },
  { record: 'N3', what: 'Which bills a lobbyist was paid to work on', found: 'Out of reach', where: 'Virginia Conflict of Interest and Ethics Advisory Council', fix: 'Offer the filings as one download, and add a bill number to the form.' },
  { record: 'M7', what: 'Whether two spellings of a name are one donor', found: 'Incomplete', where: 'Department of Elections', fix: 'Give each donor one ID across all campaigns.' },
];
/** What we found; pointing at it, or tabbing or tapping to it, shows what the word means. */
const finding = (f: Finding, i: number): HTMLElement => h('button', { type: 'button', class: 'cause c' + Object.keys(FINDINGS).indexOf(f), 'aria-describedby': 'why-' + i }, f, h('i', { 'aria-hidden': 'true' }, '?'), h('span', { class: 'tip', id: 'why-' + i, role: 'tooltip' }, FINDINGS[f]));
const COLUMNS = ['What we looked for', 'What we found', 'Who keeps it', 'What would fix it'];
const checkTable = (): HTMLElement => h('table', { class: 'gaps' }, h('caption', { class: 'hide' }, 'Examples from Virginia\'s transparency check'),
  h('thead', null, h('tr', null, COLUMNS.map(t => h('th', { scope: 'col' }, t)))),
  h('tbody', null, CHECKS.map((c, i) => h('tr', null, h('th', { scope: 'row' }, c.what), [finding(c.found, i), c.where, c.fix].map((x, k) => h('td', { 'data-l': COLUMNS[k + 1] }, x))))));

// ---- how it is made: each step has its drawing in v3art.ts ----
const METHOD: [heading: string, text: string][] = [
  ['Check what is public', 'We start with a transparency report. It looks at which records the WatchThemBack™ Report needs, whether the government publishes them, and how complete they are.'],
  ['Download the official record', 'Votes and bills come from the legislature. Gifts, spending and results come from the elections office. Each page names its source.'],
  ['AI digs for context', 'AI is asked to be an investigative journalist and search filings, donors\' websites and the news.'],
  ['AI normalizes data', 'AI produces scripts to extract and normalize data. AI also performs general natural language tasks, like deciding which issue a bill falls under. These tasks take two AI raters.'],
  ['User settles the rest', 'When two AI raters disagree on a ruling, the question is passed to the user. Every ruling records who made it.'],
  ['Share what is new', 'Every government shares the same lists of issues, industries and kinds of office. When one government brings something new, we add it to the shared repository.'],
];

// ---- how to help ----
const CLONE = 'git clone ' + REPO + '.git\ncd WatchThemBack\nclaude';
const PROMPT = `Read AGENTS.md. I am a contributor, not the maintainer. Follow the project's rules.

I want to build the WatchThemBack record for [your government]. Start with the transparency research.

When my decisions are needed, please surface the items to me as a local, interactive questionnaire described in AGENTS.md.`;
function copyable(text: string, name: string): HTMLElement {
  const button = h('button', { type: 'button', class: 'btn', 'aria-label': 'Copy ' + name, onclick: () => navigator.clipboard.writeText(text).then(() => { button.textContent = 'Copied'; }, () => { button.textContent = 'Select the text to copy it'; }) }, 'Copy');
  return h('div', { class: 'code' }, button, h('pre', { tabindex: 0, 'aria-label': name }, text));
}

// ---- what comes next: the first is done, the others are plans and are worded as plans ----
const ROADMAP: [status: string, heading: string, ...text: string[]][] = [
  ['Done', 'The WatchThemBack™ Methodology', 'We have produced a repeatable methodology that takes an agent through one government to produce the WatchThemBack™ Report.'],
  ['Next', 'Chat Interface', 'WatchThemBack as an MCP.'],
  ['After that', 'Continuous Updates', 'Agents will run on a server, on a schedule, to pick up new votes, information and news.'],
  ['Later', 'Open Commentary', 'Citizens will be able to comment on any subject.'],
];

const band = (id: string, heading: string, lede: Kid, ...kids: Kid[]): HTMLElement => h('section', { id, class: 'band ' + id }, h('header', null, h('h2', null, heading), lede ? h('p', null, lede) : null), kids);
const step = (heading: string, ...text: Kid[]): HTMLElement => h('li', null, h('h3', null, heading), text.map(t => typeof t === 'string' ? h('p', null, t) : t));

const GITHUB = 'M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z';
/** The top bar outside a government. Its orange button waits until the front page's big one is off screen. */
export const homeLinks = (page: string, [g]: Gov[]): Kid => h('nav', { class: 'homenav' + (page ? '' : ' waits'), 'aria-label': 'Main' }, g ? h('a', { class: 'cta', href: '/' + g.id }, h('i', null, 'See '), g.name + '\'s Report') : null,
  h('a', { href: '/about', 'aria-current': page === 'about' ? 'page' : null }, 'About us'),
  h('a', { class: 'star', href: REPO, rel: 'noopener', 'aria-label': 'Star on GitHub' }, s('svg', { class: 'ic', viewBox: '0 0 16 16', 'aria-hidden': 'true' }, s('path', { d: GITHUB })), h('span', null, 'Star', h('i', null, ' on GitHub'))));

// ---- /about: the people behind the site ----
/** `photo`: two cut-outs of one size in static/people; the second is shown while the picture is pointed at, tapped or scrolled past. */
interface Person { name: string; role: string; photo: { still: string; active: string; alt: string }; text: Kid[][]; links: [icon: string, label: string, url: string, on?: string][] }
const INDEX = 'https://www.c4integrity.org/radio-iq-virginia-is-one-of-the-worst-offenders-when-it-comes-to-lax-campaign-finance-laws/';
const PEOPLE: Person[] = [
  { name: 'Andrew Chen', role: 'Creator', photo: { still: '/people/andrew-chen.webp', active: '/people/andrew-chen-binoculars.webp', alt: 'Andrew Chen, holding a pair of binoculars' }, text: [
    ['I am a computer scientist conducting research in cryptography, the design of programming languages, and the interpretability of AI systems. I am also a candidate for Virginia State Senate, District 35.'],
    ['WatchThemBack is my step towards building trust through good software. I realized that, despite ranking ', out(INDEX, '43rd in the Coalition for Integrity\'s 2022 State Campaign Finance Index'), ', Virginia does have most of the data needed for an incisive analysis of our legislators and donors.'],
    ['May we all be a little bit open. And may our politicians serve us.'],
  ], links: [['website', 'chenforva.com', 'https://chenforva.com'], ['x', 'chenforva', 'https://x.com/chenforva', 'X'], ['instagram', 'chenforva', 'https://www.instagram.com/chenforva', 'Instagram'], ['facebook', 'chenforva', 'https://www.facebook.com/chenforva', 'Facebook']] },
];
/** The chamber behind a portrait: 100 seats in five rows, as in the House of Delegates. Decoration, not a real vote:
 *  each seat stays cream, turns orange when the picture changes, or is a dashed gap. `wait`: seconds, so the change spreads from the middle. */
interface Seat { x: number; y: number; r: number; kind: 'cream' | 'turns' | 'gap'; wait: number }
const ROWS = [14, 17, 20, 23, 26];
const SEATS: Seat[] = ROWS.flatMap((n, row) => Array.from({ length: n }, (_, i): Seat => {
  const deg = 188 - i * 196 / (n - 1), a = deg * Math.PI / 180, reach = 142 + row * 32;
  const mix = (i * 37 + row * 53 + i * i * 11) % 100; // fixed, so the picture is the same on every visit
  return { x: 270 + reach * Math.cos(a), y: 292 - reach * Math.sin(a), r: 7.2 + row * 1.25, kind: mix < 7 ? 'gap' : mix < 55 ? 'turns' : 'cream', wait: Math.abs(deg - 90) / 98 * 0.42 + row * 0.03 };
}));
const seat = ({ x, y, r, kind, wait }: Seat): SVGElement[] => {
  const dot = (cls: string, radius: number): SVGElement => s('circle', { class: cls, cx: x.toFixed(1), cy: y.toFixed(1), r: radius.toFixed(1) });
  if (kind === 'gap') return [dot('gap', r - 1.5)];
  if (kind === 'cream') return [dot('cream', r)];
  const vote = dot('vote', r + 0.6);
  vote.style.transitionDelay = wait.toFixed(2) + 's'; // set from script: the page's policy blocks style attributes
  return [dot('cream', r), vote];
};
function portrait({ photo, name }: Person): HTMLElement {
  const chamber = s('svg', { viewBox: '0 0 560 470', 'aria-hidden': 'true' }, SEATS.flatMap(seat));
  const el = h('button', { type: 'button', class: 'portrait', 'aria-label': photo.alt + '. Press to look through them', 'aria-pressed': 'false', onclick: () => set(el.getAttribute('aria-pressed') !== 'true'),
    onpointerenter: (e: PointerEvent) => el.classList.toggle('over', e.pointerType === 'mouse'), onpointerleave: () => el.classList.remove('over') },
    chamber, h('img', { class: 'still', src: photo.still, alt: '', width: 1112, height: 828 }), h('img', { class: 'active', src: photo.active, alt: '', width: 1112, height: 828 }));
  const set = (up: boolean): void => el.setAttribute('aria-pressed', String(up));
  // Without a pointer to hover with, scrolling past the picture does it: down raises the binoculars, back up lowers them.
  let past = false;
  const scrolled = (): void => {
    if (!el.isConnected) return removeEventListener('scroll', scrolled);
    const r = el.getBoundingClientRect(), middle = r.top + r.height / 2, now = middle < Math.min(middle + scrollY - 70, innerHeight * 0.45);
    if (now !== past) set(past = now);
  };
  if (matchMedia('(hover: none)').matches) addEventListener('scroll', scrolled, { passive: true });
  return h('figure', null, el, h('figcaption', { class: 'hide' }, name));
}
export const about = (): View => ({ title: 'About us', wide: true, body: h('div', { class: 'home about' }, h('section', { class: 'band close' },
  h('h1', { tabindex: -1 }, 'About us'),
  PEOPLE.map(x => h('article', { class: 'person' }, portrait(x), h('div', null, h('h2', null, x.name), h('p', { class: 'role' }, x.role), x.text.map(t => h('p', null, t)), h('p', { class: 'follow' }, x.links.map(([name, label, url, on]) => out(url, icon(name), h('span', null, label, on ? h('span', { class: 'hide' }, ' on ' + on) : null))))))))) });

// ---- /disclaimer: what the site cannot tell a reader ----
// The 747 example is Rob Sand's, who prosecuted the cases; not linked on the page (the user, 2026-12-24): https://podscripts.co/podcasts/the-ezra-klein-show/the-winning-democrat-who-wants-to-break-up-political-parties
const LIMITS: [heading: string, ...text: Kid[][]][] = [
  ['We are trusting institutions', ['We rely on politicians\' own financial reports, on auditors, and on the news media.']],
  ['Corruption is sophisticated', ['Corruption in the United States can be extremely sophisticated. Laws might “secretly” combine to enable corruption and loopholes. An example we think about is Iowa giving filmmakers tax credits worth up to half of what they spent, and the ability to sell those credits. Buy a 747, use it in the background of a single shot, sell it for 95 cents on the dollar, and still collect a credit for half of what you paid.'],
    ['We think AI agents scrutinizing our laws will be how we find loopholes. ', out('https://github.com/lexifina', 'Some startups have started looking into this'), '.']],
  ['Details in Methodology', ['You should read our method deeply. We make some opinionated choices, such as only searching for and tagging the industries of the organizations that make up 90% of the funding.']],
];
export const limits = (): View => ({ title: 'Disclaimer', wide: true, body: h('div', { class: 'home about' }, h('section', { class: 'band close' },
  h('h1', { tabindex: -1 }, 'Disclaimer'), LIMITS.map(([heading, ...text]) => h('section', { class: 'limit' }, h('h2', null, heading), text.map(t => h('p', null, t)))))) });

/** The bar's own button shows only while these, the big ones, are off screen. */
function waits(big: HTMLElement): HTMLElement {
  new IntersectionObserver(([e]) => { if (big.isConnected) document.querySelector('.homenav')?.classList.toggle('waits', e.isIntersecting); }).observe(big);
  return big;
}
export async function home(govs: Gov[]): Promise<View> {
  const states = await fetch('/us-states.json').then(r => r.json() as Promise<StateDTO[]>).catch((): StateDTO[] => []), demo = govs.find(g => g.examples); // without the map the list of governments still opens them
  return { title: 'Politicians, donors, bills, issues, elections and news in one place', wide: true, body: h('div', { class: 'home' },
    h('section', { class: 'band hero' },
      h('div', null, h('h1', { tabindex: -1 }, 'Politicians, donors, bills, issues, and news, ', h('s', null, 'scattered across the web'), ' aggregated in one platform and cross-referenced to reveal insights.'),
        h('p', null, 'We provide a methodology to analyze any government at any level. Brought to you by ', h('a', { href: '/about' }, 'Andrew Chen'), ', a candidate for Virginia State Senate. WatchThemBack is completely open-source and free. May we all live under the Sun!'),
        waits(h('div', null, chooser(govs)))),
      map(states, govs)),
    demo?.examples ? h('section', { id: 'data', class: 'band data' }, h('div', { class: 'intro' },
      h('header', null, h('h2', null, 'The WatchThemBack™ Report'), h('p', null, 'We identified four main subjects: politicians, donors, bills, and issues. The cross-product of these subjects produces the bulk of our analysis. We also scrape for news about politicians and donors. Together, we hope to make the activity of US politics blatantly clear. You should not need to be a journalist to understand insights from the available records.')), video(VIDEOS.demo)),
      matrix(demo, demo.examples)) : null,
    band('method', 'The WatchThemBack™ Methodology', null,
      h('ol', { class: 'steps' }, METHOD.map(([heading, text], i) => h('li', null, stage(i), h('h3', null, heading), p(text))))),
    band('missing', 'A built-in transparency checker', 'During the public record check, we answer 46 questions. These make up essentially a transparency report. We encourage citizens to surface these reports to their legislators and ask for missing data. Here are four example answers in Virginia\'s transparency report.', checkTable(),
      h('p', { class: 'more' }, h('a', { class: 'enter', href: '/us-va/transparency' }, 'See Virginia\'s full transparency check'))),
    band('contribute', 'Contributing', 'Help by pointing your AI to a new government. The methodology is fully detailed in our repository. The AI has full access to the WatchThemBack™ methodology.',
      h('div', { class: 'help' }, h('ol', { class: 'steps' },
        step('Get the project', h('p', null, 'You need ', out('https://claude.com/claude-code', 'Claude Code'), ', ', out('https://antigravity.google/', 'Antigravity'), ' or your favorite AI agent, and a plan or API credit that pays for its tokens. The following downloads the repository and starts the agent inside it.'), copyable(CLONE, 'the commands'), h('p', null, 'If you don\'t use Claude Code, replace the last line with your agent\'s command.')),
        step('Start work', 'Now just paste the following, with your government filled in:', copyable(PROMPT, 'the first message')),
        step('Merging', h('p', null, 'When you\'re done, ask the agent to open a pull request. We will review it before merging it. ', out(REPO + '/pulls', 'See open pull requests')))),
        video(VIDEOS.contribute))),
    band('roadmap', 'Roadmap', 'Where the project is today, and what we want to build next.', h('ol', { class: 'road' }, ROADMAP.map(([status, heading, ...text], i) =>
      h('li', { class: i ? '' : 'done' }, h('span', { class: 'when' }, status), h('h3', null, heading), text.map(p)))))) };
}
