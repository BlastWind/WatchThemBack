// "Who funds whom": three views, each opening with a question and its answer in words.
//   blocks   every donor as a block sized by dollars, coloured by the party the money went to
//   one name its payments on two arcs, one step and two steps away; lines appear only for the name pointed at
//   map      every politician, near the ones who share their donors
// The layout is in v3spot.ts. A line is one payment total between two names, never a donor's dollars traced through a committee.
import { h, s, flat, db, get, usd, usdK, pct, num, plural, partyWord, kindsBar, seg, mark, link, pathsHref, here, govHref, type Kid, type View } from './v3lib.js';
import { network, nameBox, kindOf, sourcePayments, NOTE } from './v3paths.js';
import { statewideOf, donorsOf, giftsOf, industryOf, committeesOf, portrait, nameOf, ranFor, pageOf, memberProfile, statewideProfile, nameProfile, entityFor, idOf, INDUSTRY, type GiftsDTO, type Person, type PersonOf, type Statewide, type Entity, type NodePage } from './v3money.js';
import { resolveNodes, step, type Dollars, type Net, type NodeId } from './v3graph.js';
import { addUp, byName } from './v3flow.js';
import { treemap, grouped, stack, bend, closeness, spread, LINE, type Group, type Rect, type Spot } from './v3spot.js';

type Gift = [to: Person, amount: Dollars];
interface Donor { id: NodeId; name: string; industry: string; kind: string; to: Gift[] }
/** Everything a view needs, loaded once. */
interface World { net: Net; g: GiftsDTO; wide: Statewide[]; people: Person[]; donors: Donor[]; counted: Record<NodeId, { name: string }[]>; personOf: PersonOf }

const whoHref = (id = '', extra = ''): string => govHref('who' + (id ? '/' + encodeURIComponent(id) : '') + (extra ? '/' + encodeURIComponent(extra) : ''));
const go = (id = '', extra = ''): void => { location.hash = whoHref(id, extra); };
const paid = (xs: Gift[]): Dollars => xs.reduce((a, [, x]) => a + x, 0);
const since = (): string => 'since ' + db.site.period.from.slice(0, 4);
const role = (p: Person): string => partyWord(p.party) + ' · ' + (p.body === 'Statewide' ? ranFor(p) : p.body + ' district ' + p.district);
const blocOf = (p: Person): string => p.body === 'Statewide' ? 'Statewide officials' : p.body + ' ' + partyWord(p.party) + 's';

async function world(): Promise<World | null> {
  const [net, g, counted] = await Promise.all([network(), get<GiftsDTO>('v3-gifts'), committeesOf()]);
  if (!net) return null;
  const wide = statewideOf(g), donors = donorsOf(g, wide).map((f): Donor => { const [industry, kind] = industryOf(g, f); return { id: f[0], name: f[1], industry, kind, to: giftsOf(g, wide, f) }; });
  const personOf: PersonOf = id => { const n = net.graph.nodes[net.byId.get(id) ?? -1]; return n && (db.member.get(n.member_id) || wide.find(p => p.id === n.politician_id)); };
  return { net, g, wide, people: [...wide, ...db.site.members], donors, counted, personOf };
}
/** The heading every view shares: where the reader is, the question, and its answer. */
const heading = (w: World, trail: Kid, question: string, answer: Kid, tools: Kid): HTMLElement => h('header', { class: 'wtop' }, h('div', null, trail, h('h1', { tabindex: -1 }, question), h('p', { class: 'answer' }, answer)),
  h('div', { class: 'wtools' }, tools, nameBox('who-find', 'Find a politician or a donor', w.net, undefined, n => { if (n) go(w.personOf(n.id)?.id || n.id); })));
const views = (now: 'blocks' | 'map'): Kid => h('nav', { class: 'wviews', 'aria-label': 'Views' }, ([['blocks', 'All donors', ''], ['map', 'Who shares donors', 'map']] as const).map(([id, text, to]) => h('a', { class: 'btn', href: whoHref(to), 'aria-current': id === now ? 'page' : null }, text)));

// ---- blocks ----
const TO: [string, string, (p: Person) => boolean][] = [['all', 'Everyone', () => true], ['D', 'Democrats', p => p.party === 'D'], ['R', 'Republicans', p => p.party === 'R'],
  ['House', 'House', p => p.body === 'House'], ['Senate', 'Senate', p => p.body === 'Senate'], ['Statewide', 'Statewide', p => p.body === 'Statewide']];
