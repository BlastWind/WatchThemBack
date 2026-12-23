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
    if (place === 'us') { const us = govs.find(g => g.id === 'us'); return us ? ready(us, 'Federal government') : missing('Federal government'); }
    const found = within(place.id), state = found.find(g => g.id === place.id), title = place.name + (place.id === 'us-dc' ? ' government' : ' state government');
    return [state ? ready(state, title) : missing(title), found.filter(g => g !== state).map(g => ready(g, g.name)), place.id === 'us-dc' ? null : missing(found.length > (state ? 1 : 0) ? 'Other counties, cities and towns' : 'Counties, cities and towns')];
  };
  const shapes = new Map<string, SVGGraphicsElement>(), panel = h('div', { class: 'mpanel', role: 'status' });
  const label = (x: StateDTO): SVGElement => {
    const [xs, ys] = [0, 1].map(i => [...x.d.matchAll(/([\d.]+),([\d.]+)/g)].map(m => Number(m[i + 1])));
    // shortcut: the name sits to the right of the state, over open sea; place it another way when a state that is not on the east coast is loaded.
    return s('text', { x: Math.max(...xs) + 10, y: (Math.min(...ys) + Math.max(...ys)) / 2 + 10 }, x.name);
  };
  const draw = (x: StateDTO): SVGElement => {
    const loaded = within(x.id).length > 0, go = (): void => zoom(x);
    const keys = (e: KeyboardEvent): void => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
    const path = s('path', { d: x.d }, s('title', null, x.name)) as SVGGraphicsElement; // only loaded states are stops for the Tab key: the list above the map reaches every one
    shapes.set(x.id, path);
    return s('g', { class: loaded ? 'state loaded' : 'state', onclick: go, ...(loaded ? { role: 'button', tabindex: 0, 'aria-label': 'Zoom in on ' + x.name, onkeydown: keys } : {}) }, path, loaded ? label(x) : null);
  };
  const byLoaded = [...states].sort((a, b) => within(a.id).length - within(b.id).length); // loaded ones last, so their names are drawn on top
  const world = s('g', { class: 'world' }, byLoaded.map(draw));
  const back = h('button', { type: 'button', class: 'mbtn', onclick: () => { zoom(null); pick.focus(); } }, 'Back to the full map');
  const federal = h('button', { type: 'button', class: 'mbtn', onclick: () => zoom('us') }, 'Federal government');
  const pick = h('select', { id: 'state', class: 'mbtn', 'aria-label': 'Pick a state', onchange: () => zoom(states.find(x => x.id === pick.value) || null) }, h('option', { value: '' }, 'Pick a state'), states.map(x => h('option', { value: x.id }, x.name))) as HTMLSelectElement;
  const root = h('div', { class: 'map', onkeydown: (e: KeyboardEvent) => { if (e.key === 'Escape') zoom(null); } }, h('div', { class: 'mbar' }, back, federal, pick),
    s('svg', { viewBox: `0 0 ${SHEET.w} ${SHEET.h}`, role: 'group', 'aria-label': 'Map of the United States' }, world), panel);
  function zoom(to: Place): void {
    const state = to && to !== 'us' ? to : null, path = state && shapes.get(state.id)!;
    root.dataset.view = state ? 'state' : to ? 'us' : 'all';
    back.hidden = !to; federal.setAttribute('aria-pressed', String(to === 'us')); pick.value = state?.id || '';
    for (const [id, el] of shapes) el.parentElement!.classList.toggle('on', id === state?.id);
    if (path) {
      const b = path.getBBox(), k = Math.min(0.88 * SHEET.w / b.width, 0.86 * SHEET.h / b.height, MAX_ZOOM);
      world.style.transform = `translate(${SHEET.w / 2 - k * (b.x + b.width / 2)}px, ${SHEET.h / 2 - k * (b.y + b.height / 2)}px) scale(${k})`;
    } else world.style.transform = '';
    panel.replaceChildren(...flat(to ? [h('h2', null, state ? state.name : 'United States'), h('ul', null, listOf(to))] : h('p', null, 'Highlighted areas are jurisdictions we have analyzed. Click to open.')));
  }
  zoom(null);
  return root;
}
const govRow = (g: Gov): HTMLElement => h('li', null, h('a', { class: 'go', href: '/' + g.id }, 'Open ' + g.name, s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d: 'M4 12h15M13 5.5 19.5 12 13 18.5' }))));

