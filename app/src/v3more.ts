// The views beside the main ones: a committee and who gave to its members, a ballot question and the money on each side, what a member
// asked for in the budget, what a donor's politicians did topic by topic, and a statewide office's own acts. Data: build/views.py.
import { bar, billHref, billRow, box, cap, crumbsOf, day, db, entry, face, facts, flat, fold, funderHref, get, govHref, h, label, link, memberHref, moneyDates, num, out, pct, plural, seg, sourceMoney, sourceTopics, sourceVotes, title, topicHref, track, usd, 
  type Body, type Committees, type Kid, type Member, type TopicCard, type View } from './v3lib.js';

import { notLoaded } from './v3transparency.js';
import { byTopic, givenTo, type Dollars, type FunderId, type MemberId, type TopicVotesDTO } from './v3sums.js';
type CommitteeId = string;
type Url = string;
const head = (heading: string, lede: Kid, ...path: [string, string?][]): HTMLElement => h('header', { class: 'head' }, path.length ? crumbsOf(...path) : null, h('h1', { tabindex: -1 }, heading), lede ? h('p', { class: 'lede' }, lede) : null);
const share = (part: number, all: number): string => all ? pct(part / all) : '–';

// ---- committees ----
export const committeeHref = (id: CommitteeId): string => govHref('committee/' + encodeURIComponent(id));
interface GiftsDTO { members: MemberId[]; gifts: Record<FunderId, [number, Dollars][]>; industries: Record<string, string>; industry: Record<FunderId, string>; more: [FunderId, string, string, [number, Dollars][], [number, Dollars][]][]; small: { gifts: [number, Dollars][] } }
export async function committeesView(): Promise<View> {
  const coms = await get<Committees>('v3-committees'), list = (body: Body): HTMLElement[] => Object.entries(coms).filter(([, c]) => c[1] === body && !c[2] && c[3].length).sort((a, b) => a[1][0].localeCompare(b[1][0]))
    .map(([id, c]) => h('li', null, h('span', { class: 'line' }, link(committeeHref(id), h('b', null, c[0])), h('span', { class: 'mono' }, plural(c[3].length, 'member')))));
  const seated = [...new Set(Object.values(coms).filter(c => !c[2] && c[3].length).map(c => c[1]))];
  return { title: 'Committees', body: [head('Committees', seated.length ? null : [await notLoaded('committees') ? 'Who sits on each committee is published, and is not on this site yet. ' : 'We found no list of who sits on a committee. ', link(govHref('transparency'), 'See what the public record holds'), '.']),
    h('div', { class: 'two' }, seated.sort().map(body => box(h('b', null, body), h('ul', { class: 'list tight' }, list(body)))))] };
}
/** The word in the address of the Topics page that puts committees in the place of topics. */
export const BY_COMMITTEE = 'committees';
/** Each committee as a card the Topics page can list bills under, with the chambers in the place of subjects. */
export async function committeeCards(): Promise<{ cards: TopicCard[]; none: TopicCard; chambers: { id: string; name: string }[] }> {
  const main = Object.entries(await get<Committees>('v3-committees')).filter(([, c]) => !c[2]), chamberId = (body: string): string => BY_COMMITTEE + '-' + body;
  const card = (id: string, question: string, in_: string[]): TopicCard => ({ id, question, end_a: '', end_b: '', subject_ids: in_, parent_id: null, bills: {}, contested: {} });
  const none = card('no-committee', 'No committee found by us', []);
  return { cards: [...main.map(([id, c]) => card(id, c[1] + ' ' + c[0], [chamberId(c[1])])), none], none, chambers: [...new Set(main.map(([, c]) => c[1]))].sort().map(b => ({ id: chamberId(b), name: b })) };
}
export async function committeeView(id: CommitteeId): Promise<View> {
  const [coms, g] = await Promise.all([get<Committees>('v3-committees'), get<GiftsDTO>('v3-gifts')]), c = coms[id];
  if (!c) throw new Error('no committee ' + id);
  const [name, body, parent, ids, before] = c, members = ids.map(i => db.member.get(i)).filter((m): m is Member => !!m).sort((a, b) => a.party.localeCompare(b.party) || a.name.localeCompare(b.name)), on = new Set(ids);
  const more = new Map(g.more.map(d => [d[0], d])), known = new Map(db.funders.map(f => [f[0], f[1]])), nameOf = (i: FunderId): string => known.get(i) || more.get(i)?.[1] || i;
  const all = givenTo({ ...g.gifts, ...Object.fromEntries(g.more.map(d => [d[0], d[3]])) }, g.members, on), small = g.small.gifts.filter(([i]) => on.has(g.members[i])).reduce((a, [, x]) => a + x, 0), total = all.reduce((a, d) => a + d.total, small);
  const kinds = [...all.reduce((m, d) => m.set(g.industry[d.id] || '', (m.get(g.industry[d.id] || '') || 0) + d.total), new Map<string, Dollars>())].filter(([k]) => k).sort((a, b) => b[1] - a[1]).slice(0, 12);
  const subs = Object.entries(coms).filter(([, x]) => x[2] === id && x[3].length), row = (what: Kid, x: Dollars, max: Dollars, note: Kid): HTMLElement => h('li', null, h('span', { class: 'line' }, what, h('span', { class: 'mono' }, usd(x))), bar(x, max), h('small', null, note));
  const earlier = db.meta.sessions.filter(([s]) => before[s]);
  return { title: body + ' ' + name, body: [head(name, [body + (parent ? ' subcommittee of ' : ' committee'), parent ? link(committeeHref(parent), coms[parent][0]) : null, '. ', plural(members.length, 'member') + ' now.'], ['Committees', govHref('committees')], [name]),
    box(h('b', null, 'Who sits on it now'), h('div', { class: 'faces' }, members.map(m => face(m))), h('p', { class: 'sub' }, ['D', 'R', 'I'].map(p => [p, members.filter(m => m.party === p).length] as const).filter(([, n]) => n).map(([p, n]) => plural(n, ({ D: 'Democrat', R: 'Republican', I: 'Independent' } as Record<string, string>)[p])).join(', ') + '. Which of them is the chair is not in the files we read.'),
      subs.length ? h('p', null, 'Subcommittees: ', subs.map(([i, x], n) => [n ? ', ' : '', link(committeeHref(i), x[0])])) : null,
      earlier.length ? h('details', null, h('summary', null, 'Who sat on it in earlier sessions'), h('ul', { class: 'plain' }, earlier.map(([s, when]) => h('li', null, h('b', null, when + ' '), before[s].map(i => db.member.get(i)).filter((m): m is Member => !!m).map((m, n) => [n ? ', ' : '', link(memberHref(m), title(m))]))))) : null),
    parent ? null : (sent => sent.length ? box([h('b', null, 'Bills sent here first ', h('span', { class: 'count' }, num(sent.length))), link(govHref('issues/' + BY_COMMITTEE), 'All committees\' bills')], h('ul', { class: 'list' }, fold(sent.map(b => billRow(b)), 10, 'bills'))) : null)(db.bills.filter(b => b[11] === id)),
    box(h('b', null, 'Who gave to its members'), h('p', { class: 'sub' }, usd(total) + ' to the campaigns of the members who sit on it now, ' + moneyDates() + '. Much of it was given before they joined. A member on several committees is counted on each, so do not add committees together. A gift is not evidence of a favour.'),
      h('ol', { class: 'list tight' }, fold(all.slice(0, 100).map(d => row(link(funderHref(d.id), nameOf(d.id)), d.total, all[0].total, facts('to ' + d.to + ' of ' + members.length + ' members', g.industry[d.id] && g.industries[g.industry[d.id]]))), 15, 'donors')),
      all.length > 100 ? h('p', { class: 'sub' }, 'The 100 largest of ' + num(all.length) + ' named donors.') : null),
    kinds.length ? box(h('b', null, 'By industry'), h('p', { class: 'sub' }, 'Labelled donors only: ' + share(kinds.reduce((a, [, x]) => a + x, 0), total) + ' of the money.'), h('ol', { class: 'list tight' }, kinds.map(([k, x]) => row(g.industries[k], x, kinds[0][1], share(x, total) + ' of the money')))) : null,
    sourceMoney(), h('p', { class: 'source' }, 'Seats: the committee lists of the Legislative Information System.')] };
}

