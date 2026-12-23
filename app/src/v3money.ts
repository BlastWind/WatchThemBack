// The money web: donors as bubbles on one side, every politician on the other. No lines: pointing at a donor puts the politicians in the order of
// what it gave them and makes the bubbles it paid glow; pointing at a politician makes the bubbles that gave to them glow. A kind of donor opens into its donors.
// A bubble is sized by its own payments, one step only: never by a donor's dollars traced through a committee. Where bubbles and faces go: v3flow.ts.
import type * as MotionLib from 'motion';
import { h, flat, fold, likeness, photoCredit, db, get, entry, news, newsList, usd, usdK, pct, num, plural, cap, visit, missedNote, moneyDates, share, shares, bar, face, mark, title, partyChip, partyWord, kindsBar, fundedBy, familyLine, track, link, out, evidence, seg, tabs, funderHref,
  govHref, memberHref, politicianHref, moneyHref, sourceVotes, safeUrl, day, related, type Claim, type Dir, type Evidence, type FunderPage, type Kid, type Member, type View } from './v3lib.js';
import { donorTopics } from './v3more.js';
import { network, nameBox, kindOf, sourcePayments, type NodePage, type Row as PaidRow } from './v3net.js';
import { missedWin, partyOf, politiciansOf, type SeatDTO } from './v3people.js';
import { resolveNodes, siblings, type Dollars, type GraphEdge, type GraphNode, type Net, type NodeId } from './v3graph.js';
import { cutWords, prefs } from './v3settings.js';
import { addUp, byName, fitCell, nest, type Circle, type Key, type MemberId } from './v3flow.js';

type IndustryId = string;
interface GiftsDTO { members: MemberId[]; gifts: Record<NodeId, [member: number, amount: Dollars][]>; industries?: Record<IndustryId, string>; industry?: Record<NodeId, IndustryId>;
  statewide?: StatewideDTO[]; gave?: Record<NodeId, [statewide: number, amount: Dollars][]>; extra?: [NodeId, string, string][];
  more?: [NodeId, string, string, [number, Dollars][], [number, Dollars][]][]; small?: { people: number; under: Dollars; gifts: [number, Dollars][]; gave: [number, Dollars][] } }
type Run = [office: string, cycle: string, result: string, votes: number | null, source: string];
type StatewideDTO = [id: string, name: string, party: string, raised: Dollars, runs: Run[], acts: Record<string, number>];
/** Where a face stands: with those who hold the office, with members who left, or with those who ran and lost, since our results begin. */
type Place = 'Statewide' | 'House' | 'Senate' | 'Left' | 'Lost';
const inOffice = (p: Place): boolean => p !== 'Left' && p !== 'Lost';
/** A politician known by their elections, not by votes here: elected statewide or someone who lost or was elected after this session. */
interface Statewide { id: string; name: string; party: string; body: 'Statewide'; place: Place; raised: Dollars; runs: Run[]; acts: Record<string, number> }
/** Whoever has a face on the wall. */
type Person = Member | Statewide;
type Donor = [id: NodeId, name: string, kind: string];
/** What a click opens. */
type Entity = { tag: 'member'; m: Member } | { tag: 'statewide'; p: Statewide } | { tag: 'name'; id: NodeId; name: string } | { tag: 'industry'; id: IndustryId; name: string };
const INDUSTRY = 'industry-';

// ---- the donors by industry ----
const OTHER: Record<string, [IndustryId, string]> = { individual: ['people', 'People'], 'political committee': ['committees', 'Political committees'] };
const NONE: [IndustryId, string] = ['none', 'Unlabelled'];
const industryOf = (g: GiftsDTO, f: Donor): [IndustryId, string] => { const id = g.industry?.[f[0]]; return id && g.industries?.[id] ? [id, g.industries[id]] : OTHER[f[2]] || NONE; };
const statewide = ([id, name, party, raised, runs, acts]: StatewideDTO, place: Place): Statewide => ({ id, name, party: /^[DR]$/.test(partyOf(party)) ? partyOf(party) : 'I', body: 'Statewide', place, raised, runs, acts });
const statewideOf = (g: GiftsDTO): Statewide[] => (g.statewide || []).filter(([, , , , runs]) => runs.some(x => x[2] === 'won')).map(p => statewide(p, 'Statewide'));
/** Everyone with a face, once: a member who was elected statewide is shown by that office. */
const everyone = (wide: Statewide[]): Person[] => [...wide, ...db.site.members.filter(m => !wide.some(p => p.id === m.id))];
const giftsOf = (g: GiftsDTO, wide: Statewide[], f: Donor): [Person, Dollars][] => [
  ...(g.gifts[f[0]] || []).flatMap(([i, x]): [Person, Dollars][] => { const m = wide.find(p => p.id === g.members[i]) || db.member.get(g.members[i]); return m ? [[m, x]] : []; }), ...(g.gave?.[f[0]] || []).flatMap(([i, x]): [Person, Dollars][] => { const p = wide.find(w => w.id === g.statewide![i][0]); return p ? [[p, x]] : []; })];
/** Every donor in one shape: those among somebody's 25 largest, who have a file, and the rest (`more`). `small`: people who are only a total. */
const loadGifts = async (): Promise<GiftsDTO> => {
  const g = await get<GiftsDTO>('v3-gifts'), more = g.more || [];
  return { ...g, gifts: { ...g.gifts, ...Object.fromEntries(more.map(d => [d[0], d[3]])) }, gave: { ...g.gave, ...Object.fromEntries(more.map(d => [d[0], d[4]])) }, extra: [...(g.extra || []), ...more.map((d): Donor => [d[0], d[1], d[2]])] };
};
const SMALL = 'small', PEOPLE: IndustryId = 'people';
type Paid = [groups: Dollars, campaigns: Dollars, ballot: Dollars, received: Dollars | null];
type Pairs = [number, Dollars][];
/** build/build_v3.py, flows(): what this page needs beyond v3-gifts. */
interface FlowsDTO { years?: string[]; ran: [...StatewideDTO, Exclude<Place, 'Statewide'>][]; donors: [NodeId, string, string, Pairs, Pairs, Pairs][]; ran_to: Record<NodeId, Pairs>; flow: Record<NodeId, Paid>; within: Record<IndustryId, Dollars>; owner: Record<NodeId, NodeId>;
  small: Record<IndustryId, [donors: number, gifts: Pairs, gave: Pairs, ran: Pairs, flow: Paid]>; industry: Record<NodeId, IndustryId>; industries: Record<IndustryId, string> }
/** v3-year-<year>.json: what the same donors gave in one year. `edges`: dollars for each edge of the graph, in its order. */
interface YearDTO { people: MemberId[]; raised: Dollars[]; to: Record<NodeId, Pairs>; flow: Record<NodeId, Paid>; small: Record<IndustryId, [donors: number, to: Pairs, flow: Paid]>; within: Record<IndustryId, Dollars>; edges: Dollars[] }
/** The committees whose gifts an older merge still counts under a funder's id (data/money/join_names/METHOD.md). */
type Counted = Record<NodeId, { id: NodeId; name: string }[]>;
// ---- names and faces ----
const RAN: Record<string, string> = { won: 'elected', 'election not held yet': 'running for', 'not on a ballot found by us': 'filed to run for', 'result not found by us': 'filed to run for', 'took office': 'elected' };
/** 'Elected Governor, 2025': the latest race that was held, a win first. */
const ranFor = (p: Statewide): string => { const [office, cycle, result] = p.runs[0]; return cap(RAN[result] || 'ran for') + ' ' + office + ', ' + cycle.slice(0, 4); };
const entityFor = (p: Person): Entity => p.body === 'Statewide' ? { tag: 'statewide', p } : { tag: 'member', m: p };
const idOf = (e: Entity): string => e.tag === 'member' ? e.m.id : e.tag === 'statewide' ? e.p.id : e.tag === 'industry' ? INDUSTRY + e.id : e.id;
const portrait = (p: Person): HTMLElement => p.body === 'Statewide' && db.member.has(p.id) ? face(db.member.get(p.id)!, { link: false }) : p.body === 'Statewide' ? h('span', { class: 'face p' + p.party, role: 'img', 'aria-label': p.name }, likeness(p)) : face(p, { link: false });
const pageOf = (id: NodeId): Promise<NodePage | null> => entry<NodePage>('network/node', id).catch(() => null);
// ---- the profile beside the picture ----
type Listed = { id: NodeId; name: string; total: Dollars; person?: Person; pay?: PaidRow; /** who paid whom, to open each single payment */ way?: [from: NodeId, to: NodeId] };
const SHOWN = 6, NEXT = 100;
type PaymentDTO = [date: string, amount: Dollars, report: string];
/** Every single payment behind one total, read when it is opened. */
function eachPayment(n: number, [from, to]: [NodeId, NodeId]): HTMLElement {
  const inside = h('div', null);
  const fill = async (): Promise<void> => {
    if (inside.childNodes.length) return;
    inside.append('Loading…');
    const rows = await entry<Record<NodeId, PaymentDTO[]>>('network/pay', from).then(x => x[to] || []).catch((): PaymentDTO[] => []);
    inside.replaceChildren(...flat(rows.length ? h('ol', { class: 'plain' }, fold(rows.map(([date, x, report]) => h('li', { class: 'line' }, out(db.meta.names.money.report + report, day(date, true)), h('span', { class: 'mono' }, usd(x)))), 20, 'payments')) : 'Could not be loaded.'));
  };
  return h('details', { class: 'each', ontoggle: () => { void fill(); } }, h('summary', null, 'Each of the ' + plural(n, 'payment')), inside);
}
/** Names with their dollars, largest first. Some committees have thousands of donors, so rows are made only when asked for. */
function list(heading: string, rows: Listed[], open: (e: Entity) => void): Kid {
  if (!rows.length) return null;
  const row = ({ id, name, total, person: m, pay, way }: Listed): HTMLElement => h('li', null, m ? portrait(m) : mark(name), h('span', { class: 'grow' }, h('span', { class: 'line' }, h('button', { type: 'button', class: 'as-link', onclick: () => open(m ? entityFor(m) : { tag: 'name', id, name }) }, name), h('span', { class: 'mono' }, usd(total))), bar(total, rows[0].total),
    pay ? h('small', null, plural(pay.gifts, 'payment') + ' · ' + (pay.first === pay.last ? day(pay.first, true) : day(pay.first, true) + ' to ' + day(pay.last, true)), safeUrl(pay.report) ? [' · ', out(pay.report, 'A filing', h('span', { class: 'hide' }, ' that reports ' + name))] : null) : null, pay && way && pay.gifts > 1 ? eachPayment(pay.gifts, way) : null));
  const ol = h('ol', { class: 'recips' }, rows.slice(0, SHOWN).map(row)), left = (): number => rows.length - ol.children.length, text = (): string => 'Show ' + (left() > NEXT ? NEXT + ' more of ' : '') + num(left()) + (left() > NEXT ? '' : ' more');
  const more = h('button', { type: 'button', class: 'btn', onclick: () => {
    const added = rows.slice(ol.children.length, ol.children.length + NEXT).map(row);
    ol.append(...added);
    if (left()) more.textContent = text(); else more.remove();
    added[0].querySelector('button')!.focus({ preventScroll: true });
  } }, text());
  return [h('h3', null, heading), ol, left() ? more : null];
}
type PersonOf = (id: NodeId) => Person | undefined;
const nameOf = (p: Person): string => p.body === 'Statewide' ? p.name : title(p);
const SECTIONS: [keyof Omit<Evidence, 'checked_by' | 'date'>, string][] = [['who', 'Who is behind it'], ['stake', 'What it wants from the government'], ['did', 'What it did'],
  ['dispute', 'In dispute'], ['own_case', 'Its own case'], ['other_side', 'The other side']];
