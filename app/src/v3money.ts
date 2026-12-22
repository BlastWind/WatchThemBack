// New Money: donors as bubbles on one side, every elected politician on the other. No lines: pointing at a donor puts the politicians in the order of
// what it gave them and makes the bubbles it paid glow; pointing at a politician makes the bubbles that gave to them glow. A kind of donor opens into its donors.
// Where bubbles and faces go: v3flow.ts. Each amount is one payment total, never a donor's dollars traced through a committee.
import type * as MotionLib from 'motion';
import { h, flat, initials, db, get, news, newsList, usd, usdK, pct, num, plural, cap, share, shares, bar, face, mark, title, partyChip, partyWord, kindsBar, fundedBy, familyLine, track, link, out, here, evidence, seg,
  govHref, memberHref, politicianHref, funderHref, sourceVotes, type FunderPage, type Kid, type Member, type View } from './v3lib.js';
import { network, nameBox, kindOf, sourcePayments, NOTE, type NodePage, type Row as PaidRow } from './v3paths.js';
import { evidenceView } from './v3web.js';
import { resolveNodes, type Dollars, type GraphNode, type Net, type NodeId } from './v3graph.js';
import { addUp, byName, fitCell, nest, type Circle, type Key, type MemberId } from './v3flow.js';

type IndustryId = string;
export interface GiftsDTO { members: MemberId[]; gifts: Record<NodeId, [member: number, amount: Dollars][]>; industries?: Record<IndustryId, string>; industry?: Record<NodeId, IndustryId>;
  statewide?: StatewideDTO[]; gave?: Record<NodeId, [statewide: number, amount: Dollars][]>; extra?: [NodeId, string, string][];
  more?: [NodeId, string, string, [number, Dollars][], [number, Dollars][]][]; small?: { people: number; under: Dollars; gifts: [number, Dollars][]; gave: [number, Dollars][] } }
type Run = [office: string, cycle: string, result: string, votes: number | null, source: string];
type StatewideDTO = [id: string, name: string, party: string, raised: Dollars, runs: Run[], acts: Record<string, number>];
/** Who was elected Governor, Lieutenant Governor or Attorney General. Those who lost are on the Politicians page (the user, 2026-12-22). */
export interface Statewide { id: string; name: string; party: string; body: 'Statewide'; raised: Dollars; runs: Run[]; acts: Record<string, number> }
/** Whoever has a face on the wall. */
export type Person = Member | Statewide;
type Donor = [id: NodeId, name: string, kind: string];
/** What a click opens. */
export type Entity = { tag: 'member'; m: Member } | { tag: 'statewide'; p: Statewide } | { tag: 'name'; id: NodeId; name: string } | { tag: 'industry'; id: IndustryId; name: string };
export const INDUSTRY = 'industry-';
export type { NodePage };
const moneyHref = (id = ''): string => govHref('money' + (id ? '/' + encodeURIComponent(id) : ''));
const since = (): string => 'since ' + db.site.period.from.slice(0, 4);

// ---- the donors by industry ----
const OTHER: Record<string, [IndustryId, string]> = { individual: ['people', 'People'], 'political committee': ['committees', 'Political committees'] };
const NONE: [IndustryId, string] = ['none', 'Not labelled by us'];
export const industryOf = (g: GiftsDTO, f: Donor): [IndustryId, string] => { const id = g.industry?.[f[0]]; return id && g.industries?.[id] ? [id, g.industries[id]] : OTHER[f[2]] || NONE; };
export const statewideOf = (g: GiftsDTO): Statewide[] => (g.statewide || []).filter(([, , , , runs]) => runs.some(x => x[2] === 'won')).map(([id, name, party, raised, runs, acts]) => ({ id, name, party: party === 'D' || party === 'R' ? party : 'I', body: 'Statewide', raised, runs, acts }));
export const giftsOf = (g: GiftsDTO, wide: Statewide[], f: Donor): [Person, Dollars][] => [
  ...(g.gifts[f[0]] || []).flatMap(([i, x]): [Person, Dollars][] => { const m = db.member.get(g.members[i]); return m ? [[m, x]] : []; }), ...(g.gave?.[f[0]] || []).flatMap(([i, x]): [Person, Dollars][] => { const p = wide.find(w => w.id === g.statewide![i][0]); return p ? [[p, x]] : []; })];
/** Every donor in one shape: those among somebody's 25 largest, who have a file, and the rest (`more`). `small`: people who are only a total. */
export const loadGifts = async (): Promise<GiftsDTO> => {
  const g = await get<GiftsDTO>('v3-gifts'), more = g.more || [];
  return { ...g, gifts: { ...g.gifts, ...Object.fromEntries(more.map(d => [d[0], d[3]])) }, gave: { ...g.gave, ...Object.fromEntries(more.map(d => [d[0], d[4]])) }, extra: [...(g.extra || []), ...more.map((d): Donor => [d[0], d[1], d[2]])] };
};
const SMALL = 'small', PEOPLE: IndustryId = 'people';
/** People who gave too little to be named, as one donor. */
export const smallOf = (g: GiftsDTO, wide: Statewide[]): { name: string; to: [Person, Dollars][] } =>
  ({ name: 'Smaller donors', to: g.small ? giftsOf({ ...g, gifts: { [SMALL]: g.small.gifts }, gave: { [SMALL]: g.small.gave } }, wide, [SMALL, '', 'individual']) : [] });
export const smallNote = (g: GiftsDTO): string => g.small ? `Every itemised cash gift is counted. People are named if they are among some politician’s 25 largest donors or gave ${usd(g.small.under)} or more in all; the other ${num(g.small.people)} are one total.` : '';
const total = (xs: [unknown, Dollars][]): Dollars => xs.reduce((a, [, x]) => a + x, 0);

export const donorsOf = (g: GiftsDTO, wide: Statewide[]): Donor[] => [...db.site.funders.map((f): Donor => [f[0], f[1], f[2]]), ...(g.extra || [])].filter(f => giftsOf(g, wide, f).length > 0);

