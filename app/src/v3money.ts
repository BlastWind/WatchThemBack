// New Money: one page to follow money between groups and on to the politicians: every member, and candidates for Governor, Lieutenant Governor and Attorney General. All are always on the page, lit when the
// picture's money reaches them; groups come a few at a time. A click opens a profile beside the picture; "Follow the money" puts
// that name in the centre. Where the boxes and bands go: v3flow.ts. Each band is one payment total, never a donor's dollars traced through a committee.
import { h, s, flat, initials, db, get, news, newsList, usd, usdK, pct, num, plural, cap, share, shares, bar, face, mark, title, partyChip, partyWord, kindsBar, fundedBy, familyLine, track, link, out, here, evidence,
  govHref, memberHref, politicianHref, funderHref, sourceVotes, type FunderPage, type Kid, type Member, type View } from './v3lib.js';
import { network, nameBox, kindOf, sourcePayments, NOTE, type NodePage, type Row as PaidRow } from './v3paths.js';
import { evidenceView } from './v3web.js';
import { resolveNodes, step, type Dollars, type GraphNode, type Net, type NodeId } from './v3graph.js';
import { addUp, around, byName, bands, faceKey, heightFor, place, top, HEAD, type Box, type Key, type Link, type MemberId, type Payment, type Row, type Scene } from './v3flow.js';

type IndustryId = string;
interface GiftsDTO { members: MemberId[]; gifts: Record<NodeId, [member: number, amount: Dollars][]>; industries?: Record<IndustryId, string>; industry?: Record<NodeId, IndustryId>;
  statewide?: StatewideDTO[]; gave?: Record<NodeId, [statewide: number, amount: Dollars][]>; extra?: [NodeId, string, string][] }
type Run = [office: string, cycle: string, result: string, votes: number | null, source: string];
type StatewideDTO = [id: string, name: string, party: string, raised: Dollars, runs: Run[], acts: Record<string, number>];
/** Someone who ran for Governor, Lieutenant Governor or Attorney General. */
interface Statewide { id: string; name: string; party: string; body: 'Statewide'; raised: Dollars; runs: Run[]; acts: Record<string, number> }
/** Whoever has a face on the wall. */
type Person = Member | Statewide;
type Donor = [id: NodeId, name: string, kind: string];
/** What a click opens. */
type Entity = { tag: 'member'; m: Member } | { tag: 'statewide'; p: Statewide } | { tag: 'name'; id: NodeId; name: string } | { tag: 'industry'; id: IndustryId; name: string };
type Shown = (first: (col: string) => number) => Scene;
interface Picture { name: string; lede: Kid; scene: Shown; open: Entity | null; politician?: boolean }

const FIRST = 10, MORE = 15, INDUSTRY = 'industry-';
const moneyHref = (id = ''): string => govHref('money' + (id ? '/' + encodeURIComponent(id) : ''));
const go = (id: string): void => { location.hash = moneyHref(id); };
const since = (): string => 'since ' + db.site.period.from.slice(0, 4);
const groupKey = (m: Person): Key => 'g:' + m.body + '-' + m.party;

// ---- the donors by industry, for the first two pictures ----
const OTHER: Record<string, [IndustryId, string]> = { individual: ['people', 'People'], 'political committee': ['committees', 'Political committees'] };
const NONE: [IndustryId, string] = ['none', 'Not labelled by us'];
const industryOf = (g: GiftsDTO, f: Donor): [IndustryId, string] => { const id = g.industry?.[f[0]]; return id && g.industries?.[id] ? [id, g.industries[id]] : OTHER[f[2]] || NONE; };
const statewideOf = (g: GiftsDTO): Statewide[] => (g.statewide || []).map(([id, name, party, raised, runs, acts]) => ({ id, name, party: party === 'D' || party === 'R' ? party : 'I', body: 'Statewide', raised, runs, acts }));
const donorsOf = (g: GiftsDTO): Donor[] => [...db.site.funders.map((f): Donor => [f[0], f[1], f[2]]), ...(g.extra || [])];
const giftsOf = (g: GiftsDTO, wide: Statewide[], f: Donor): [Person, Dollars][] => [
  ...(g.gifts[f[0]] || []).flatMap(([i, x]): [Person, Dollars][] => { const m = db.member.get(g.members[i]); return m ? [[m, x]] : []; }), ...(g.gave?.[f[0]] || []).map(([i, x]): [Person, Dollars] => [wide[i], x])];
