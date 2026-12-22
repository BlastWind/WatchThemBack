// Money paths: one name in the centre with the money in on its left and the money out on its right, and the routes
// between any two names. Data: static/data/<government>/network/ (plan.md, "Money network and evidence search").
// Each payment is shown with its own amount and share. No total for a whole route is ever worked out or shown.
import { h, s, flat, db, get, usd, usdK, pct, num, plural, cap, bar, fold, fundedBy, familyLine, related, box, link, out, safeUrl, day, mark, label, govHref, pathsHref, memberHref, politicianHref, funderHref,
  type FundedPart, type Kid, type View } from './v3lib.js';
import { indexGraph, findRoutes, findNames, resolveNodes, siblings, step, type Graph, type GraphNode, type Net, type NodeId, type Route, type Dollars } from './v3graph.js';

export interface Row { id: NodeId; name: string; kind: string; ends: string; total: Dollars; gifts: number; first: string; last: string; report: string }
interface Side { total: Dollars; individuals_small: Dollars; rows: Row[] }
interface Tie { type: string; id: NodeId; name: string; text: string; source: string }
export interface NodePage { id: NodeId; name: string; kind: string; ctype: string; code: string; spellings: string[]; in: Side; out: Side; reported_out: Dollars | null; funded_by?: FundedPart[]; links: Tie[]; ends_source: string }
type Way = 'in' | 'out';

const FIRST = 10, NEXT = 100, MOST_ROUTES = 200;
const nets = new WeakMap<Graph, Net>();
export async function network(): Promise<Net | null> {
  const graph = await get<Graph>('network/graph').catch(() => null);
  if (!graph) return null;
  if (!nets.has(graph)) nets.set(graph, indexGraph(graph));
  return nets.get(graph)!;
}
export const kindOf = (n: { kind: string; ctype: string }): string => cap(n.ctype ? n.ctype + (/PAC|committee/i.test(n.ctype) ? '' : ' committee') : n.kind);
const part = (amount: Dollars, whole: Dollars): string => { const x = whole > 0 ? amount / whole : 0; return x > 0 && x < 0.01 ? 'under 1%' : pct(x); };
const END: Record<string, string> = { 'not-disclosed': 'Donors not disclosed', 'no-filing': 'We matched no Virginia filing of its own donors' };
/** Where the state's record of the money stops. */
const stub = (n: { kind: string; ends?: string } | undefined, source = ''): HTMLElement | null => n?.ends ? h('span', { class: 'stub' },
  n.kind === 'person' ? 'A person: the trail ends here' : END[n.ends], safeUrl(source) ? [' · ', out(source, 'Source')] : null) : null;
export const sourcePayments = (g: Graph | null): Kid => h('p', { class: 'source' }, 'Payments: what each committee reported receiving, in its filings with the ', out('https://cfreports.elections.virginia.gov/', 'Virginia Department of Elections'),
  g ? ', ' + g.period.from + ' to ' + g.period.to : '', '. Names were matched by rule and have not been checked by a person.');