const claim = (c: Claim): HTMLElement => h('li', null, c.text, h('small', null, out(c.url, c.outlet || 'Source'), c.date ? ' · ' + c.date : ''));
/** What was researched about a funder, each claim with its source. Null: no evidence file yet; undefined: this one was not researched. */
const evidenceView = (e: Evidence | null | undefined): Kid => e === null ? null : !e ? h('p', { class: 'sub' }, 'Who is behind it and what it wants: not researched by us yet.')
  : [SECTIONS.map(([key, heading]) => [h('h3', null, heading), e[key]?.length ? h('ul', { class: 'claims' }, e[key]!.map(claim)) : h('p', { class: 'sub' }, 'Not found by us.')]),
    h('p', { class: 'source' }, 'Researched with AI help' + (e.date ? ', ' + e.date : '') + '. Checked by: ' + (e.checked_by || 'nobody yet') + '.')];
/** How the members a donor gave to voted, each counted in proportion to the money; shown only with three or more of them. */
function votesOf(to: [Member, Dollars][]): Kid {
  const gaps = to.length < 3 ? [] : db.site.directions.flatMap((d, i): { d: Dir; base: number; v: number }[] => {
    const got = to.flatMap(([m, x]): [number, Dollars][] => { const v = share(m, i); return v == null || x <= 0 ? [] : [[v, x]]; }), all = shares(i, () => true);
    return got.length < 3 || !db.usable[i] ? [] : [{ d, base: all.reduce((a, b) => a + b, 0) / all.length, v: got.reduce((a, [v, x]) => a + v * x, 0) / got.reduce((a, [, x]) => a + x, 0) }];
  }).sort((a, b) => Math.abs(b.v - b.base) - Math.abs(a.v - a.base)).slice(0, 4);
  return gaps.length ? [h('h3', null, 'How the members it funded voted'),
    h('p', { class: 'sub' }, 'The dot is the members it funded, counted by dollar. The ring is all ' + db.site.members.length + ' members. A gap is a match, not a cause: most of it follows from which party the money went to.'),
    h('ul', { class: 'leanings' }, gaps.map(o => h('li', null, h('span', { class: 'line' }, h('b', null, cap(o.v >= 0.5 ? o.d.side_1 : o.d.side_2)), h('span', { class: 'mono' }, pct(Math.max(o.v, 1 - o.v)) + ' · all ' + pct(o.v >= 0.5 ? o.base : 1 - o.base))),
      track('Funded members ' + pct(o.v) + ' toward ' + o.d.side_1 + ', all members ' + pct(o.base), [['ring', o.base], ['at', o.v]], o.d)))), sourceVotes()] : null;
}

const committeesOf = (): Promise<Counted> => get<Counted>('network/funded_by').catch(() => ({}));
async function memberProfile(m: Member, open: (e: Entity) => void): Promise<Kid> {
  const said = (await news())[m.id] || [], run = politiciansOf(await get<SeatDTO[]>('v3-politicians').catch(() => [])).find(p => p.id === m.id || p.member === m.id);
  // Where the votes sit furthest from the average member: the topics that say most about this one.
  const lean = db.site.directions.flatMap((d, i) => { const v = db.usable[i] ? share(m, i) : null, all = shares(i, () => true); return v == null ? [] : [{ d, v, base: all.reduce((a, b) => a + b, 0) / all.length }]; })
    .sort((a, b) => Math.abs(b.v - b.base) - Math.abs(a.v - a.base)).slice(0, 5);
  return [h('header', { class: 'phead' }, face(m, { link: false }), h('div', null, h('h2', null, title(m)), h('p', null, partyChip(m)), photoCredit(m))),
    h('p', { class: 'big mono' }, m.raised == null ? 'No total' : usd(m.raised)), h('p', { class: 'sub' }, m.raised == null ? 'We matched no campaign committee to this member. That is a gap in our matching.' : 'raised ' + moneyDates()), run && !m.left && m.raised != null ? missedNote(missedWin(run, db.site.period.from)) : null,
    h('p', { class: 'acts' }, h('a', { class: 'btn', href: memberHref(m) }, 'Full record')),
    m.kinds && m.raised ? kindsBar(m.kinds, m.raised) : null, list('Largest donors', m.top.map(([id, name, x]) => ({ id, name, total: x })), open),
    lean.length ? [h('h3', null, 'How they vote'), h('p', { class: 'sub' }, 'The topics where they sit furthest from the average member. The dot is this member, the ring is all members.' + (m.compared ? ' They broke with their party on ' + m.breaks + ' of the ' + num(m.compared) + ' final votes where ' + cutWords(prefs.now.cut) + ' of it voted one way.' : '')),
      h('ul', { class: 'leanings' }, lean.map(o => h('li', null, h('b', null, o.d.name), track(m.name + ' ' + pct(o.v) + ' toward ' + o.d.side_1 + ', all members ' + pct(o.base), [['ring', o.base], ['at', o.v]], o.d)))), sourceVotes()] : null,
    h('h3', null, 'In the news'), newsList(said.slice(0, 5), m.name), said.length > 5 ? h('p', null, link(memberHref(m) + '/news', 'All ' + said.length + ' articles')) : null];
}
async function statewideProfile(p: Statewide, net: Net, open: (e: Entity) => void, personOf: PersonOf): Promise<Kid> {
  const nodes = resolveNodes(net, p.id), own = new Set(nodes.map(n => n.id)), pages = (await Promise.all(nodes.map(n => pageOf(n.id)))).filter((d): d is NodePage => !!d), said = (await news())[p.id] || [];
  const side = (rows: PaidRow[]): Listed[] => byName(rows.filter(r => !own.has(r.id))).sort((a, b) => b.total - a.total).map(r => ({ id: r.id, name: r.name, total: r.total, person: personOf(r.id) })).map(r => r.person ? { ...r, name: nameOf(r.person) } : r);
  const words = (s: string): string[] => s.toLowerCase().split(/\s+/), [a, z] = [words(p.name)[0], words(p.name).at(-1)], twin = db.site.members.find(m => m.id !== p.id && words(m.name)[0] === a && words(m.name).at(-1) === z);
  const acts = Object.entries(p.acts).sort((x, y) => y[1] - x[1]);
  return [h('header', { class: 'phead' }, portrait(p), h('div', null, h('h2', null, p.name), h('p', null, h('span', { class: 'pchip p' + p.party }, partyWord(p.party)), ' ' + ranFor(p)), photoCredit(db.member.get(p.id) || p))),
    h('p', { class: 'big mono' }, usd(p.raised)), h('p', { class: 'sub' }, 'raised ' + moneyDates() + ' by their campaigns'),
    h('p', { class: 'acts' }, h('a', { class: 'btn', href: politicianHref(p.id) }, 'Full record')),
    nodes.length ? null : h('p', { class: 'sub' }, 'No payment pair over ' + usd(net.graph.floor - 1) + ', so there is no list of payments here.'),
    twin ? h('p', { class: 'sub' }, 'The wall also shows ', h('button', { type: 'button', class: 'as-link', onclick: () => open({ tag: 'member', m: twin }) }, title(twin)), ', a member of the same name, with the money of the legislative campaign. We have not joined the two records yet.') : null,
    list('Largest donors', side(pages.flatMap(d => d.in.rows)), open), list('Largest payments out', side(pages.flatMap(d => d.out.rows)), open),
    h('h3', null, 'Elections'), h('ul', { class: 'plain' }, p.runs.map(([office, cycle, result, votes, source]) => h('li', null, h('b', null, office + ', ' + cycle.slice(0, 4)), h('br', null), source ? out(source, result + (votes == null ? '' : ', ' + num(votes) + ' votes')) : result))),
    acts.length ? [h('h3', null, 'Acts on bills, ' + db.meta.session), h('ul', { class: 'plain' }, acts.map(([act, n]) => h('li', { class: 'line' }, cap(act), h('span', { class: 'mono' }, plural(n, 'bill'))))), h('p', { class: 'source' }, 'From the bill histories of the Legislative Information System. A bill can be counted under more than one act.')]
      : h('p', { class: 'sub' }, 'No voting record is shown: this page has votes for legislators and bill actions for the governor only.'),
    h('h3', null, 'In the news'), newsList(said.slice(0, 5), p.name)];
}
/** Everything held about one donor, group or committee, for the panel's summary and for its page. */
async function funderFacts(id: NodeId, net: Net) {
  const n: GraphNode | undefined = resolveNodes(net, id)[0], d = await pageOf(n?.id || id), fid = [id, n?.funder_id || ''].find(x => db.site.funders.some(f => f[0] === x)) || '';
  const [f, file, all, counted, kin, tied] = await Promise.all([fid ? entry<FunderPage>('funder', fid).catch(() => null) : null, evidence(), news(), committeesOf(), familyLine(n?.id || id), related(n?.id || id)]);
  const ids = [id, n?.funder_id || '', fid], known = file?.funders?.[ids.find(x => file.funders?.[x]) || '']; // research and news cover donors who have no file of their own too
  return { n, d, fid, f, file, known, kin, counted: counted[fid] || [], others: n ? siblings(net, n).filter(o => !tied(o.id)) : [], said: all[ids.find(x => all[x]) || ''] || all[n?.politician_id || ''] || [] };
}
type Facts = Awaited<ReturnType<typeof funderFacts>>;
const paidRows = (rows: PaidRow[], personOf: PersonOf, from: NodeId): Listed[] => rows.map(r => { const p = personOf(r.id); return { id: r.id, name: p ? nameOf(p) : r.name, total: r.total, person: p, pay: r, way: [from, r.id] }; });
const gotRows = (rows: PaidRow[], to: NodeId): Listed[] => rows.map(r => ({ id: r.id, name: r.name, total: r.total, pay: r, way: [r.id, to] }));
const kindLine = ({ n, f }: Facts): string => (n ? kindOf(n) : cap(f?.kind || 'donor')) + (f?.industry ? ' · ' + f.industry.name : '');
/** What the group is, in one line with its source; never a line about its members' own PAC, or the other way round. */
const aboutLine = ({ d, f }: Facts): Kid => f?.about && (d?.kind === 'committee') === (f.kind === 'political committee') ? h('p', null, f.about.text, ' ', out(f.about.source, 'Source'), h('small', null, 'Written by an AI rater from that page and checked against it by a second one')) : null;
const mixedNote = ({ d, f, counted }: Facts, where: string): Kid => f && d && d.kind !== 'committee' && counted.length ? h('p', { class: 'sub' }, 'The payments listed here are its own. ' + where + ' also counts gifts from ' + counted.map(c => c.name).join(' and ') + ', which we have not separated there yet.') : null;
const alsoAs = ({ others }: Facts, href: (id: NodeId) => string): Kid => others.length ? h('p', { class: 'sub' }, 'The same person or group also appears as ', others.map((o, i) => [i ? ', ' : '', link(href(o.id), o.name)]), '.') : null;