const total = (xs: [unknown, Dollars][]): Dollars => xs.reduce((a, [, x]) => a + x, 0);

/** `drawn`: the politicians with a payment large enough to be in the network; the others have no face, so no band. */
function everyone(g: GiftsDTO, wide: Statewide[], drawn: Set<string>): Picture {
  const known = donorsOf(g).map(f => ({ of: industryOf(g, f), to: giftsOf(g, wide, f).filter(([m]) => m.body !== 'Statewide' || drawn.has(m.id)) })), named = addUp(known.flatMap(r => r.to.map(([m, x]): [MemberId, Dollars] => [m.id, x])));
  // A donor has a file only when it is one of somebody's 25 largest. What everyone else gave is one row, so the picture adds up to what was raised.
  const left = [...db.site.members, ...wide.filter(p => drawn.has(p.id))].map((m): [Person, Dollars] => [m, (m.raised || 0) - (named.get(m.id) || 0)]).filter(([, x]) => x >= 100); // less is rounding
  const rows = [...known, { of: ['', 'All other donors'] as [IndustryId, string], to: left }], name = new Map(rows.map(r => r.of)), idOf = (of: IndustryId): string => of && INDUSTRY + of;
  const donors = addUp(rows.map(r => [r.of[0], 1])), sums = addUp(rows.map(r => [r.of[0], total(r.to)]));
  const payments = [...sums].map(([id, amount]): Payment => ({ id: idOf(id), name: name.get(id)!, note: id ? plural(donors.get(id)!, 'donor') : 'outside every top 25', amount }));
  const lit = addUp(rows.flatMap(r => r.to.map(([m, x]): [MemberId, Dollars] => [m.id, x])));
  return { name: '', open: null, lede: 'What kinds of donor gave to the ' + db.site.members.length + ' members and to candidates for Governor, Lieutenant Governor and Attorney General, ' + since() + '. Pick one to see its donors.', scene: first => {
    const kinds = top('kind', payments, first('kind')), keyOf = new Map(kinds.filter(r => r.kind === 'name').map(r => [r.id, r.key]));
    const pairs = addUp(rows.flatMap(r => r.to.map(([m, x]): [string, Dollars] => [(keyOf.get(idOf(r.of[0])) || 'kind:rest') + '\n' + groupKey(m), x])));
    return { cols: [{ id: 'kind', title: 'Kinds of donor', rows: kinds }], links: [...pairs].map(([k, amount]): Link => { const [from, to] = k.split('\n'); return { from, to, amount }; }), lit, via: new Map() };
  } };
}
/** The committees whose gifts an older merge still counts under a funder's id (data/money/join_names/METHOD.md). */
type Counted = Record<NodeId, { id: NodeId; name: string }[]>;
function industry(g: GiftsDTO, wide: Statewide[], counted: Counted, net: Net, id: IndustryId): Picture | null {
  const mine = donorsOf(g).filter(f => industryOf(g, f)[0] === id), name = mine.length ? industryOf(g, mine[0])[1] : '';
  if (!name) return null;
  const to = new Map(mine.map(f => [f[0], giftsOf(g, wide, f)])), lit = addUp([...to.values()].flat().map(([m, x]): [MemberId, Dollars] => [m.id, x]));
  const payments = mine.map((f): Payment => ({ id: f[0], name: f[1], note: (net.byId.has(f[0]) && counted[f[0]]?.length ? 'with its PAC · ' : '') + 'to ' + plural(to.get(f[0])!.length, 'politician'), amount: total(to.get(f[0])!) }));
  return { name, open: { tag: 'industry', id, name }, lede: 'Its donors, and the politicians they paid directly. Pick a donor to read about it.', scene: first => {
    const donors = top('donor', payments, first('donor'));
    const shown = new Set(donors.map(r => r.id)), rest = addUp(mine.filter(f => !shown.has(f[0])).flatMap(f => to.get(f[0])!.map(([m, x]): [MemberId, Dollars] => [m.id, x])));
    return { cols: [{ id: 'donor', title: 'Donors', rows: donors }], lit, via: new Map(), links: [
      ...donors.filter(r => r.kind === 'name').flatMap(r => to.get(r.id)!.map(([m, amount]) => ({ from: r.key, to: faceKey(m.id), amount }))), ...[...rest].map(([m, amount]) => ({ from: 'donor:rest', to: faceKey(m), amount }))] };
  } };
}