// ---- the matrix: the same four subjects down the side and across the top; each box and each subject opens a short explanation ----
type Example = NonNullable<Gov['examples']>;
/** What two subjects show together. `asks`: questions the research puts to its sources. `to`: the page of the example government that shows it. */
interface Pair { text: string; more: string[]; asks?: string[]; after?: string; to: (x: Example) => string }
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
const RACES: Pair = { text: 'Who ran and who won', more: ['Every seat this person has run for since 2023, with the year and the result.'], to: person() };
const TIMING: Pair = { text: 'When the money came in', more: ['A politician\'s donations, quarter by quarter, with their elections marked. You can see whether the money came before the vote or after the win.'], to: person('/money') };
const PERSON_NEWS: Pair = { text: 'What the news says about them', more: ['Stories since 2024 that name this politician. We search for each one by name and keep what we find, flattering or not. Some outlets don\'t let AI tools read their sites, so coverage is incomplete. For every story we ask:'],
  asks: ['Is this the same person, or someone who shares the name?', 'Is the story about them, or do they only get a mention?', 'Does it say they were investigated, charged or accused of something?'], after: 'In our wider search, a summary that accuses someone of wrongdoing waits until a person has reviewed it.', to: person('/news') };
const DONOR_NEWS: Pair = { text: 'What is public but easy to miss', more: ['A lawsuit is in one article, the owner is named in another, and what the group wants is on its own website. All of it is public, and hardly anyone puts it together. For the donors we research, an AI agent goes looking for the uncomfortable parts:'],
  asks: ['Who owns this group, or pays for it?', 'What does it want from Virginia\'s legislature or its regulators?', 'Has it been sued, investigated or made to settle?', 'Who is fighting it, and why?', 'What does it say in its own defense?'], after: 'Each answer needs a quote from a page we opened. If we find nothing, the page says so.', to: donor('/about') };
const PAIRS: (Pair | null)[][] = [
  [null, { text: 'Who backed the politician?', more: ['Every itemized donation in the state\'s files for {money}, added up by donor. You can see the biggest donors, how much came from people, businesses and PACs, and what the campaign spent it on.'], to: person('/money') },
    { text: 'Every recorded vote of the politician', more: ['Their votes in subcommittee, committee and on the floor, counted for each day, with the ones they missed. You can also open every vote where they broke with their party.', 'Votes on procedure, and resolutions that honor someone, are left out. The state\'s files show no votes from Senate subcommittees, so those are missing.'], to: x => 'politician/' + x.legislator }, STANDS],
  [{ text: 'Which politicians does the donor back?', more: ['Every politician, party and PAC this donor paid, starting with the largest amount.'], to: donor() },
    { text: 'The donor to donor network', more: ['PACs raise money too. The money web shows who paid whom, so you can go one step back from a PAC to the people and companies behind it.', 'Money mixes inside a PAC, so we never claim that one donor\'s dollar reached a particular campaign.'], to: () => '' }, null, FUNDED_VOTES],
  [{ text: 'How did the politicians vote on this bill?', more: ['Each recorded vote on the bill, in committee and on the floor, with legislators listed by name under yes and no.'], to: bill('/votes') }, null, null,
    { text: 'What topic does the bill belong to?', more: ['Each bill is matched to a topic and marked with the end it moves toward, along with the reason.', 'Two AI raters decide separately. They read the bill\'s title and summary and never see who voted for it. When they disagree, a person decides.'], to: bill('/topics') }],
  [STANDS, FUNDED_VOTES, { text: 'The bills filed under each topic', more: ['Every bill on the topic, which end it moves toward, and how the House and Senate voted. A legislator\'s position is worked out from this list.'], to: onTopic }, null],
];
/** Two more kinds of record, shown under the matrix because they lead to politicians and donors only. */
const BESIDE: [string, Pair][] = [['Politicians and elections', RACES], ['Donors and elections', TIMING], ['Politicians and news', PERSON_NEWS], ['Donors and news', DONOR_NEWS]];
console.assert(PAIRS.length === SUBJECTS.length && PAIRS.every(row => row.length === SUBJECTS.length), 'a cell for every pair');
function matrix(g: Gov, x: Example): Kid {
  const body = h('div', null), box = h('dialog', { class: 'explain', 'aria-labelledby': 'explain-title', onclick: (e: Event) => { if (e.target === box) box.close(); } }, // a click on the dimmed page around it lands on the dialog itself
    h('button', { type: 'button', class: 'x', 'aria-label': 'Close', onclick: () => box.close() }, '×'), body) as HTMLDialogElement;
  const show = (kicker: string, heading: string, ...kids: Kid[]): void => { body.replaceChildren(...flat([h('p', { class: 'kick' }, kicker), h('h3', { id: 'explain-title' }, heading), kids])); box.showModal(); };
  const paras = (xs: Kid[]): Kid => xs.map(t => typeof t === 'string' ? p(t.replace('{money}', g.money.replace(' – ', ' to ')).replace('{session}', g.session)) : t);
  const subject = (i: number, scope: 'row' | 'col'): HTMLElement => { const it = SUBJECTS[i];
    return h('th', { scope }, h('button', { type: 'button', 'aria-haspopup': 'dialog', onclick: () => show('What we mean by ' + it.one, it.name, p(it.short), paras(it.more)) }, it.name, h('i', { 'aria-hidden': 'true' }, '?'), h('span', { class: 'tip', 'aria-hidden': 'true' }, it.short))); };
  const opener = (c: Pair, kicker: string, ...label: Kid[]): HTMLElement => h('button', { type: 'button', 'aria-haspopup': 'dialog',
    onclick: () => show(kicker, c.text, paras(c.more), c.asks ? h('ul', { class: 'asks' }, c.asks.map(q => h('li', null, q))) : null, c.after ? p(c.after) : null,
      h('a', { class: 'enter', href: '/' + g.id + '/' + c.to(x) }, 'See ' + g.name + '\'s')) }, label);
  const cell = (c: Pair | null, row: number, col: number): HTMLElement => !c ? h('td', { class: 'na' }, 'N/A') : h('td', null, opener(c, row === col ? SUBJECTS[row].name : SUBJECTS[row].name + ' and ' + SUBJECTS[col].name.toLowerCase(), c.text));
  return [h('div', { class: 'scroll', tabindex: 0, role: 'region', 'aria-label': 'What each pair of subjects shows' }, h('table', { class: 'matrix' },
    h('thead', null, h('tr', null, h('td', null), SUBJECTS.map((_, i) => subject(i, 'col')))), h('tbody', null, PAIRS.map((row, i) => h('tr', null, subject(i, 'row'), row.map((c, j) => cell(c, i, j))))))),
    h('p', { class: 'beside-h' }, 'We also tie politicians and donors to elections and the news:'), h('ul', { class: 'beside' }, BESIDE.map(([kicker, c]) => h('li', null, opener(c, kicker, h('small', null, kicker), c.text)))), box];
}

