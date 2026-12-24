// The front page (/): what the site is, the map that opens a government, what is collected and how it links, how it is made,
// what the record leaves out, and how to help. Its Virginia examples are named in static/governments.json.
import { flat, h, out, s, type Gov, type Kid, type View } from './v3lib.js';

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

// ---- the map: pick a state, or the federal government, to see which of its governments can be opened ----
interface StateDTO { id: Gov['id']; name: string; d: string }
export const govName = (g: Gov): string => g.name + ' ' + g.level.charAt(0).toUpperCase() + g.level.slice(1);
/** What the map is zoomed to: one state, the federal government ('us'), or nothing. */
type Place = StateDTO | 'us' | null;
const SHEET = { w: 1100, h: 610 }, MAX_ZOOM = 9;
function map(states: StateDTO[], govs: Gov[]): Kid {
  if (!states.length) return null;
  const within = (id: string): Gov[] => govs.filter(g => g.id === id || g.id.startsWith(id + '-')); // 'us-va' and, one day, 'us-va-fairfax'
  const help = (): HTMLElement => h('a', { href: '#contribute' }, 'Help add it');
  const ready = (g: Gov, name: string): HTMLElement => h('li', null, h('span', null, h('b', null, name), h('small', null, g.body)), h('a', { class: 'enter', href: '/' + g.id, 'aria-label': 'Open ' + name }, 'Open'));
  const missing = (name: string): HTMLElement => h('li', { class: 'none' }, h('span', null, h('b', null, name), h('small', null, 'Not analyzed yet')), help());
  const listOf = (place: StateDTO | 'us'): Kid => {
    if (place === 'us') { const us = govs.find(g => g.id === 'us'); return us ? ready(us, 'Federal Government') : missing('Federal Government'); }
    const found = within(place.id), state = found.find(g => g.id === place.id), title = place.name + (place.id === 'us-dc' ? ' government' : ' state government');
    return [state ? ready(state, title) : missing(title), found.filter(g => g !== state).map(g => ready(g, g.name)), place.id === 'us-dc' ? null : missing(found.length > (state ? 1 : 0) ? 'Other counties, cities and towns' : 'Counties, cities and towns')];
  };
  let at: Place = null;
  const toggle = (to: Place): void => zoom(to === at ? null : to); // choosing what is already chosen goes back to the whole map
  const shapes = new Map<string, SVGGraphicsElement>(), panel = h('div', { class: 'mpanel', role: 'status' });
  const draw = (x: StateDTO): SVGElement => {
    const loaded = within(x.id).length > 0, go = (): void => toggle(x);
    const keys = (e: KeyboardEvent): void => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
    const path = s('path', { d: x.d }, s('title', null, x.name)) as SVGGraphicsElement; // only loaded states are stops for the Tab key: the list above the map reaches every one
    shapes.set(x.id, path);
    return s('g', { class: loaded ? 'state loaded' : 'state', onclick: go, ...(loaded ? { role: 'button', tabindex: 0, 'aria-label': x.name, 'aria-pressed': 'false', onkeydown: keys } : {}) }, path);
  };
  const byLoaded = [...states].sort((a, b) => within(a.id).length - within(b.id).length); // loaded ones last, so their names are drawn on top
  const world = s('g', { class: 'world' }, byLoaded.map(draw));
  const federal = h('button', { type: 'button', class: 'mbtn', onclick: () => toggle('us') }, 'Federal Government');
  const pick = h('select', { id: 'state', class: 'mbtn', 'aria-label': 'Pick a state', onchange: () => zoom(states.find(x => x.id === pick.value) || null) }, h('option', { value: '' }, 'Pick a state'), states.map(x => h('option', { value: x.id }, x.name))) as HTMLSelectElement;
  const root = h('div', { class: 'map', onkeydown: (e: KeyboardEvent) => { if (e.key === 'Escape') zoom(null); } }, h('div', { class: 'mbar' }, federal, h('span', null, 'or'), pick),
    s('svg', { viewBox: `0 0 ${SHEET.w} ${SHEET.h}`, role: 'group', 'aria-label': 'Map of the United States', onclick: (e: Event) => { if (e.target === e.currentTarget) zoom(null); } }, world), panel);
  function zoom(to: Place): void {
    const state = to && to !== 'us' ? to : null, path = state && shapes.get(state.id)!;
    root.dataset.view = state ? 'state' : to ? 'us' : 'all';
    at = to; federal.setAttribute('aria-pressed', String(to === 'us')); pick.value = state?.id || '';
    for (const [id, el] of shapes) { const g = el.parentElement!, on = id === state?.id; g.classList.toggle('on', on); if (g.hasAttribute('role')) g.setAttribute('aria-pressed', String(on)); }
    if (path) {
      const b = path.getBBox(), k = Math.min(0.88 * SHEET.w / b.width, 0.86 * SHEET.h / b.height, MAX_ZOOM);
      world.style.transform = `translate(${SHEET.w / 2 - k * (b.x + b.width / 2)}px, ${SHEET.h / 2 - k * (b.y + b.height / 2)}px) scale(${k})`;
    } else world.style.transform = '';
    panel.replaceChildren(...flat(to ? [h('h2', null, state ? state.name : 'United States'), h('ul', null, listOf(to))] : h('p', null, 'Highlighted areas are jurisdictions we have analyzed. Click to open.')));
  }
  zoom(null);
  return root;
}
const govRow = (g: Gov): HTMLElement => h('li', null, h('a', { class: 'go', href: '/' + g.id }, 'See ' + g.name + '\'s Report', s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d: 'M4 12h15M13 5.5 19.5 12 13 18.5' }))));