// ---- ballot questions ----
type Side = 'yes' | 'no' | '';
interface BallotCommitteeDTO { name: string; questions: string[]; local: string; side: Side; basis: string; source: Url; quote: string; raised: Dollars; donors: [FunderId, string, Dollars][]; small: Dollars; years: [string, string] }
interface QuestionDTO { id: string; date: string; title: string; question_text: string; explanation: string; what_yes_does: string; what_no_does: string; result: string; resolution_numbers: string; text_source: Url; result_source: Url; note: string; /** Only on a local question. */ place?: string; topics: [topic: string, end: string, centrality: string, reason: string][]; yes: number | null; no: number | null; committees: string[] }
interface BallotDTO { questions: QuestionDTO[]; /** The local questions we found campaign groups for. */ local: QuestionDTO[]; committees: Record<string, BallotCommitteeDTO> }
const ballotHref = (id: string): string => govHref('ballot/' + encodeURIComponent(id));
const SIDES: [Side, string][] = [['yes', 'For a yes vote'], ['no', 'For a no vote'], ['', 'Side not settled']];
const raisedFor = (d: BallotDTO, q: QuestionDTO, side: Side): Dollars => q.committees.map(c => d.committees[c]).filter(c => c.side === side).reduce((a, c) => a + c.raised, 0);
/** Yes against no as two bars. Neither side has a party's colour. */
const versus = (rows: [string, number, string][]): HTMLElement => h('ul', { class: 'versus' }, rows.map(([what, x, text], i) => h('li', null, h('span', { class: 'line' }, h('b', null, what), h('span', { class: 'mono' }, text)), bar(x, Math.max(...rows.map(r => r[1])), i ? 'v1' : 'v0'))));
const votesOf = (q: QuestionDTO): Kid => q.yes == null || q.no == null ? h('p', { class: 'sub' }, 'Votes not found by us.') : versus([['Yes', q.yes, num(q.yes) + ' (' + pct(q.yes / (q.yes + q.no)) + ')'], ['No', q.no, num(q.no) + ' (' + pct(q.no / (q.yes + q.no)) + ')']]);
function ballotCommittee(c: BallotCommitteeDTO, here = ''): HTMLElement {
  const others = c.questions.filter(q => q !== here).length;
  return h('li', null, h('span', { class: 'line' }, h('b', null, c.name), h('span', { class: 'mono' }, usd(c.raised))), c.local ? h('small', null, facts(!here && c.questions.length ? c.questions.map((q, i) => [i ? ', ' : '', link(ballotHref(q), i ? 'and another' : cap(c.local))]) : cap(c.local), c.side ? 'for a ' + c.side + ' vote' : 'side not settled', c.years[0] === c.years[1] ? c.years[0] : c.years.join(' to '))) : null,
    here && others ? h('p', { class: 'sub' }, 'Also worked on ' + plural(others, 'other question') + ' of the same ballot. Its money is not split between them.') : null,
    c.donors.length ? h('details', null, h('summary', null, plural(c.donors.length, 'named donor')), h('ol', { class: 'plain' }, fold(c.donors.map(([id, name, x]) => h('li', { class: 'line' }, link(funderHref(id), name), h('span', { class: 'mono' }, usd(x)))), 12, 'donors')), c.small ? h('p', { class: 'sub' }, 'And ' + usd(c.small) + ' in smaller gifts from people.') : null) : h('p', { class: 'sub' }, c.raised ? 'Only smaller gifts from people.' : 'No gift found in its filings.'),
    h('small', null, 'Its side: ', out(c.source, 'source'), c.quote ? ' “' + c.quote.slice(0, 220) + (c.quote.length > 220 ? '…' : '') + '”' : '', ' (' + c.basis + ')'));
}
const sourceBallot = (): HTMLElement => h('p', { class: 'source' }, 'Money: what each campaign group (a "referendum committee" in state filings) reported receiving. Which side a group is on comes from its own state registration, its site or the news: two AI raters looked each one up, and no person has checked them yet. One group can pay another, so a side\'s total can count a dollar twice.');
/** The questions put to voters that are about a topic, latest first. None when this government has no ballot file. */
export type Asked = { q: QuestionDTO; end: string; reason: string };
export const asked = (): Promise<Map<string, Asked[]>> => get<BallotDTO>('v3-ballot').then(d => d.questions.reduce((m, q) => { for (const [t, end, , reason] of q.topics) m.set(t, [...(m.get(t) || []), { q, end, reason }]); return m; }, new Map<string, Asked[]>())).catch(() => new Map<string, Asked[]>());
/** A ballot question in a topic's list of bills: it stands above them, because the voters decided it themselves. */
export const askedRow = ({ q, end, reason }: Asked): HTMLElement => h('li', { class: 'asked' },
  h('p', null, label('Decided by voters', undefined, 'voters'), ' ', label(end === 'mixed' ? 'A and B' : 'Yes is toward ' + end, undefined, 'e' + end), ' ', link(ballotHref(q.id), h('b', null, q.title)), ' ', reason),
  h('small', null, facts(day(q.date, true), cap(q.result) + (q.yes && q.no ? ', ' + pct(q.yes / (q.yes + q.no)) + ' yes' : ''))));