// ---- one name in the centre ----
const RAN: Record<string, string> = { won: 'elected', 'election not held yet': 'running for', 'not on a ballot found by us': 'filed to run for' };
/** 'Elected Governor, 2025': the latest race that was held, a win first. */
const ranFor = (p: Statewide): string => { const [office, cycle, result] = p.runs[0]; return cap(RAN[result] || 'ran for') + ' ' + office + ', ' + cycle.slice(0, 4); };
const entityFor = (p: Person): Entity => p.body === 'Statewide' ? { tag: 'statewide', p } : { tag: 'member', m: p };
const idOf = (e: Entity): string => e.tag === 'member' ? e.m.id : e.tag === 'statewide' ? e.p.id : e.tag === 'industry' ? INDUSTRY + e.id : e.id;
const portrait = (p: Person): HTMLElement => p.body === 'Statewide' ? h('span', { class: 'face p' + p.party, role: 'img', 'aria-label': p.name }, h('span', { 'aria-hidden': 'true' }, initials(p.name))) : face(p, { link: false });
const pageOf = (id: NodeId): Promise<NodePage | null> => get<NodePage>('network/node/' + encodeURIComponent(id)).catch(() => null);
const payments = (rows: PaidRow[]): Payment[] => rows.map(r => ({ id: r.id, name: r.name, note: plural(r.gifts, 'payment'), amount: r.total }));
async function centred(net: Net, wide: Statewide[], arg: string): Promise<Picture | null> {
  const found = resolveNodes(net, arg), who: Person | undefined = db.member.get(arg) || db.member.get(found[0]?.member_id || '') || wide.find(p => p.id === arg || p.id === found[0]?.politician_id);
  const nodes = who ? resolveNodes(net, who.id) : found.slice(0, 1); // a politician may have several committees: all of them are the centre
  const pages = (await Promise.all(nodes.map(n => pageOf(n.id)))).filter((p): p is NodePage => !!p);
  if (!pages.length) return null;
  const n = nodes[0], politician = !!who || !!n.politician_id || n.ctype === 'candidate', name = who ? who.name : n.name, small = pages.reduce((a, p) => a + p.in.individuals_small, 0);
  const paidIn = [...payments(byName(pages.flatMap(p => p.in.rows))), ...(small > 0 ? [{ id: '', name: 'Smaller gifts from people', note: 'added together', amount: small }] : [])];
  const centre = { ids: nodes.map(x => x.id), name, note: who ? partyWord(who.party) + ' · ' + (who.body === 'Statewide' ? ranFor(who) : who.body + ' ' + who.district) : kindOf(n), politician, paidIn, paidOut: payments(byName(pages.flatMap(p => p.out.rows))) };
  return { name, politician, open: who ? entityFor(who) : { tag: 'name', id: n.id, name }, scene: first => around(net, centre, new Set([...db.member.keys(), ...wide.map(p => p.id)]), first),
    lede: politician ? 'Who paid their campaign, and who paid those. Lit faces are politicians their campaign paid.' : 'Who paid it, whom it paid, and the politicians at the end. Faint faces with a dashed ring were paid by a committee it paid.' };
}