/** The panel: who it is, the totals and the largest payments. Everything else is on its page. */
async function nameProfile(id: NodeId, name: string, net: Net, open: (e: Entity) => void, personOf: PersonOf, gave: Listed[] = []): Promise<Kid> {
  const x = await funderFacts(id, net), { n, d, f, fid } = x;
  return [h('header', { class: 'phead' }, mark(name, id, n?.funder_id, fid), h('div', null, h('h2', null, name), h('p', null, kindLine(x)))),
    d ? h('p', { class: 'inout' }, h('span', null, h('b', { class: 'mono' }, n?.ends && !d.in.total ? 'Donors' : usdK(d.in.total)), n?.ends && !d.in.total ? ' not found by us' : ' in'), h('span', null, h('b', { class: 'mono' }, usdK(d.out.total)), ' out')) : null,
    n?.politician_id || n?.member_id ? h('p', { class: 'acts' }, h('a', { class: 'btn', href: personHref(n.member_id || n.politician_id) }, 'Politician page')) : d || f ? h('p', { class: 'acts' }, h('a', { class: 'btn', href: funderHref(id) }, 'Full record')) : null,
    d ? null : h('p', { class: 'sub' }, 'It has no total over $5,000 with any one name, so its payments are not listed.'),
    mixedNote(x, 'Its bubble'), aboutLine(x), x.kin, alsoAs(x, moneyHref),
    d ? [list('Largest payments in', gotRows(d.in.rows.slice(0, SHOWN), d.id), open), list('Largest payments out', paidRows(d.out.rows.slice(0, SHOWN), personOf, d.id), open)] : null,
    !d && !f ? list('Gave to', gave, open) : null];
}
const personHref = (id: string): string => db.member.has(id) ? govHref('member/' + encodeURIComponent(id)) : politicianHref(id);
/** A donor's, group's or committee's own page: all its payments, what was researched about it, how the members it funded voted, its news. */
export async function funderPage(id: NodeId, tab: string): Promise<View> {
  const [net, g, more] = await Promise.all([network(), loadGifts(), get<FlowsDTO>('v3-flows').catch(() => null)]);
  if (!net) throw new Error('no network');
  const x = await funderFacts(id, net), { n, d, f, fid, file, known, said } = x, name = f?.name || d?.name || n?.name;
  if (!name) throw new Error('no funder with that id');
  const person = new Map(everyone([...statewideOf(g), ...(more?.ran || []).map(([i, who, party, raised, runs, acts, place]) => statewide([i, who, party, raised, runs, acts], place))]).map(p => [p.id, p]));
  const personOf: PersonOf = i => { const node = net.graph.nodes[net.byId.get(i) ?? -1]; return node && (person.get(node.politician_id) || db.member.get(node.member_id)); };
  const open = (e: Entity): void => visit(e.tag === 'name' ? funderHref(e.id) : e.tag === 'industry' ? moneyHref() : personHref(idOf(e)));
  const gaveTo = (f?.gave_to || []).map((r): Listed => { const p = person.get(r.member_id || r.politician_id || ''); return { id: r.politician_id || r.member_id, name: p ? nameOf(p) : r.name, total: r.total, person: p }; }).sort((a, b) => b.total - a.total);
  const claims = known ? SECTIONS.reduce((k, [key]) => k + (known[key]?.length || 0), 0) : 0, votes = f ? votesOf(f.gave_to.flatMap((r): [Member, Dollars][] => { const m = db.member.get(r.member_id); return m ? [[m, r.total]] : []; })) : null;
  const joint = d?.kind !== 'committee' && x.counted.length > 0; // its gifts to politicians are still counted together with its PAC's
  const block = (kid: Kid): Kid => { const kids = flat([kid]); return kids.length ? h('section', { class: 'box fbox' }, kids) : null; };
  const payments = (): Kid => [mixedNote(x, 'The total given to politicians'),
    d ? [block(list('Payments out', paidRows(d.out.rows, personOf, d.id), open)), joint ? block(list('Gifts to politicians, its PAC’s included', gaveTo, open)) : null, block(list('Payments in', gotRows(d.in.rows, d.id), open)),
      d.in.individuals_small > 0 ? h('p', { class: 'sub' }, 'Also ' + usd(d.in.individuals_small) + ' in smaller gifts from people, added together.') : null,
      d.kind === 'committee' && d.funded_by ? block([h('h3', null, 'Funded by'), fundedBy(d.funded_by, d.in.total)]) : null,
      d.reported_out ? h('p', { class: 'sub' }, 'Its own filings say it spent ' + usd(d.reported_out) + ' in all. That includes costs such as advertising and staff, so it is more than the payments out listed here.') : null, sourcePayments(net.graph)]
      : [h('p', { class: 'sub' }, 'It has no total over $5,000 with any one name in the network of payments, so only its gifts to politicians are listed.'), block(list('Gave to', gaveTo, open)), sourcePayments(net.graph)]];
  const funded = (f?.gave_to || []).filter(r => r.total > 0 && db.member.has(r.member_id)).map(r => r.member_id);
  const views: [id: string, text: string, count: number | null, show: () => Kid | Promise<Kid>][] = [['', 'Payments', null, payments], ['about', 'Who they are', claims, () => block(evidenceView(file && known)) || h('p', { class: 'blank' }, 'Not researched by us yet.')],
    ...(votes ? [['votes', 'How those it funded voted', null, () => block(votes)] as [string, string, null, () => Kid]] : []), ...(funded.length >= 3 ? [['topics', 'Topic by topic', null, () => donorTopics(funded)] as [string, string, null, () => Kid | Promise<Kid>]] : []), ['news', 'News', said.length, () => newsList(said, name)]];
  const now = views.find(v => v[0] === tab) || views[0], fact = (what: string, value: string): HTMLElement => h('div', null, h('dt', null, what), h('dd', { class: 'mono' }, value));
  const col = h('aside', { class: 'pcol' }, mark(name, id, n?.funder_id, fid), h('h1', { tabindex: -1 }, name), h('p', { class: 'lede' }, kindLine(x)),
    h('dl', { class: 'facts' }, d ? [fact('Paid out', usd(d.out.total)), fact('Received', n?.ends && !d.in.total ? 'Not found by us' : usd(d.in.total))] : null, f ? [fact(joint ? 'With its PAC, to politicians' : 'Given to politicians', usd(f.gave_to.reduce((a, r) => a + r.total, 0))), fact('Politicians it gave to', num(f.gave_to.length))] : null),
    aboutLine(x), x.kin, alsoAs(x, funderHref), h('p', null, link(moneyHref(id), 'See it in the money web')),
    d && d.spellings.length > 1 ? h('details', { class: 'sub' }, h('summary', null, 'Filed under ' + d.spellings.length + ' spellings'), d.spellings.join(' · ')) : null);
  return { title: name, body: [h('nav', { class: 'crumbs', 'aria-label': 'You are here' }, link(moneyHref(), 'Money web'), h('span', { 'aria-hidden': 'true' }, '/'), h('b', { 'aria-current': 'page' }, name)),
    h('div', { class: 'profile' }, col, h('div', { class: 'main' }, tabs(funderHref(id), now[0], views.map(([to, text, count]) => count == null ? [to, text] : [to, text, count])), await now[3]()))] };
}
const industryProfile = (id: IndustryId, name: string, donors: number, x: Sums, byParty: [string, Dollars][], when: string): Kid => {
  const line = (what: string, amount: Dollars): Kid => amount > 0 ? h('li', { class: 'line' }, what, h('span', { class: 'mono' }, usd(amount))) : null;
  return [h('header', { class: 'phead' }, mark(name), h('div', null, h('h2', null, name), h('p', null, plural(donors, 'donor')))), h('p', { class: 'big mono' }, usd(measured(x, 'all'))), h('p', { class: 'sub' }, 'given ' + when + ', leaving out what these donors paid each other.'),
    h('ul', { class: 'plain' }, line('To politicians shown here', x.politicians), line('To PACs and parties', x.groups), line('To other campaigns', x.campaigns), line('To ballot measures, not in the total', x.ballot), line('Received, where reported to ' + db.meta.names.place, x.received || 0)),
    byParty.length ? h('h3', null, 'To politicians, by party') : null, h('ul', { class: 'recips' }, byParty.map(([p, x]) => h('li', null, h('span', { class: 'grow' }, h('span', { class: 'line' }, partyWord(p) + 's', h('span', { class: 'mono' }, usd(x))), bar(x, byParty[0][1], 'p' + p))))),
    h('p', { class: 'sub' }, id === NONE[0] ? 'We found no page that says what these donors are.' : id in { people: 1, committees: 1 } ? 'Grouped by how the state files them.' : 'Labelled by what each group openly is, not by who funds it. Two AI raters agreed or the site\'s editor decided; most labels have not been checked by a person.')];
};
// ---- the page ----
/** What a bubble paid and got. `politicians`: people with a face here. `groups`: PACs and parties. `campaigns`: other candidates and inaugurations.
 *  `received`: -1 when the group does not report to Virginia, null when the question does not apply. */