/** Every campaign group on a local question. Those since 2023 lead to their question; we hold no question from before. */
function localMoney(d: BallotDTO): View {
  const local = Object.values(d.committees).filter(c => c.local).sort((a, b) => b.raised - a.raised), heading = 'Money on local ballot questions';
  if (!local.length) return { title: heading, body: [head(heading, ['We hold no campaign group on a local question. ', link(govHref('transparency'), 'See what the public record holds'), '.'], ['Issues', govHref('issues')], [heading])] };
  return { title: heading, body: [head(heading, null, ['Issues', govHref('issues')], [heading]), box([h('b', null, 'Campaign groups ', h('span', { class: 'count' }, local.length))], h('ul', { class: 'list' }, fold(local.map(c => ballotCommittee(c)), 10, 'groups'))), sourceBallot()] };
}
/** The question a resolution put to the voters, if we have it: 'HJ1 2025' is how the question's file names one. */
export const putToVoters = (key: string): Promise<QuestionDTO | undefined> => get<BallotDTO>('v3-ballot').then(d => d.questions.find(q => { const b = db.bill.get(key); return !!b && q.resolution_numbers.split(';').some(r => { const [n, year] = r.trim().split(' '); return key.replace(/^\d{4}-/, '') === n && b[10].startsWith(year); }); })).catch(() => undefined);
export async function ballotView(id: string): Promise<View> {
  const d = await get<BallotDTO>('v3-ballot');
  if (id === 'local') return localMoney(d);
  const q = [...d.questions, ...d.local].find(x => x.id === id);
  if (!q) throw new Error('no question ' + id);
  const paid = q.committees.length > 0;
  return { title: q.title, body: [head(q.title, [q.place ? q.place + ', ' : '', day(q.date, true) + '. ', h('b', null, cap(q.result)), '. ', q.note ? linked(q.note) : null], ['Issues', govHref('issues')], [q.title]),
    q.topics.length ? h('p', { class: 'labels' }, 'Issue: ', q.topics.map(([t]) => db.topic.get(t)).filter(t => !!t).map(t => label(t!.question, topicHref(t!.id)))) : null,
    h('div', { class: 'two' }, box(h('b', null, 'The vote'), votesOf(q), q.result_source ? h('p', { class: 'source' }, out(q.result_source, 'Results')) : null),
      box(h('b', null, 'The money'), paid ? versus([['Raised for yes', raisedFor(d, q, 'yes'), usd(raisedFor(d, q, 'yes'))], ['Raised for no', raisedFor(d, q, 'no'), usd(raisedFor(d, q, 'no'))]]) : h('p', { class: 'sub' }, 'No campaign group on this question found by us.'))),
    box(h('b', null, 'What it asked'), h('blockquote', null, q.question_text || 'Text not found by us.'), q.explanation ? h('p', null, q.explanation) : null, !q.what_yes_does ? null : h('div', { class: 'ends' }, h('div', { class: 'box' }, label('Yes'), h('p', null, q.what_yes_does)), h('div', { class: 'box' }, label('No'), h('p', null, q.what_no_does))),
      q.resolution_numbers ? h('p', { class: 'sub' }, 'Proposed by ' + db.meta.names.legislature + ' in ', q.resolution_numbers.split(';').map((r, i) => [i ? ', ' : '', resolution(r.trim())]), '.') : null, q.text_source ? h('p', { class: 'source' }, out(q.text_source, 'Text')) : null),
    SIDES.map(([side, what]) => { const cs = q.committees.map(c => d.committees[c]).filter(c => c.side === side); return cs.length ? box([h('b', null, what), h('span', { class: 'mono' }, usd(cs.reduce((a, c) => a + c.raised, 0)))], h('ul', { class: 'list' }, cs.map(c => ballotCommittee(c, q.id)))) : null; }), paid ? sourceBallot() : null] };
}
/** A note with its addresses made into links. */
const linked = (note: string): Kid => note.split(/\((https?:[^)]+)\)/).map((x, i) => i % 2 ? out(x, 'source') : x);
/** 'HJ1 2025' as a link to that resolution's page, when we hold it. */
function resolution(text: string): Kid {
  const [n, year] = text.split(' '), key = [year + '-' + n, n].find(k => db.bill.get(k)?.[10].startsWith(year));
  return key ? link(billHref(key), text) : text;
}