const chosen = { to: 'all' };
interface Block { id: string; name: string; amount: Dollars; toD: Dollars; politicians: number; open: string }
const blockOf = (d: Donor, to: Gift[]): Block => ({ id: d.id, name: d.name, amount: paid(to), toD: paid(to.filter(([p]) => p.party === 'D')), politicians: new Set(to.map(([p]) => p.id)).size, open: d.id });
const merge = (bs: Block[], id: string, name: string, open: string): Block => ({ id, name, open, amount: bs.reduce((a, b) => a + b.amount, 0), toD: bs.reduce((a, b) => a + b.toD, 0), politicians: 0 });
/** Blue the more went to Democrats, red the more went to Republicans, grey for an even split. */
const lean = (b: Block): string => { const t = b.amount ? 2 * b.toD / b.amount - 1 : 0; return `color-mix(in oklab, var(${t > 0 ? '--D' : '--R'}) ${(48 * Math.abs(t)).toFixed(0)}%, var(--even))`; };

function blocks(w: World, only: string): View {
  const kindName = only && w.donors.find(d => d.industry === only)?.kind, title = kindName ? kindName + ': who are the donors?' : 'Who funds Virginia’s politicians?';
  const canvas = h('div', { class: 'wblocks' }), answer = h('p', { class: 'answer' }), tip = h('p', { class: 'wtip', 'aria-hidden': 'true' });
  let kinds: { kind: Block; donors: Block[] }[] = [], other: Block | null = null, size = '';
  function count(): void {
    const keep = TO.find(t => t[0] === chosen.to)![2], known = w.donors.filter(d => !only || d.industry === only).map(d => ({ d, to: d.to.filter(([p]) => keep(p)) })).filter(x => x.to.length);
    const by = known.reduce((m, x) => m.set(x.d.industry, [...(m.get(x.d.industry) || []), blockOf(x.d, x.to)]), new Map<string, Block[]>());
    kinds = [...by].map(([id, bs]) => ({ kind: merge(bs, id, w.donors.find(d => d.industry === id)!.kind, INDUSTRY + id), donors: bs.sort((a, b) => b.amount - a.amount) })).sort((a, b) => b.kind.amount - a.kind.amount);
    const got = addUp(known.flatMap(x => x.to.map(([p, x2]): [string, Dollars] => [p.id, x2]))), left = w.people.filter(keep).map((p): Gift => [p, Math.max(0, (p.raised || 0) - (got.get(p.id) || 0))]);
    other = only ? null : { id: '', name: 'Everyone else', open: '', amount: paid(left), toD: paid(left.filter(([p]) => p.party === 'D')), politicians: 0 };
    const first = kinds.flatMap(k => k.donors).sort((a, b) => b.amount - a.amount)[0], sum = kinds.reduce((a, k) => a + k.kind.amount, 0);
    const largest = first ? ['The largest is ', link(whoHref(first.open), first.name), `: ${usdK(first.amount)} to ${plural(first.politicians, 'politician')}${chosen.to === 'D' || chosen.to === 'R' ? '' : ', ' + pct(first.toD / first.amount) + ' of it to Democrats'}.`] : null;
    answer.replaceChildren(...flat(only ? [`${plural(kinds[0]?.donors.length || 0, 'donor')} gave ${usdK(sum)} ${since()}. `, largest]
      : [`${usdK(sum + other!.amount)} ${since()}. `, kinds[0] ? `${kinds[0].kind.name} gave the most of any kind we can name, ${usdK(kinds[0].kind.amount)}. ` : '', largest]));
  }
  const tell = (b: Block): string => b.name + ': ' + usd(b.amount) + (b.politicians ? ' to ' + plural(b.politicians, 'politician') : '') + ', ' + pct(b.toD / (b.amount || 1)) + ' to Democrats';
  const place = (t: Rect): string => `left:${t.x.toFixed(1)}px;top:${t.y.toFixed(1)}px;width:${Math.max(0, t.w - 2).toFixed(1)}px;height:${Math.max(0, t.h - 2).toFixed(1)}px;`; // 2px of surface between blocks
  const fits = (t: Rect): boolean => t.w > 62 && t.h > 26;
  const words = (b: Block, t: Rect): Kid => fits(t) ? [h('b', null, b.name), t.h > 44 ? h('span', { class: 'mono' }, usdK(b.amount)) : null] : null;
  const tile = (b: Block, t: Rect, cls = ''): HTMLElement => {
    const style = place(t) + `padding:${fits(t) ? '5px 7px' : '0'};background:${b.id || b.open ? lean(b) : 'transparent'};font-size:${Math.min(24, Math.max(11, Math.sqrt(t.w * t.h) / 11)).toFixed(1)}px`;
    return b.open ? h('a', { class: 'wtile ' + cls, href: whoHref(b.open), 'aria-label': tell(b), 'data-tip': tell(b), style }, words(b, t)) : h('div', { class: 'wtile ' + cls, 'data-tip': tell(b), style }, words(b, t));
  };
  function draw(): void {
    const box = { x: 0, y: 0, w: canvas.clientWidth, h: canvas.clientHeight }, bar = 20;
    const inside = (k: { kind: Block; donors: Block[] }, t: Rect, most: number): HTMLElement[] => {
      const shown = k.donors.slice(0, most), rest = k.donors.slice(most), all = rest.length ? [...shown, merge(rest, 'rest', num(rest.length) + ' more', only ? '' : k.kind.open)] : shown;
      return treemap(all.map(item => ({ item, size: item.amount })), t).map(x => tile(x.item, x, x.item.id === 'rest' ? 'rest' : ''));
    };
    if (only) { canvas.replaceChildren(...(kinds[0] ? inside(kinds[0], box, 90) : [])); return; }
    const sum = kinds.reduce((a, k) => a + k.kind.amount, 0), part = sum / ((sum + other!.amount) || 1), tall = box.h > box.w, named = tall ? { ...box, h: box.h * part } : { ...box, w: box.w * part }; // those we cannot name stand together at the right, or below on a phone
    const outer = [...treemap(kinds.map(k => ({ item: k, size: k.kind.amount })), named), { item: { kind: other!, donors: [] as Block[] }, x: tall ? 0 : named.w, y: tall ? named.h : 0, w: tall ? box.w : box.w - named.w, h: tall ? box.h - named.h : box.h }];
    canvas.replaceChildren(...outer.flatMap(t => {
      if (!t.item.kind.open) return [tile(t.item.kind, t, 'rest')];
      const head = t.h > 60 && t.w > 60, room = { x: t.x, y: t.y + (head ? bar : 0), w: t.w, h: t.h - (head ? bar : 0) };
      return [...(head ? [h('a', { class: 'wkind', href: whoHref(t.item.kind.open), 'data-tip': tell(t.item.kind), style: `left:${t.x}px;top:${t.y}px;width:${t.w - 2}px;height:${bar}px` }, h('b', null, t.item.kind.name), ' ' + usdK(t.item.kind.amount))] : []),
        ...inside(t.item, room, Math.max(3, Math.round(t.w * t.h / 3500)))];
    }));
  }
  const show = (e: Event): void => { const t = (e.target as Element).closest<HTMLElement>('[data-tip]'); tip.textContent = t?.dataset.tip || tip.dataset.rest!; };
  tip.dataset.rest = tip.textContent = 'Point at a block to read it. Click one to follow its money.';
  canvas.addEventListener('pointerover', show); canvas.addEventListener('focusin', show);
  new ResizeObserver(() => { const now = canvas.clientWidth + 'x' + canvas.clientHeight; if (canvas.clientWidth && now !== size) { size = now; draw(); } }).observe(canvas);
  count();
  const pick: HTMLElement = seg('Money to', TO.map(([id, text]): [string, string] => [id, text]), chosen.to, v => { chosen.to = v; [...pick.children].forEach((b, i) => b.setAttribute('aria-pressed', String(TO[i][0] === v))); count(); draw(); });
  const trail = only ? h('nav', { class: 'crumbs', 'aria-label': 'Steps taken' }, link(whoHref(), 'All donors'), h('span', { 'aria-hidden': 'true' }, '/'), h('b', null, kindName || '')) : views('blocks');
  const head = heading(w, trail, title, '', pick);
  head.querySelector('.answer')!.replaceWith(answer);
  return { title, wide: true, body: h('div', { class: 'wpage' }, head, canvas, h('div', { class: 'wfoot' }, h('p', { class: 'wkey' }, h('span', null, 'Went to Republicans'), h('i', { 'aria-hidden': 'true' }), h('span', null, 'to Democrats')), tip),
    h('div', { class: 'wnote' }, h('p', { class: 'sub' }, 'A block’s area is its dollars. Named donors are those among some politician’s 25 largest; “Everyone else” is all other giving. Some groups are counted together with their own PAC here. Kinds are what each group openly is, set by AI raters and mostly not checked by a person. Money to people who won their seat only: the members, Governor, Lieutenant Governor and Attorney General.'), sourcePayments(w.net.graph))) };
}