/** The committees whose gifts an older merge still counts under a funder's id (data/money/join_names/METHOD.md). */
type Counted = Record<NodeId, { id: NodeId; name: string }[]>;
// ---- names and faces ----
const RAN: Record<string, string> = { won: 'elected', 'election not held yet': 'running for', 'not on a ballot found by us': 'filed to run for' };
/** 'Elected Governor, 2025': the latest race that was held, a win first. */
export const ranFor = (p: Statewide): string => { const [office, cycle, result] = p.runs[0]; return cap(RAN[result] || 'ran for') + ' ' + office + ', ' + cycle.slice(0, 4); };
export const entityFor = (p: Person): Entity => p.body === 'Statewide' ? { tag: 'statewide', p } : { tag: 'member', m: p };
export const idOf = (e: Entity): string => e.tag === 'member' ? e.m.id : e.tag === 'statewide' ? e.p.id : e.tag === 'industry' ? INDUSTRY + e.id : e.id;
export const portrait = (p: Person): HTMLElement => p.body === 'Statewide' ? h('span', { class: 'face p' + p.party, role: 'img', 'aria-label': p.name }, h('span', { 'aria-hidden': 'true' }, initials(p.name))) : face(p, { link: false });
export const pageOf = (id: NodeId): Promise<NodePage | null> => get<NodePage>('network/node/' + encodeURIComponent(id)).catch(() => null);
// ---- the profile beside the picture ----
type Listed = { id: NodeId; name: string; total: Dollars; person?: Person };
const list = (heading: string, rows: Listed[], open: (e: Entity) => void): Kid => rows.length ? [h('h3', null, heading), h('ol', { class: 'recips' }, rows.slice(0, 6).map(r => {
  const m = r.person;
  return h('li', null, m ? portrait(m) : mark(r.name), h('span', { class: 'grow' }, h('span', { class: 'line' }, h('button', { type: 'button', class: 'as-link', onclick: () => open(m ? entityFor(m) : { tag: 'name', id: r.id, name: r.name }) }, r.name), h('span', { class: 'mono' }, usd(r.total))), bar(r.total, rows[0].total)));
}))] : null;
export type PersonOf = (id: NodeId) => Person | undefined;
export const nameOf = (p: Person): string => p.body === 'Statewide' ? p.name : title(p);
const follow = (id: string, centre: string): Kid => id === centre ? null : h('a', { class: 'btn primary', href: govHref('who/' + encodeURIComponent(id)) }, 'Who pays whom, step by step');