// ---- in the search box ----
export type Hit = { href: string; kind: string; text: string; sub?: string };
/** Every committee with members now, and every ballot question. */
export async function searchable(): Promise<Hit[]> {
  const [coms, d] = await Promise.all([get<Committees>('v3-committees'), get<BallotDTO>('v3-ballot')]);
  return [...[...d.questions, ...d.local].map((q): Hit => ({ href: ballotHref(q.id), kind: 'Ballot question', text: q.title, sub: (q.place ? q.place + ', ' : '') + day(q.date, true) })),
    ...Object.entries(coms).filter(([, c]) => !c[2] && c[3].length).map(([id, c]): Hit => ({ href: committeeHref(id), kind: 'Committee', text: c[1] + ' ' + c[0] }))];
}

// ---- the budget ----
type RequestDTO = [session: string, bill: string, item: string, number: string, title: string, text: string, firstYear: string, first: Dollars | null, second: Dollars | null, url: Url];
export const budgetOf = (id: MemberId): Promise<RequestDTO[]> => entry<RequestDTO[]>('v3/budget', id).catch(() => []);
const signed = (x: Dollars): string => (x < 0 ? '−' : '') + usd(Math.abs(x));
export function budgetTab(rows: RequestDTO[], m: Member): Kid {
  if (!rows.length) return h('p', { class: 'blank' }, 'No request found by us. They may not have asked for a change as chief patron.');
  const years = [...new Set(rows.map(r => r[0]))], list = h('div', { class: 'box flush' });
  const show = (y: string): void => { const mine = rows.filter(r => r[0] === y);
    list.replaceChildren(...flat([h('header', null, seg('Year', years.map((x): [string, string] => [x, x]), y, show), h('small', null, plural(mine.length, 'request'))),
      h('ul', { class: 'list' }, fold(mine.map(([, bill, item, , name, text, first, a, b, url]) => h('li', null, h('span', { class: 'line' }, h('b', null, name), a == null && b == null ? h('small', null, 'Wording only, no amount') : h('span', { class: 'byyear' }, ([[first, a], [String(Number(first) + 1), b]] as [string, Dollars | null][]).filter(([, x]) => x != null).map(([y, x]) => h('span', null, h('small', null, 'Fiscal year ' + y), h('span', { class: 'mono' }, signed(x!)))))),
        h('p', null, text), h('small', null, facts(billNameOf(bill) + (item && item !== '0' ? ', item ' + item : ''), out(url, 'See the request'))))), 20, 'requests'))])); };
  show(years[0]);
  return [h('p', { class: 'sub' }, 'Changes to the state budget that ' + m.name + ' asked for. We cannot tell which ones were approved, because the budget site does not say. An amount with a minus sign is a cut.'), list,
    h('p', { class: 'source' }, 'From the member requests on the ', out(db.meta.names.budget!.url, db.meta.names.budget!.name), '. Requests made during floor debate, and those a member only joined, are not here.')];
}
const billNameOf = (b: string): string => b.replace(/^([A-Z]+)/, '$1 ');