// ---- one name ----
/** Two arcs and the payments between them. `flow`: 'in' when the arcs hold payers, 'out' when they hold the paid. */
interface Focus { id: string; name: string; note: string; entity: Entity; flow: 'in' | 'out'; one: Spot[]; two: (shown: Spot[]) => { spots: Spot[]; links: [near: NodeId, far: NodeId, amount: Dollars][] }; behind: Spot[]; person?: Person }
const kindName = (w: World, id: NodeId): string => {
  const n = w.net.graph.nodes[w.net.byId.get(id) ?? -1], by = w.g.industry?.[n?.funder_id || id] || w.g.industry?.[id];
  return w.personOf(id) ? 'Politicians' : by && w.g.industries?.[by] ? w.g.industries[by] : !n ? 'Kind not known to us' : n.kind === 'person' ? 'People' : n.ctype === 'candidate' ? 'Other candidates’ committees' : n.kind === 'committee' ? 'Political committees' : 'Kind not known to us';
};
const together = (spots: Spot[]): Spot[] => [...spots.reduce((m, s) => { const had = m.get(s.id); return m.set(s.id, had ? { ...had, amount: had.amount + s.amount } : s); }, new Map<NodeId, Spot>()).values()];

async function focusOn(w: World, arg: string): Promise<Focus | null> {
  const { net } = w, found = resolveNodes(net, arg), person = w.people.find(p => p.id === arg) || (found[0] && w.personOf(found[0].id)), nodes = person ? resolveNodes(net, person.id) : found.slice(0, 1);
  const donor = w.donors.find(d => d.id === arg || d.id === nodes[0]?.funder_id), own = new Set(nodes.map(n => n.id)), pages = (await Promise.all(nodes.map(n => pageOf(n.id)))).filter((d): d is NodePage => !!d);
  const spotOf = (id: NodeId, name: string, amount: Dollars, out: boolean): Spot => { const p = w.personOf(id); return p ? { id: p.id, name: nameOf(p), amount, group: out ? blocOf(p) : 'Politicians' } : { id, name, amount, group: kindName(w, id) }; };
  const inRows = byName(pages.flatMap(d => d.in.rows)).filter(r => !own.has(r.id)), small = pages.reduce((a, d) => a + d.in.individuals_small, 0);
  const payers = [...together(inRows.map(r => spotOf(r.id, r.name, r.total, false))), ...(small > 0 ? [{ id: '', name: 'Smaller gifts from people', amount: small, group: 'People' }] : [])];
  if (person) return { id: person.id, name: nameOf(person), note: role(person), entity: entityFor(person), flow: 'in', person, behind: [], one: payers, two: shown => {
    const links = shown.flatMap(s => resolveNodes(net, s.id).flatMap(n => [...net.got[net.byId.get(n.id)!].values()].map(e => ({ from: net.graph.nodes[e[0]], amount: e[2] })).filter(x => !own.has(x.from.id)).map((x): [NodeId, Spot] => [s.id, spotOf(x.from.id, x.from.name, x.amount, false)])));
    return { spots: together(links.map(([, s]) => s)), links: links.map(([near, s]) => [near, s.id, s.amount]) };
  } };
  if (!nodes.length && !donor) return null;
  const name = nodes[0]?.name || donor!.name, id = nodes[0]?.id || donor!.id;
  const gave = pages.length ? byName(pages.flatMap(d => d.out.rows)).map(r => spotOf(r.id, r.name, r.total, true)) : donor!.to.map(([p, x]): Spot => ({ id: p.id, name: nameOf(p), amount: x, group: blocOf(p) }));
  return { id, name, note: nodes[0] ? kindOf(nodes[0]) + (kindName(w, id) !== 'Political committees' && nodes[0].kind !== 'person' ? ' · ' + kindName(w, id) : '') : donor!.kind, entity: { tag: 'name', id, name }, flow: 'out', behind: payers, one: together(gave), two: shown => {
    const links = shown.filter(s => net.byId.has(s.id)).flatMap(s => [...net.paid[net.byId.get(s.id)!].values()].flatMap((e): [NodeId, Spot][] => { const to = net.graph.nodes[e[1]], p = w.personOf(to.id); return p ? [[s.id, spotOf(to.id, to.name, e[2], true)]] : []; }));
    return { spots: together(links.map(([, s]) => s)), links: links.map(([near, s]) => [near, s.id, s.amount]) };
  } };
}