interface Sums { politicians: Dollars; groups: Dollars; campaigns: Dollars; ballot: Dollars; received: Dollars | null }
/** What a bubble's size means. Ballot measures never count (the user, 2026-12-22). */
type Measure = 'all' | 'politicians' | 'groups' | 'received';
const measured = (x: Sums, by: Measure): Dollars => by === 'all' ? x.politicians + x.groups + x.campaigns : Math.max(0, x[by] || 0);
const together = (xs: Sums[]): Sums => ({ politicians: sumOf(xs, x => x.politicians), groups: sumOf(xs, x => x.groups), campaigns: sumOf(xs, x => x.campaigns), ballot: sumOf(xs, x => x.ballot), received: xs.some(x => (x.received ?? -1) >= 0) ? sumOf(xs, x => Math.max(0, x.received || 0)) : null });
const sumOf = (xs: Sums[], f: (x: Sums) => Dollars): Dollars => xs.reduce((a, x) => a + f(x), 0);
/** A donor as the page needs it. `to`: what it gave each politician. `paid`: the other donors it paid. */
interface Giver { id: NodeId; name: string; kind: IndustryId; kindName: string; to: Map<MemberId, Dollars>; paid: Map<NodeId, Dollars>; sums: Sums }
/** Donors too small to be named, as one. */
interface Small { donors: number; to: Map<MemberId, Dollars>; sums: Sums }
interface Kind { id: IndustryId; name: string; to: Map<MemberId, Dollars>; sums: Sums; givers: Giver[]; small?: Small }
/** What pointing at something means: money to politicians, and money between it and other bubbles. */
interface Focus { name: string; text: string; faces: Map<MemberId, Dollars> | null; bubbles: Map<Key, Dollars>; word: 'Received' | 'Gave'; entity: Entity | null }
type Order = 'money' | 'name';

const kindKey = (id: IndustryId): Key => 'k:' + id, giverKey = (id: NodeId): Key => 'd:' + id, faceKey = (id: MemberId): Key => 'p:' + id, moreKey = (kind = ''): Key => 'more:' + kind;
const sums = (m: Map<unknown, Dollars>): Dollars => [...m.values()].reduce((a, b) => a + b, 0);
const smallKey = (kind: IndustryId): Key => SMALL + ':' + kind; // donors who are only a total: a bubble with no profile
const FIRST_LOST = 20; // of those who lost, until the reader asks for all
const FIRST_KINDS = 12, FIRST = 12, MORE = 15, HOLD = 220; // HOLD: ms before the page returns to rest once nothing is pointed at

/** The donors by kind, each with whom it paid, over the whole period or in one year. A kind's own totals leave out what its donors paid each other. */
function donorsByKind(g: GiftsDTO, more: FlowsDTO, wide: Statewide[], net: Net, year?: YearDTO): Kind[] {
  const inYear = year && new Map(net.graph.edges.map((e, i) => [e, year.edges[i]])), paidOn = (e: GraphEdge): Dollars => inYear ? inYear.get(e) || 0 : e[2], toIn = (list: Pairs = []): Map<MemberId, Dollars> => new Map(list.map(([i, x]) => [year!.people[i], x]));
  const ran = new Map(wide.map(p => [p.id, p])), place = (list: Pairs = []): [MemberId, Dollars][] => list.map(([i, x]) => [more.ran[i][0], x]);
  const all = new Map<NodeId, Donor>([...db.site.funders.map((f): Donor => [f[0], f[1], f[2]]), ...(g.extra || []), ...more.donors.map((d): Donor => [d[0], d[1], d[2]])].filter(d => more.flow[d[0]]).map(d => [d[0], d]));
  const added = new Map(more.donors.map(d => [d[0], d[5]])), named = { ...g, industries: { ...g.industries, ...more.industries }, industry: { ...g.industry, ...more.industry }, gifts: { ...g.gifts, ...Object.fromEntries(more.donors.map(d => [d[0], d[3]])) }, gave: { ...g.gave, ...Object.fromEntries(more.donors.map(d => [d[0], d[4]])) } };
  const toOf = (gifts: GiftsDTO, d: Donor, lost: Pairs = []): Map<MemberId, Dollars> => addUp([...giftsOf(gifts, wide, d).filter(([, x]) => x > 0).map(([p, x]): [MemberId, Dollars] => [p.id, x]), ...place(lost).filter(([id]) => ran.has(id))]);
  const sumsOf = (to: Map<MemberId, Dollars>, [groups, campaigns, ballot, received]: Paid): Sums => ({ politicians: sums(to), groups, campaigns, ballot, received });
  const owner = net.graph.nodes.map(n => { const id = more.owner[n.id] || n.id; return all.has(id) ? id : ''; }), nodesOf = new Map<NodeId, number[]>();
  owner.forEach((id, i) => { if (id) nodesOf.set(id, [...(nodesOf.get(id) || []), i]); });
  const apart = net.graph.nodes.map(n => n.ctype === 'referendum' || db.member.has(n.member_id) || ran.has(n.politician_id)); // ballot measures are left out; money to a campaign with a face already shows on it
  const givers = [...all.values()].map((d): Giver => {
    const [kind, kindName] = industryOf(named, d), to = year ? toIn(year.to[d[0]]) : toOf(named, d, added.get(d[0]) || more.ran_to[d[0]]), edges = (nodesOf.get(d[0]) || []).flatMap(i => [...net.paid[i].values()]).filter(e => owner[e[1]] && owner[e[1]] !== d[0] && !apart[e[1]] && paidOn(e) > 0);
    return { id: d[0], name: d[1], kind, kindName, to, paid: addUp(edges.map(e => [owner[e[1]], paidOn(e)])), sums: sumsOf(to, year ? year.flow[d[0]] || [0, 0, 0, null] : more.flow[d[0]]) };
  });
  const by = givers.reduce((m, d) => m.set(d.kind, [...(m.get(d.kind) || []), d]), new Map<IndustryId, Giver[]>());
  return [...by].map(([id, ds]): Kind => {
    const rest = more.small[id], then = year?.small[id], to = year ? toIn(then?.[1]) : rest && toOf({ ...g, gifts: { [SMALL]: rest[1] }, gave: { [SMALL]: rest[2] } }, [SMALL, '', ''], rest[3]);
    const small = year ? then && { donors: then[0], to: to!, sums: sumsOf(to!, then[2]) } : rest && { donors: rest[0], to: to!, sums: sumsOf(to!, rest[4]) };
    const one = together([...ds.map(d => d.sums), ...(small ? [small.sums] : [])]), inside = (year || more).within[id] || 0;
    return { id, name: ds[0].kindName, to: addUp([...ds.flatMap(d => [...d.to]), ...(small?.to || [])]), givers: ds, small, sums: { ...one, groups: one.groups - inside, received: one.received == null || id === PEOPLE ? null : Math.max(0, one.received - inside) } };
  });
}
/** What the size switch chose: only what has any of it, largest first. */
const rankBy = (kinds: Kind[], by: Measure): Kind[] => kinds.filter(k => measured(k.sums, by) > 0).map(k => ({ ...k, givers: k.givers.filter(d => measured(d.sums, by) > 0).sort((a, b) => measured(b.sums, by) - measured(a.sums, by)) })).sort((a, b) => measured(b.sums, by) - measured(a.sums, by));
/** Motion (motion.dev), our copy of its one file. Without it everything still moves to its place, at once. */
let motion: Promise<typeof MotionLib | null> | null = null;
const loadMotion = (): Promise<typeof MotionLib | null> => motion ??= new Promise(done => {
  const tag = h('script', { src: '/motion.js' }) as HTMLScriptElement;
  tag.onload = () => done((globalThis as unknown as { Motion?: typeof MotionLib }).Motion || null); tag.onerror = () => { motion = null; done(null); };
  document.head.append(tag);
});
/** Blue the more went to Democrats, red the more went to Republicans, purple for an even split. */
const tint = (toD: Dollars, all: Dollars): string => { const t = all ? 2 * toD / all - 1 : 0; return `color-mix(in oklab, var(${t > 0 ? '--lean-D' : '--lean-R'}) ${(100 * Math.abs(t)).toFixed(0)}%, var(--even))`; };
const surname = (p: Person): string => p.name.replace(/,.*$/, '').split(' ').at(-1)!;

