// The money web: every donor in one scrollable list at the centre, every member on rings around it (House outside,
// Senate inside), and a line for each gift from the donors in view. Lines follow the list as it scrolls.
// A match of money and seats, never a cause.
import { h, s, flat, db, get, usd, usdK, pct, plural, cap, num, share, shares, face, mark, partyBar, partyChip, bar, track, fold, link, memberHref, funderHref, politicianHref,
  title, sourceMoney, sourceVotes, kindsBar, ROLE, govHref, here, out, news, newsList, evidence, pathsHref, fundedBy, familyLine, type Claim, type Evidence, type FundedPart, type NewsItem, type Kid, type Member, type FunderRow, type FunderPage, type View, type Dir } from './v3lib.js';

interface Gift { m: Member; total: number; gifts: number; first: string; last: string }
interface FNode { id: string; name: string; kind: string; funded: Funded[] | null; kin: Kid; about: FunderPage['about']; said: NewsItem[]; found: Evidence | null | undefined; spellings: number; total: number; toD: number; to: Gift[]; others: { id: string; name: string; total: number }[] }
interface Gifts { members: string[]; gifts: Record<string, [number, number][]> }
interface Pair { f: FunderRow; m: Member; amt: number }
const ROW = 40, HEAD = 48; // heights of a donor row and of the list's search bar, as the stylesheet sets them
const state = { focus: '', picked: '', last: 'funder' as 'funder' | 'member' };
let byF: Map<string, Pair[]> | null = null, byM = new Map<string, Pair[]>(), byGov = ''; // byGov: the government these were built for

interface Funded { id: string; name: string; total: number; parts: FundedPart[] }
/** A political committee's registered committees and who funds each; empty: no donor filing found; null: not a committee, or not built. */
async function funded(f: FunderPage): Promise<Funded[] | null> {
  const all = await get<Record<string, Funded[]>>('network/funded_by').catch(() => null);
  return all && (all[f.id] || (f.kind === 'political committee' ? [] : null));
}
async function node(id: string): Promise<FNode> {
  const f = await get<FunderPage>('funder/' + id);
  const to = f.gave_to.map(g => ({ m: db.member.get(g.member_id), total: g.total, gifts: g.gifts, first: g.first_date, last: g.last_date }))
    .filter((g): g is Gift => !!g.m).sort((a, b) => b.total - a.total);
  const others = f.gave_to.filter(g => !g.member_id && g.politician_id).map(g => ({ id: g.politician_id!, name: g.name, total: g.total })); // candidates who are not members
  const said = (await news())[f.id] || [], file = await evidence(), found = file && file.funders?.[f.id];
  const paid = await funded(f);
  return { id: f.id, name: f.name, about: f.about, said, found, funded: paid, kin: await familyLine(f.id, paid?.map(c => c.id)), kind: f.kind + (f.industry ? ' · ' + f.industry.name : ''), spellings: f.spellings.length, to, others, total: to.reduce((a, g) => a + g.total, 0), toD: to.filter(g => g.m.party === 'D').reduce((a, g) => a + g.total, 0) };
}
/** n points evenly spaced along an ellipse of half-axes a and b, from the top and down the left side first. */
function ring(n: number, a: number, b: number): [number, number][] {
  const S = 720, pts: [number, number][] = [], cum = [0];
  for (let k = 0; k <= S; k++) {
    const t = -Math.PI / 2 - 2 * Math.PI * k / S;
    pts.push([a * Math.cos(t), b * Math.sin(t)]);
    if (k) cum.push(cum[k - 1] + Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]));
  }
  const out: [number, number][] = [];
  for (let i = 0, k = 0; i < n; i++) {
    const want = (i + 0.5) * cum[S] / n;
    while (cum[k + 1] < want) k++;
    const u = (want - cum[k]) / (cum[k + 1] - cum[k]);
    out.push([pts[k][0] + u * (pts[k + 1][0] - pts[k][0]), pts[k][1] + u * (pts[k + 1][1] - pts[k][1])]);
  }
  return out;
}
{ const r = ring(40, 300, 150), gaps = r.map((p, i) => Math.hypot(p[0] - r[(i + 1) % 40][0], p[1] - r[(i + 1) % 40][1]));
  console.assert(r.length === 40 && r[0][0] < 0 && r[0][1] < -140 && Math.max(...gaps) / Math.min(...gaps) < 1.1, 'ring spacing'); }