// ---- choosing a name ----
/** A text box that suggests names from the network. Arrow keys move, Enter takes one, Escape closes. */
export function nameBox(id: string, text: string, net: Net, start: GraphNode | undefined, pick: (n: GraphNode | undefined) => void): HTMLElement {
  let hits: GraphNode[] = [], at = -1;
  const list = h('ul', { id: id + '-list', role: 'listbox', 'aria-label': text, hidden: true });
  const input = h('input', { id, type: 'text', role: 'combobox', autocomplete: 'off', maxlength: 200, placeholder: 'Type a name', value: start?.name, 'aria-autocomplete': 'list', 'aria-expanded': 'false', 'aria-controls': id + '-list' }) as HTMLInputElement;
  const close = (): void => { list.hidden = true; at = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); };
  const take = (n: GraphNode): void => { input.value = n.name; close(); pick(n); };
  const move = (to: number): void => {
    at = to;
    [...list.children].forEach((li, i) => { li.setAttribute('aria-selected', String(i === at)); if (i === at) li.scrollIntoView({ block: 'nearest' }); });
    input.setAttribute('aria-activedescendant', id + '-' + at);
  };
  const open = (): void => {
    hits = findNames(net.graph, input.value, 12);
    close();
    if (!input.value.trim()) return;
    list.replaceChildren(...(hits.length ? hits.map((n, i) => h('li', { id: id + '-' + i, role: 'option', 'aria-selected': 'false', onmousedown: (e: Event) => { e.preventDefault(); take(n); } },
      h('b', null, n.name), h('small', null, kindOf(n) + ' · ' + (n.ends ? '' : usdK(n.in) + ' in, ') + usdK(n.out) + ' out'))) : [h('li', { class: 'none', role: 'option', 'aria-disabled': 'true' }, 'No name in the network matches.')]));
    list.hidden = false;
    input.setAttribute('aria-expanded', 'true');
  };
  input.addEventListener('input', () => { pick(undefined); open(); });
  input.addEventListener('blur', close);
  input.addEventListener('keydown', e => {
    if (e.key === 'Escape') { close(); return; }
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && list.hidden) { e.preventDefault(); open(); return; }
    if (list.hidden || !hits.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); move((at + 1) % hits.length); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); move(at <= 0 ? hits.length - 1 : at - 1); }
    else if (e.key === 'Enter') { e.preventDefault(); take(hits[Math.max(at, 0)]); }
  });
  return h('div', { class: 'namebox' }, h('label', { for: id }, text), h('div', null, input, list));
}
const go = (href: string): void => { location.hash = href; };
function between(net: Net, a?: GraphNode, z?: GraphNode): HTMLElement {
  let from = a, to = z;
  const said = h('p', { class: 'sub', role: 'status' });
  const submit = (e: Event): void => {
    e.preventDefault();
    if (from && to && from !== to) { go(pathsHref(from.id, to.id)); return; }
    said.textContent = from && to ? 'Pick two different names.' : 'Pick both names from the suggestions.';
    document.getElementById(from ? 'path-to' : 'path-from')?.focus();
  };
  return box(h('b', null, 'Paths between two names'),
    h('form', { class: 'pair', onsubmit: submit }, nameBox('path-from', 'Money from', net, a, n => { from = n; }), nameBox('path-to', 'Money to', net, z, n => { to = n; }), h('button', { type: 'submit', class: 'btn primary' }, 'Find paths')), said);
}
const recentre = (net: Net): HTMLElement => nameBox('path-centre', 'Put a name in the centre', net, undefined, n => { if (n) { trail = []; go(pathsHref(n.id)); } });

// ---- one name in the centre ----
let trail: { id: NodeId; name: string }[] = [];
const steps = (now?: string): HTMLElement => h('nav', { class: 'crumbs', 'aria-label': 'Steps taken' }, link(govHref('paths'), 'Money paths'),
  (now ? [{ id: '', name: now }] : trail).map((t, i, all) => [h('span', { 'aria-hidden': 'true' }, i || now ? '/' : ':'), i === all.length - 1 ? h('b', { 'aria-current': 'page' }, t.name) : link(pathsHref(t.id), t.name)]));