/** Panel sizes the reader dragged, kept until the page is reloaded: the web's share of the width in %, the profile's width in px, a phone's profile height in % of the screen. */
type Edge = 'web' | 'side' | 'sheet';
const EDGES: Record<Edge, { name: string; min: number; max: number; start: number; step: number }> = { web: { name: 'Width of the money web', min: 25, max: 75, start: 50, step: 2 }, side: { name: 'Width of the profile', min: 260, max: 640, start: 340, step: 20 }, sheet: { name: 'Height of the profile', min: 20, max: 85, start: 42, step: 4 } };
const sizes: Record<Edge, number> = { web: EDGES.web.start, side: EDGES.side.start, sheet: EDGES.sheet.start };
/** An edge between panels: drag it, use the arrow keys, or double-click for the starting size. `at` is the size a pointer asks for; `grows` is 1 when moving right or down makes it larger. */
function edge(id: Edge, at: (e: PointerEvent) => number, grows: 1 | -1, show: () => void): HTMLElement {
  const { name, min, max, start, step } = EDGES[id];
  const set = (v: number): void => { sizes[id] = Math.min(max, Math.max(min, v)); el.setAttribute('aria-valuenow', String(Math.round(sizes[id]))); show(); };
  const el = h('div', { class: 'nedge ' + id, role: 'separator', tabindex: 0, title: name + ': drag to change, double-click to reset', 'aria-label': name, 'aria-orientation': id === 'sheet' ? 'horizontal' : 'vertical', 'aria-valuemin': min, 'aria-valuemax': max, 'aria-valuenow': Math.round(sizes[id]),
    onpointerdown: (e: PointerEvent) => { e.preventDefault(); el.setPointerCapture(e.pointerId); }, onpointermove: (e: PointerEvent) => { if (el.hasPointerCapture(e.pointerId)) set(at(e)); }, ondblclick: () => set(start),
    onkeydown: (e: KeyboardEvent) => { const way = ({ ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 } as Record<string, number>)[e.key]; if (way) { e.preventDefault(); set(sizes[id] + way * grows * step); } } });
  return el;
}