// ---- the matrix: the same four subjects down the side and across the top; each box and each subject opens a short explanation ----
type Example = NonNullable<Gov['examples']>;
/** What two subjects show together. `to`: the page of the example government that shows it. */
interface Pair { text: string; more: string[]; to: (x: Example) => string }
interface Subject { name: string; one: string; short: string; more: Kid[] }
const p = (text: string): HTMLElement => h('p', null, text);
const SUBJECTS: Subject[] = [
  { name: 'Politicians', one: 'a politician', short: 'Anyone who holds elected office, or ran for one.', more: ['We include candidates who lost, because donors paid for their campaigns too. In Virginia that covers the governor, lieutenant governor, attorney general, state senators and delegates.'] },
  { name: 'Donors', one: 'a donor', short: 'A person, company or group that gave money to a campaign.', more: ['Virginia sets no limit on how much a donor can give. Campaigns have to name anyone who gives more than $100, and those reports are where our numbers come from.', 'The same donor often appears under several spellings. We join them when the filings show they are one donor, and keep every spelling on record.'] },
  { name: 'Bills', one: 'a bill', short: 'A proposed law.', more: ['A legislator files it, and committees can change it or stop it. If the House and Senate both pass it, it goes to the governor to sign, change or veto. What we have loaded: {session}.'] },
  { name: 'Topics', one: 'a topic', short: 'A question that bills answer in one of two directions.', more: ['Hundreds of bills are hard to compare one by one. So we write a question they have in common, keep the wording neutral, and name the two directions a bill can push.', () => h('dl', { class: 'ends2' },
    h('div', { class: 'q' }, h('dt', null, 'Topic'), h('dd', null, 'The state minimum wage and overtime pay')),
    h('div', null, h('dt', null, 'One end'), h('dd', null, 'Raises the wage, or covers more workers')), h('div', null, h('dt', null, 'The other end'), h('dd', null, 'Lowers the wage, or exempts more workers'))),
    'House Bill 1 raises the minimum wage to $15 an hour by 2028. A yes vote on it counts toward the first end, and a no vote toward the second. Add up votes like that across every bill on the topic and you can see where a legislator stands.', 'A topic is narrower than a subject like "labor" or "energy". Those are only headings we file topics under.'].map(x => typeof x === 'function' ? x() : x) },
];
const person = (tab = '') => (x: Example): string => 'politician/' + x.politician + tab, donor = (tab = '') => (x: Example): string => 'funder/' + x.funder + tab, bill = (tab = '') => (x: Example): string => 'bill/' + x.bill + tab;
const onTopic = (x: Example): string => 'topic/' + x.topic;
const STANDS: Pair = { text: 'How politicians stand on a topic', more: ['Legislators are lined up by how often their votes moved toward each end of a topic. Only final floor votes count.', 'It tells you how they voted. It can\'t tell you what they believe.'], to: onTopic };
const FUNDED_VOTES: Pair = { text: 'How the politicians backed by a donor voted on a topic', more: ['We take the legislators a donor gave to and compare their votes with everyone else\'s.', 'A donor may simply give to people who already agree with them, so a match here doesn\'t show that money changed a vote.'], to: donor('/votes') };
const PAIRS: (Pair | null)[][] = [
  [null, { text: 'Who backed the politician?', more: ['Every itemized donation in the state\'s files for {money}, added up by donor. You can see the biggest donors, how much came from people, businesses and PACs, and what the campaign spent it on.'], to: person('/money') },
    { text: 'Every recorded vote of the politician', more: ['Their votes in subcommittee, committee and on the floor, counted for each day, with the ones they missed. You can also open every vote where they broke with their party.', 'Votes on procedure, and resolutions that honor someone, are left out. The state\'s files show no votes from Senate subcommittees, so those are missing.'], to: x => 'politician/' + x.legislator }, STANDS],
  [{ text: 'Which politicians does the donor back?', more: ['Every politician, party and PAC this donor paid, starting with the largest amount.'], to: donor() },
    { text: 'The donor to donor network', more: ['PACs raise money too. The money web shows who paid whom, so you can go one step back from a PAC to the people and companies behind it.', 'Money mixes inside a PAC, so we never claim that one donor\'s dollar reached a particular campaign.'], to: () => '' }, null, FUNDED_VOTES],
  [{ text: 'How did the politicians vote on this bill?', more: ['Each recorded vote on the bill, in committee and on the floor, with legislators listed by name under yes and no.'], to: bill('/votes') }, null, null,
    { text: 'What topic does the bill belong to?', more: ['Each bill is matched to a topic and marked with the end it moves toward, along with the reason.', 'Two AI raters decide separately. They read the bill\'s title and summary and never see who voted for it. When they disagree, a person decides.'], to: bill('/topics') }],
  [STANDS, FUNDED_VOTES, { text: 'The bills filed under each topic', more: ['Every bill on the topic, which end it moves toward, and how the House and Senate voted. A legislator\'s position is worked out from this list.'], to: onTopic }, null],
];
console.assert(PAIRS.length === SUBJECTS.length && PAIRS.every(row => row.length === SUBJECTS.length), 'a cell for every pair');
function matrix(g: Gov, x: Example): Kid {
  const body = h('div', null), box = h('dialog', { class: 'explain', 'aria-labelledby': 'explain-title', onclick: (e: Event) => { if (e.target === box) box.close(); } }, // a click on the dimmed page around it lands on the dialog itself
    h('button', { type: 'button', class: 'x', 'aria-label': 'Close', onclick: () => box.close() }, '×'), body) as HTMLDialogElement;
  const show = (kicker: string, heading: string, ...kids: Kid[]): void => { body.replaceChildren(...flat([h('p', { class: 'kick' }, kicker), h('h3', { id: 'explain-title' }, heading), kids])); box.showModal(); };
  const paras = (xs: Kid[]): Kid => xs.map(t => typeof t === 'string' ? p(t.replace('{money}', g.money.replace(' – ', ' to ')).replace('{session}', g.session)) : t);
  const subject = (i: number, scope: 'row' | 'col'): HTMLElement => { const it = SUBJECTS[i];
    return h('th', { scope }, h('button', { type: 'button', 'aria-haspopup': 'dialog', onclick: () => show('What we mean by ' + it.one, it.name, p(it.short), paras(it.more)) }, it.name, h('i', { 'aria-hidden': 'true' }, '?'), h('span', { class: 'tip', 'aria-hidden': 'true' }, it.short))); };
  const both = (row: number, col: number): string => row === col ? SUBJECTS[row].name : SUBJECTS[row].name + ' and ' + SUBJECTS[col].name.toLowerCase(); // on a phone each box carries this, since the columns are gone
  const cell = (c: Pair | null, row: number, col: number): HTMLElement => !c ? h('td', { class: 'na' }, 'N/A') : h('td', { class: col < row && PAIRS[col][row] === c ? 'twin' : '' }, h('button', { type: 'button', 'aria-haspopup': 'dialog', 'data-l': both(row, col),
    onclick: () => show(both(row, col), c.text, paras(c.more),
      h('a', { class: 'enter', href: '/' + g.id + '/' + c.to(x) }, 'Go to ' + g.name + '\'s')) }, c.text));
  return [h('div', { class: 'scroll', tabindex: 0, role: 'region', 'aria-label': 'What each pair of subjects shows' }, h('table', { class: 'matrix' },
    h('thead', null, h('tr', null, h('td', null), SUBJECTS.map((_, i) => subject(i, 'col')))), h('tbody', null, PAIRS.map((row, i) => h('tr', null, subject(i, 'row'), row.map((c, j) => cell(c, i, j))))))), box];
}