// ---- the profile beside the picture ----
type Listed = { id: NodeId; name: string; total: Dollars; person?: Person };
const list = (heading: string, rows: Listed[], open: (e: Entity) => void): Kid => rows.length ? [h('h3', null, heading), h('ol', { class: 'recips' }, rows.slice(0, 6).map(r => {
  const m = r.person;
  return h('li', null, m ? portrait(m) : mark(r.name), h('span', { class: 'grow' }, h('span', { class: 'line' }, h('button', { type: 'button', class: 'as-link', onclick: () => open(m ? entityFor(m) : { tag: 'name', id: r.id, name: r.name }) }, r.name), h('span', { class: 'mono' }, usd(r.total))), bar(r.total, rows[0].total)));
}))] : null;
type PersonOf = (id: NodeId) => Person | undefined;
const nameOf = (p: Person): string => p.body === 'Statewide' ? p.name : title(p);
const follow = (id: string, centre: string): Kid => id === centre ? null : h('button', { type: 'button', class: 'btn primary', onclick: () => go(id) }, 'Follow the money');

const committeesOf = (): Promise<Counted> => get<Counted>('network/funded_by').catch(() => ({}));
async function memberProfile(m: Member, net: Net, centre: string, open: (e: Entity) => void): Promise<Kid> {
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
async function statewideProfile(p: Statewide, net: Net, centre: string, open: (e: Entity) => void, personOf: PersonOf): Promise<Kid> {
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
async function nameProfile(id: NodeId, name: string, net: Net, centre: string, open: (e: Entity) => void, personOf: PersonOf): Promise<Kid> {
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
    fid && file ? evidenceView(file.funders?.[fid]) : null, h('h3', null, 'In the news'), newsList(said.slice(0, 5), name),
    fid ? h('p', null, link(funderHref(fid), 'See it in the old money web')) : null];
}
const industryProfile = (e: { id: IndustryId; name: string }, g: GiftsDTO, wide: Statewide[], centre: string): Kid => {
  const mine = donorsOf(g).filter(f => industryOf(g, f)[0] === e.id), given = mine.flatMap(f => giftsOf(g, wide, f)), byParty = [...addUp(given.map(([m, x]) => [m.party, x]))].sort((a, b) => b[1] - a[1]);
  return [h('header', { class: 'phead' }, mark(e.name), h('div', null, h('h2', null, e.name), h('p', null, plural(mine.length, 'donor')))), h('p', { class: 'big mono' }, usd(total(given))), h('p', { class: 'sub' }, 'given directly to members and statewide candidates, ' + since() + '. Only donors among some politician\'s 25 largest are counted.'),
    h('p', { class: 'acts' }, follow(INDUSTRY + e.id, centre)), h('ul', { class: 'recips' }, byParty.map(([p, x]) => h('li', null, h('span', { class: 'grow' }, h('span', { class: 'line' }, partyWord(p) + 's', h('span', { class: 'mono' }, usd(x))), bar(x, byParty[0][1], 'p' + p))))),
    h('p', { class: 'sub' }, e.id === NONE[0] ? 'We found no page that says what these donors are.' : e.id in { people: 1, committees: 1 } ? 'Grouped by how the state files them.' : 'Labelled by what each group openly is, not by who funds it. Two AI raters agreed or the site\'s editor decided; most labels have not been checked by a person.')];
};
const welcome = (): Kid => [h('h2', null, 'Follow the money'), h('p', { class: 'sub' }, 'Pick a name or a face to read about it here. “Follow the money” then puts it in the centre, with who paid it on the left and whom it paid on the right.'),
  h('p', { class: 'sub' }, NOTE + ' So every band shows one payment total, and none runs through a committee.')];

// ---- the page ----
let trail: { id: NodeId; name: string }[] = [];
/** `fresh`: the reader came from another part of the site, so a new trail starts. */
export async function money(arg: string, fresh: boolean): Promise<View> {
  const gov = here.gov, [net, g, counted] = await Promise.all([network(), get<GiftsDTO>('v3-gifts'), committeesOf()]);
  if (!net) return { title: 'New Money', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'New Money'), h('p', { class: 'lede' }, 'The payments between committees have not been built for this government yet, or could not be loaded.')) };
  const wide = statewideOf(g), drawn = new Set(net.graph.nodes.map(n => n.politician_id)), people = [...wide.filter(p => drawn.has(p.id)), ...db.site.members];
  const drawnWide = people.length - db.site.members.length;
  const personOf: PersonOf = id => { const n = net.graph.nodes[net.byId.get(id) ?? -1]; return n && (db.member.get(n.member_id) || wide.find(p => p.id === n.politician_id)); };
  const found = !arg ? everyone(g, wide, drawn) : arg.startsWith(INDUSTRY) ? industry(g, wide, counted, net, arg.slice(INDUSTRY.length)) : await centred(net, wide, arg), pic = found || everyone(g, wide, drawn);
  trail = !arg || !found || here.gov !== gov ? [] : step(trail, { id: arg, name: pic.name }, fresh);

  const extra = new Map<string, number>(), first = (col: string): number => FIRST + (extra.get(col) || 0);
  const svg = s('svg', { class: 'mbands', 'aria-hidden': 'true' }), columns = h('div', { class: 'mcols' }), panel = h('aside', { class: 'panel', 'aria-label': 'Profile', tabindex: -1 }), status = h('p', { class: 'hide', role: 'status' });
  const faces = new Map(people.map(m => [m.id, h('button', { type: 'button', class: 'mface p' + m.party, 'data-key': faceKey(m.id), onclick: () => open(entityFor(m)) }, portrait(m))]));
  const parties = [...new Set(people.map(m => m.party))].sort(), byDistrict = (a: Person, b: Person): number => a.body === 'Statewide' || b.body === 'Statewide' ? 0 : Number(a.district) - Number(b.district); // statewide: as built, winners first
  const wall = h('div', { class: 'mwall', 'aria-label': 'Politicians', role: 'group' }, (['Statewide', 'House', 'Senate'] as const).flatMap(body => parties.map(p => {
    const those = people.filter(m => m.body === body && m.party === p).sort(byDistrict);
    return those.length ? h('section', { class: 'p' + p, 'data-key': 'g:' + body + '-' + p }, h('h2', null, body + ' ' + partyWord(p) + 's'), h('div', null, those.map(m => faces.get(m.id)!))) : null;
  })));
  const faceParty = new Map(people.map(m => [faceKey(m.id), m.party]));
  const canvas = h('div', { class: 'mcanvas' }, svg, columns, wall);
  let scene = pic.scene(first), picked: Key = '', turn = 0;

  const isPicked = (e: Entity, r: Row): boolean => e.tag === 'member' || e.tag === 'statewide' ? personOf(r.id)?.id === idOf(e) : r.id === idOf(e);
  async function open(e: Entity, byReader = true): Promise<void> {
    const mine = ++turn;
    picked = e.tag === 'member' || e.tag === 'statewide' ? faceKey(idOf(e)) : scene.cols.flatMap(c => c.rows).find(r => isPicked(e, r))?.key || '';
    paintPicked();
    const view = e.tag === 'member' ? await memberProfile(e.m, net!, arg, open) : e.tag === 'statewide' ? await statewideProfile(e.p, net!, arg, open, personOf) : e.tag === 'name' ? await nameProfile(e.id, e.name, net!, arg, open, personOf) : industryProfile(e, g, wide, arg);
    if (mine !== turn) return; // another name was picked while this one loaded
    panel.replaceChildren(h('button', { type: 'button', class: 'x close', 'aria-label': 'Close the profile', onclick: close }, '×'), ...flat(view));
    panel.scrollTop = 0;
    panel.classList.toggle('up', byReader); // on a phone the panel is a sheet, raised only when asked for
    if (byReader) panel.focus({ preventScroll: true });
  }
  const close = (): void => { panel.classList.remove('up'); canvas.querySelector<HTMLElement>(`button[data-key="${CSS.escape(picked)}"]`)?.focus({ preventScroll: true }); };
  const paintPicked = (): void => canvas.querySelectorAll<HTMLElement>('button[data-key]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.key === picked)));
  const entityOf = (r: Row): Entity | null => {
    const p = personOf(r.id);
    return r.key === 'me' ? pic.open : p ? entityFor(p) : r.id.startsWith(INDUSTRY) ? { tag: 'industry', id: r.id.slice(INDUSTRY.length), name: r.name } : r.id ? { tag: 'name', id: r.id, name: r.name } : null;
  };
  const grow = (col: string): void => { extra.set(col, (extra.get(col) || 0) + MORE); draw(); status.textContent = 'More names shown.'; columns.querySelector<HTMLElement>(`[data-col="${col}"] li:nth-child(${first(col) - MORE + 1}) button`)?.focus({ preventScroll: true }); };
  const rowView = (col: string, r: Row): HTMLElement => {
    const e = entityOf(r), inner = [h('b', null, r.name), h('small', null, h('span', { class: 'mono' }, r.key === 'me' ? '' : usdK(r.amount)), r.note ? (r.key === 'me' ? '' : ' · ') + r.note : '')];
    return h('li', { class: r.key === 'me' ? 'me' : r.kind, 'data-row': r.key }, r.kind === 'rest' ? h('button', { type: 'button', 'data-key': r.key, onclick: () => grow(col) }, inner)
      : e ? h('button', { type: 'button', 'data-key': r.key, title: r.name, onclick: () => open(e), ondblclick: () => go(idOf(e)) }, inner) : h('div', { 'data-key': r.key }, inner));
  };
  /** The words and faces; where they go is layout()'s. */
  function draw(): void {
    scene = pic.scene(first);
    columns.replaceChildren(...scene.cols.map(c => h('section', { class: 'mcol', 'data-col': c.id }, h('h2', null, c.title), c.rows.length ? h('ol', null, c.rows.map(r => rowView(c.id, r))) : h('p', { class: 'sub' }, c.id === 'in' && !pic.politician ? 'We matched no Virginia filing of its own donors.' : 'None found by us.'))));
    for (const m of people) {
      const got = scene.lit.get(m.id), via = scene.via.get(m.id), el = faces.get(m.id)!, me = !!pic.open && idOf(pic.open) === m.id;
      const said = nameOf(m) + ' (' + m.party + (m.body === 'Statewide' ? ', ' + ranFor(m) : '') + ')' + (me ? ', in the centre' : got ? ', ' + usdK(got) : via ? ', paid by a committee it paid' : ', no payment found');
      el.className = 'mface p' + m.party + (me ? ' me' : got ? ' lit' : via ? ' via' : '');
      el.setAttribute('aria-label', said); el.dataset.tip = said;
    }
    paintPicked(); layout();
  }
  /** Boxes and bands for the room there is. On a narrow screen the stylesheet stacks plain lists and there are no bands. */
  function layout(): void {
    const wide = getComputedStyle(svg).display !== 'none', rows = [...columns.querySelectorAll<HTMLElement>('[data-row]')];
    canvas.style.height = '';
    if (!wide) { rows.forEach(r => { r.style.cssText = ''; }); return; }
    const height = heightFor(scene.cols, Math.max(canvas.clientHeight, wall.offsetHeight)), { boxes, scale } = place(scene.cols, height);
    canvas.style.height = height + 'px';
    rows.forEach(r => { const b = boxes.get(r.dataset.row!)!; r.style.cssText = `top:${b.y.toFixed(1)}px;height:${b.h.toFixed(1)}px`; });
    const o = canvas.getBoundingClientRect(), rect = (el: Element): DOMRect => el.getBoundingClientRect();
    const ends = [...wall.querySelectorAll<HTMLElement>('[data-key]')].map((el): [Key, Box, number] => { const r = rect(el); return [el.dataset.key!, { y: r.top - o.top, h: r.height }, r.left - o.left]; });
    const all = new Map([...boxes, ...ends.map(([k, b]): [Key, Box] => [k, b])]), left = new Map(ends.map(([k, , x]) => [k, x])), right = new Map<Key, number>();
    rows.forEach(r => { const b = rect(r); left.set(r.dataset.row!, b.left - o.left); right.set(r.dataset.row!, b.right - o.left); });
    svg.setAttribute('viewBox', `0 0 ${o.width} ${height}`);
    svg.replaceChildren(...bands(scene.links, all, scale).map(b => {
      const x1 = right.get(b.from)! + 3, x2 = left.get(b.to)! - 3, mid = (x1 + x2) / 2, thick = (x: number): number => Math.max(1, x); // a small payment still shows as a hairline
      const [h1, h2] = [thick(b.h1), thick(b.h2)], party = faceParty.get(b.to) || /^g:.*-(.+)$/.exec(b.to)?.[1];
      return s('path', { class: 'mband' + (party ? ' p' + party : ''), 'data-from': b.from, 'data-to': b.to, d: `M${x1} ${b.y1}C${mid} ${b.y1} ${mid} ${b.y2} ${x2} ${b.y2}V${b.y2 + h2}C${mid} ${b.y2 + h2} ${mid} ${b.y1 + h1} ${x1} ${b.y1 + h1}Z` });
    }));
  }
  /** Pointing at a name keeps its own bands and quiets the rest. */
  const point = (e: Event): void => {
    const key = (e.target as Element).closest<HTMLElement>('[data-key]')?.dataset.key || '', on = !!key && (e.type === 'pointerover' || e.type === 'focusin');
    canvas.classList.toggle('pointing', on);
    svg.querySelectorAll<SVGElement>('path').forEach(p => p.classList.toggle('hot', on && (p.dataset.from === key || p.dataset.to === key)));
  };
  for (const kind of ['pointerover', 'pointerout', 'focusin', 'focusout']) canvas.addEventListener(kind, point);
  let seen = 0;
  new ResizeObserver(() => { if (canvas.clientWidth && canvas.clientWidth !== seen) { seen = canvas.clientWidth; layout(); } }).observe(canvas);

  const crumbs = trail.length ? h('nav', { class: 'crumbs', 'aria-label': 'Steps taken' }, link(moneyHref(), 'All donors'), trail.map((t, i) => [h('span', { 'aria-hidden': 'true' }, '/'), i === trail.length - 1 ? h('b', { 'aria-current': 'page' }, t.name) : link(moneyHref(t.id), t.name)])) : null;
  draw();
  if (pic.open) open(pic.open, false); else panel.replaceChildren(...flat(welcome()));
  return { title: (pic.name ? pic.name + ': ' : '') + 'New Money', wide: true, body: h('div', { class: 'money' }, h('section', { class: 'mstage', 'aria-label': 'Payments' },
    h('header', { class: 'mhead' }, h('div', null, crumbs, h('h1', { tabindex: -1 }, pic.name || 'New Money'), h('p', { class: 'sub' }, found ? pic.lede : 'No payment to or from that name was found by us, so here is everyone.')),
      nameBox('money-find', 'Find a group or a person', net, undefined, n => { if (n) go(personOf(n.id)?.id || n.id); })),
    canvas, status, h('div', { class: 'mfoot' }, h('p', { class: 'sub' }, (scene.cols.some(c => c.ownScale) ? 'Thicker is more; the first column has its own scale, because it shows everything those payers received. ' : 'Thicker is more, on one scale within a picture. ') + NOTE + (wide.length > drawnWide ? ' ' + plural(wide.length - drawnWide, 'more person', 'more people') + ' filed for a statewide office with no payment pair of ' + usd(net.graph.floor) + ' or more, and are only on the Politicians page.' : '') + (arg && !arg.startsWith(INDUSTRY) ? ' Payments one step further out are counted only where two names total ' + usd(net.graph.floor) + ' or more.' : '')), sourcePayments(net.graph))), panel) };
}