export const committeesOf = (): Promise<Counted> => get<Counted>('network/funded_by').catch(() => ({}));
export async function memberProfile(m: Member, net: Net, centre: string, open: (e: Entity) => void): Promise<Kid> {
  const said = (await news())[m.id] || [], mine = resolveNodes(net, m.id);
  // Where the votes sit furthest from the average member: the topics that say most about this one.
  const lean = db.site.directions.flatMap((d, i) => { const v = db.usable[i] ? share(m, i) : null, all = shares(i, () => true); return v == null ? [] : [{ d, v, base: all.reduce((a, b) => a + b, 0) / all.length }]; })
    .sort((a, b) => Math.abs(b.v - b.base) - Math.abs(a.v - a.base)).slice(0, 5);
  return [h('header', { class: 'phead' }, face(m, { link: false }), h('div', null, h('h2', null, title(m)), h('p', null, partyChip(m)))),
    h('p', { class: 'big mono' }, m.raised == null ? 'No total' : usd(m.raised)), h('p', { class: 'sub' }, m.raised == null ? 'We matched no campaign committee to this member. That is a gap in our matching.' : 'raised ' + since()),
    h('p', { class: 'acts' }, mine.length ? follow(m.id, centre) : null, h('a', { class: 'btn', href: memberHref(m) }, 'Full record')),
    m.kinds && m.raised ? kindsBar(m.kinds, m.raised) : null, list('Largest donors', m.top.map(([id, name, x]) => ({ id, name, total: x })), open),
    lean.length ? [h('h3', null, 'How they vote'), h('p', { class: 'sub' }, 'The topics where they sit furthest from the average member. The dot is this member, the ring is all members.' + (m.compared ? ' They broke with most of their party on ' + m.breaks + ' of ' + num(m.compared) + ' final votes.' : '')),
      h('ul', { class: 'leanings' }, lean.map(o => h('li', null, h('b', null, o.d.name), track(m.name + ' ' + pct(o.v) + ' toward ' + o.d.side_1 + ', all members ' + pct(o.base), [['ring', o.base], ['at', o.v]], o.d)))), sourceVotes()] : null,
    h('h3', null, 'In the news'), newsList(said.slice(0, 5), m.name), said.length > 5 ? h('p', null, link(memberHref(m) + '/news', 'All ' + said.length + ' articles')) : null];
}
export async function statewideProfile(p: Statewide, net: Net, centre: string, open: (e: Entity) => void, personOf: PersonOf): Promise<Kid> {
  const nodes = resolveNodes(net, p.id), own = new Set(nodes.map(n => n.id)), pages = (await Promise.all(nodes.map(n => pageOf(n.id)))).filter((d): d is NodePage => !!d), said = (await news())[p.id] || [];
  const side = (rows: PaidRow[]): Listed[] => byName(rows.filter(r => !own.has(r.id))).sort((a, b) => b.total - a.total).map(r => ({ id: r.id, name: r.name, total: r.total, person: personOf(r.id) })).map(r => r.person ? { ...r, name: nameOf(r.person) } : r);
  const words = (s: string): string[] => s.toLowerCase().split(/\s+/), [a, z] = [words(p.name)[0], words(p.name).at(-1)], twin = db.site.members.find(m => words(m.name)[0] === a && words(m.name).at(-1) === z);
  const acts = Object.entries(p.acts).sort((x, y) => y[1] - x[1]);
  return [h('header', { class: 'phead' }, portrait(p), h('div', null, h('h2', null, p.name), h('p', null, h('span', { class: 'pchip p' + p.party }, partyWord(p.party)), ' ' + ranFor(p)))),
    h('p', { class: 'big mono' }, usd(p.raised)), h('p', { class: 'sub' }, 'raised ' + since() + ' by their statewide campaigns'),
    h('p', { class: 'acts' }, nodes.length ? follow(p.id, centre) : null, h('a', { class: 'btn', href: politicianHref(p.id) }, 'Full record')),
    nodes.length ? null : h('p', { class: 'sub' }, 'No payment pair of ' + usd(net.graph.floor) + ' or more, so there is no picture of their own.'),
    twin ? h('p', { class: 'sub' }, 'The wall also shows ', h('button', { type: 'button', class: 'as-link', onclick: () => open({ tag: 'member', m: twin }) }, title(twin)), ', a member of the same name, with the money of the legislative campaign. We have not joined the two records yet.') : null,
    list('Largest donors', side(pages.flatMap(d => d.in.rows)), open), list('Largest payments out', side(pages.flatMap(d => d.out.rows)), open),
    h('h3', null, 'Elections'), h('ul', { class: 'plain' }, p.runs.map(([office, cycle, result, votes, source]) => h('li', null, h('b', null, office + ', ' + cycle.slice(0, 4)), h('br', null), source ? out(source, result + (votes == null ? '' : ', ' + num(votes) + ' votes')) : result))),
    acts.length ? [h('h3', null, 'Acts on bills, ' + db.meta.session), h('ul', { class: 'plain' }, acts.map(([act, n]) => h('li', { class: 'line' }, cap(act), h('span', { class: 'mono' }, plural(n, 'bill'))))), h('p', { class: 'source' }, 'From the bill histories of the Legislative Information System. A bill can be counted under more than one act.')]
      : h('p', { class: 'sub' }, 'No voting record is shown: this page has votes for legislators and bill actions for the governor only.'),
    h('h3', null, 'In the news'), newsList(said.slice(0, 5), p.name)];
}
export async function nameProfile(id: NodeId, name: string, net: Net, centre: string, open: (e: Entity) => void, personOf: PersonOf, gave: Listed[] = []): Promise<Kid> {
  const n: GraphNode | undefined = resolveNodes(net, id)[0], d = await pageOf(n?.id || id), fid = [id, n?.funder_id || ''].find(x => db.site.funders.some(f => f[0] === x)) || '';
  const [f, file, all, counted] = await Promise.all([fid ? get<FunderPage>('funder/' + fid).catch(() => null) : null, evidence(), news(), committeesOf()]), kin = await familyLine(n?.id || id), said = all[fid] || all[n?.politician_id || ''] || [];
  const asPerson = (rows: PaidRow[]): Listed[] => rows.map(r => { const p = personOf(r.id); return { id: r.id, name: p ? nameOf(p) : r.name, total: r.total, person: p }; });
  return [h('header', { class: 'phead' }, mark(name), h('div', null, h('h2', null, name), h('p', null, (n ? kindOf(n) : cap(f?.kind || 'donor')) + (f?.industry ? ' · ' + f.industry.name : '')))),
    d ? h('p', { class: 'inout' }, h('span', null, h('b', { class: 'mono' }, n?.ends && !d.in.total ? 'Donors' : usdK(d.in.total)), n?.ends && !d.in.total ? ' not found by us' : ' in'), h('span', null, h('b', { class: 'mono' }, usdK(d.out.total)), ' out')) : null,
    n && d ? h('p', { class: 'acts' }, follow(n.id, centre)) : h('p', { class: 'sub' }, 'No payment pair of ' + usd(net.graph.floor) + ' or more, so it has no picture of its own.'),
    f && d && d.kind !== 'committee' && counted[fid]?.length ? h('p', { class: 'sub' }, 'The amounts here are its own payments. In the pictures by kind of donor, its total also counts gifts from ' + counted[fid].map(c => c.name).join(' and ') + ', which we have not separated there yet.') : null,
    f?.about && (d?.kind === 'committee') === (f.kind === 'political committee') ? h('p', null, f.about.text, ' ', out(f.about.source, 'Source'), h('small', null, 'Written by an AI rater from that page and checked against it by a second one')) : null, kin,
    n?.politician_id ? h('p', null, link(politicianHref(n.politician_id), 'Politician page')) : null,
    d ? [list('Largest payments in', d.in.rows, open), list('Largest payments out', asPerson(d.out.rows), open), d.kind === 'committee' && d.funded_by ? [h('h3', null, 'Funded by'), fundedBy(d.funded_by, d.in.total)] : null] : null,
    !d && !f ? list('Gave to', gave, open) : null,
    fid && file ? evidenceView(file.funders?.[fid]) : null, h('h3', null, 'In the news'), newsList(said.slice(0, 5), name),
    fid ? h('p', null, link(funderHref(fid), 'See it in the old money web')) : null];
}
const industryProfile = (e: { id: IndustryId; name: string }, g: GiftsDTO, wide: Statewide[]): Kid => {
  const mine = donorsOf(g, wide).filter(f => industryOf(g, f)[0] === e.id), people = e.id === PEOPLE && g.small ? g.small.people : 0, given = [...mine.flatMap(f => giftsOf(g, wide, f)), ...(people ? smallOf(g, wide).to : [])], byParty = [...addUp(given.map(([m, x]) => [m.party, x]))].sort((a, b) => b[1] - a[1]);
  return [h('header', { class: 'phead' }, mark(e.name), h('div', null, h('h2', null, e.name), h('p', null, plural(mine.length + people, 'donor')))), h('p', { class: 'big mono' }, usd(total(given))), h('p', { class: 'sub' }, 'given directly to members and statewide officials, ' + since() + '.'),
    h('ul', { class: 'recips' }, byParty.map(([p, x]) => h('li', null, h('span', { class: 'grow' }, h('span', { class: 'line' }, partyWord(p) + 's', h('span', { class: 'mono' }, usd(x))), bar(x, byParty[0][1], 'p' + p))))),
    h('p', { class: 'sub' }, e.id === NONE[0] ? 'We found no page that says what these donors are.' : e.id in { people: 1, committees: 1 } ? 'Grouped by how the state files them.' : 'Labelled by what each group openly is, not by who funds it. Two AI raters agreed or the site\'s editor decided; most labels have not been checked by a person.')];
};
// ---- the page ----
/** A donor as the page needs it. `to`: what it gave each politician. `paid`: the other donors it paid. `beyond`: groups it paid that are no bubble here. */
interface Giver { id: NodeId; name: string; kind: IndustryId; kindName: string; to: Map<MemberId, Dollars>; paid: Map<NodeId, Dollars>; beyond: { name: string; amount: Dollars }[] }
interface Kind { id: IndustryId; name: string; amount: Dollars; to: Map<MemberId, Dollars>; givers: Giver[]; small?: Map<MemberId, Dollars>; donors: number }
/** What pointing at something means: money to politicians, and money between it and other bubbles. */
interface Focus { name: string; text: string; faces: Map<MemberId, Dollars> | null; bubbles: Map<Key, Dollars>; word: 'Received' | 'Gave'; entity: Entity | null }
type Order = 'money' | 'name';