// ---- what the record leaves out (FINDINGS.md). A gap is 'not found by us' until the office confirms it; never say a thing is not recorded without proof ----
type Cause = 'Not found by us' | 'Out of reach' | 'Incomplete';
const CAUSES: Record<Cause, string> = {
  'Not found by us': 'We looked and couldn\'t find it. It may exist, and the office that keeps it can point us to it.',
  'Out of reach': 'The government has it, but keeps it where a program can\'t read it, so nobody can study all of it at once.',
  'Incomplete': 'Some of it is published, without the piece that would answer the question.',
};
/** `record`: its id on Virginia's Transparency tab; build/test_app.py checks it is there. */
const GAPS: { record: string; what: string; cause: Cause; where: string; ask: string }[] = [
  { record: 'C4-senate', what: 'Who voted to advance or stop a bill in a Senate subcommittee', cause: 'Not found by us', where: 'Clerk of the Senate', ask: 'List these votes in the legislature\'s files, as the House does.' },
  { record: 'N3', what: 'Which bills a lobbyist was paid to work on', cause: 'Out of reach', where: 'Virginia Conflict of Interest and Ethics Advisory Council', ask: 'Offer the filings as one download, and add a bill number to the form.' },
  { record: 'M7', what: 'Whether two spellings of a name are one donor', cause: 'Incomplete', where: 'Department of Elections', ask: 'Give each donor one ID across all campaigns.' },
];
/** Why a voter can't see it; pointing at it, or tabbing or tapping to it, shows what the word means. */
const why = (c: Cause, i: number): HTMLElement => h('button', { type: 'button', class: 'cause c' + Object.keys(CAUSES).indexOf(c), 'aria-describedby': 'why-' + i }, c, h('i', { 'aria-hidden': 'true' }, '?'), h('span', { class: 'tip', id: 'why-' + i, role: 'tooltip' }, CAUSES[c]));
const gapTable = (): HTMLElement => h('table', { class: 'gaps' }, h('caption', { class: 'hide' }, 'Examples of what Virginia\'s record does not show'),
  h('thead', null, h('tr', null, ['What voters can\'t see', 'Why', 'Who can fix it', 'What to ask them for'].map(t => h('th', { scope: 'col' }, t)))),
  h('tbody', null, GAPS.map((g, i) => h('tr', null, h('th', { scope: 'row' }, g.what), h('td', { 'data-l': 'Why' }, why(g.cause, i)), h('td', { 'data-l': 'Who can fix it' }, g.where), h('td', { 'data-l': 'What to ask them for' }, g.ask)))));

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
/** The top bar outside a government. */
export const homeLinks = (page: string): Kid => h('nav', { class: 'homenav', 'aria-label': 'Main' }, h('a', { href: '/about', 'aria-current': page === 'about' ? 'page' : null }, 'About us'),
  h('a', { class: 'star', href: REPO, rel: 'noopener', 'aria-label': 'Star on GitHub' }, s('svg', { class: 'ic', viewBox: '0 0 16 16', 'aria-hidden': 'true' }, s('path', { d: GITHUB })), h('span', null, 'Star', h('i', null, ' on GitHub'))));