// ---- what a donor's politicians did, topic by topic ----
export async function donorTopics(ids: MemberId[]): Promise<Kid> {
  const rows = byTopic(await get<TopicVotesDTO>('v3-topic-votes'), new Set(ids)).flatMap(r => { const t = db.topic.get(r.topic); return t ? [{ r, t }] : []; });
  if (!rows.length) return h('p', { class: 'blank' }, 'It gave to fewer than three members with a counted vote on the same issue.');
  return [h('p', { class: 'sub' }, 'How the ' + plural(ids.length, 'member') + ' it gave to voted on each issue, beside every member. Each vote counts the same, however much was given. The dot is the members it gave to; the ring is everyone. The widest gaps come first. A gap is a match, not a cause: most of it follows from which party the money went to.'),
    h('div', { class: 'box' }, h('ul', { class: 'leanings' }, fold(rows.map(({ r, t }) => { const v = r.a / (r.a + r.b), all = r.allA / (r.allA + r.allB); return h('li', null, h('span', { class: 'line' }, link(topicHref(t.id), h('b', null, t.question)), h('span', { class: 'mono' }, plural(r.a + r.b, 'vote'))),
      h('small', null, pct(Math.max(v, 1 - v)) + ' of their votes, and ' + pct(v >= 0.5 ? all : 1 - all) + ' of everyone\'s, moved toward: ' + (v >= 0.5 ? t.end_a : t.end_b)), track(pct(v) + ' toward ' + t.end_a + ', everyone ' + pct(all), [['ring', all], ['at', v]], { id: t.id, name: t.question, side_1: t.end_a, side_2: t.end_b })); }), 12, 'issues'))), sourceVotes(), sourceTopics()];
}