function sideOf(way: Way, d: NodePage, net: Net | null): HTMLElement {
  const side = d[way], max = Math.max(side.rows[0]?.total || 0, side.individuals_small), nodeOf = (id: NodeId): GraphNode | undefined => net?.graph.nodes[net.byId.get(id) ?? -1];
  const row = (r: Row): HTMLElement => h('li', { 'data-total': r.total }, h('span', { class: 'line' }, !net || net.byId.has(r.id) ? h('a', { class: 'whole', href: pathsHref(r.id) }, r.name) : h('span', null, r.name), h('span', { class: 'mono' }, usd(r.total))),
    bar(r.total, max), h('small', null, part(r.total, side.total) + ' of money ' + way + ' · ' + plural(r.gifts, 'payment') + ' · ' + (r.first === r.last ? day(r.first, true) : day(r.first, true) + ' to ' + day(r.last, true)),
      safeUrl(r.report) ? [' · ', out(r.report, 'A filing', h('span', { class: 'hide' }, ' that reports ' + r.name))] : null),
    way === 'in' && r.kind !== 'person' ? stub(r) : null); // a person is plainly the end, so only organisations carry the label
  // Some committees have thousands of donors, so rows are made only when asked for.
  const list = h('ol', { class: 'frows' }, side.rows.slice(0, FIRST).map(row)), left = (): number => side.rows.length - list.querySelectorAll('.bar').length;
  const label = (): string => left() > NEXT ? 'Show ' + NEXT + ' more of ' + num(left()) : 'Show ' + num(left()) + ' more';
  const more = h('button', { type: 'button', class: 'btn', onclick: () => {
    const from = side.rows.length - left(), added = side.rows.slice(from, from + NEXT).map(row);
    list.append(...added);
    if (left()) more.textContent = label(); else more.remove();
    added[0].tabIndex = -1; added[0].focus({ preventScroll: true });
  } }, label());
  const hidden = way === 'in' && !side.rows.length && nodeOf(d.id)?.ends; // no record of its donors, which is not the same as $0
  const small = side.individuals_small > 0 ? h('div', { class: 'frow', 'data-total': side.individuals_small }, h('span', { class: 'line' }, h('span', null, 'Smaller gifts from people, added together'), h('span', { class: 'mono' }, usd(side.individuals_small))),
    bar(side.individuals_small, max), h('small', null, part(side.individuals_small, side.total) + ' of money ' + way)) : null;
  return h('section', { class: 'fside ' + way, 'aria-label': 'Money ' + way }, h('h2', null, 'Money ' + way, hidden ? null : h('span', { class: 'mono' }, usd(side.total))),
    h('p', { class: 'sub' }, hidden ? 'We can follow the money no further.' : way === 'in' ? 'What it reported receiving.' : 'What other committees reported receiving from it.'),
    side.rows.length || small ? [list, left() ? more : null, small, net && side.rows.some(r => !net.byId.has(r.id)) ? h('p', { class: 'sub' }, 'A name without a link has no page here: it has no total of ' + usd(net.graph.floor) + ' or more with any one name.') : null]
      : hidden ? stub(nodeOf(d.id), d.ends_source) : h('p', { class: 'blank' }, 'No payment found by us.'));
}

/** Draws a line from each row in view to the centre, as thick as its dollars. The lists beside it say the same in words. */
function wire(flow: HTMLElement, svg: SVGElement, card: HTMLElement): void {
  const draw = (): void => {
    const o = flow.getBoundingClientRect(), c = card.getBoundingClientRect(), rows = [...flow.querySelectorAll<HTMLElement>('.frows > li, .frow')];
    const max = Math.max(1, ...rows.map(r => Number(r.dataset.total)));
    svg.setAttribute('viewBox', `0 0 ${o.width} ${o.height}`);
    svg.replaceChildren(...['in', 'out'].flatMap(way => rows.filter(r => r.closest('.fside')!.classList.contains(way)).map((r, i, all) => {
      const b = r.getBoundingClientRect(), y1 = b.top + b.height / 2 - o.top, y2 = c.top - o.top + c.height * (i + 0.5) / all.length;
      const [x1, x2] = way === 'in' ? [b.right - o.left, c.left - o.left] : [b.left - o.left, c.right - o.left], mid = (x1 + x2) / 2;
      return s('path', { d: `M${x1} ${y1}C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}`, style: 'stroke-width:' + Math.max(1.5, 14 * Number(r.dataset.total) / max).toFixed(1) + 'px' });
    })));
  };
  new ResizeObserver(draw).observe(flow);
}