let trail: { id: NodeId; name: string }[] = [];
function around(w: World, f: Focus): View {
  const total = f.one.reduce((a, x) => a + x.amount, 0), first = [...f.one].sort((a, b) => b.amount - a.amount).find(x => x.id), inward = f.flow === 'in';
  const most = { 1: 14, 2: 16 }, svg = s('svg', { class: 'wlines', 'aria-hidden': 'true' }), arcs = h('div', { class: 'warcs' }), line = h('p', { class: 'wtip', role: 'status' });
  const question = inward ? 'Who funds ' + f.name + '?' : 'Whom does ' + f.name + ' fund?';
  const answer: Kid = first ? [w.personOf(first.id) || w.net.byId.has(first.id) || w.people.some(p => p.id === first.id) ? link(whoHref(first.id), first.name) : first.name, inward ? ` gave the most: ${usdK(first.amount)}, ${pct(first.amount / total)} of ${usdK(total)}.` : ` got the most: ${usdK(first.amount)}, ${pct(first.amount / total)} of ${usdK(total)} paid out.`]
    : inward ? 'No payment to them was found by us.' : 'No payment from it was found by us.';
  let near: Group[] = [], far: Group[] = [], links: [NodeId, NodeId, Dollars][] = [];
  const spots = new Map<string, Spot>(), person = (id: string): Person | undefined => w.people.find(p => p.id === id);

  const spotView = (arc: 1 | 2, x: Spot, max: Dollars): HTMLElement => {
    const p = person(x.id), r = 3 + 8 * Math.sqrt(x.amount / (max || 1)), key = arc + ':' + x.id;
    spots.set(key, x);
    const inner = [h('span', { class: 'wdot' }, p ? portrait(p) : h('i', { style: `width:${(2 * r).toFixed(1)}px;height:${(2 * r).toFixed(1)}px` })), h('b', null, x.name), h('span', { class: 'mono' }, usdK(x.amount))];
    return h('li', null, x.id ? h('a', { href: whoHref(x.id), 'data-key': key }, inner) : h('span', { 'data-key': key }, inner));
  };
  const arcView = (arc: 1 | 2, title: string, groups: Group[], empty: string): HTMLElement => {
    const max = Math.max(0, ...groups.flatMap(g => g.shown.map(x => x.amount)));
    return h('section', { 'data-arc': arc }, h('h2', null, title), groups.length ? groups.map(g => h('div', { class: 'wgroup' }, h('h3', null, g.name, h('small', { class: 'mono' }, usdK(g.total))),
      h('ol', null, g.shown.map(x => spotView(arc, x, max)), g.more ? h('li', null, h('button', { type: 'button', class: 'wmore', onclick: () => { most[arc] += 20; draw(); arcs.querySelector<HTMLElement>(`[data-arc="${arc}"] a`)?.focus({ preventScroll: true }); } }, `${num(g.more)} more, ${usdK(g.moreAmount)}`)) : null))) : h('p', { class: 'sub' }, empty));
  };
  function draw(): void {
    spots.clear();
    near = grouped(f.one, most[1]);
    const next = f.two(near.flatMap(g => g.shown).filter(x => x.id)); // the second step starts only from names on the first arc
    links = next.links; far = grouped(next.spots, most[2]);
    arcs.replaceChildren(arcView(1, inward ? 'Who paid them' : 'Whom it paid', near, 'None found by us.'), arcView(2, inward ? 'Who paid those' : 'Politicians those committees paid', far, inward ? 'No payments to these names were found by us.' : 'None of these names paid a politician, as far as we found.'));
    layout(); point(first ? '1:' + first.id : '');
  }
  const card = h('aside', { class: 'wcard', 'aria-label': f.name }, h('div', { class: 'wme' }, f.person ? portrait(f.person) : mark(f.name)), h('h2', null, f.name), h('p', { class: 'sub' }, f.note),
    h('p', { class: 'big mono' }, usdK(total)), h('p', { class: 'sub' }, (inward ? 'raised ' : 'paid out ') + since()), f.person && f.person.body !== 'Statewide' && f.person.kinds && f.person.raised ? kindsBar(f.person.kinds, f.person.raised) : null,
    h('p', { class: 'acts' }, h('button', { type: 'button', class: 'btn primary', onclick: () => profile() }, f.person ? 'Profile, votes and news' : 'Profile and news'), f.person ? h('a', { class: 'btn', href: whoHref('map', f.id) }, 'Who shares their donors') : null, w.net.byId.has(f.id) || f.person ? h('a', { class: 'btn', href: pathsHref(f.id) }, 'Trace to another name') : null),
    f.flow === 'out' ? h('div', null, h('h3', null, 'Who paid it'), f.behind.length ? h('ul', { class: 'plain' }, [...f.behind].sort((a, b) => b.amount - a.amount).slice(0, 5).map(x => h('li', { class: 'line' }, x.id ? link(whoHref(x.id), x.name) : h('span', null, x.name), h('span', { class: 'mono' }, usdK(x.amount)))), f.behind.length > 5 ? h('li', { class: 'sub' }, num(f.behind.length - 5) + ' more in its profile') : null) : h('p', { class: 'sub' }, 'We matched no Virginia filing of its own donors.')) : null);
  const canvas = h('div', { class: 'warcstage' }, svg, card, arcs), dialog = h('dialog', { class: 'panel wdialog', 'aria-label': 'Profile of ' + f.name }) as HTMLDialogElement;
  async function profile(): Promise<void> {
    const open = (e: Entity): void => { dialog.close(); go(idOf(e)); }, e = f.entity;
    dialog.replaceChildren(h('button', { type: 'button', class: 'x close', 'aria-label': 'Close the profile', onclick: () => dialog.close() }, '×'), h('p', { class: 'sub' }, 'Loading…'));
    dialog.showModal();
    const view = await (e.tag === 'member' ? memberProfile(e.m, w.net, f.id, open) : e.tag === 'statewide' ? statewideProfile(e.p, w.net, f.id, open, w.personOf) : nameProfile(f.id, f.name, w.net, f.id, open, w.personOf)).catch((): Kid => h('p', null, 'The profile could not be loaded. Close this and try again.'));
    dialog.replaceChild(h('div', { class: 'wprofile' }, view), dialog.lastChild!);
  }
  dialog.addEventListener('click', e => { if (e.target === dialog || (e.target as Element).closest('a')) dialog.close(); });

  const flat_ = (): boolean => getComputedStyle(svg).display === 'none'; // a narrow screen: plain lists, no arcs
  function layout(): void {
    canvas.style.height = '';
    const all = arcs.querySelectorAll<HTMLElement>('h3, li'), heads = 34;
    if (flat_()) { all.forEach(el => { el.style.cssText = ''; }); svg.replaceChildren(); return; }
    const width = arcs.clientWidth, room = canvas.clientHeight, height = Math.max(...[near, far].map(g => stack(g, room, heads).height), card.offsetHeight);
    canvas.style.height = height + 'px';
    const starts = [0, width / 2], label = Math.min(150, width * 0.15), bulge = Math.min(46, width * 0.045);
    [near, far].forEach((groups, a) => {
      const sec = arcs.children[a] as HTMLElement, rows = stack(groups, height, heads).rows, names = width / 2 - label - bulge - 20;
      sec.querySelector<HTMLElement>('h2')!.style.cssText = `left:${starts[a] + label + bulge * 0.4}px`;
      sec.querySelectorAll<HTMLElement>('.wgroup').forEach((g, i) => {
        const mid = (rows[i][0] + rows[i].at(-1)! + LINE) / 2;
        g.querySelector<HTMLElement>('h3')!.style.cssText = `left:${starts[a] + bend(mid, height, bulge)}px;top:${mid}px;width:${label - 14}px`;
        g.querySelectorAll<HTMLElement>('li').forEach((li, j) => { const y = rows[i][j]; li.style.cssText = `left:${starts[a] + label + bend(y + LINE / 2, height, bulge)}px;top:${y}px;max-width:${names}px`; });
      });
    });
    svg.setAttribute('viewBox', `0 0 ${canvas.clientWidth} ${height}`);
    paint();
  }
  let at = '';
  /** Say in words, and draw, the payments of the name pointed at. */
  function point(key: string): void {
    at = key;
    const x = spots.get(key), arc = key[0], id = key.slice(2), via = links.filter(l => l[1] === id);
    line.textContent = !x ? '' : arc === '1' ? (inward ? `${x.name} paid ${f.name} ${usd(x.amount)}, ${pct(x.amount / total)} of the money.` : `${f.name} paid ${x.name} ${usd(x.amount)}.`)
      : inward ? `${x.name} paid ${plural(via.length, 'name')} on the first arc ${usd(x.amount)}. That is not money traced to ${f.name}: a committee mixes what it gets.` : `${x.name} was paid ${usd(x.amount)} by ${plural(via.length, 'name')} on the first arc. That is not ${f.name}’s money: a committee mixes what it gets.`;
    paint();
  }
  function paint(): void {
    const id = at.slice(2), far_ = at[0] === '2', on = far_ ? links.filter(l => l[1] === id) : links.filter(l => l[0] === id), lit = new Set([at, ...(far_ ? on.map(l => '1:' + l[0]) : on.map(l => '2:' + l[1]))]);
    canvas.classList.toggle('pointing', !!at);
    arcs.querySelectorAll<HTMLElement>('[data-key]').forEach(el => el.classList.toggle('hot', lit.has(el.dataset.key!)));
    if (flat_()) return;
    const o = canvas.getBoundingClientRect(), box = (key: string): DOMRect | undefined => arcs.querySelector(`[data-key="${CSS.escape(key)}"]`)?.getBoundingClientRect(), me = card.querySelector('.wme')!.getBoundingClientRect();
    const curve = (x1: number, y1: number, x2: number, y2: number, amount: Dollars, max: Dollars): SVGElement => { const m = (x1 + x2) / 2; return s('path', { d: `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`, 'stroke-width': (1.5 + 5 * Math.sqrt(amount / (max || 1))).toFixed(1) }); };
    const nears = far_ ? [...new Set(on.map(l => l[0]))] : at && spots.has(at) ? [id] : [], top = Math.max(0, ...f.one.map(x => x.amount)), topFar = Math.max(0, ...links.map(l => l[2]));
    svg.replaceChildren(...nears.flatMap(n => { const b = box('1:' + n), x = spots.get('1:' + n); return b && x ? [curve(me.right - o.left + 6, me.top + me.height / 2 - o.top, b.left - o.left - 2, b.top + b.height / 2 - o.top, x.amount, top)] : []; }),
      ...on.flatMap(l => { const a = box('1:' + l[0]), b = box('2:' + l[1]); return a && b ? [curve(a.right - o.left + 6, a.top + a.height / 2 - o.top, b.left - o.left - 2, b.top + b.height / 2 - o.top, l[2], topFar)] : []; }));
  }
  const over = (e: Event): void => { const k = (e.target as Element).closest<HTMLElement>('[data-key]')?.dataset.key; if (k && k !== at) point(k); };
  arcs.addEventListener('pointerover', over); arcs.addEventListener('focusin', over);
  let seen = 0;
  new ResizeObserver(() => { if (canvas.clientWidth && canvas.clientWidth !== seen) { seen = canvas.clientWidth; layout(); } }).observe(canvas);
  draw();
  const crumbs = h('nav', { class: 'crumbs', 'aria-label': 'Steps taken' }, link(whoHref(), 'All donors'), trail.map((t, i) => [h('span', { 'aria-hidden': 'true' }, '/'), i === trail.length - 1 ? h('b', { 'aria-current': 'page' }, t.name) : link(whoHref(t.id), t.name)]));
  return { title: question, wide: true, body: h('div', { class: 'wpage' }, heading(w, crumbs, question, answer, null), canvas, h('div', { class: 'wfoot' }, line), dialog,
    h('div', { class: 'wnote' }, h('p', { class: 'sub' }, NOTE + ' Dots are sized by dollars, each arc on its own scale. The second arc starts only from the names shown on the first, and counts only pairs that total ' + usd(w.net.graph.floor) + ' or more.'), sourcePayments(w.net.graph))) };
}

