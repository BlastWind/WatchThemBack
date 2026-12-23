// The front page (/): what the site is, the map that opens a government, what is collected and how it links, how it is made,
// what the record leaves out, and how to help. Its Virginia examples are named in static/governments.json.
import { flat, h, icon, out, s, type Gov, type Kid, type View } from './v3lib.js';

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

// ---- the map ----
interface StateDTO { id: Gov['id']; name: string; d: string }
export const govName = (g: Gov): string => g.name + ' ' + g.level.charAt(0).toUpperCase() + g.level.slice(1);
function map(states: StateDTO[], govs: Gov[]): Kid {
  if (!states.length) return null;
  const note = h('p', { class: 'hnote', role: 'status' }, 'Pick a state. Virginia is the first one loaded.');
  const shape = (x: StateDTO): SVGElement => s('path', { d: x.d }, s('title', null, x.name));
  const open = (x: StateDTO): SVGElement => {
    const a = s('a', { href: '/' + x.id, 'aria-label': 'Open ' + x.name }, shape(x)), [xs, ys] = [0, 1].map(i => [...x.d.matchAll(/(\d+),(\d+)/g)].map(m => Number(m[i + 1])));
    // shortcut: the name sits to the right of the state, over open sea; place it another way when a state that is not on the east coast is loaded.
    a.append(s('text', { x: Math.max(...xs) + 10, y: (Math.min(...ys) + Math.max(...ys)) / 2 + 10 }, x.name));
    return a;
  };
  const closed = (x: StateDTO): SVGElement => {
    const el = shape(x);
    el.addEventListener('click', () => note.replaceChildren(...flat([x.name + ' is not loaded yet. ', h('a', { href: '#contribute' }, 'Help add it')])));
    return el;
  };
  const loaded = (x: StateDTO): boolean => govs.some(g => g.id === x.id);
  return h('div', { class: 'map' }, s('svg', { viewBox: '0 0 1100 610', role: 'group', 'aria-label': 'Map of the United States' }, states.filter(x => !loaded(x)).map(closed), states.filter(loaded).map(open)), note);
}
const govRow = (g: Gov): HTMLElement => h('li', null, h('a', { class: 'go', href: '/' + g.id }, 'Open ' + g.name),
  h('p', null, h('b', null, g.name + ' ' + g.body), h('small', null, 'Votes: ' + g.session + '. Money: ' + g.money + '. '), out(g.download, icon('down'), 'Download data')));

// ---- the matrix: each subject against every subject before it, then the subject itself ----
type Example = NonNullable<Gov['examples']>;
/** open: a page of the example government. gap: the record does not allow it. todo: we have not linked the two. */
type Cell = { kind: 'open'; text: string; to: (x: Example) => string } | { kind: 'gap' | 'todo'; text: string };
const open = (text: string, to: (x: Example) => string): Cell => ({ kind: 'open', text, to }), TODO: Cell = { kind: 'todo', text: 'Not linked yet' };
const SUBJECTS: { name: string; own: Cell; pairs: Cell[] }[] = [
  { name: 'Politicians', own: open('Who holds office, and who ran and lost', () => 'politicians'), pairs: [] },
  { name: 'Donors', own: open('People, companies and PACs, and who pays whom', () => ''), pairs: [open('Who funded each campaign', x => 'politician/' + x.politician + '/money')] },
  { name: 'Bills', own: open('Every step from filing to outcome', x => 'bill/' + x.bill), pairs: [open('How each member voted', x => 'bill/' + x.bill + '/votes'), { kind: 'gap', text: 'Who lobbied on it: we cannot read the filings' }] },
  { name: 'Topics', own: open('Neutral questions, each with two named ends', () => 'topics'), pairs: [open('Where each member stands', x => 'topic/' + x.topic), open('How the politicians a donor funded voted', x => 'funder/' + x.funder + '/votes'), open('Which end a bill moves toward, and why', x => 'bill/' + x.bill + '/topics')] },
  { name: 'Elections', own: { kind: 'todo', text: 'Who stood for each seat, and the result' }, pairs: [open('Races won and lost', x => 'politician/' + x.politician), open('Money by quarter, with election dates', x => 'politician/' + x.politician + '/money'), TODO, TODO] },
  { name: 'News', own: { kind: 'todo', text: 'Articles, each quoted and linked' }, pairs: [open('Articles that name a politician', x => 'politician/' + x.politician + '/news'), open('Articles that name a donor', x => 'funder/' + x.funder + '/news'), TODO, TODO, TODO] },
];
console.assert(SUBJECTS.every((x, i) => x.pairs.length === i), 'one cell for each earlier subject');
function matrix(g: Gov): HTMLElement {
  const cell = (c: Cell, heading: string, cls: string, at: string): HTMLElement => {
    const kids = [h(cls ? 'h3' : 'small', null, heading), h('span', null, c.text)], attrs = { class: 'cell ' + c.kind + ' ' + cls, style: at };
    return c.kind === 'open' && g.examples ? h('a', { ...attrs, href: '/' + g.id + '/' + c.to(g.examples) }, kids) : c.kind === 'gap' ? h('a', { ...attrs, href: '#missing' }, kids) : h('div', attrs, kids);
  };
  return h('div', { class: 'matrix' }, video(VIDEOS.demo), SUBJECTS.map((x, row) => [ // the subject comes first, for a narrow screen and for a screen reader; the grid puts it at the end of its row
    cell(x.own, x.name, 'own', `grid-area: ${row + 1} / ${row + 1}`),
    x.pairs.map((c, col) => cell(c, x.name + ' and ' + SUBJECTS[col].name.toLowerCase(), '', `grid-area: ${row + 1} / ${col + 1}`))]));
}