const kindKey = (id: IndustryId): Key => 'k:' + id, giverKey = (id: NodeId): Key => 'd:' + id, faceKey = (id: MemberId): Key => 'p:' + id, moreKey = (kind = ''): Key => 'more:' + kind;
const sums = (m: Map<unknown, Dollars>): Dollars => [...m.values()].reduce((a, b) => a + b, 0);
const SMALL_KEY: Key = SMALL + ':'; // the people who are only a total: a bubble with no profile
const FIRST_KINDS = 12, FIRST = 12, MORE = 15, HOLD = 220; // HOLD: ms before the page returns to rest once nothing is pointed at

/** The donors by kind, largest first, each with whom it paid. */
function donorsByKind(g: GiftsDTO, wide: Statewide[], net: Net, counted: Counted): Kind[] {
  const all = donorsOf(g, wide), ids = new Set(all.map(d => d[0])), parent = new Map(Object.entries(counted).flatMap(([id, cs]) => cs.map((c): [NodeId, NodeId] => [c.id, id])));
  // Which bubble a committee's payments belong to: its own, or that of the group its gifts are counted with.
  const owner = net.graph.nodes.map(n => [n.id, parent.get(n.id) || '', n.funder_id].find(id => ids.has(id)) || ''), nodesOf = new Map<NodeId, number[]>();
  owner.forEach((id, i) => { if (id) nodesOf.set(id, [...(nodesOf.get(id) || []), i]); });
  const seated = net.graph.nodes.map(n => db.member.has(n.member_id) || wide.some(p => p.id === n.politician_id)); // their own committees: that money already shows on their face
  const givers = all.map((d): Giver => {
    const [kind, kindName] = industryOf(g, d), edges = (nodesOf.get(d[0]) || []).flatMap(i => [...net.paid[i].values()]).filter(e => owner[e[1]] !== d[0] && !seated[e[1]]);
    const beyond = addUp(edges.filter(e => !owner[e[1]]).map(e => [net.graph.nodes[e[1]].name, e[2]]));
    return { id: d[0], name: d[1], kind, kindName, to: addUp(giftsOf(g, wide, d).filter(([, x]) => x > 0).map(([p, x]) => [p.id, x])), paid: addUp(edges.filter(e => owner[e[1]]).map(e => [owner[e[1]], e[2]])),
      beyond: [...beyond].map(([name, amount]) => ({ name, amount })).sort((a, b) => b.amount - a.amount) };
  });
  const by = givers.reduce((m, d) => m.set(d.kind, [...(m.get(d.kind) || []), d]), new Map<IndustryId, Giver[]>());
  const kinds = [...by].map(([id, ds]): Kind => { const small = id === PEOPLE && g.small ? addUp(smallOf(g, wide).to.map(([p, x]): [MemberId, Dollars] => [p.id, x])) : undefined, to = addUp([...ds.flatMap(d => [...d.to]), ...(small || [])]); return { id, name: ds[0].kindName, to, amount: sums(to), donors: ds.length + (small ? g.small!.people : 0), small, givers: ds.sort((a, b) => sums(b.to) - sums(a.to)) }; });
  return kinds.sort((a, b) => b.amount - a.amount);
}
/** Motion (motion.dev), our copy of its one file. Without it everything still moves to its place, at once. */
let motion: Promise<typeof MotionLib | null> | null = null;
const loadMotion = (): Promise<typeof MotionLib | null> => motion ??= new Promise(done => {
  const tag = h('script', { src: '/motion.js' }) as HTMLScriptElement;
  tag.onload = () => done((globalThis as unknown as { Motion?: typeof MotionLib }).Motion || null); tag.onerror = () => { motion = null; done(null); };
  document.head.append(tag);
});
/** Blue the more went to Democrats, red the more went to Republicans, purple for an even split. */
export const tint = (toD: Dollars, all: Dollars): string => { const t = all ? 2 * toD / all - 1 : 0; return `color-mix(in oklab, var(${t > 0 ? '--lean-D' : '--lean-R'}) ${(100 * Math.abs(t)).toFixed(0)}%, var(--even))`; };
export const surname = (p: Person): string => p.name.replace(/,.*$/, '').split(' ').at(-1)!;