// ---- /about: the people behind the site ----
/** `photo`: two cut-outs of one size in static/people; the second is shown while the picture is pointed at, tapped or scrolled past. */
interface Person { name: string; role: string; photo: { still: string; active: string; alt: string }; text: Kid[][] }
const INDEX = 'https://www.c4integrity.org/radio-iq-virginia-is-one-of-the-worst-offenders-when-it-comes-to-lax-campaign-finance-laws/';
const PEOPLE: Person[] = [
  { name: 'Andrew Chen', role: 'Founder', photo: { still: '/people/andrew-chen.webp', active: '/people/andrew-chen-binoculars.webp', alt: 'Andrew Chen, holding a pair of binoculars' }, text: [
    ['I am a computer scientist conducting research in cryptography, the design of programming languages, and the interpretability of AI systems. I am also a candidate for Virginia State Senate.'],
    ['A core theme of my campaign is to build infrastructure and build trust, and to accelerate both by writing the right kinds of software to centralize and streamline bureaucracies.'],
    ['I realized that, despite ranking ', out(INDEX, '43rd in the Coalition for Integrity\'s 2022 State Campaign Finance Index'), ', Virginia does have most of the data needed for a detailed and incisive analysis of our legislators and donors. Upon that realization, WatchThemBack was born in just a week.'],
    ['Every politician says they will build trust. It cannot be just an empty promise, so I am tackling it from the perspective of software and data aggregation.'],
    ['May we all be a little bit open. And may our politicians serve us.'],
  ] },
];
/** Paper pieces around a portrait: each drifts by itself (inner group) and is thrown outward when the picture changes (outer group). */
const piece = (n: number, x: number, y: number, ...kids: Kid[]): SVGElement => s('g', { transform: `translate(${x} ${y})` }, s('g', { class: 'fly f' + n }, s('g', { class: 'drift' }, kids)));
const tag = (word: string, cls: string): Kid => [s('rect', { class: cls, x: -42, y: -20, width: 84, height: 40, rx: 4 }), s('text', { class: cls + '-t', y: 8, 'text-anchor': 'middle' }, word)];
function portrait({ photo, name }: Person): HTMLElement {
  const back = s('svg', { viewBox: '0 0 560 470', 'aria-hidden': 'true' },
    s('defs', null, s('pattern', { id: 'dots', width: 14, height: 14, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(30)' }, s('circle', { class: 'cream', cx: 7, cy: 7, r: 2.6 }))),
    s('circle', { class: 'disc', cx: 272, cy: 240, r: 182 }), s('circle', { cx: 408, cy: 150, r: 92, fill: 'url(#dots)' }), s('circle', { class: 'ring', cx: 272, cy: 240, r: 212 }),
    piece(1, 92, 92, s('path', { class: 'cream', d: 'M-34 -44h50l18 18v70h-68z' }), s('path', { class: 'line', d: 'M-20 -22h26M-20 -6h40M-20 10h40M-20 26h24' })), // a bill
    piece(2, 474, 82, s('circle', { class: 'cream', r: 32 }), s('circle', { class: 'line', r: 25 }), s('text', { class: 'ink-t', y: 11, 'text-anchor': 'middle' }, '$')));
  const front = s('svg', { viewBox: '0 0 560 470', 'aria-hidden': 'true' },
    piece(3, 74, 236, tag('YEA', 'hot')), piece(4, 496, 226, tag('NAY', 'cream')),
    piece(5, 488, 398, s('path', { class: 'cream', d: 'M-40 -36h80v72h-80z' }), s('path', { class: 'hot', d: 'M-28 8h12v18h-12z M12 -24h12v50h-12z' }), s('path', { class: 'dark', d: 'M-8 -8h12v34h-12z' })), // a chart
    piece(6, 66, 396, s('circle', { class: 'hot', r: 9 }), s('circle', { class: 'cream', cx: 26, cy: -14, r: 9 }), s('circle', { class: 'cream', cx: -4, cy: -32, r: 9 })));
  const el = h('button', { type: 'button', class: 'portrait', 'aria-label': photo.alt + '. Press to look through them', 'aria-pressed': 'false', onclick: () => set(el.getAttribute('aria-pressed') !== 'true'),
    onpointerenter: (e: PointerEvent) => el.classList.toggle('over', e.pointerType === 'mouse'), onpointerleave: () => el.classList.remove('over') },
    back, h('img', { class: 'still', src: photo.still, alt: '', width: 1112, height: 828 }), h('img', { class: 'active', src: photo.active, alt: '', width: 1112, height: 828 }), front);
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
  PEOPLE.map(x => h('article', { class: 'person' }, portrait(x), h('div', null, h('h2', null, x.name), h('p', { class: 'role' }, x.role), x.text.map(t => h('p', null, t))))),
  h('div', { class: 'fair' }, h('p', null, 'The candidate and their opponents get the same pages, under the same rules, as everyone else here.'),
    h('p', null, 'If something is wrong, ', out(REPO + '/issues', 'tell us on GitHub'), '. ', out(REPO, 'The code and rulings'), ' are public.')))) });