// ---- what the record leaves out (FINDINGS.md, governments/us-va/record.md) ----
type Cause = 'Not recorded' | 'Recorded, not usable' | 'Not reached by us';
const CAUSES: [Cause, string][] = [
  ['Not recorded', 'The government never wrote it down.'],
  ['Recorded, not usable', 'It exists, but a program cannot read it or match it up.'],
  ['Not reached by us', 'It is public and we have not loaded it. That gap is ours.'],
];
const GAPS: { what: string; cause: Cause; where: string; ask: string }[] = [
  { what: 'How senators vote in subcommittee', cause: 'Not recorded', where: 'Senate of Virginia', ask: 'Record each vote by name, as House subcommittees do.' },
  { what: 'Who decided on 78 House bills left in committee in 2026', cause: 'Not recorded', where: 'House of Delegates', ask: 'Take a named vote on every bill before the committee closes.' },
  { what: 'What each lobbyist worked on', cause: 'Recorded, not usable', where: 'Virginia Conflict of Interest and Ethics Advisory Council', ask: 'Publish the filings as one open file, with no CAPTCHA and a field for the bill number.' },
  { what: 'Whether two similar donor names are one donor', cause: 'Recorded, not usable', where: 'Virginia Department of Elections', ask: 'Give each donor one ID across all filings.' },
  { what: 'Which member asked for a budget amendment', cause: 'Not reached by us', where: 'WatchThemBack', ask: 'Help us load it from the state budget pages.' },
];
const gapTable = (): HTMLElement => h('table', { class: 'gaps' }, h('caption', { class: 'hide' }, 'Examples of what Virginia\'s record does not show'),
  h('thead', null, h('tr', null, ['What you cannot find out', 'Why', 'Who can fix it', 'What to ask for'].map(t => h('th', { scope: 'col' }, t)))),
  h('tbody', null, GAPS.map(g => h('tr', null, h('th', { scope: 'row' }, g.what), h('td', { 'data-l': 'Why' }, h('span', { class: 'cause c' + CAUSES.findIndex(c => c[0] === g.cause) }, g.cause)), h('td', { 'data-l': 'Who can fix it' }, g.where), h('td', { 'data-l': 'What to ask for' }, g.ask)))));

// ---- how to help ----
const CLONE = 'git clone ' + REPO + '.git\ncd WatchThemBack\nclaude';
const PROMPT = `Read AGENTS.md, plan.md and FINDINGS.md first.
I am a contributor, not the maintainer. Follow the project's rules, do not change the fixed scaffold, and write anything that needs the maintainer's ruling as a question in the pull request.

I want to help with: [check labels in Virginia | fill a gap in Virginia's record | research another state's public record]

Propose one small piece of work. Tell me how many AI runs it needs and wait for my yes before you start. Do one batch first and show me the result and what it used.`;
function copyable(text: string, name: string): HTMLElement {
  const button = h('button', { type: 'button', class: 'btn', 'aria-label': 'Copy ' + name, onclick: () => navigator.clipboard.writeText(text).then(() => { button.textContent = 'Copied'; }, () => { button.textContent = 'Select the text to copy it'; }) }, 'Copy');
  return h('div', { class: 'code' }, button, h('pre', { tabindex: 0, 'aria-label': name }, text));
}

const band = (id: string, heading: string, lede: Kid, ...kids: Kid[]): HTMLElement => h('section', { id, class: 'band ' + id }, h('header', null, h('h2', null, heading), h('p', null, lede)), kids);
const step = (heading: string, ...text: Kid[]): HTMLElement => h('li', null, h('h3', null, heading), text.map(t => typeof t === 'string' ? h('p', null, t) : t));