export async function money(arg: string): Promise<View> {
  const [net, g, more, counted, lib] = await Promise.all([network(), loadGifts(), get<FlowsDTO>('v3-flows').catch(() => null), committeesOf(), loadMotion()]);
  if (!net || !more) return { title: 'Money web', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Money web'), h('p', { class: 'lede' }, 'The payments between committees have not been built for this government yet, or could not be loaded.')) };
  const wide = [...statewideOf(g), ...more.ran.map(([id, name, party, raised, runs, acts, place]) => statewide([id, name, party, raised, runs, acts], place))], people = everyone(wide), person = new Map(people.map(p => [p.id, p])), byId = (ks: Kind[]): Map<NodeId, Giver> => new Map(ks.flatMap(k => k.givers).map(d => [d.id, d])), always = donorsByKind(g, more, wide, net), ever = byId(always);
  let year = '', kinds = always, givers = ever, raised = new Map(people.map(p => [p.id, p.raised || 0])); // '' is the whole period
  const inYear = (): string => year && ' in ' + year;
  const personOf: PersonOf = id => { const n = net.graph.nodes[net.byId.get(id) ?? -1]; return n && (person.get(n.politician_id) || db.member.get(n.member_id)); };
  const placeOf = (p: Person): Place => p.body === 'Statewide' ? p.place : p.left ? 'Left' : p.body, still = matchMedia('(prefers-reduced-motion: reduce)');
  let order: Order = 'money', by: Measure = 'all', ranked = rankBy(kinds, by), lostToo = true, allLost = false, pin: Key = '', hover: Key = '', shownKinds = FIRST_KINDS, timer = 0, quiet = 0;
  const opened = new Map<IndustryId, number>(); // how many donors each opened kind shows

  // -- what is on the page --
  const kindsShown = (): Kind[] => ranked.length <= shownKinds + 1 ? ranked : ranked.slice(0, shownKinds);
  const giversShown = (k: Kind): Giver[] => { const n = opened.get(k.id) || 0; return k.givers.length <= n + 1 ? k.givers : k.givers.slice(0, n); };
  /** The bubble a donor is seen in now: its own, or the one that holds it. */
  const seenIn = (): ((d: { id: NodeId; kind: IndustryId }) => Key) => {
    const on = new Set(kindsShown().map(k => k.id)), own = new Set(kindsShown().filter(k => opened.has(k.id)).flatMap(k => giversShown(k).map(d => d.id)));
    return d => own.has(d.id) ? giverKey(d.id) : !on.has(d.kind) ? moreKey() : opened.has(d.kind) ? moreKey(d.kind) : kindKey(d.kind);
  };
  interface Bubble { key: Key; name: string; amount: Dollars; sums: Sums; to: Map<MemberId, Dollars>; group: Giver[]; does: 'opens' | 'closes' | 'pins' | 'adds'; small?: Small; inside?: Bubble[] }
  const bubble = (key: Key, name: string, does: Bubble['does'], x: { sums: Sums; to: Map<MemberId, Dollars> }, group: Giver[], rest: Partial<Bubble> = {}): Bubble => ({ key, name, does, amount: measured(x.sums, by), sums: x.sums, to: x.to, group, ...rest });
  const many = (key: Key, name: string, xs: { sums: Sums; to: Map<MemberId, Dollars> }[], group: Giver[]): Bubble => bubble(key, name, 'adds', { sums: together(xs.map(x => x.sums)), to: addUp(xs.flatMap(x => [...x.to])) }, group);
  const bubbles = (): Bubble[] => {
    const shown = kindsShown(), hidden = ranked.slice(shown.length);
    return [...shown.map((k): Bubble => {
      if (!opened.has(k.id)) return bubble(kindKey(k.id), k.name, 'opens', k, k.givers);
      const on = giversShown(k), off = k.givers.slice(on.length), rest = k.small;
      return bubble(kindKey(k.id), k.name, 'closes', k, k.givers, { inside: [...on.map(d => bubble(giverKey(d.id), d.name, 'pins', d, [d])),
        ...(rest && measured(rest.sums, by) > 0 ? [bubble(smallKey(k.id), 'Smaller donors', 'pins', rest, [], { small: rest })] : []), ...(off.length ? [many(moreKey(k.id), num(off.length) + ' more', off, off)] : [])] });
    }), ...(hidden.length ? [many(moreKey(), num(hidden.length) + ' more kinds', hidden, hidden.flatMap(k => k.givers))] : [])];
  };

  // -- the elements --
  const tags = h('div', { class: 'ntags', 'aria-hidden': 'true' }), // over every bubble
     field = h('div', { class: 'nfield' }), donors = h('section', { class: 'ndonors', 'aria-label': 'Donors' }, field);
  const about = h('div', { class: 'nabout', hidden: true }), status = h('p', { class: 'hide', role: 'status' }), panel = h('aside', { class: 'panel', 'aria-label': 'Profile', tabindex: -1, hidden: true });
  const cells = new Map(people.map(p => [p.id, h('button', { type: 'button', class: 'nface p' + p.party, 'data-key': faceKey(p.id), 'aria-pressed': 'false', onclick: () => choose(faceKey(p.id)) }, portrait(p), h('small', null, ''))]));
  const parties = [...new Set(people.map(p => p.party))].sort(), lost = people.filter(p => placeOf(p) === 'Lost'), left = people.filter(p => placeOf(p) === 'Left');
  const groups = [...(['Statewide', 'House', 'Senate'] as const).flatMap(body => parties.map(party => ({ body: body as Place, party, people: people.filter(p => placeOf(p) === body && p.party === party) }))), { body: 'Left' as Place, party: '', people: left }, { body: 'Lost' as Place, party: '', people: lost }].filter(x => x.people.length)
    .map(x => ({ ...x, grid: h('div', { class: 'ngrid' }) }));
  const allOf = h('button', { type: 'button', class: 'as-link', 'aria-expanded': 'false', onclick: () => showLost(!allLost) }, '');
  const sections = groups.map(x => h('section', null, h('h2', null, x.body === 'Lost' ? ['Ran and lost ', h('span', null, 'since ' + db.meta.names.results_from + ' '), lost.length > FIRST_LOST ? allOf : null] : x.body === 'Left' ? ['Left ' + db.meta.names.legislature + ' ', h('span', null, 'since ' + db.meta.names.results_from)] : [x.body + ' ', h('span', null, x.body === 'Statewide' ? '' : partyWord(x.party) + 's')]), x.grid));
  const wall = h('div', { class: 'nwall' }, sections);
  /** A row of choices that shows which one is on. */
  const choice = <T extends string>(name: string, options: [T, string][], now: T, pick: (v: T) => void): { el: HTMLElement; set: (v: T) => void } => {
    const set = (v: T): void => [...el.children].forEach((b, i) => b.setAttribute('aria-pressed', String(options[i][0] === v))), el = seg<T>(name, options, now, v => { set(v); pick(v); });
    return { el, set };
  };
  const sorter = choice<Order>('Sort politicians by', [['money', 'Money'], ['name', 'Name']], order, v => { order = v; size(); paint(); });
  const filter = choice<'all' | 'won'>('Politicians shown', [['all', 'Everyone'], ['won', 'In office']], 'all', v => showWinners(v === 'won'));
  const sizer = choice<Measure>('Size donors by', [['all', 'All giving'], ['politicians', 'To politicians'], ['groups', 'To groups'], ['received', 'Received']], by, v => sizeBy(v));
  const onWall = (x: { body: Place; people: Person[] }): number => inOffice(x.body) ? x.people.length : !lostToo ? 0 : x.body === 'Left' || allLost ? x.people.length : Math.min(FIRST_LOST, x.people.length);
  function showLost(all: boolean): void { allLost = all; allOf.textContent = all ? 'Show fewer' : 'Show all ' + num(lost.length); allOf.setAttribute('aria-expanded', String(all)); paint(); }
  function showWinners(only: boolean): void {
    lostToo = !only; filter.set(only ? 'won' : 'all'); groups.forEach((x, i) => { sections[i].hidden = only && !inOffice(x.body); });
    if (only && [...left, ...lost].some(p => pin === faceKey(p.id))) choose('');
    size(); paint();
  }
  const years = more.years || [], yearPick = choice<string>('Money given in', [['', moneyDates()], ...years.map((y): [string, string] => [y, y === db.site.period.to.slice(0, 4) && !db.site.period.to.endsWith('12-31') ? y + ' so far' : y])], year, v => { void showYear(v); });
  let picked = 0;
  /** Everything on the page for one year, or for the whole period. */
  async function showYear(y: string): Promise<void> {
    const mine = ++picked, only = y ? await get<YearDTO>('v3-year-' + y).catch(() => null) : undefined;
    if (mine !== picked) return; // another was picked while this one loaded
    if (only === null) { yearPick.set(year); status.textContent = y + ' could not be loaded.'; return; }
    year = y; kinds = only ? donorsByKind(g, more!, wide, net!, only) : always; givers = only ? byId(kinds) : ever; ranked = rankBy(kinds, by);
    const at = only && new Map(only.people.map((id, i) => [id, only.raised[i]])); raised = new Map(people.map(p => [p.id, (at ? at.get(p.id) : p.raised) || 0]));
    if (!seenPinned()) { pin = ''; panel.hidden = true; turn++; }
    draw(); refit(); settle();
    if (pin.startsWith('k:') && !panel.hidden) profile(focusOf(pin).entity!); // a kind's profile follows the year; a name's covers the whole period, and says so
    status.textContent = 'Showing money given ' + (y ? 'in ' + y : moneyDates()) + '.';
  }
  function sizeBy(v: Measure): void { by = v; ranked = rankBy(kinds, v); sizer.set(v); if (!seenPinned()) { pin = ''; panel.hidden = true; turn++; } draw(); refit(); settle(); }
  const elements = new Map<Key, HTMLElement>();
  let drawn = new Map<Key, Bubble>(), circles = new Map<Key, Circle>();

  // -- pointing --
  const focusOf = (key: Key): Focus => {
    const id = key.slice(key.indexOf(':') + 1), at = seenIn(), p = key.startsWith('p:') ? person.get(id) : undefined, b = drawn.get(key);
    if (p) {
      const from = [...givers.values()].filter(d => d.to.has(p.id)), seen = (d: Giver): Key => measured(d.sums, by) > 0 ? at(d) : '', gave = addUp([...from.map((d): [Key, Dollars] => [seen(d), d.to.get(p.id)!]), ...ranked.filter(k => k.small?.to.has(p.id)).map((k): [Key, Dollars] => [opened.has(k.id) ? smallKey(k.id) : at({ id: '', kind: k.id }), k.small!.to.get(p.id)!])]);
      gave.delete(''); // donors the size switch leaves out
      const best = from.sort((x, y) => y.to.get(p.id)! - x.to.get(p.id)!)[0];
      return { name: nameOf(p), text: `raised ${usdK(raised.get(p.id) || 0)}${inYear()}. ` + (best ? `Largest donor: ${best.name}, ${usdK(best.to.get(p.id)!)}. The bubbles marked Gave paid them.` : 'None of the named donors gave to them.'), faces: null, bubbles: gave, word: 'Gave', entity: entityFor(p) };
    }
    if (!b) return { name: '', text: '', faces: null, bubbles: new Map(), word: 'Received', entity: null };
    const own = new Set(b.group.map(d => d.id)), paid = addUp(b.group.flatMap(d => [...d.paid]).filter(([to]) => !own.has(to) && measured(givers.get(to)!.sums, by) > 0).map(([to, x]): [Key, Dollars] => [at(givers.get(to)!), x]));
    paid.delete(key);
    const one = b.group.length === 1 && key.startsWith('d:') ? b.group[0] : null;
    return { name: b.name, faces: b.to, bubbles: paid, word: 'Received', entity: one ? { tag: 'name', id: one.id, name: one.name } : key.startsWith('k:') ? { tag: 'industry', id, name: b.name } : null, text: account(b, one ? 'It' : 'They') };
  };
  /** A bubble's money in words: what it gave, to whom, and what it received. */
  function account(b: Bubble, they: string): string {
    const x = b.sums, all = measured(x, 'all'), who = plural([...b.to.keys()].filter(id => lostToo || inOffice(placeOf(person.get(id)!))).length, 'politician') + (lostToo ? '' : ' in office');
    const parts = [x.politicians > 0 ? `${usdK(x.politicians)} to ${lostToo ? who : 'politicians, ' + who + ' among them'}` : '', x.groups > 0 ? `${usdK(x.groups)} to groups` : '', x.campaigns > 0 ? `${usdK(x.campaigns)} to other campaigns` : ''].filter(Boolean);
    const list = parts.length > 1 ? parts.slice(0, -1).join(', ') + ' and ' + parts.at(-1) : parts[0];
    return [all > 0 ? parts.length > 1 ? `gave ${usdK(all)}${inYear()}: ${list}.` : `gave ${list}${inYear()}.` : x.ballot > 0 ? '' : `gave nothing we found${inYear()}.`, x.ballot > 0 ? all > 0 ? `Also ${usdK(x.ballot)} to ballot measures, not in its size.` : `gave ${usdK(x.ballot)}${inYear()}, only to ballot measures, which are not in its size.` : '',
      x.received == null ? '' : x.received === 0 ? 'No money in from others found.' : x.received < 0 ? `What ${they.toLowerCase()} received is not reported to ${db.meta.names.place}.` : `Received ${usdK(x.received)}.`, b.small ? `${they} are ${plural(b.small.donors, 'donor')}, each too small to name.` : ''].filter(Boolean).join(' ');
  }
  const byRank = (amounts: Map<MemberId, Dollars>) => (a: Person, b: Person): number => (order === 'money' ? (amounts.get(b.id) || 0) - (amounts.get(a.id) || 0) || (raised.get(b.id) || 0) - (raised.get(a.id) || 0) : 0) || surname(a).localeCompare(surname(b)) || a.name.localeCompare(b.name);
  /** Everything that depends on what is pointed at: order, amounts and dimming of the faces, the glow, the words. */
  function paint(): void {
    const key = hover || pin, f = focusOf(key), amounts = f.faces || raised, me = key.startsWith('p:') ? key.slice(2) : '';
    wall.classList.toggle('aimed', !!f.faces || !!me); if (!allOf.textContent) allOf.textContent = 'Show all ' + num(lost.length);
    for (const [id, el] of cells) {
      const p = person.get(id)!, x = amounts.get(id) || 0;
      el.classList.toggle('lit', me ? id === me : x > 0); el.classList.toggle('me', id === me); el.setAttribute('aria-pressed', String(pin === faceKey(id)));
      const text = x ? usdK(x) : f.faces || year ? '–' : 'no total';
      el.lastElementChild!.replaceChildren(...flat(order === 'name' ? [h('span', null, surname(p)), text] : text)); el.title = `${nameOf(p)} (${p.party}): ${f.faces ? (x ? usdK(x) + ' from ' + f.name : 'nothing found from ' + f.name) : x ? usdK(x) + ' raised' + inYear() : year ? 'nothing found' + inYear() : 'no total'}`; el.setAttribute('aria-label', el.title);
    }
    const held = new Set(drawn.get(key)?.inside?.map(b => b.key));
    field.classList.toggle('aimed', !!key);
    const strongest = Math.max(0, ...f.bubbles.values());
    for (const [k, el] of elements) {
      const b = drawn.get(k), x = f.bubbles.get(k);
      if (!b) continue; // on its way out
      el.classList.toggle('glow', x != null); el.classList.toggle('gave', x != null && f.word === 'Gave'); if (x != null) el.style.setProperty('--g', (15 + 85 * Math.sqrt(x / strongest)).toFixed(0) + '%'); el.classList.toggle('me', k === key); el.classList.toggle('held', held.has(k)); if (b.does === 'pins') el.setAttribute('aria-pressed', String(k === pin));
      el.querySelector('small')!.textContent = usdK(b.amount);
    }
    const at = circles.get(key); // the words lie over the bubbles, in the half away from the one pointed at
    about.hidden = !f.name; about.classList.toggle('upper', !!at && EDGE + spot.y + at.y * spot.scale > donors.clientHeight / 2);
    about.replaceChildren(h('p', null, h('b', null, f.name), ' ', f.text), h('div', { class: 'acts' }, f.entity && key === pin ? h('button', { type: 'button', class: 'btn primary', onclick: () => profile(f.entity!) }, 'Profile') : null, pin && key === pin ? h('button', { type: 'button', class: 'btn', onclick: () => choose('') }, 'Clear') : null));
    tags.replaceChildren(...[...drawn].flatMap(([k, b]) => {
      const x = f.bubbles.get(k), c = circles.get(k)!;
      return k !== key && x == null ? [] : [h('b', { class: 'ntag' + (k === key || f.word === 'Gave' ? ' out' : ''), style: `left:${Math.min(field.clientWidth - 40, Math.max(40, c.x))}px;top:${c.y - c.r - (b.does === 'closes' ? 14 : 9)}px` }, k === key ? 'Giving' : f.word + ' ' + usdK(x!))];
    }));
    arrange(amounts);
  }
  const spring = { type: 'spring', bounce: 0.12, duration: 0.55 } as const;
  /** Faces in their new order, each sliding from where it is now to its new place. */
  function arrange(amounts: Map<MemberId, Dollars>): void {
    const next = groups.map(x => [...x.people].sort(byRank(amounts)).slice(0, onWall(x)).map(p => cells.get(p.id)!)), same = next.every((els, i) => els.length === groups[i].grid.children.length && els.every((el, j) => groups[i].grid.children[j] === el));
    if (same) return;
    const holds = document.activeElement as HTMLElement | null, moves = !!lib && !still.matches && wall.isConnected, from = moves ? new Map(next.flat().filter(el => el.offsetParent).map(el => [el, el.getBoundingClientRect()])) : null;
    next.forEach((els, i) => groups[i].grid.replaceChildren(...els));
    if (holds && holds !== document.activeElement && wall.contains(holds)) { quiet = performance.now() + 50; holds.focus({ preventScroll: true }); }
    if (!moves) return;
    const o = wall.getBoundingClientRect();
    const steps = [...from!.keys()].map(el => { const a = from!.get(el)!; return { el, dx: a.left - o.left - el.offsetLeft, dy: a.top - o.top - el.offsetTop }; });
    for (const { el, dx, dy } of steps) if (Math.abs(dx) + Math.abs(dy) > 0.5) lib!.animate(el, { x: [dx, 0], y: [dy, 0] }, spring);
  }

  const aim = (key: Key): void => { clearTimeout(timer); if (key === hover) return; timer = window.setTimeout(() => { hover = key; paint(); }, key ? 60 : HOLD); }; // a short wait, so crossing the page does not shuffle it
  /** A click: a donor or politician stays chosen until cleared, a kind opens or closes, "more" adds names. */
  function choose(key: Key): void {
    clearTimeout(timer); hover = '';
    const b = drawn.get(key), kind = key.slice(key.indexOf(':') + 1);
    if (b?.does === 'opens') { opened.set(kind, FIRST); pin = key; }
    else if (b?.does === 'closes') { opened.delete(kind); if (pin === key || !seenPinned()) pin = ''; }
    else if (b?.does === 'adds') { if (kind) opened.set(kind, opened.get(kind)! + MORE); else shownKinds += MORE; }
    else pin = key;
    if (b && b.does !== 'pins') draw();
    refit(); settle();
    const e = b && b.does !== 'pins' ? null : focusOf(pin).entity; // a group or a politician opens its profile at once; a kind opens its bubble
    if (pin && e) profile(e); else if (!b || b.does !== 'adds') { turn++; panel.hidden = true; }
    status.textContent = b?.does === 'adds' ? 'More names shown.' : b?.does === 'opens' ? b.name + ' opened.' : pin ? about.firstElementChild!.textContent! : '';
  }
  const seenPinned = (): boolean => pin.startsWith(SMALL + ':') || pin.startsWith('k:') ? ranked.some(k => k.id === pin.slice(pin.indexOf(':') + 1) && (pin.startsWith('k:') || opened.has(k.id) && !!k.small && measured(k.small.sums, by) > 0)) : !pin.startsWith('d:') || measured(givers.get(pin.slice(2))!.sums, by) > 0 && seenIn()(givers.get(pin.slice(2))!) === pin;
  const settle = (): void => { paint(); history.replaceState(null, '', moneyHref(pin.startsWith('k:') ? INDUSTRY + pin.slice(2) : pin.startsWith(SMALL + ':') ? INDUSTRY + pin.slice(SMALL.length + 1) : pin.slice(2))); }; // the address follows what is chosen, without a new visit
  /** Open what must be open for a name to be seen, and choose it. False when it has no place here. */
  function reveal(id: string): boolean {
    const p = person.get(id) || personOf(id), n = net!.graph.nodes[net!.byId.get(id) ?? -1], up = Object.entries(counted).find(([, cs]) => cs.some(c => c.id === id))?.[0], d = givers.get(id) || givers.get(up || '') || givers.get(n?.funder_id || '');
    if (p && person.has(p.id)) { hover = ''; pin = faceKey(p.id); if (!inOffice(placeOf(p))) { if (!lostToo) showWinners(false); if (!cells.get(p.id)!.isConnected) showLost(true); } settle(); return true; }
    if (!d) return false;
    const fits = ([by, 'all', 'received'] as const).find(m => measured(d.sums, m) > 0); // a donor to ballot measures only has no bubble
    if (!fits) return false;
    if (fits !== by) sizeBy(fits);
    const at = ranked.findIndex(k => k.id === d.kind);
    shownKinds = Math.max(shownKinds, at + 1); opened.set(d.kind, Math.max(opened.get(d.kind) || FIRST, ranked[at].givers.indexOf(d) + 1));
    hover = ''; pin = giverKey(d.id); draw(); refit(); settle();
    elements.get(pin)?.scrollIntoView({ block: 'nearest' }); // a phone's page
    return true;
  }

  /** Choose a name and open its profile; one with no bubble or face gets the profile alone. */
  function show(id: string, name: string): void { if (reveal(id)) profile(focusOf(pin).entity!); else { choose(''); history.replaceState(null, '', moneyHref(id)); profile({ tag: 'name', id, name }); } }

  // -- zooming and panning: the field moves and scales inside its pane, which itself never scrolls --
  interface Spot { x: number; y: number; scale: number }
  const HOME: Spot = { x: 0, y: 0, scale: 1 }, EDGE = 16, KEEP = 80; // the field's margin; the least of it, in px, that stays in sight
  let spot = HOME, moved = false, dragged = false; // moved: by the reader, so the page no longer places it
  const percent = h('span', { class: 'mono', role: 'status' }, '100%'), step = (by: number): void => { moved = true; zoom(by, donors.clientWidth / 2, donors.clientHeight / 2, true); };
  const zooms = h('div', { class: 'nzoom', role: 'group', 'aria-label': 'Zoom the money web' }, h('button', { type: 'button', class: 'btn', 'aria-label': 'Zoom out', onclick: () => step(1 / 1.25) }, '−'), percent, h('button', { type: 'button', class: 'btn', 'aria-label': 'Zoom in', onclick: () => step(1.25) }, '+'),
    h('button', { type: 'button', class: 'btn', onclick: () => { moved = false; place(HOME, true); } }, 'Reset'));
  function place(to: Spot, glide = false): void {
    const keep = (v: number, field_: number, pane: number): number => Math.min(pane - KEEP, Math.max(KEEP - field_ * to.scale, v));
    spot = { scale: to.scale, x: keep(to.x, field.clientWidth, donors.clientWidth), y: keep(to.y, field.clientHeight, donors.clientHeight) };
    field.style.transition = glide ? 'transform 0.25s' : ''; field.style.transform = `translate(${spot.x}px, ${spot.y}px) scale(${spot.scale})`;
    donors.classList.toggle('zoomed', spot.scale > 1); percent.textContent = Math.round(spot.scale * 100) + '%';
    quiet = performance.now() + (glide ? 350 : 100); // bubbles moving under a still pointer are not being pointed at
  }
  /** Zoom by a factor, keeping the point (x, y) of the pane where it is. */
  function zoom(by: number, x: number, y: number, glide = false): void {
    const scale = Math.min(5, Math.max(0.4, spot.scale * by)), k = scale / spot.scale;
    place({ scale, x: x - EDGE - (x - EDGE - spot.x) * k, y: y - EDGE - (y - EDGE - spot.y) * k }, glide);
  }
  /** Move the field just enough for a bubble to be seen whole, smaller if it has to be. */
  function bringIn(key: Key): void {
    const c = circles.get(key), w = donors.clientWidth - 2 * EDGE, tall = donors.clientHeight - 2 * EDGE;
    if (!c) return;
    const scale = Math.min(spot.scale, w / (2 * c.r), tall / (2 * c.r)), k = scale / spot.scale, within = (v: number, mid: number, room: number): number => Math.min(room - (mid + c.r) * scale, Math.max(-(mid - c.r) * scale, v));
    const to = { scale, x: within(spot.x * k, c.x, w), y: within(spot.y * k, c.y, tall) };
    if (Math.abs(to.x - spot.x) + Math.abs(to.y - spot.y) > 1 || scale !== spot.scale) place(to, true);
  }
  /** After a redraw: back to the start unless the reader moved it, with what is chosen in sight. */
  const refit = (): void => { if (!moved) place(HOME, spot !== HOME); else place(spot); bringIn(pin); };
  donors.addEventListener('wheel', e => { e.preventDefault(); const o = donors.getBoundingClientRect(), px = e.deltaY * (e.deltaMode ? 16 : 1); moved = true; zoom(Math.exp(-Math.max(-60, Math.min(60, px)) * (e.ctrlKey ? 0.01 : 0.003)), e.clientX - o.left, e.clientY - o.top); }, { passive: false }); // a trackpad's pinch arrives as Ctrl and the wheel, in smaller steps
  const fingers = new Map<number, { x: number; y: number }>(); // the mouse, or one or two fingers
  donors.addEventListener('pointerdown', e => { if (e.button) return; if (!fingers.size) dragged = false; fingers.set(e.pointerId, { x: e.clientX, y: e.clientY }); });
  donors.addEventListener('pointermove', e => {
    const was = fingers.get(e.pointerId), now = { x: e.clientX, y: e.clientY };
    if (!was || (!dragged && fingers.size < 2 && Math.hypot(now.x - was.x, now.y - was.y) < 5)) return;
    if (!dragged) { dragged = moved = true; aim(''); for (const id of fingers.keys()) donors.setPointerCapture(id); }
    const other = [...fingers].find(([id]) => id !== e.pointerId)?.[1], o = donors.getBoundingClientRect(), apart = (p: { x: number; y: number }): number => Math.max(20, Math.hypot(p.x - other!.x, p.y - other!.y));
    fingers.set(e.pointerId, now);
    if (other) zoom(apart(now) / apart(was), other.x - o.left, other.y - o.top); else place({ ...spot, x: spot.x + now.x - was.x, y: spot.y + now.y - was.y });
  });
  for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) donors.addEventListener(end, e => { if (end !== 'lostpointercapture' || e.target === donors) fingers.delete(e.pointerId); }); // a finger is first held by the bubble it touched; that one losing it to the pane is not the end
  donors.addEventListener('pointerleave', e => { if (!dragged) fingers.delete(e.pointerId); }); // let go outside before a drag began
  donors.addEventListener('click', e => { if (dragged && e.detail) { e.stopPropagation(); e.preventDefault(); } dragged = false; }, true); // letting go after a drag is not a click

  // -- the bubbles --
  const label = (b: Bubble): string => `${b.name}: ${usdK(b.amount)} ${{ all: 'given', politicians: 'given to politicians', groups: 'given to PACs and parties', received: 'received' }[by]}${inYear()}`;
  function draw(): void {
    const now = bubbles(), flat_ = now.flatMap(b => [b, ...(b.inside || [])]), least = donors.clientWidth < 460 ? 25 : 30, space = { w: field.clientWidth, h: Math.max(donors.clientHeight - 32, 400) }; // 32: room for a glow at the edges
    if (space.w <= 0) return;
    const holder = new Map(now.flatMap(b => (b.inside || []).map((c): [Key, Key] => [c.key, b.key]))), before = circles, holds = (document.activeElement as HTMLElement | null)?.dataset.key;
    const placed = nest(now, space, least);
    circles = placed.circles; drawn = new Map(flat_.map(b => [b.key, b])); field.style.height = placed.height + 'px';
    for (const [key, el] of [...elements]) if (!drawn.has(key)) { elements.delete(key); el.inert = true; if (lib && !still.matches) lib.animate(el, { opacity: 0, scale: 0.4 }, { duration: 0.18 }).then(() => el.remove()); else el.remove(); }
    for (const b of flat_) {
      const had = elements.get(b.key), el = had || h('button', { type: 'button', 'data-key': b.key, onclick: () => choose(b.key) }, h('span', null, h('b', null, ''), h('small', { class: 'mono' }, '')));
      const c = circles.get(b.key)!, start = before.get(holder.get(b.key) || '') || c, to = { x: c.x - c.r, y: c.y - c.r, width: 2 * c.r, height: 2 * c.r };
      elements.set(b.key, el);
      el.className = 'nbubble ' + b.does + (b.small ? ' rest' : '') + (b.does !== 'closes' && !b.sums.politicians ? ' plain' : '') + (c.r < 34 ? ' small' : '');
      el.title = label(b); el.setAttribute('aria-label', label(b)); if (b.does === 'opens' || b.does === 'closes') el.setAttribute('aria-expanded', String(b.does === 'closes'));
      el.querySelector('b')!.textContent = b.name;
      el.style.background = b.does === 'closes' ? '' : tint(sums(new Map([...b.to].filter(([id]) => person.get(id)?.party === 'D'))), b.sums.politicians);
      el.style.fontSize = Math.max(b.does === 'opens' ? 7.5 : 8, Math.min(20, Math.max(10, c.r / 4.6), 1.8 * (c.r - (b.does === 'opens' ? 6 : 0)) / (0.62 * Math.max(...b.name.split(/[\s-]+/).map(w => w.length))))).toFixed(1) + 'px';
      if (!lib || still.matches || !before.size) Object.assign(el.style, { transform: `translate(${to.x}px, ${to.y}px)`, width: to.width + 'px', height: to.height + 'px' });
      if (lib && before.size && !still.matches) lib.animate(el, had ? to : { x: [start.x - 6, to.x], y: [start.y - 6, to.y], width: [12, to.width], height: [12, to.height], opacity: [0, 1] }, spring);
      else if (lib) lib.animate(el, to, { duration: 0 });
    }
    // An opened bubble comes before what it holds, so the page reads in order and the names lie on top.
    field.replaceChildren(...flat_.map(b => elements.get(b.key)!), ...[...field.children].filter(el => (el as HTMLElement).inert), tags);
    quiet = performance.now() + 500; // bubbles sliding under a still pointer are not being pointed at
    if (holds) elements.get(holds)?.focus({ preventScroll: true });
  }
  function size(): void {
    const narrow = matchMedia('(max-width: 900px)').matches, room = { w: groups[0].grid.getBoundingClientRect().width, /* not clientWidth: rounded up, it promises a face too many a row */ h: narrow ? Math.max(280, innerHeight * 0.44) : wall.clientHeight };
    const named = order === 'name', cell = Math.max(named ? 46 : 34, fitCell(groups.filter(x => lostToo || inOffice(x.body)).map(x => x.body === 'Lost' ? Math.min(FIRST_LOST, x.people.length) : x.people.length), room, narrow ? 5 : 28, () => named ? 26 : 14)); // never too narrow for a whole amount, or most surnames; past that the wall scrolls
    wall.style.setProperty('--cell', cell + 'px'); wall.classList.toggle('named', named);
  }

  // -- the profile --
  let turn = 0;
  async function profile(e: Entity): Promise<void> {
    const mine = ++turn;
    panel.hidden = false;
    const people = wall.parentElement!;
    if (matchMedia('(max-width: 900px)').matches && people.getBoundingClientRect().top > 0) scrollTo({ top: scrollY + people.getBoundingClientRect().top, behavior: still.matches ? 'auto' : 'smooth' }); // a phone's sheet covers the lower half, so the faces go to the top
    panel.replaceChildren(closer(), h('p', { class: 'sub' }, 'Loading…'));
    const open = (to: Entity): void => { reveal(idOf(to)); profile(to); };
    const view = await (e.tag === 'member' ? memberProfile(e.m, open) : e.tag === 'statewide' ? statewideProfile(e.p, net!, open, personOf) : e.tag === 'name' ? nameProfile(e.id, e.name, net!, open, personOf, [...(ever.get(e.id)?.to || [])].map(([id, x]): Listed => ({ id, name: nameOf(person.get(id)!), total: x, person: person.get(id) })).sort((a, b) => b.total - a.total)) : Promise.resolve(kindProfile(e.id, e.name))).catch((): Kid => h('p', null, 'The profile could not be loaded. Close this and try again.'));
    if (mine !== turn) return; // another name was picked while this one loaded
    panel.replaceChildren(closer(), ...flat(view)); panel.scrollTop = 0; panel.focus({ preventScroll: true });
  }
  const kindProfile = (id: IndustryId, name: string): Kid => { const k = kinds.find(x => x.id === id)!, party = [...addUp([...k.to].map(([p, x]): [string, Dollars] => [person.get(p)!.party, x]))].sort((a, b) => b[1] - a[1]); return industryProfile(id, name, (year ? k.givers.filter(d => measured(d.sums, 'all') + d.sums.ballot > 0).length : k.givers.length) + (k.small?.donors || 0), k.sums, party, year ? 'in ' + year : moneyDates()); };
  const closer = (): HTMLElement => h('button', { type: 'button', class: 'x close', 'aria-label': 'Close the profile', onclick: close }, '×');
  const close = (): void => { turn++; panel.hidden = true; (elements.get(pin) || cells.get(pin.slice(2)))?.focus({ preventScroll: true }); };

  const keyAt = (e: Event): Key => (e.target as Element).closest<HTMLElement>('[data-key]')?.dataset.key || '';
  const body = h('div', { class: 'money' }, h('header', { class: 'nhead' }, h('h1', { class: 'hide', tabindex: -1 }, 'Money web'),
      h('div', { class: 'nsize' }, h('span', { 'aria-hidden': 'true' }, 'Size by'), sizer.el),
      years.length > 1 ? h('div', { class: 'nsize' }, h('span', { 'aria-hidden': 'true' }, 'Given'), yearPick.el) : null,
      nameBox('money-find', 'Find a donor or politician', net, undefined, n => { if (n) show(n.id, n.name); }),
      h('p', { class: 'wkey' }, h('span', null, 'Money to Republicans'), h('i', { 'aria-hidden': 'true' }), h('span', null, 'to Democrats'), h('span', { class: 'none' }, h('i', { class: 'nplain', 'aria-hidden': 'true' }), 'none to politicians')), zooms),
    donors, about, h('section', { class: 'npeople', 'aria-label': 'Politicians' }, h('div', { class: 'nbar' }, h('div', { class: 'nsort' }, h('span', { 'aria-hidden': 'true' }, 'Show'), filter.el, h('span', { 'aria-hidden': 'true' }, 'Sort by'), sorter.el)), wall), panel,
    edge('web', e => { const l = donors.getBoundingClientRect().left; return 100 * (e.clientX - l) / (wall.parentElement!.getBoundingClientRect().right - l); }, 1, resize),
    edge('side', e => panel.getBoundingClientRect().right - e.clientX, -1, resize), edge('sheet', e => 100 * (innerHeight - e.clientY) / innerHeight, -1, resize), status);
  function resize(): void { for (const [k, v] of [['--web', sizes.web + 'fr'], ['--wall', 100 - sizes.web + 'fr'], ['--side', sizes.side + 'px'], ['--sheet', sizes.sheet + 'dvh']]) body.style.setProperty(k, v); }
  resize();
  for (const pane of [field, wall]) {
    pane.addEventListener('pointerover', e => { if ((e as PointerEvent).pointerType === 'mouse' && performance.now() > quiet) aim(keyAt(e)); });
    pane.addEventListener('pointermove', e => { if ((e as PointerEvent).pointerType === 'mouse' && performance.now() > quiet && !hover) aim(keyAt(e)); });
    pane.addEventListener('pointerleave', () => aim(''));
    pane.addEventListener('focusin', e => { if (performance.now() > quiet && (e.target as Element).matches(':focus-visible')) { aim(keyAt(e)); bringIn(keyAt(e)); } });
    pane.addEventListener('focusout', () => aim(''));
  }
  body.addEventListener('keydown', e => { if (e.key !== 'Escape' || (e.target as Element).closest('.namebox')) return; if (!panel.hidden) close(); else if (pin) choose(''); });
  let seen = '';
  const watch = new ResizeObserver(() => {
    const now = [donors.clientWidth, donors.clientHeight, wall.clientWidth, matchMedia('(max-width: 900px)').matches ? '' : wall.clientHeight].join();
    if (!donors.clientWidth || now === seen) return;
    const first = !seen;
    seen = now; size();
    if (!first) { draw(); refit(); paint(); return; }
    draw();
    // An address may name a kind, a donor or a politician.
    const named = person.get(arg)?.name || givers.get(arg)?.name || resolveNodes(net, arg)[0]?.name || db.site.funders.find(f => f[0] === arg)?.[1], missing = arg && (arg.startsWith(INDUSTRY) ? !ranked.some(k => k.id === arg.slice(INDUSTRY.length)) : !named);
    if (arg.startsWith(INDUSTRY) && !missing) { const id = arg.slice(INDUSTRY.length); shownKinds = Math.max(shownKinds, ranked.findIndex(k => k.id === id) + 1); draw(); choose(kindKey(id)); }
    paint();
    if (named) show(arg, named);
    if (missing) { about.hidden = false; about.replaceChildren(h('p', null, 'That name has no place on this page, so here is everyone.')); }
  });
  watch.observe(donors); watch.observe(wall); // not the page: a profile opening beside them changes only these
  return { title: 'Money web', wide: true, body };
}