export async function money(arg: string): Promise<View> {
  const [net, g, counted, lib] = await Promise.all([network(), loadGifts(), committeesOf(), loadMotion()]);
  if (!net) return { title: 'New Money', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'New Money'), h('p', { class: 'lede' }, 'The payments between committees have not been built for this government yet, or could not be loaded.')) };
  const wide = statewideOf(g), people: Person[] = [...wide, ...db.site.members], person = new Map(people.map(p => [p.id, p])), kinds = donorsByKind(g, wide, net, counted), givers = new Map(kinds.flatMap(k => k.givers).map(d => [d.id, d]));
  const personOf: PersonOf = id => { const n = net.graph.nodes[net.byId.get(id) ?? -1]; return n && (db.member.get(n.member_id) || wide.find(p => p.id === n.politician_id)); };
  const small = kinds.find(k => k.small)?.small, raised = new Map(people.map(p => [p.id, p.raised || 0])), still = matchMedia('(prefers-reduced-motion: reduce)');
  let order: Order = 'money', pin: Key = '', hover: Key = '', shownKinds = FIRST_KINDS, timer = 0, quiet = 0;
  const opened = new Map<IndustryId, number>(); // how many donors each opened kind shows

  // -- what is on the page --
  const kindsShown = (): Kind[] => kinds.length <= shownKinds + 1 ? kinds : kinds.slice(0, shownKinds);
  const giversShown = (k: Kind): Giver[] => { const n = opened.get(k.id) || 0; return k.givers.length <= n + 1 ? k.givers : k.givers.slice(0, n); };
  /** The bubble a donor is seen in now: its own, or the one that holds it. */
  const seenIn = (): ((d: Giver) => Key) => {
    const on = new Set(kindsShown().map(k => k.id)), own = new Set(kindsShown().filter(k => opened.has(k.id)).flatMap(k => giversShown(k).map(d => d.id)));
    return d => own.has(d.id) ? giverKey(d.id) : !on.has(d.kind) ? moreKey() : opened.has(d.kind) ? moreKey(d.kind) : kindKey(d.kind);
  };
  interface Bubble { key: Key; name: string; amount: Dollars; to: Map<MemberId, Dollars>; group: Giver[]; does: 'opens' | 'closes' | 'pins' | 'adds'; inside?: Bubble[] }
  const more = (key: Key, group: Giver[], many: string): Bubble => { const to = addUp(group.flatMap(d => [...d.to])); return { key, name: many, amount: sums(to), to, group, does: 'adds' }; };
  const bubbles = (): Bubble[] => {
    const shown = kindsShown(), hidden = kinds.slice(shown.length);
    return [...shown.map((k): Bubble => {
      if (!opened.has(k.id)) return { key: kindKey(k.id), name: k.name, amount: k.amount, to: k.to, group: k.givers, does: 'opens' };
      const on = giversShown(k), off = k.givers.slice(on.length);
      return { key: kindKey(k.id), name: k.name, amount: k.amount, to: k.to, group: k.givers, does: 'closes', inside: [...on.map((d): Bubble => ({ key: giverKey(d.id), name: d.name, amount: sums(d.to), to: d.to, group: [d], does: 'pins' })), ...(k.small ? [{ key: SMALL_KEY, name: 'Smaller donors', amount: sums(k.small), to: k.small, group: [], does: 'pins' as const }] : []), ...(off.length ? [more(moreKey(k.id), off, num(off.length) + ' more')] : [])] };
    }), ...(hidden.length ? [more(moreKey(), hidden.flatMap(k => k.givers), num(hidden.length) + ' more kinds')] : [])];
  };

  // -- the elements --
  const flow = h('div', { class: 'nflow', 'aria-hidden': 'true' }), tags = h('div', { class: 'nflow ntags', 'aria-hidden': 'true' }), // both lie over every bubble
     field = h('div', { class: 'nfield' }), donors = h('section', { class: 'ndonors', 'aria-label': 'Donors' }, field);
  const about = h('div', { class: 'nabout' }), status = h('p', { class: 'hide', role: 'status' }), panel = h('aside', { class: 'panel', 'aria-label': 'Profile', tabindex: -1, hidden: true });
  const cells = new Map(people.map(p => [p.id, h('button', { type: 'button', class: 'nface p' + p.party, 'data-key': faceKey(p.id), 'aria-pressed': 'false', onclick: () => choose(faceKey(p.id)) }, portrait(p), h('small', null, ''))]));
  const parties = [...new Set(people.map(p => p.party))].sort();
  const groups = (['Statewide', 'House', 'Senate'] as const).flatMap(body => parties.map(party => ({ body, party, people: people.filter(p => p.body === body && p.party === party) }))).filter(x => x.people.length)
    .map(x => ({ ...x, grid: h('div', { class: 'ngrid' }) }));
  const wall = h('div', { class: 'nwall' }, groups.map(x => h('section', null, h('h2', null, x.body + ' ', h('span', null, x.body === 'Statewide' ? '' : partyWord(x.party) + 's')), x.grid)));
  const sorter = seg<Order>('Sort politicians by', [['money', 'Money'], ['name', 'Name']], order, v => { order = v; [...sorter.children].forEach((b, i) => b.setAttribute('aria-pressed', String((i === 0) === (v === 'money')))); paint(); });
  const elements = new Map<Key, HTMLElement>();
  let drawn = new Map<Key, Bubble>(), circles = new Map<Key, Circle>();

  // -- pointing --
  const focusOf = (key: Key): Focus => {
    const id = key.slice(key.indexOf(':') + 1), at = seenIn(), p = key.startsWith('p:') ? person.get(id) : undefined, b = drawn.get(key);
    if (p) {
      const from = [...givers.values()].filter(d => d.to.has(p.id)), gave = addUp([...from.map((d): [Key, Dollars] => [at(d), d.to.get(p.id)!]), ...(small?.has(p.id) ? [[opened.has(PEOPLE) ? SMALL_KEY : kindsShown().some(k => k.id === PEOPLE) ? kindKey(PEOPLE) : moreKey(), small.get(p.id)!] as [Key, Dollars]] : [])]);
      const best = from.sort((x, y) => y.to.get(p.id)! - x.to.get(p.id)!)[0];
      return { name: nameOf(p), text: `raised ${usdK(p.raised || 0)}. ` + (best ? `Largest donor: ${best.name}, ${usdK(best.to.get(p.id)!)}. The bubbles marked Gave paid them.` : 'None of the named donors gave to them.'), faces: null, bubbles: gave, word: 'Gave', entity: entityFor(p) };
    }
    if (!b) return { name: 'Everyone', text: `raised ${usdK(sums(raised))} ${since()}. Point at a donor to see who it paid.`, faces: null, bubbles: new Map(), word: 'Received', entity: null };
    const own = new Set(b.group.map(d => d.id)), paid = addUp(b.group.flatMap(d => [...d.paid]).filter(([to]) => !own.has(to)).map(([to, x]): [Key, Dollars] => [at(givers.get(to)!), x]));
    paid.delete(key);
    const one = b.group.length === 1 && key.startsWith('d:') ? b.group[0] : null, off = one?.beyond || [];
    return { name: b.name, faces: b.to, bubbles: paid, word: 'Received', entity: one ? { tag: 'name', id: one.id, name: one.name } : key.startsWith('k:') ? { tag: 'industry', id, name: b.name } : null,
      text: `gave ${usdK(b.amount)} to ${plural(b.to.size, 'politician')}.` + (key === SMALL_KEY ? ` They are ${num(g.small!.people)} people who each gave less than ${usd(g.small!.under)}.` : '') + (paid.size ? ` ${one ? 'It' : 'They'} also paid the bubbles marked Received, ${usdK(sums(paid))} in all.` : '') + (off.length ? ` ${paid.size ? 'And' : 'It also paid'} ${plural(off.length, 'name')} not shown here, most to ${off[0].name}, ${usdK(off[0].amount)}.` : '') };
  };
  const byRank = (amounts: Map<MemberId, Dollars>) => (a: Person, b: Person): number => (order === 'money' ? (amounts.get(b.id) || 0) - (amounts.get(a.id) || 0) || (raised.get(b.id) || 0) - (raised.get(a.id) || 0) : 0) || surname(a).localeCompare(surname(b)) || a.name.localeCompare(b.name);
  /** Everything that depends on what is pointed at: order, amounts and dimming of the faces, the glow, the words. */
  function paint(): void {
    const key = hover || pin, f = focusOf(key), amounts = f.faces || raised, me = key.startsWith('p:') ? key.slice(2) : '';
    wall.classList.toggle('aimed', !!f.faces || !!me);
    for (const [id, el] of cells) {
      const p = person.get(id)!, x = amounts.get(id) || 0;
      el.classList.toggle('lit', me ? id === me : x > 0); el.classList.toggle('me', id === me); el.setAttribute('aria-pressed', String(pin === faceKey(id)));
      const text = !f.faces && order === 'name' ? surname(p) : x ? usdK(x) : f.faces ? '–' : 'no total';
      el.lastElementChild!.textContent = text; el.title = `${nameOf(p)} (${p.party}): ${f.faces ? (x ? usdK(x) + ' from ' + f.name : 'nothing found from ' + f.name) : x ? usdK(x) + ' raised' : 'no total'}`; el.setAttribute('aria-label', el.title);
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
    about.replaceChildren(h('p', null, h('b', null, f.name), ' ', f.text), h('div', { class: 'acts' }, f.entity && key === pin ? h('button', { type: 'button', class: 'btn primary', onclick: () => profile(f.entity!) }, 'Profile') : null, pin && key === pin ? h('button', { type: 'button', class: 'btn', onclick: () => choose('') }, 'Clear') : null));
    tags.replaceChildren(...[...drawn].flatMap(([k, b]) => {
      const x = f.bubbles.get(k), c = circles.get(k)!;
      return k !== key && x == null ? [] : [h('b', { class: 'ntag' + (k === key || f.word === 'Gave' ? ' out' : ''), style: `left:${Math.min(field.clientWidth - 40, Math.max(40, c.x))}px;top:${c.y - c.r - (b.does === 'closes' ? 14 : 9)}px` }, k === key ? 'Giving' : f.word + ' ' + usdK(x!))];
    }));
    arrange(amounts); stream(f.word === 'Received' ? key : '', f.bubbles);
  }
  let streaming: { key: Key; at: Map<Key, Circle> } = { key: '', at: circles }, stops: { stop(): void }[] = [];
  /** Dots moving from the giver into each bubble it paid, so the direction is seen and not only read. Largest payments only; none when the reader prefers less motion. */
  function stream(key: Key, paid: Map<Key, Dollars>): void {
    if (streaming.key === key && streaming.at === circles) return;
    streaming = { key, at: circles };
    stops.forEach(s => s.stop()); stops = []; flow.replaceChildren();
    const a = circles.get(key), most = Math.max(0, ...paid.values());
    if (!a || !lib || still.matches) return;
    for (const [to, x] of [...paid].sort((p, q) => q[1] - p[1]).slice(0, 12)) {
      const b = circles.get(to), far = b ? Math.hypot(b.x - a.x, b.y - a.y) : 0;
      if (!b || !far) continue;
      const [ux, uy] = [(b.x - a.x) / far, (b.y - a.y) / far], wide = 5 + 5 * Math.sqrt(x / most), start = Math.min(a.r * 0.6, far), end = Math.max(start, far - b.r * 0.35), at = (d: number, o: number, u: number): number => o + u * d - wide / 2;
      for (let i = 0; i < 3; i++) {
        const dot = h('i', { style: `width:${wide.toFixed(1)}px;height:${wide.toFixed(1)}px;opacity:0` });
        flow.append(dot);
        stops.push(lib.animate(dot, { x: [at(start, a.x, ux), at(end, b.x - ux * far, ux)], y: [at(start, a.y, uy), at(end, b.y - uy * far, uy)], opacity: [0, 1, 1, 0] }, { duration: 1.5, delay: i * 0.5, repeat: Infinity, ease: 'easeInOut' }));
      }
    }
  }
  const spring = { type: 'spring', bounce: 0.12, duration: 0.55 } as const;
  /** Faces in their new order, each sliding from where it is now to its new place. */
  function arrange(amounts: Map<MemberId, Dollars>): void {
    const next = groups.map(x => [...x.people].sort(byRank(amounts)).map(p => cells.get(p.id)!)), same = next.every((els, i) => els.length === groups[i].grid.children.length && els.every((el, j) => groups[i].grid.children[j] === el));
    if (same) return;
    const holds = document.activeElement as HTMLElement | null, moves = !!lib && !still.matches && wall.isConnected, from = moves ? new Map(next.flat().map(el => [el, el.getBoundingClientRect()])) : null;
    next.forEach((els, i) => groups[i].grid.replaceChildren(...els));
    if (holds && holds !== document.activeElement && wall.contains(holds)) { quiet = performance.now() + 50; holds.focus({ preventScroll: true }); }
    if (!moves) return;
    const o = wall.getBoundingClientRect();
    const steps = next.flat().map(el => { const a = from!.get(el)!; return { el, dx: a.left - o.left - el.offsetLeft, dy: a.top - o.top - el.offsetTop }; });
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
    settle();
    const e = b && b.does !== 'pins' ? null : focusOf(pin).entity; // a group or a politician opens its profile at once; a kind opens its bubble
    if (pin && e) profile(e); else if (!b || b.does !== 'adds') { turn++; panel.hidden = true; }
    status.textContent = b?.does === 'adds' ? 'More names shown.' : b?.does === 'opens' ? b.name + ' opened.' : pin ? about.firstElementChild!.textContent! : '';
  }
  const seenPinned = (): boolean => pin === SMALL_KEY ? opened.has(PEOPLE) : !pin.startsWith('d:') || !!givers.get(pin.slice(2)) && seenIn()(givers.get(pin.slice(2))!) === pin;
  const settle = (): void => { paint(); history.replaceState(null, '', moneyHref(pin.startsWith('k:') ? INDUSTRY + pin.slice(2) : pin === SMALL_KEY ? INDUSTRY + PEOPLE : pin.slice(2))); }; // the address follows what is chosen, without a new visit
  /** Open what must be open for a name to be seen, and choose it. False when it has no place here. */
  function reveal(id: string): boolean {
    const p = person.get(id) || personOf(id), n = net!.graph.nodes[net!.byId.get(id) ?? -1], up = Object.entries(counted).find(([, cs]) => cs.some(c => c.id === id))?.[0], d = givers.get(id) || givers.get(up || '') || givers.get(n?.funder_id || '');
    if (p) { hover = ''; pin = faceKey(p.id); settle(); return true; }
    if (!d) return false;
    const at = kinds.findIndex(k => k.id === d.kind);
    shownKinds = Math.max(shownKinds, at + 1); opened.set(d.kind, Math.max(opened.get(d.kind) || FIRST, kinds[at].givers.indexOf(d) + 1));
    hover = ''; pin = giverKey(d.id); draw(); settle();
    elements.get(pin)?.scrollIntoView({ block: 'nearest' });
    return true;
  }

  // -- the bubbles --
  const label = (b: Bubble): string => `${b.name}: ${usdK(b.amount)} to ${plural(b.to.size, 'politician')}` + (b.does === 'opens' ? `, ${plural(kinds.find(k => kindKey(k.id) === b.key)!.donors, 'donor')}` : '');
  function draw(): void {
    const now = bubbles(), flat_ = now.flatMap(b => [b, ...(b.inside || [])]), least = donors.clientWidth < 460 ? 25 : 30, space = { w: field.clientWidth, h: Math.max(donors.clientHeight - 32, 400) }; // 32: room for a glow at the edges
    if (space.w <= 0) return;
    const holder = new Map(now.flatMap(b => (b.inside || []).map((c): [Key, Key] => [c.key, b.key]))), before = circles, holds = (document.activeElement as HTMLElement | null)?.dataset.key;
    const placed = nest(now, space, least);
    circles = placed.circles; drawn = new Map(flat_.map(b => [b.key, b])); field.style.height = placed.height + 'px';
    for (const [key, el] of [...elements]) if (!drawn.has(key)) { elements.delete(key); el.inert = true; if (lib && !still.matches) lib.animate(el, { opacity: 0, scale: 0.4 }, { duration: 0.18 }).then(() => el.remove()); else el.remove(); }
    for (const b of flat_) {
      const had = elements.get(b.key), el = had || h('button', { type: 'button', 'data-key': b.key, onclick: () => choose(b.key) }, h('span', null, h('b', null, ''), h('small', { class: 'mono' }, ''), h('i', null, '')));
      const c = circles.get(b.key)!, start = before.get(holder.get(b.key) || '') || c, to = { x: c.x - c.r, y: c.y - c.r, width: 2 * c.r, height: 2 * c.r };
      elements.set(b.key, el);
      el.className = 'nbubble ' + b.does + (b.key === SMALL_KEY ? ' rest' : '') + (c.r < 34 ? ' small' : '');
      el.title = label(b); el.setAttribute('aria-label', label(b)); if (b.does === 'opens' || b.does === 'closes') el.setAttribute('aria-expanded', String(b.does === 'closes'));
      el.querySelector('b')!.textContent = b.name; el.querySelector('i')!.textContent = b.does === 'opens' && c.r >= 40 ? plural(kinds.find(k => kindKey(k.id) === b.key)!.donors, 'donor') : '';
      el.style.background = b.does === 'closes' ? '' : tint(sums(new Map([...b.to].filter(([id]) => person.get(id)?.party === 'D'))), b.amount);
      el.style.fontSize = Math.max(b.does === 'opens' ? 7.5 : 8, Math.min(20, Math.max(10, c.r / 4.6), 1.8 * (c.r - (b.does === 'opens' ? 6 : 0)) / (0.62 * Math.max(...b.name.split(/[\s-]+/).map(w => w.length))))).toFixed(1) + 'px';
      if (!lib || still.matches || !before.size) Object.assign(el.style, { transform: `translate(${to.x}px, ${to.y}px)`, width: to.width + 'px', height: to.height + 'px' });
      if (lib && before.size && !still.matches) lib.animate(el, had ? to : { x: [start.x - 6, to.x], y: [start.y - 6, to.y], width: [12, to.width], height: [12, to.height], opacity: [0, 1] }, spring);
      else if (lib) lib.animate(el, to, { duration: 0 });
    }
    // An opened bubble comes before what it holds, so the page reads in order and the names lie on top.
    field.replaceChildren(...flat_.map(b => elements.get(b.key)!), ...[...field.children].filter(el => (el as HTMLElement).inert), flow, tags);
    quiet = performance.now() + 500; // bubbles sliding under a still pointer are not being pointed at
    if (holds) elements.get(holds)?.focus({ preventScroll: true });
  }
  function size(): void {
    const narrow = matchMedia('(max-width: 900px)').matches, room = { w: groups[0].grid.clientWidth, h: narrow ? Math.max(280, innerHeight * 0.44) : wall.clientHeight };
    const cell = fitCell(groups.map(x => x.people.length), room, narrow ? 5 : 28, c => c >= 30 ? 14 : 0);
    wall.style.setProperty('--cell', cell + 'px'); wall.classList.toggle('bare', cell < 30);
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
    const view = await (e.tag === 'member' ? memberProfile(e.m, net!, '', open) : e.tag === 'statewide' ? statewideProfile(e.p, net!, '', open, personOf) : e.tag === 'name' ? nameProfile(e.id, e.name, net!, '', open, personOf, [...(givers.get(e.id)?.to || [])].map(([id, x]): Listed => ({ id, name: nameOf(person.get(id)!), total: x, person: person.get(id) })).sort((a, b) => b.total - a.total)) : Promise.resolve(industryProfile(e, g, wide))).catch((): Kid => h('p', null, 'The profile could not be loaded. Close this and try again.'));
    if (mine !== turn) return; // another name was picked while this one loaded
    panel.replaceChildren(closer(), ...flat(view)); panel.scrollTop = 0; panel.focus({ preventScroll: true });
  }
  const closer = (): HTMLElement => h('button', { type: 'button', class: 'x close', 'aria-label': 'Close the profile', onclick: close }, '×');
  const close = (): void => { turn++; panel.hidden = true; (elements.get(pin) || cells.get(pin.slice(2)))?.focus({ preventScroll: true }); };

  const keyAt = (e: Event): Key => (e.target as Element).closest<HTMLElement>('[data-key]')?.dataset.key || '';
  const body = h('div', { class: 'money' }, h('header', { class: 'nhead' }, h('div', null, h('h1', { tabindex: -1 }, 'New Money'), h('p', { class: 'sub' }, 'Donors, and everyone in office they gave to. Open a kind of donor to see who is in it.')),
      nameBox('money-find', 'Find a donor or a politician', net, undefined, n => { if (!n) return; if (reveal(n.id)) profile(focusOf(pin).entity!); else { choose(''); profile({ tag: 'name', id: n.id, name: n.name }); } })),
    donors, h('section', { class: 'npeople', 'aria-label': 'Politicians' }, h('div', { class: 'nbar' }, about, h('div', { class: 'nsort' }, h('span', { 'aria-hidden': 'true' }, 'Sort by'), sorter)), wall), panel, status);
  for (const pane of [field, wall]) {
    pane.addEventListener('pointerover', e => { if ((e as PointerEvent).pointerType === 'mouse' && performance.now() > quiet) aim(keyAt(e)); });
    pane.addEventListener('pointermove', e => { if ((e as PointerEvent).pointerType === 'mouse' && performance.now() > quiet && !hover) aim(keyAt(e)); });
    pane.addEventListener('pointerleave', () => aim(''));
    pane.addEventListener('focusin', e => { if (performance.now() > quiet && (e.target as Element).matches(':focus-visible')) aim(keyAt(e)); });
    pane.addEventListener('focusout', () => aim(''));
  }
  body.addEventListener('keydown', e => { if (e.key !== 'Escape' || (e.target as Element).closest('.namebox')) return; if (!panel.hidden) close(); else if (pin) choose(''); });
  let seen = '';
  const watch = new ResizeObserver(() => {
    const now = [donors.clientWidth, donors.clientHeight, wall.clientWidth, matchMedia('(max-width: 900px)').matches ? '' : wall.clientHeight].join();
    if (!donors.clientWidth) stream('', new Map()); // the page was left: nothing keeps moving
    if (!donors.clientWidth || now === seen) return;
    const first = !seen;
    seen = now; size();
    if (!first) { draw(); paint(); return; }
    draw();
    const missing = arg && (arg.startsWith(INDUSTRY) ? !kinds.some(k => k.id === arg.slice(INDUSTRY.length)) : !reveal(arg)); // an address may name a kind, a donor or a politician
    if (arg.startsWith(INDUSTRY) && !missing) { const id = arg.slice(INDUSTRY.length); shownKinds = Math.max(shownKinds, kinds.findIndex(k => k.id === id) + 1); draw(); choose(kindKey(id)); }
    paint();
    if (missing) about.prepend(h('p', null, 'That name has no place on this page, so here is everyone.'));
  });
  watch.observe(donors); watch.observe(wall); // not the page: a profile opening beside them changes only these
  return { title: 'New Money', wide: true, body: h('div', null, body, h('div', { class: 'nfoot' }, h('p', { class: 'wkey' }, h('i', { class: 'nkind', 'aria-hidden': 'true' }), h('span', null, 'A kind of donor: click to open it'), h('i', { class: 'ngroup', 'aria-hidden': 'true' }), h('span', null, 'One donor: click for its profile')), h('p', { class: 'wkey' }, h('span', null, 'Money went to Republicans'), h('i', { 'aria-hidden': 'true' }), h('span', null, 'to Democrats')), h('p', { class: 'wkey' }, h('b', { class: 'ntag out' }, 'Giving'), h('span', null, 'money going out'), h('b', { class: 'ntag' }, 'Received'), h('span', null, 'money coming in; a brighter glow is more')),
    h('p', { class: 'sub' }, 'A bubble’s area is its dollars; the smallest are drawn larger so they can be read and tapped. ' + smallNote(g) + ' Some groups are counted together with their own PAC. Payments between bubbles are counted where two names total ' + usd(net.graph.floor) + ' or more. ' + NOTE + ' Kinds are what each group openly is, set by AI raters and mostly not checked by a person. Only people who won their seat are shown; ', link(govHref('politicians'), 'the others are here'), '.'), sourcePayments(net.graph))) };
}