export async function home(govs: Gov[]): Promise<View> {
  const states = await fetch('/us-states.json').then(r => r.json() as Promise<StateDTO[]>).catch((): StateDTO[] => []), demo = govs.find(g => g.examples); // without the map the list of governments still opens them
  return { title: 'Politicians, donors, bills, topics, elections and news in one place', wide: true, body: h('div', { class: 'home' },
    h('section', { class: 'band hero' },
      h('div', null, h('h1', { tabindex: -1 }, 'Politicians, donors, bills, topics, and news, aggregated in one platform and cross-referenced to reveal insights.'),
        h('p', null, 'We provide a methodology to analyze any government at any level. Brought to you by ', h('a', { href: '/about' }, 'Andrew Chen'), ', a candidate for Virginia State Senate. WatchThemBack is completely open-source and free. May we all live under the Sun!'),
        h('ul', { class: 'opens' }, govs.map(govRow))),
      map(states, govs)),
    demo?.examples ? h('section', { id: 'data', class: 'band data' }, h('div', { class: 'intro' },
      h('header', null, h('h2', null, 'The WatchThemBack™ Report'), h('p', null, 'We identified four main subjects: politicians, donors, bills, and topics. The cross-product of these subjects produces the bulk of our analysis. We also scrape for news about politicians and donors. Together, we hope to make the activity of US politics blatantly clear. You should not need to be a journalist to understand insights from the available records.')), video(VIDEOS.demo)),
      matrix(demo, demo.examples)) : null,
    band('method', 'The WatchThemBack™ Methodology', null,
      h('ol', { class: 'steps' },
        step('Check what is public', 'We start with a transparency report. It looks at which records the WatchThemBack™ Report needs, whether the government publishes them, and how complete they are.'),
        step('Download the official record', 'Votes and bills come from the legislature. Gifts, spending and results come from the elections office. Each page names its source.'),
        step('AI digs for context', 'AI is asked to be an investigative journalist and search filings, donors\' websites and the news.'),
        step('AI normalizes data', 'AI produces scripts to extract and normalize data. AI also performs general natural language tasks, like deciding which topic a bill falls under.'),
        step('User settles the rest', 'When two AI raters disagree on a ruling, the question is passed to the user. Every ruling records who made it.'),
        step('Share what is new', 'Every government shares the same lists of topics, industries and kinds of office. When one government brings something new, we add it to the shared repository.'))),
    band('missing', 'A built-in transparency checker', null, gapTable(),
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