// ---- a statewide office's own acts ----
export interface OfficeActsDTO { orders?: [number: string, kind: string, date: string, title: string, url: Url][]; clemency?: [year: string, kind: string, count: number, url: Url][]; opinions?: [number: string, date: string, by: string, subject: string, url: Url][]; cases?: [name: string, document: string, url: Url][] }
export const actsOf = (id: string): Promise<OfficeActsDTO> => get<Record<string, OfficeActsDTO>>('v3-acts').then(x => x[id] || {}).catch(() => ({}));
const when = (d: string): string => d.length === 10 ? day(d, true) : d.length === 7 ? new Date(d + '-15T12:00:00').toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : d || 'date not given';
type Tab = [id: string, text: string, count: number, show: () => Kid];
export function officeTabs(x: OfficeActsDTO): Tab[] {
  const list = (rows: HTMLElement[], noun: string, note: string): Kid => [h('p', { class: 'sub' }, note), h('div', { class: 'box flush' }, h('ul', { class: 'list' }, fold(rows, 25, noun)))];
  const years = [...new Set((x.clemency || []).map(c => c[0]))].sort().reverse(), cases = [...(x.cases || []).reduce((m, [name, doc, url]) => m.set(name, [...(m.get(name) || []), [doc, url]]), new Map<string, [string, Url][]>())];
  const tabs: Tab[] = [
    ['orders', 'Orders', x.orders?.length || 0, () => list(x.orders!.map(([n, kind, date, name, url]) => h('li', null, h('span', { class: 'line' }, out(url, name), h('small', null, when(date))), h('small', null, cap(kind) + ' ' + n))), 'orders', 'Executive orders and directives. An order directs the state\'s agencies; it does not need a vote.')],
    ['clemency', 'Clemency', years.length, () => [h('p', { class: 'sub' }, 'How many people received each kind of clemency, from the yearly report to ' + db.meta.names.legislature + '. We do not list their names.'), years.map(y => box(h('b', null, y), h('ul', { class: 'plain' }, x.clemency!.filter(c => c[0] === y).map(([, kind, n, url]) => h('li', { class: 'line' }, out(url, cap(kind)), h('span', { class: 'mono' }, num(n)))))))]],
    ['opinions', 'Opinions', x.opinions?.length || 0, () => list(x.opinions!.map(([n, date, by, subject, url]) => h('li', null, h('span', { class: 'line' }, out(url, 'Opinion ' + n), h('small', null, when(date))), h('p', null, subject), by ? h('small', null, 'Asked by ' + by) : null)), 'opinions', 'Official opinions, which say what the office thinks the law means. The summary is the office\'s own.')],
    ['cases', 'Cases', cases.length, () => list(cases.map(([name, docs]) => h('li', null, h('b', null, name), h('small', null, docs.map(([doc, url], i) => [i ? ', ' : '', out(url, doc)])))), 'cases', 'Consumer protection cases on the office\'s own list. The list has no dates, so some were brought by earlier Attorneys General, and other cases are not on it.')]];
  return tabs.filter(t => t[2] > 0);
}