const clamp = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi, v));
const PARTY_ORDER = (p: string): number => p === 'D' ? 0 : p === 'R' ? 2 : 1; // any other party sits between the two, at the bottom of the ring

export async function web(focusId: string): Promise<View> {
  if (!byF || byGov !== here.gov) {
    Object.assign(state, { focus: '', picked: '', last: 'funder' }); // ids from another government mean nothing here
    byGov = here.gov;
    const g = await get<Gifts>('v3-gifts'), members = g.members.map(id => db.member.get(id));
    byF = new Map(); byM = new Map();
    for (const f of db.site.funders) {
      const pairs = (g.gifts[f[0]] || []).map(([i, amt]) => ({ f, m: members[i], amt })).filter((p): p is Pair => !!p.m);
      byF.set(f[0], pairs);
      for (const p of pairs) byM.set(p.m.id, [...(byM.get(p.m.id) || []), p]);
    }
    for (const list of byM.values()) list.sort((a, b) => b.amt - a.amt);
  }
  const gifts = byF;
  if (focusId && gifts.has(focusId)) { state.focus = focusId; state.picked = ''; state.last = 'funder'; }
  if (!gifts.has(state.focus)) state.focus = db.site.funders[0][0];

  const edgesEl = s('svg', { class: 'edges', 'aria-hidden': 'true' }), search = h('input', { type: 'search', 'aria-label': 'Search donors' }) as HTMLInputElement;
  const clear = h('button', { type: 'button', class: 'x', 'aria-label': 'Back to all donors', hidden: true }, '×'), ul = h('ul', { class: 'drows' }), none = h('p', { class: 'none', hidden: true }, 'No donor matches.');
  const list = h('div', { class: 'dlist', role: 'group', 'aria-label': 'Donors, largest first' }, h('div', { class: 'dhead' }, search, clear), ul, none);
  const status = h('p', { class: 'wstatus', role: 'status' }), panel = h('aside', { class: 'panel' });
  const canvas = h('div', { class: 'canvas' }, edgesEl, list);
  let W = 1000, H = 700, wl = 320, hl = 448, live: { f: FunderRow; amt: number; li: HTMLElement }[] = [], rows: typeof live = [], lines = new Map<string, SVGElement[]>(), queued = false;
  const at = new Map<Member, [number, number]>(), nodes = new Map<Member, HTMLElement>();
  const hot = (key: string, on: boolean): void => { canvas.classList.toggle('hovering', on); for (const l of lines.get(key) || []) l.classList.toggle('hot', on); };
  const hover = (el: HTMLElement, key: string): HTMLElement => { el.addEventListener('mouseenter', () => hot(key, true)); el.addEventListener('mouseleave', () => hot(key, false)); return el; };
  const tip = (m: Member): string => title(m) + ' · ' + m.party + ' · ' + (m.body === 'House' ? 'HD ' : 'SD ') + m.district;

  for (const m of db.site.members) {
    const el = hover(h('button', { type: 'button', class: 'node p' + m.party, 'aria-label': tip(m), onclick: () => pick(state.picked === m.id && state.last === 'member' ? '' : m.id) }, face(m, { link: false })), 'm:' + m.id);
    nodes.set(m, el); canvas.append(el);
  }

  /** Place the rings and size the list for the room there is. Runs again whenever the canvas changes size. */
  function layout(): void {
    W = canvas.clientWidth || W; H = canvas.clientHeight || H;
    const perim = (a: number, b: number): number => Math.PI * (3 * (a + b) - Math.sqrt((3 * a + b) * (a + 3 * b)));
    const house = db.site.members.filter(m => m.body === 'House'), senate = db.site.members.filter(m => m.body !== 'House');
    const order = (a: Member, b: Member): number => PARTY_ORDER(a.party) - PARTY_ORDER(b.party) || Number(a.district) - Number(b.district);
    const aO = W / 2 - 36, bO = H / 2 - 34, dH = clamp(2 * perim(aO, bO) / Math.max(1, house.length) - 12, 10, 26), gap = dH + 8; // the House ring is two deep, staggered
    const aS = aO - gap - dH / 2 - 26, bS = bO - gap - dH / 2 - 22, dS = clamp(perim(aS, bS) / Math.max(1, senate.length) - 12, 12, 34);
    const put = (m: Member, x: number, y: number, d: number): void => {
      at.set(m, [W / 2 + x, H / 2 + y]);
      nodes.get(m)!.style.cssText = `left:${(W / 2 + x).toFixed(1)}px;top:${(H / 2 + y).toFixed(1)}px;--d:${d.toFixed(0)}px`;
    };
    const outer = ring(house.length, aO, bO), inner = ring(house.length, aO - gap, bO - gap);
    house.sort(order).forEach((m, i) => put(m, ...(i % 2 ? inner : outer)[i], dH));
    ring(senate.length, aS, bS).forEach((p, i) => put(senate.sort(order)[i], ...p, dS));
    wl = clamp(2 * (aS - dS / 2 - 64), 180, 340);
    hl = HEAD + ROW * clamp(Math.floor((2 * (bS - dS / 2 - 18) - HEAD) / ROW), 4, 12);
    list.style.cssText = `width:${wl}px;height:${hl}px`;
    edgesEl.setAttribute('viewBox', `0 0 ${W} ${H}`);
    drawEdges();
  }

  /** The list's rows: every donor, or with a member picked, that member's donors by what each gave them. */
  function fill(): void {
    const m = db.member.get(state.picked);
    rows = (m ? (byM.get(m.id) || []).map(p => ({ f: p.f, amt: p.amt })) : db.site.funders.map(f => ({ f, amt: f[3] }))).map(r => ({ ...r,
      li: hover(h('li', { 'data-id': r.f[0] }, h('button', { type: 'button', onclick: () => focusOn(r.f[0]) }, mark(r.f[1]), h('span', null, r.f[1]), h('span', { class: 'mono' }, usdK(r.amt)))), 'f:' + r.f[0]) }));
    ul.replaceChildren(...rows.map(r => r.li));
    search.value = ''; search.placeholder = m ? 'Search ' + plural(rows.length, 'donor') + ' to ' + m.name : 'Search all ' + num(rows.length) + ' donors';
    clear.hidden = !m;
    filter();
  }
  function filter(): void {
    const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    for (const r of rows) r.li.hidden = !words.every(w => r.f[1].toLowerCase().includes(w));
    live = rows.filter(r => !r.li.hidden);
    none.hidden = live.length > 0;
    ul.scrollTop = 0;
    show();
  }
  /** Mark the focused row, optionally bring it into view, and redraw the lines. */
  function show(reveal = false): void {
    for (const r of rows) r.li.classList.toggle('on', r.f[0] === state.focus && state.last === 'funder');
    const i = live.findIndex(r => r.f[0] === state.focus);
    if (reveal && i >= 0) ul.scrollTop = i * ROW - (hl - HEAD - ROW) / 2;
    drawEdges();
  }

  /** One line per gift from the donors now in view. Lit: the focused donor's gifts, or every gift to the picked member. */
  function drawEdges(): void {
    queued = false;
    const top = ul.scrollTop, view = hl - HEAD, y0 = H / 2 - hl / 2 + HEAD, x0 = W / 2 - wl / 2;
    const first = Math.max(0, Math.floor(top / ROW)), last = Math.min(live.length - 1, Math.ceil((top + view) / ROW) - 1), picked = state.last === 'member' ? db.member.get(state.picked) : undefined;
    const inView = live.slice(first, last + 1).map((r, k) => ({ f: r.f, y: (first + k) * ROW + ROW / 2 - top }));
    const fi = live.findIndex(r => r.f[0] === state.focus);
    if (!picked && fi >= 0 && (fi < first || fi > last)) inView.push({ f: live[fi].f, y: fi * ROW + ROW / 2 - top }); // scrolled away: its lines leave from the list's edge
    const pairs = inView.flatMap(r => (gifts.get(r.f[0]) || []).map(p => ({ ...p, y: y0 + clamp(r.y, 5, view - 5), lit: picked ? p.m === picked : p.f[0] === state.focus })));
    const max = Math.max(1, ...pairs.filter(p => p.lit).map(p => p.amt)), got = new Map<Member, number>();
    lines = new Map();
    const paths: SVGElement[] = [];
    for (const p of pairs.sort((a, b) => Number(a.lit) - Number(b.lit))) { // lit lines last, so they sit on top
      const [x2, y2] = at.get(p.m)!, dir = x2 < W / 2 ? -1 : 1, x1 = dir < 0 ? x0 : x0 + wl, reach = Math.min(90, Math.abs(x2 - x1) * 0.5 + 24);
      // Leaves the row level, arrives pointing at the centre, so lines fan out around the ring.
      const el = s('path', { d: `M${x1} ${p.y.toFixed(1)}C${x1 + dir * reach} ${p.y.toFixed(1)} ${(x2 + (W / 2 - x2) * 0.3).toFixed(1)} ${(y2 + (H / 2 - y2) * 0.3).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
        class: 'edge' + (p.lit ? ' on p' + p.m.party : ''), style: p.lit ? 'stroke-width:' + (1.5 + 5 * Math.sqrt(p.amt / max)).toFixed(1) + 'px' : null });
      paths.push(el);
      for (const key of ['m:' + p.m.id, 'f:' + p.f[0]]) lines.set(key, [...(lines.get(key) || []), el]);
      if (p.lit && !picked) got.set(p.m, p.amt);
    }
    edgesEl.replaceChildren(...paths);
    for (const [m, el] of nodes) {
      const amt = got.get(m), on = m.id === state.picked;
      el.className = 'node p' + m.party + (amt != null || m === picked ? ' got' : '') + (on ? ' on' : '');
      el.style.setProperty('--s', (amt != null ? 1 + 0.45 * Math.sqrt(amt / max) : m === picked ? 1.45 : 1).toFixed(2));
      el.dataset.tip = tip(m) + (amt != null ? ' · ' + usdK(amt) : '');
      el.setAttribute('aria-pressed', String(on));
    }
  }
  const later = (): void => { if (!queued) { queued = true; requestAnimationFrame(drawEdges); } };

  let turn = 0;
  async function showPanel(): Promise<void> {
    const mine = ++turn, m = db.member.get(state.picked), f = db.site.funders.find(x => x[0] === state.focus)!;
    if (state.last === 'member' && m) {
      status.textContent = plural((byM.get(m.id) || []).length, 'donor') + ' gave to ' + m.name + '. The list shows them, largest first.';
      panel.replaceChildren(...flat(memberPanel(m, byM.get(m.id) || [], focusOn, () => pick(''))));
      return;
    }
    status.textContent = f[1] + ' gave to ' + plural(f[4], 'member') + '.';
    const full = await node(f[0]);
    if (mine === turn) panel.replaceChildren(...flat(funderPanel(full)));
  }
  function focusOn(id: string): void { state.focus = id; state.last = 'funder'; history.replaceState(null, '', funderHref(id)); show(); showPanel(); }
  function pick(id: string): void { state.picked = id; state.last = id ? 'member' : 'funder'; fill(); if (!id) show(true); showPanel(); }

  search.addEventListener('input', filter);
  clear.addEventListener('click', () => pick(''));
  ul.addEventListener('scroll', later, { passive: true });
  let seen = '';
  new ResizeObserver(() => { const now = canvas.clientWidth + 'x' + canvas.clientHeight; if (now !== seen && canvas.clientWidth) { seen = now; layout(); show(!state.picked); } }).observe(canvas);
  layout(); fill(); show(true); showPanel();
  return { title: 'Money web', wide: true, body: h('div', { class: 'web' },
    h('section', { class: 'stage', 'aria-label': 'Donors and the members they gave to' },
      h('header', { class: 'whead' }, h('h1', { tabindex: -1 }, 'Money web')), canvas,
      h('div', { class: 'wkey' }, status, h('span', null, h('i', { class: 'key pD' }), 'Democrat'), h('span', null, h('i', { class: 'key pR' }), 'Republican'), h('span', null, 'Outer ring House, inner ring Senate'),
        h('span', null, 'A line is money given since ' + db.site.period.from.slice(0, 4) + '; thicker is more'), link(govHref('funders'), 'Donors as a table'))), panel) };
}

const SECTIONS: [keyof Omit<Evidence, 'checked_by' | 'date'>, string][] = [['who', 'Who is behind it'], ['stake', 'What it wants from Virginia'], ['did', 'What it did'],
  ['dispute', 'In dispute'], ['own_case', 'Its own case'], ['other_side', 'The other side']];
const claim = (c: Claim): HTMLElement => h('li', null, c.text, h('small', null, out(c.url, c.outlet || 'Source'), c.date ? ' · ' + c.date : ''));
/** What was researched about a funder, each claim with its source. Null: no evidence file yet; undefined: this one was not researched. */
export const evidenceView = (e: Evidence | null | undefined): Kid => e === null ? null : !e ? h('p', { class: 'sub' }, 'Who is behind it and what it wants: not researched by us yet.')
  : [SECTIONS.map(([key, heading]) => [h('h3', null, heading), e[key]?.length ? h('ul', { class: 'claims' }, e[key]!.map(claim)) : h('p', { class: 'sub' }, 'Not found by us.')]),
    h('p', { class: 'source' }, 'Researched with AI help' + (e.date ? ', ' + e.date : '') + '. Checked by: ' + (e.checked_by || 'nobody yet') + '.')];

function funderPanel(f: FNode): Kid {
  const max = f.to[0]?.total || 1, d = f.total ? f.toD / f.total : 0;
  const rows = f.to.map(g => h('li', null, face(g.m), h('span', { class: 'grow' }, h('span', { class: 'line' }, link(memberHref(g.m), title(g.m)), h('span', { class: 'mono' }, usd(g.total))),
    bar(g.total, max, 'p' + g.m.party), h('small', null, plural(g.gifts, 'gift') + ' · ' + (g.first === g.last ? g.first : g.first + ' to ' + g.last)))));
  // How the members it gave to voted, each counted in proportion to the money; shown only with three or more of them.
  const gaps = f.to.length < 3 ? [] : db.site.directions.map((x, i) => {
    const got = f.to.map(g => [share(g.m, i), g.total]).filter((e): e is [number, number] => e[0] != null), all = shares(i, () => true);
    return { x, base: all.reduce((a, b) => a + b, 0) / (all.length || 1), v: got.length < 3 || !db.usable[i] ? null : got.reduce((a, [sh, v]) => a + sh * v, 0) / got.reduce((a, e) => a + e[1], 0) };
  }).filter((o): o is { x: Dir; base: number; v: number } => o.v != null).sort((a, b) => Math.abs(b.v - b.base) - Math.abs(a.v - a.base)).slice(0, 4);
  return [
    h('header', { class: 'phead' }, mark(f.name, f.id), h('div', null, h('h2', null, f.name), h('p', null, cap(f.kind) + (f.spellings > 1 ? ' · filed under ' + f.spellings + ' spellings' : '')))),
    f.about ? h('p', null, f.about.text, ' ', out(f.about.source, 'Source'), h('small', null, ' · written by an AI rater from that page and checked against it by a second one')) : null,
    h('p', { class: 'big mono' }, usd(f.total)),
    h('p', { class: 'sub' }, 'given to ' + plural(f.to.length, 'member') + ' of the ' + db.meta.session + ', since ' + db.site.period.from.slice(0, 4)),
    f.kin, h('p', null, h('a', { class: 'btn', href: pathsHref(f.id) }, 'Follow its money through committees')),
    f.total ? [partyBar(f.toD, f.total), h('p', { class: 'split' }, h('span', null, pct(d) + ' to Democrats'), h('span', null, pct(1 - d) + ' to Republicans'))] : null,
    f.to.length ? [h('h3', null, 'Recipients ', h('span', { class: 'count' }, f.to.length)), h('ol', { class: 'recips' }, fold(rows, 8, 'recipients'))] : h('p', { class: 'sub' }, 'No gifts to members of this session.'),
    f.funded ? [h('h3', null, 'Funded by'), f.funded.length ? f.funded.map(c => [h('p', { class: 'sub' }, link(pathsHref(c.id), c.name)), fundedBy(c.parts, c.total)]) : fundedBy([], 0)] : null,
    evidenceView(f.found),
    gaps.length ? [h('h3', null, 'How the members it funded voted'),
      h('p', { class: 'sub' }, 'The dot is the members it funded, counted by dollar. The ring is all ' + db.site.members.length + ' members. A gap is a match, not a cause: most of it follows from which party the money went to.'),
      h('ul', { class: 'leanings' }, gaps.map(o => h('li', null,
        h('span', { class: 'line' }, h('b', null, cap(o.v >= 0.5 ? o.x.side_1 : o.x.side_2)), h('span', { class: 'mono' }, pct(Math.max(o.v, 1 - o.v)) + ' · all ' + pct(o.v >= 0.5 ? o.base : 1 - o.base))),
        track('Funded members ' + pct(o.v) + ' toward ' + o.x.side_1 + ', all members ' + pct(o.base), [['ring', o.base], ['at', o.v]], o.x))))] : null,
    f.others.length ? [h('h3', null, 'Also gave to candidates who are not members ', h('span', { class: 'count' }, f.others.length)),
      h('p', { class: 'sub' }, usd(f.others.reduce((a, o) => a + o.total, 0)) + ' in all, not counted above.'),
      h('ol', { class: 'recips' }, fold(f.others.map(o => h('li', null, h('span', { class: 'line' }, link(politicianHref(o.id), o.name), h('span', { class: 'mono' }, usd(o.total))))), 8, 'candidates'))] : null,
    f.said.length ? [h('h3', null, 'In the news ', h('span', { class: 'count' }, f.said.length)), newsList(f.said.slice(0, 8), f.name)] : null,
    sourceMoney(), gaps.length ? sourceVotes() : null];
}

function memberPanel(m: Member, gave: Pair[], focusOn: (id: string) => void, close: () => void): Kid {
  const max = gave[0]?.amt || 1, found = gave.reduce((a, p) => a + p.amt, 0);
  const rows = gave.map(p => h('li', null, mark(p.f[1]), h('span', { class: 'grow' },
    h('span', { class: 'line' }, h('button', { type: 'button', class: 'as-link', onclick: () => focusOn(p.f[0]) }, p.f[1]), h('span', { class: 'mono' }, usd(p.amt))), bar(p.amt, max), h('small', null, p.f[2]))));
  return [
    h('header', { class: 'phead' }, face(m, { link: false }), h('div', null, h('h2', null, m.name), h('p', null, ROLE[m.body] + ' · ', partyChip(m))),
      h('button', { type: 'button', class: 'x', 'aria-label': 'Back to all donors', onclick: close }, '×')),
    h('p', { class: 'big mono' }, m.raised == null ? usd(found) : usd(m.raised)),
    h('p', { class: 'sub' }, m.raised == null ? 'from the donors we matched; no campaign committee total found' : 'raised since ' + db.site.period.from.slice(0, 4) + '; ' + plural(gave.length, 'donor') + ' listed here'),
    m.kinds && m.raised ? kindsBar(m.kinds, m.raised) : null,
    gave.length ? [h('h3', null, 'Donors ', h('span', { class: 'count' }, gave.length)), h('ol', { class: 'recips' }, fold(rows, 8, 'donors'))] : h('p', { class: 'sub' }, 'No donor matched to this member.'),
    h('p', null, h('a', { class: 'btn primary', href: memberHref(m) }, 'Open ' + m.name.split(' ')[0] + '\'s record'), ' ', h('a', { class: 'btn', href: pathsHref(m.id) }, 'Money paths')),
    sourceMoney()];
}