// ---- what the record leaves out (FINDINGS.md). A gap is 'not found by us' until the office confirms it; never say a thing is not recorded without proof ----
type Cause = 'Not found by us' | 'Out of reach' | 'Incomplete';
const CAUSES: [Cause, string][] = [
  ['Not found by us', 'We looked and couldn\'t find it. It may exist, and the office that keeps it can point us to it.'],
  ['Out of reach', 'The government has it, but keeps it where a program can\'t read it, so nobody can study all of it at once.'],
  ['Incomplete', 'Some of it is published, without the piece that would answer the question.'],
];
/** `record`: its id on Virginia's Transparency tab; build/test_app.py checks it is there. */
const GAPS: { record: string; what: string; cause: Cause; where: string; ask: string }[] = [
  { record: 'C4-senate', what: 'Who voted to advance or stop a bill in a Senate subcommittee', cause: 'Not found by us', where: 'Clerk of the Senate', ask: 'List these votes in the legislature\'s files, as the House does.' },
  { record: 'N3', what: 'Which bills a lobbyist was paid to work on', cause: 'Out of reach', where: 'Virginia Conflict of Interest and Ethics Advisory Council', ask: 'Offer the filings as one download, and add a bill number to the form.' },
  { record: 'M7', what: 'Whether two spellings of a name are one donor', cause: 'Incomplete', where: 'Department of Elections', ask: 'Give each donor one ID across all campaigns.' },
  { record: 'B7', what: 'Which law a failed 2025 or 2026 bill would have changed', cause: 'Incomplete', where: 'Legislative Information System', ask: 'Bring back the file it published for earlier years.' },
];
const gapTable = (): HTMLElement => h('table', { class: 'gaps' }, h('caption', { class: 'hide' }, 'Examples of what Virginia\'s record does not show'),
  h('thead', null, h('tr', null, ['What voters can\'t see', 'Why', 'Who can fix it', 'What to ask them for'].map(t => h('th', { scope: 'col' }, t)))),
  h('tbody', null, GAPS.map(g => h('tr', null, h('th', { scope: 'row' }, h('a', { href: '/us-va/transparency/' + g.record }, g.what)), h('td', { 'data-l': 'Why' }, h('span', { class: 'cause c' + CAUSES.findIndex(c => c[0] === g.cause) }, g.cause)), h('td', { 'data-l': 'Who can fix it' }, g.where), h('td', { 'data-l': 'What to ask them for' }, g.ask)))));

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
  ['Next', 'Continuous Updates', 'Agents will run on a server, on a schedule, to pick up new votes, information and news.'],
  ['After that', 'Open Commentary', 'Citizens will be able to comment on any subject.'],
  ['Later', 'Chat Interface', 'WatchThemBack as an MCP.', 'You will be able to type a question into an AI chat here and get the votes, donations and records that answer it, laid out in the clearest form. A WatchThemBack MCP server will let AI assistants you already use, such as Claude, look things up in the same data.'],
];