// ---- the map ----
interface Shared { donor: Donor; a: Dollars; b: Dollars }
function map(w: World, picked: string): View {
  const at = new Map(w.people.map((p, i) => [p.id, i])), alike = closeness(w.donors.map(d => d.to.map(([p, x]): [number, Dollars] => [at.get(p.id)!, x])), w.people.length);
  const shared = (a: Person, b: Person): Shared[] => w.donors.flatMap(d => { const x = d.to.find(([p]) => p === a), y = d.to.find(([p]) => p === b); return x && y && x[1] > 0 && y[1] > 0 ? [{ donor: d, a: x[1], b: y[1] }] : []; }).sort((m, n) => Math.min(n.a, n.b) - Math.min(m.a, m.b));
  const nearest = (p: Person): Person[] => { const row = alike[at.get(p.id)!]; return w.people.filter(q => q !== p).sort((a, b) => row[at.get(b.id)!] - row[at.get(a.id)!]).slice(0, 8); };
  const svg = s('svg', { class: 'wlines', 'aria-hidden': 'true' }), side = h('aside', { class: 'wside', 'aria-live': 'polite' }), last = (p: Person): string => p.name.replace(/,.*$/, '').split(' ').at(-1)!;
  const faces = w.people.map(p => h('button', { type: 'button', class: 'wface p' + p.party, 'aria-label': nameOf(p) + ', ' + role(p), 'aria-pressed': 'false', onclick: () => pick(p) }, portrait(p), h('span', { 'aria-hidden': 'true' }, last(p))));
  const canvas = h('div', { class: 'wmap' }, svg, faces);
  let one = w.people.find(p => p.id === picked) || null, two: Person | null = null, spots: { x: number; y: number }[] = [];
  const pairs = w.people.flatMap((a, i) => w.people.slice(i + 1).filter(b => a.party !== b.party && a.body !== 'Statewide' && b.body !== 'Statewide').map(b => ({ a, b, like: alike[i][at.get(b.id)!] }))).sort((x, y) => y.like - x.like)[0];

  function pick(p: Person): void {
    if (one === p) { one = two; two = null; } else if (two === p) two = null; else if (one) two = p; else one = p;
    paint();
  }
  const button = (p: Person, text: string): Kid => h('li', null, portrait(p), h('button', { type: 'button', class: 'as-link', onclick: () => { two = p; paint(); } }, nameOf(p)), h('small', null, text));
  function paint(): void {
    const close = one ? nearest(one) : [];
    faces.forEach((f, i) => { const p = w.people[i], on = p === one || p === two; f.setAttribute('aria-pressed', String(on)); f.classList.toggle('dim', !!one && !on && (!!two || !close.includes(p))); });
    const line = (a: Person, b: Person): SVGElement => { const [p, q] = [spots[at.get(a.id)!], spots[at.get(b.id)!]]; return s('line', { x1: p.x + 29, y1: p.y + 16, x2: q.x + 29, y2: q.y + 16, 'stroke-width': (1 + 5 * alike[at.get(a.id)!][at.get(b.id)!]).toFixed(1) }); };
    svg.replaceChildren(...(one && spots.length ? (two ? [two] : close).map(b => line(one!, b)) : []));
    side.replaceChildren(...flat(!one ? [h('h2', null, 'Pick a face'), h('p', { class: 'sub' }, 'You will see the eight politicians whose donors are most like theirs. Pick a second face to list the donors the two share.')]
      : two ? comparison(one, two) : [h('div', { class: 'wtwo' }, portrait(one)), h('h2', null, nameOf(one)), h('p', { class: 'sub' }, role(one)), h('p', { class: 'acts' }, h('a', { class: 'btn primary', href: whoHref(one.id) }, 'Who funds them')),
        h('h3', null, 'Most alike in donors'), h('ul', { class: 'wlist' }, close.map(p => button(p, plural(shared(one!, p).length, 'shared donor')))), h('p', { class: 'sub' }, 'Pick one, or any other face, to list what they share.')]));
  }
  const comparison = (a: Person, b: Person): Kid => {
    const both = shared(a, b);
    return [h('div', { class: 'wtwo' }, portrait(a), portrait(b)), h('h2', null, nameOf(a) + ' and ' + nameOf(b)), h('p', { class: 'answer' }, both.length ? plural(both.length, 'donor') + ' gave to both.' : 'We found no donor who gave to both.'),
      both.length ? h('table', null, h('thead', null, h('tr', null, h('th', null, 'Donor'), h('th', null, last(a)), h('th', null, last(b)))), h('tbody', null, both.slice(0, 12).map(x => h('tr', null, h('td', null, link(whoHref(x.donor.id), x.donor.name)), h('td', { class: 'mono' }, usdK(x.a)), h('td', { class: 'mono' }, usdK(x.b)))))) : null,
      both.length > 12 ? h('p', { class: 'sub' }, num(both.length - 12) + ' more gave to both, in smaller amounts.') : null,
      h('p', { class: 'acts' }, h('button', { type: 'button', class: 'btn', onclick: () => { two = null; paint(); } }, 'Back to ' + last(a)), h('button', { type: 'button', class: 'btn', onclick: () => { one = two = null; paint(); } }, 'Clear'))];
  };
  let seen = '';
  function layout(): void {
    const box = { w: canvas.clientWidth - 58, h: canvas.clientHeight - 48 };
    spots = spread(alike, box, { x: 58, y: 48 });
    faces.forEach((f, i) => { f.style.cssText = `left:${spots[i].x.toFixed(1)}px;top:${spots[i].y.toFixed(1)}px`; });
    svg.setAttribute('viewBox', `0 0 ${canvas.clientWidth} ${canvas.clientHeight}`);
    paint();
  }
  new ResizeObserver(() => { const now = canvas.clientWidth + 'x' + canvas.clientHeight; if (canvas.clientWidth && now !== seen) { seen = now; layout(); } }).observe(canvas);
  paint();
  const answer: Kid = pairs ? ['Faces sit near others with similar donors. Across party lines, the closest pair is ', h('button', { type: 'button', class: 'as-link', onclick: () => { one = pairs.a; two = pairs.b; paint(); } }, nameOf(pairs.a) + ' and ' + nameOf(pairs.b)), ', with ' + plural(shared(pairs.a, pairs.b).length, 'donor') + ' in common.'] : 'Faces sit near others with similar donors.';
  return { title: 'Who shares the same donors?', wide: true, body: h('div', { class: 'wpage' }, heading(w, views('map'), 'Who shares the same donors?', answer, null), h('div', { class: 'wmapstage' }, canvas, side),
    h('div', { class: 'wnote' }, h('p', { class: 'sub' }, 'Near means similar donors, not similar votes, and sharing a donor does not mean working together. Left, right, up and down mean nothing by themselves, and faces are nudged apart so none overlap. Only donors among some politician’s 25 largest are compared, and donors who give to nearly everyone count for less.'), sourcePayments(w.net.graph))) };
}

/** `fresh`: the reader came from another part of the site, so a new trail starts. */
export async function who(arg: string, extra: string, fresh: boolean): Promise<View> {
  const gov = here.gov, w = await world();
  if (!w) return { title: 'Who funds whom', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Who funds whom'), h('p', { class: 'lede' }, 'The payments between committees have not been built for this government yet, or could not be loaded.')) };
  if (arg === 'map') return map(w, extra);
  const kind = arg.startsWith(INDUSTRY) ? arg.slice(INDUSTRY.length) : '', f = arg && !kind ? await focusOn(w, arg) : null;
  if (!f) { trail = []; return blocks(w, w.donors.some(d => d.industry === kind) ? kind : ''); }
  trail = here.gov === gov ? step(trail, { id: f.id, name: f.name }, fresh) : [];
  return around(w, f);
}