export const homeLinks = (): Kid => h('nav', { class: 'homenav', 'aria-label': 'On this page' }, [['#data', 'Data'], ['#method', 'Method'], ['#missing', 'Missing records'], ['#contribute', 'Contribute']].map(([href, text]) => h('a', { href }, text)));

export async function home(govs: Gov[]): Promise<View> {
  const states = await fetch('/us-states.json').then(r => r.json() as Promise<StateDTO[]>).catch((): StateDTO[] => []), demo = govs.find(g => g.examples); // without the map the list of governments still opens them
  return { title: 'Politicians, donors, bills, topics, elections and news in one place', wide: true, body: h('div', { class: 'home' },
    h('section', { class: 'band hero' },
      h('div', null, h('h1', { tabindex: -1 }, 'Politicians, donors, bills, topics, elections and news, linked in one place.'),
        h('p', null, 'Start from a vote and reach the people who cast it, the donors who funded them and the news about both. As far as we know, WatchThemBack is the first site to link all six.'),
        h('ul', { class: 'opens' }, govs.map(govRow)),
        h('p', { class: 'by' }, 'Brought to you by a candidate for Virginia State Senate, District 35.')),
      map(states, govs)),
    demo ? band('data', 'What we collect, and what each link shows', 'Each box joins two subjects. Pick one to open a real example from ' + demo.name + '.', matrix(demo)) : null,
    band('method', 'How it is made', 'Computers do the reading. The rules, the instructions and the results are public, so anyone can check them or disagree.',
      h('ol', { class: 'steps' },
        step('Download the official record', 'Votes and bills come from the legislature. Gifts, spending and results come from the elections office. Each page names its source.'),
        step('AI judges topics', 'It proposes neutral questions with two named ends, such as raising or lowering the minimum wage. Then two AI raters, working apart, say which end each bill moves toward. They see the bill, never who voted for it.'),
        step('AI digs for context', 'It searches filings, groups\' own websites and the news to say who a donor is. A label without a page to back it is not published.'),
        step('People settle the rest', 'When two raters disagree, the question goes to a person or the label is marked as unsettled. Every ruling records who made it.')),
      h('div', { class: 'limits' }, h('p', null, h('b', null, 'What to keep in mind. '), 'Topic wording is a draft. Most AI labels were agreed by two raters and have not been checked by a person. Two raters agreeing does not make a label right.'),
        h('p', null, h('b', null, 'A link is not a motive. '), 'Donors often give to people who already agree with them. The site shows what was given and how people voted, and never says one caused the other.'))),
    band('missing', 'When the record is missing, we say so', 'A blank page can look like nothing happened. These are places where Virginia\'s record runs out, why, which office could fix it and what you can ask them for. Checked in December 2026.',
      h('dl', { class: 'causes' }, CAUSES.map(([name, text], i) => h('div', null, h('dt', { class: 'cause c' + i }, name), h('dd', null, text)))), gapTable(),
      h('p', { class: 'more' }, out(REPO + '/blob/main/FINDINGS.md', 'Read the evidence behind each gap'))),
    band('contribute', 'Help with your own AI tokens', 'Reading a government\'s record takes a lot of AI work, and tokens are what we run short of. You can give yours by running an AI agent on your computer. The repository tells it what to do.',
      h('div', { class: 'help' }, h('ol', { class: 'steps' },
        step('Get the project', h('p', null, 'You need ', out('https://claude.com/claude-code', 'Claude Code'), ' and a plan or API credit that pays for its tokens. This downloads the repository and starts the agent inside it.'), copyable(CLONE, 'the commands')),
        step('Tell it what you want to do', 'Paste this and keep one of the three choices. It makes the agent read the project\'s rules and ask you before it spends much.', copyable(PROMPT, 'the first message')),
        step('Send it back', h('p', null, 'Ask the agent to open a pull request with the instructions it used, its sources and its results. The maintainer reviews it before anything is published. ', out(REPO + '/pulls', 'See open pull requests')))),
        video(VIDEOS.contribute))),
    h('section', { class: 'band close' }, h('h2', null, 'Brought to you by a candidate for Virginia State Senate, District 35.'),
      h('p', null, 'The candidate and their opponents get the same pages, under the same rules, as everyone else here. If something is wrong, ', out(REPO + '/issues', 'tell us on GitHub'), '. ', out(REPO, 'The code and rulings'), ' are public.'),
      demo ? h('p', null, h('a', { class: 'go', href: '/' + demo.id }, 'Open ' + demo.name)) : null)) };
}