const band = (id: string, heading: string, lede: Kid, ...kids: Kid[]): HTMLElement => h('section', { id, class: 'band ' + id }, h('header', null, h('h2', null, heading), lede ? h('p', null, lede) : null), kids);
const step = (heading: string, ...text: Kid[]): HTMLElement => h('li', null, h('h3', null, heading), text.map(t => typeof t === 'string' ? h('p', null, t) : t));

const GITHUB = 'M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z';
/** The top bar outside a government. */
export const homeLinks = (page: string): Kid => h('nav', { class: 'homenav', 'aria-label': 'Main' }, h('a', { href: '/about', 'aria-current': page === 'about' ? 'page' : null }, 'About us'),
  h('a', { class: 'star', href: REPO, rel: 'noopener', 'aria-label': 'Star on GitHub' }, s('svg', { class: 'ic', viewBox: '0 0 16 16', 'aria-hidden': 'true' }, s('path', { d: GITHUB })), h('span', null, 'Star', h('i', null, ' on GitHub'))));

/** /about: who is behind the site. */
export const about = (): View => ({ title: 'About us', wide: true, body: h('div', { class: 'home about' }, h('section', { class: 'band close' },
  h('h1', { tabindex: -1 }, 'About us'),
  h('p', null, h('b', null, 'WatchThemBack is brought to you by Andrew Chen, a candidate for Virginia State Senate, District 35.')),
  h('p', null, 'It links politicians, donors, bills, topics, elections and news in one place, starting with Virginia.'),
  h('p', null, 'The candidate and their opponents get the same pages, under the same rules, as everyone else here.'),
  h('p', null, 'If something is wrong, ', out(REPO + '/issues', 'tell us on GitHub'), '. ', out(REPO, 'The code and rulings'), ' are public.'))) });

export async function home(govs: Gov[]): Promise<View> {
  const states = await fetch('/us-states.json').then(r => r.json() as Promise<StateDTO[]>).catch((): StateDTO[] => []), demo = govs.find(g => g.examples); // without the map the list of governments still opens them
  return { title: 'Politicians, donors, bills, topics, elections and news in one place', wide: true, body: h('div', { class: 'home' },
    h('section', { class: 'band hero' },
      h('div', null, h('h1', { tabindex: -1 }, 'Politicians, donors, bills, topics, elections and news, aggregated in one platform and cross-referenced to reveal insights.'),
        h('p', null, 'WatchThemBack is completely open-source and free. We provide a methodology that can be applied to any level of government. Brought to you by ', h('a', { href: '/about' }, 'Andrew Chen'), ', a candidate for Virginia State Senate, District\u00a035. May we all live under the Sun!'),
        h('ul', { class: 'opens' }, govs.map(govRow))),
      map(states, govs)),
    demo?.examples ? h('section', { id: 'data', class: 'band data' }, h('div', { class: 'intro' },
      h('header', null, h('h2', null, 'The WatchThemBack™ Report'), h('p', null, 'We identified four main subjects: politicians, donors, bills, and topics. The cross-product of these subjects produces the bulk of our analysis.')), video(VIDEOS.demo)),
      matrix(demo, demo.examples)) : null,
    band('method', 'The WatchThemBack™ Methodology', null,
      h('ol', { class: 'steps' },
        step('Check what is public', 'We start with a transparency report. It looks at which records the WatchThemBack™ Report needs, whether the government publishes them, and how complete they are.'),
        step('Download the official record', 'Votes and bills come from the legislature. Gifts, spending and results come from the elections office. Each page names its source.'),
        step('AI labels', 'It synthesizes topics. It proposes neutral questions with two named ends, such as raising or lowering the minimum wage. Then two AI raters, working apart, say which end each bill moves toward. They see the bill, never who voted for it.'),
        step('AI digs for context', 'It searches filings, groups\' own websites and the news to say who a donor is. A label without a page to back it is not published.'),
        step('People settle the rest', 'When two raters disagree, the question goes to a person or the label is marked as unsettled. Every ruling records who made it.'),
        step('Share what is new', 'Every government uses the same lists of topics, industries and kinds of office. When one government brings something new, such as a topic we had not seen, we add it to the shared list so the next government can use it too.')),
      h('div', { class: 'limits' }, h('p', null, h('b', null, 'What to keep in mind. '), 'Topic wording is a draft. Most AI labels were agreed by two raters and have not been checked by a person. Two raters agreeing does not make a label right.'),
        h('p', null, h('b', null, 'A link is not a motive. '), 'Donors often give to people who already agree with them. The site shows what was given and how people voted, and never says one caused the other.'))),
    band('missing', 'A built-in transparency checker', null,
      h('dl', { class: 'causes' }, CAUSES.map(([name, text], i) => h('div', null, h('dt', { class: 'cause c' + i }, name), h('dd', null, text)))), gapTable(),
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