async function centre(arg: string, net: Net | null, fresh: boolean): Promise<View> {
  const n = net ? resolveNodes(net, arg)[0] : undefined, d = await get<NodePage>('network/node/' + encodeURIComponent(n?.id || arg)).catch(() => null);
  if (!d) return { title: 'Money paths', body: [h('header', { class: 'head' }, steps(n?.name || 'Not found'), h('h1', { tabindex: -1 }, n ? n.name : 'Not found by us in the money network'),
    h('p', { class: 'lede' }, n ? 'The payments of this name have not been built yet.' : 'No payment to or from this name was found by us in the committees\' filings, or its page has not been built. That is a gap in our matching or data, not a finding.')), net ? [recentre(net), between(net, n)] : null] };
  trail = step(trail, { id: d.id, name: d.name }, fresh);
  const member = db.member.get(n?.member_id || ''), kin = await familyLine(d.id), tied = await related(d.id), others = net && n ? siblings(net, n).filter(o => !tied(o.id)) : [];
  const pages = [member ? link(memberHref(member), 'Votes and record') : n?.politician_id ? link(politicianHref(n.politician_id), 'Politician page') : null,
    n?.funder_id && db.site.funders.some(f => f[0] === n.funder_id) ? link(funderHref(n.funder_id), 'Funder page') : null].filter(Boolean);
  const card = h('div', { class: 'fcard' }, mark(d.name, d.id, n?.funder_id), h('b', null, d.name), h('small', null, kindOf(d) + (d.code ? ' · ' + d.code : '')),
    h('p', { class: 'mono' }, (n?.ends && !d.in.total ? '' : usdK(d.in.total) + ' in → ') + usdK(d.out.total) + ' out'), pages.length ? h('p', { class: 'fpages' }, pages) : null);
  const ties = d.links.map(t => h('li', null, label(cap(t.type.replace(/[_-]/g, ' '))), ' ', t.id && net?.byId.has(t.id) ? link(pathsHref(t.id), t.name) : h('b', null, t.name),
    t.text ? h('small', null, t.text) : null, h('small', null, safeUrl(t.source) ? out(t.source, 'Source', h('span', { class: 'hide' }, ' for the link to ' + t.name)) : 'No source found by us')));
  const svg = s('svg', { class: 'wires', 'aria-hidden': 'true' });
  const flow = h('div', { class: 'flow' }, svg, h('div', { class: 'fmid' }, card, ties.length ? h('section', { class: 'ties', 'aria-label': 'Researched links' }, h('ul', null, ties), h('small', null, 'Researched links, not payments. No money is counted for them.')) : null),
    sideOf('in', d, net), sideOf('out', d, net));
  wire(flow, svg, card);
  return { title: d.name + ': money paths', body: [
    h('header', { class: 'head' }, steps(), h('h1', { tabindex: -1 }, d.name),
      h('p', { class: 'lede' }, 'Who paid it, and whom it paid. Pick a name to put it in the centre.'),
      others.length ? h('p', { class: 'sub' }, 'The same person or group also appears as ', others.map((o, i) => [i ? ', ' : '', link(pathsHref(o.id), o.name)]), '.') : null, kin),
    net ? recentre(net) : null,
    h('ul', { class: 'fkey' }, h('li', null, h('i', { class: 'solid' }), 'Solid line: a reported payment; thicker is more'), h('li', null, h('i', { class: 'dashed' }), 'Dashed line: a researched link, not money'),
      h('li', null, h('i', { class: 'grey' }), 'Grey: we can follow the money no further')),
    d.kind === 'committee' && d.funded_by ? box(h('b', null, 'Funded by'), fundedBy(d.funded_by, d.in.total)) : null,
    flow,
    d.reported_out ? h('p', { class: 'sub' }, 'Its own filings say it spent ' + usd(d.reported_out) + ' in all. That includes costs such as advertising and staff, so it is not added to the money out shown here.') : null,
    d.spellings.length > 1 ? h('details', { class: 'sub' }, h('summary', null, 'Filed under ' + d.spellings.length + ' spellings'), d.spellings.join(' · ')) : null,
    h('p', { class: 'sub' }, NOTE),
    net ? between(net, n) : null, sourcePayments(net?.graph || null)] };
}
export const NOTE = 'Money mixes inside a committee, so a path does not show that one donor\'s dollars reached the end.';

// ---- routes between two names ----
function routes(net: Net, from: GraphNode, to: GraphNode): View {
  trail = [];
  const all = findRoutes(net, from.id, to.id), at = (i: number): GraphNode => net.graph.nodes[i], direct = all.filter(r => r.length === 1).length;
  const stop = (n: GraphNode): Kid => h('span', { class: 'stop' }, link(pathsHref(n.id), n.name), h('small', null, kindOf(n)));
  const item = (r: Route): HTMLElement => h('li', null, h('small', null, r.length === 1 ? 'Direct payment' : r.length + ' payments'), h('ol', { class: 'route' }, r.map(([a, z, total, gifts], i) => h('li', null,
    i ? h('span', { class: 'hide' }, at(a).name) : stop(at(a)),
    h('span', { class: 'hop' }, h('b', { class: 'mono' }, usd(total)), h('i', { 'aria-hidden': 'true' }), h('small', null, plural(gifts, 'payment')), h('small', null, part(total, at(a).out) + ' of the payer\'s money out'), h('small', null, part(total, at(z).in) + ' of the receiver\'s money in')),
    h('span', { class: 'hide' }, ' to '), stop(at(z))))));
  const shown = all.slice(0, MOST_ROUTES).map(item);
  return { title: from.name + ' to ' + to.name, body: [
    h('header', { class: 'head' }, steps(from.name + ' to ' + to.name), h('h1', { tabindex: -1 }, from.name + ' to ' + to.name),
      h('p', { class: 'lede' }, all.length ? plural(all.length, 'path') + ' of up to three payments' + (direct ? ', one of them direct.' : ', none of them direct.') : 'No path of up to three payments found by us, counting only pairs of names with ' + usd(net.graph.floor) + ' or more between them.')),
    h('p', { class: 'fnote' }, h('b', null, NOTE), ' Each amount below is that step\'s own total for the whole period, from every source the payer had.'),
    between(net, from, to), h('p', null, link(pathsHref(to.id, from.id), 'Look the other way: ' + to.name + ' to ' + from.name)),
    all.length ? [h('p', { class: 'sub' }, (direct ? 'The direct payment comes first, then the paths whose smallest step is largest.' : 'The paths whose smallest step is largest come first.') + (all.length > MOST_ROUTES ? ' The first ' + num(MOST_ROUTES) + ' of ' + num(all.length) + ' are listed.' : '')),
      h('div', { class: 'box flush' }, h('ol', { class: 'list routes' }, fold(shown, 12, all.length > MOST_ROUTES ? 'listed' : 'paths')))] : null,
    h('p', { class: 'sub' }, 'Payments between two names that total under ' + usd(net.graph.floor) + ' are left out of this search. Each name opens its page, where payments link to filings.'),
    from.ends ? h('p', { class: 'sub' }, 'Before ' + from.name + ': ', stub(from)) : null, sourcePayments(net.graph)] };
}

function start(net: Net): View {
  trail = [];
  const top = net.graph.nodes.filter(n => n.kind === 'committee').sort((a, b) => b.in + b.out - a.in - a.out).slice(0, 20), max = Math.max(1, ...top.map(n => n.in));
  return { title: 'Money paths', body: [
    h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Money paths'), h('p', { class: 'lede' }, 'Donors often give to a committee, which gives to another, which gives to a candidate. Follow the reported payments one step at a time.')),
    recentre(net), between(net),
    box(h('b', null, 'Committees that moved the most money'), h('ol', { class: 'list tight' }, top.map(n => h('li', null, h('span', { class: 'line' }, link(pathsHref(n.id), n.name), n.ends ? h('span', { class: 'sub' }, 'donors not found by us') : h('span', { class: 'mono' }, usd(n.in) + ' in')),
      bar(n.in, max), h('small', null, kindOf(n) + ' · ' + usd(n.out) + ' out to other committees'))))),
    h('p', { class: 'sub' }, NOTE), sourcePayments(net.graph)] };
}

/** `fresh`: the reader came from another part of the site, so a new trail starts. */
export async function paths(from: string, to: string, fresh: boolean): Promise<View> {
  const net = await network();
  if (from && !to) return centre(from, net, fresh);
  if (!net) return { title: 'Money paths', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'Money paths'), h('p', { class: 'lede' }, 'The payments between committees have not been built for this government yet, or could not be loaded.')) };
  if (!from) return start(net);
  const [a] = resolveNodes(net, from), [z] = resolveNodes(net, to);
  return a && z ? routes(net, a, z) : { title: 'Money paths', body: [h('header', { class: 'head' }, steps('Not found'), h('h1', { tabindex: -1 }, 'One of these names is not in the money network'), h('p', { class: 'lede' }, 'No payment to or from it was found by us. Pick another name.')), between(net, a, z)] };
}
