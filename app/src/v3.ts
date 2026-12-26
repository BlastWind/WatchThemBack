// The site (static/index.html): a money web, politicians like profiles, topics that open to their bills, bills laid out like pull requests.
// Data: what build/build_v2.py and build/build_v3.py write, plus the topic, money and funder files of the first site.
// Wording stays neutral: what was voted, what was given, never why.
import { bodies, bodyShown, bodySwitch, roleOf, seatOf, subjectLabel, routineCards, routineName, routineHref, ROUTINE_ID, visit, missedNote, moneyDates, h, flat, likeness, photoCredit, db, get, entry, load, loadBills, loadFunders, loadTopics, saidOf, newsList, usd, usdK, pct, num, times, plural, cap, median, day, billName, partyWord, splitText, partyTicks, ticksSaid, share, shares, kindsBar, 
  memberHref, topicHref, moneyHref, billHref, link, out, icon, title, face, who, partyChip, facts, leanKey, tallyBar, bar, track, statePill, tone, label, billRow, patronWord,
  countBreaks, tabs, filterBox, fold, seg, drop, box, sourceVotes, sourceMoney, sourceTopics, here, govHref, politicianHref,
  crumbsOf as crumbs, measures, parts, pageHead, spectrum, type Kid, type Body, type Split, type Member, type TopicCard, type BillPage, type BillRow, type Roll, type View, type Gov, type Committees } from './v3lib.js';
import { about, byState, govName, home, homeLinks, limits } from './v3home.js';
import { money as moneyWeb, funderPage } from './v3money.js';
import { gapLink, notLoaded, transparency } from './v3transparency.js';
import { ACTS, billsBy, type ActKind, type OfficeDTO } from './v3office.js';
import { actsOf, asked, BY_COMMITTEE, committeeCards, askedRow, putToVoters, ballotView, budgetOf, budgetTab, committeeHref, committeeView, committeesView, officeTabs, searchable, type Hit } from './v3more.js';
import { latest, missedWin, politiciansOf, standing, startsLater, statewideNow, type Run, type SeatDTO, type Sources, type Standing } from './v3people.js';
import { axesOverview, billsIn, billTags, BY_AXIS, directionHref, directionView, placements, sideOf, standsHref, type DirectionsDTO, lawHref, lawsView, lawView, topicTags } from './v3reach.js';
import { adopted, standOf, billsOn, kindOf, MEASURES, toward, type MeasureKind } from './v3sums.js';
import { prefs, readSettings, cutWords, reaches, allowed, RANGE, DEFAULTS, type Settings } from './v3settings.js';

type Cell = 'A' | 'B' | 'y' | 'n' | '-' | '';
interface Tally { yeas: number; nays: number; by_party: Split; date: string; lis_url: string }
interface TopicBill { number: string; title: string; lis_url: string; end: string; reason: string; outcome: string | null; via: { id: string; question: string } | null; votes: Partial<Record<Body, Tally>> }
interface TopicPage { topic: TopicCard; subjects: { id: string; name: string }[]; parent: { id: string; question: string } | null; children: { id: string; question: string }[]; bills: TopicBill[];
  chambers: Record<Body, { bills: string[]; members: { id: string; cells: Cell[] }[] }> }
interface Break { number: string; body: Body; lis_url: string; roll_url: string; date: string; vote: 'Y' | 'N'; by_party: Split; yeas: number; nays: number; topic: string; reason: string }
interface MemberVotes { breaks: Break[]; topics: [id: string, a: number, b: number][] }
interface Money { total_raised: number; contributions: number; committees: { name: string }[]; by_kind: Record<'individuals' | 'businesses_and_organisations' | 'political_committees', { total: number }>; top_funders: { id: string; name: string; kind: string; industry?: string; total: number; gifts: number }[];
  spent?: { total: number; payments: number; to_committees: number; by_category: { id: string; name: string; total: number; payments: number }[]; top_payees: { name: string; total: number; payments: number; committee: string; purposes: string[] }[] } }
type Days = Record<string, [date: string, cast: number, missed: number][]>;



/** The subject and topic the reader last came through. One topic can be in several subjects, and one bill on several topics. */
const came = { subject: '', topic: '' };
/** Topics / subject / topic: the way the reader came when it fits, else the first of each. */
function topicPath(ids: string[], subjects: string[] = []): [text: string, href: string][] {
  const t = db.topic.get(ids.includes(came.topic) ? came.topic : ids[0]), subs = t ? t.subject_ids : subjects.length ? subjects : [NO_SUBJECT], sid = subs.includes(came.subject) ? came.subject : subs[0];
  const name = db.topics.subjects.find(x => x.id === sid)?.name || 'No subject';
  return [['Issues', govHref('issues')], [name, govHref('issues/' + sid)], ...(t ? [[t.question, topicHref(t.id)] as [string, string]] : [])];
}

// ---- bill ----
const chamberOf = (letter: string): string => letter === 'G' ? db.meta.names.executive : bodies().find(b => b.letter === letter)?.name || letter;
const stageName = (r: Roll): string => r.stage === 'final passage' ? 'Floor vote, final' : r.stage === 'floor' ? 'Floor vote' : (r.committee || cap(r.stage)) + (r.stage === 'subcommittee' ? ' (subcommittee)' : '');
/** A history line that hides a vote, as names.json describes it: the link to the checklist question that says what is missing. */
const unseen = (letter: string, text: string): Kid => { const u = db.meta.names.unseen; return u && letter === u.letter && new RegExp(u.line, 'i').test(text) ? [' ', gapLink(u.gap, u.text)] : null; };
async function bill(key: string, tab: string): Promise<View> {
  const [b, coms, tags, question] = await Promise.all([entry<BillPage>('v3/bill', key), get<Committees>('v3-committees'), billTags(key), db.meta.names.to_voters.includes(key.replace(/^\d{4}-|\d+$/g, '')) ? loadBills().then(() => putToVoters(key)) : undefined]), name = billName(key), patron = b.patron?.id ? db.member.get(b.patron.id) : null;
  const rolls = Object.entries(b.rolls).sort((x, y) => x[1].date.localeCompare(y[1].date)), topics = b.topics.map(t => ({ ...t, t: db.topic.get(t.id) })).filter((t): t is typeof t & { t: TopicCard } => !!t.t);
  const finals = bodies().map(({ name: body }) => rolls.filter(([, r]) => r.body === body && r.stage === 'final passage').pop()?.[1]).filter((r): r is Roll => !!r);
  const committees = [...new Set(rolls.filter(([, r]) => r.committee).map(([, r]) => r.body + ' ' + r.committee))];
  const base = billHref(key), o = b.outcome;

  const timeline = (): Kid => [
    h('article', { class: 'box desc' },
      h('header', null, patron ? [face(patron), h('span', null, link(memberHref(patron), h('b', null, title(patron))), ' ', partyChip(patron), ' introduced this bill', b.introduced ? ' on ' + day(b.introduced, true) : '')]
        : h('span', null, 'Introduced', b.patron?.name ? ' by ' + b.patron.name : '', b.introduced ? ' on ' + day(b.introduced, true) : '')),
      h('div', null, b.summary ? [h('p', { class: 'kicker' }, b.summary_kind || 'Summary'), h('p', null, b.summary)] : h('p', { class: 'sub' }, 'No summary found by us.'))),
    h('ol', { class: 'timeline' }, b.history.map(([date, chamber, text, ref]) => {
      const r = ref ? b.rolls[ref] : null;
      return h('li', { class: r ? 'vote' : null }, h('span', { class: 'badge' }, icon(r ? 'vote' : 'dot')),
        h('div', null, h('p', null, h('b', null, chamberOf(chamber)), ' ', text, unseen(chamber, text)),
          r ? h('a', { class: 'tally', href: base + '/votes', title: 'See how each member voted' }, tallyBar(r), h('span', { class: 'mono' }, r.yeas + '–' + r.nays)) : null),
        h('time', { datetime: date }, day(date, date.slice(0, 4) !== b.introduced.slice(0, 4))));
    }), o ? h('li', { class: 'end ' + tone(o.outcome) }, h('span', { class: 'badge' }, icon(tone(o.outcome))), h('div', null, h('p', null, h('b', null, cap(o.outcome)), o.place ? ' in ' + [o.chamber, o.place].filter(Boolean).join(' ') : '')), h('time', { datetime: o.date }, day(o.date))) : null)];

  const votes = (): Kid => rolls.length ? rolls.map(([ref, r]) => {
    const group = (heading: string, ids: string[]): Kid => ids.length ? h('div', { class: 'vgroup' }, h('h3', null, heading + ' ', h('span', { class: 'count' }, ids.length)),
      h('div', { class: 'faces' }, ids.map(id => db.member.get(id)).filter((m): m is Member => !!m).sort((x, y) => x.party.localeCompare(y.party) || x.name.localeCompare(y.name)).map(m => face(m)))) : null;
    const what = b.history.find(x => x[3] === ref)?.[2];
    return box([h('span', null, h('b', null, r.body + ': ' + stageName(r)), h('small', null, day(r.date, true) + (what ? ': ' + what : ''))), out(r.url, 'Roll call on ' + db.meta.names.bills_site, icon('ext'))],
      h('p', { class: 'tally wide' }, h('span', { class: 'mono big' }, r.yeas + '–' + r.nays), tallyBar(r)),
      h('p', { class: 'sub' }, splitText(r.by_party)),
      r.printed ? h('p', { class: 'sub' }, 'The record prints ' + r.printed.join('–') + ', but its list of names is one short. We count the names.') : null,
      group('Yes', r.votes.Y), group('No', r.votes.N), group('Not voting or abstaining', r.votes.O));
  }) : h('p', { class: 'blank' }, 'No recorded vote on this bill.');

  const topicCards = (): Kid => topics.length ? [topics.map(t => box([link(topicHref(t.id), h('b', null, t.t.question)), t.centrality === 'secondary' ? label('Secondary issue') : null],
    h('p', null, t.end === 'mixed' ? label('Parts move toward each end') : [label('Moves toward ' + t.end, undefined, 'e' + t.end), ' ', cap(t.end === 'A' ? t.t.end_a : t.t.end_b)]),
    h('p', null, t.reason), h('p', { class: 'sub' }, cap(t.basis) + '.' + (t.centrality === 'secondary' ? ' A side provision of this bill: votes on it do not count toward where a member stands on this issue.' : '')))), sourceTopics()] : h('p', { class: 'blank' }, b.routine == null ? 'This bill is not placed on any issue.' : [label(routineName(b.routine), routineHref()), ' It has no two ends to take, so it is on no issue. Two AI raters agreed on this; no person has checked it.']);

  const side = h('aside', { class: 'side' },
    h('section', null, h('h2', null, cap(patronWord())), patron ? who(patron) : h('p', null, b.patron?.name || 'Not found by us'), b.patrons.length ? [h('h2', null, 'Co-patrons ', h('span', { class: 'count' }, b.patrons.length)), h('ul', { class: 'plain' }, fold(b.patrons.map(([id, role]) => { const p = db.member.get(id); return h('li', null, p ? link(memberHref(p), title(p) + (p.party && ' (' + p.party + ')')) : id, role === 'chief co-patron' ? h('small', null, 'chief co-patron') : null); }), 6, 'co-patrons'))] : db.meta.names.patron ? null : h('p', { class: 'sub' }, 'No co-patron listed.')),
    h('section', null, h('h2', null, 'Outcome'), statePill(o?.outcome || null), o ? h('p', { class: 'sub' }, o.line + (o.date ? ', ' + day(o.date, true) : '')) : null),
    question ? h('section', null, h('h2', null, 'Put to the voters'), h('p', null, link(govHref('ballot/' + question.id), question.title)), h('p', { class: 'sub' }, cap(question.result) + ' ' + day(question.date, true))) : null,
    finals.length ? h('section', null, h('h2', null, 'Final votes'), finals.map(r => h('a', { class: 'tally', href: base + '/votes' }, h('span', { class: 'mono' }, r.body + ' ' + r.yeas + '–' + r.nays), tallyBar(r)))) : null,
    b.governor?.length ? h('section', null, h('h2', null, db.meta.names.executive), h('ul', { class: 'plain' }, b.governor.map(([date, action, chapter, name]) =>
      h('li', null, cap(action) + (chapter ? ', Chapter ' + chapter : '') + ', ' + day(date, true), h('p', { class: 'sub' }, name))))) : null,
    b.referred?.length ? h('section', null, h('h2', null, 'Referred to'), h('ul', { class: 'plain' }, b.referred.map(c => h('li', null, coms[c] ? link(committeeHref(c), coms[c][1] + ' ' + coms[c][0]) : c)))) : null,
    b.laws ? h('section', null, h('h2', null, 'Code sections changed'), b.laws.length ? h('ul', { class: 'plain' }, b.laws.map(([sec, heading]) => h('li', null, link(lawHref(sec), '§ ' + sec), h('small', null, ' ' + heading))))
      : h('p', { class: 'sub' }, o?.outcome !== 'became law' ? 'None: it did not become law.' : b.session.slice(0, 4) >= db.meta.sessions[0]![0].slice(0, 4) ? 'Not found by us yet: ' + db.meta.names.law + ' online does not yet cite this session\'s laws.' : 'None found by us. Some laws change no section of the Code, such as a budget or a one-time act.')) : null,
    committees.length ? h('section', null, h('h2', null, 'Committees that voted'), h('ul', { class: 'plain' }, committees.map(c => h('li', null, c)))) : null,
    topics.length ? h('section', null, h('h2', null, 'Issues'), h('p', { class: 'labels' }, topics.map(t => label(t.t.question, topicHref(t.id))))) : null,
    b.subjects.length ? h('section', null, h('h2', null, plural(b.subjects.length, 'Subject').replace(/^\d+ /, '')), h('p', { class: 'labels' }, b.subjects.map(subjectLabel))) : null,
    tags.length ? h('section', null, h('h2', null, tags.length === 1 ? 'Political axis' : 'Political axes'), h('p', { class: 'labels' }, tags), h('p', { class: 'sub' }, 'Taken from its issue, not judged on this bill alone.')) : null,
    patron?.top.length ? h('section', null, h('h2', null, 'Largest donors of the ' + patronWord()),
      h('ol', { class: 'plain' }, patron.top.slice(0, 5).map(([id, fname, total]) => h('li', { class: 'line' }, link(moneyHref(id), fname), h('span', { class: 'mono' }, usdK(total))))),
      h('p', { class: 'sub' }, 'Given to their campaign, ' + moneyDates() + '. Not tied to this bill.')) : null,
    h('section', null, out(b.lis_url, 'This bill on ' + db.meta.names.bills_site, icon('ext'))));

  return { title: name + ': ' + b.title, body: [
    h('header', { class: 'head' }, crumbs(...topicPath(topics.map(t => t.id), b.subjects), [name]),
      h('h1', { tabindex: -1 }, b.title, ' ', h('span', { class: 'hnum' }, name)),
      h('p', { class: 'meta' }, statePill(o?.outcome || null), h('span', null, patron || b.patron?.name ? [patron ? link(memberHref(patron), title(patron)) : b.patron!.name, ' introduced it'] : 'Introduced', b.introduced ? ' ' + day(b.introduced, true) : '',
        '. ' + plural(b.history.length, 'step') + ', ' + plural(rolls.length, 'recorded vote'), o?.date ? ', last action ' + day(o.date, true) : ''))),
    tabs(base, tab, [['', 'Timeline', b.history.length], ['votes', 'Votes', rolls.length], ['issues', 'Issues', topics.length]]),
    h('div', { class: 'split' }, h('div', { class: 'main' }, tab === 'votes' ? votes() : tab === 'issues' ? topicCards() : timeline(), sourceVotes()), side)] };
}

// ---- member ----
function calendar(all: [string, number, number][]): Kid {
  if (!all.length) return h('p', { class: 'blank' }, 'No recorded vote found by us.');
  const years = [...new Set(all.map(d => d[0].slice(0, 4)))].reverse(), of = h('div', null);
  const show = (y: string): void => of.replaceChildren(...flat([years.length > 1 ? seg('Year', years.map((x): [string, string] => [x, x]), y, show) : null, oneYear(all.filter(d => d[0].startsWith(y)))]));
  show(years[0]);
  return of;
}
function oneYear(days: [string, number, number][]): Kid {
  const by = new Map(days.map(d => [d[0], d])), max = Math.max(...days.map(d => d[1])), cast = days.reduce((a, d) => a + d[1], 0), missed = days.reduce((a, d) => a + d[2], 0);
  const at = (iso: string): Date => new Date(iso + 'T12:00:00'), start = at(days[0][0]), end = at(days[days.length - 1][0]);
  start.setDate(start.getDate() - start.getDay()); // back to Sunday, so each column is one week
  const cells: HTMLElement[] = [], tip = h('div', { class: 'cal-tip', hidden: true }), months: HTMLElement[] = [];
  for (let d = new Date(start), i = 0; d <= end; d.setDate(d.getDate() + 1), i++) {
    const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'), v = by.get(iso);
    const level = v && v[1] ? 1 + Math.min(3, Math.floor(4 * v[1] / (max + 1))) : 0;
    cells.push(h('i', { class: 'lv' + level + (v && v[2] && !v[1] ? ' miss' : ''), 'data-tip': day(iso) + ': ' + (v ? plural(v[1] + v[2], 'vote') + (v[2] ? ', ' + num(v[2]) + ' missed' : '') : 'no votes') }));
    if (d.getDate() <= 7 && d.getDay() === 0) months.push(h('span', { style: 'grid-column:' + (i / 7 + 1) }, d.toLocaleDateString('en-US', { month: 'short' })));
  }
  const active = days.filter(d => d[1]).length, tile = (n: number, text: string): HTMLElement => h('div', null, h('dd', { class: 'mono' }, num(n)), h('dt', null, text));
  /** What the pointed-at day held, over it at once; kept inside the calendar's width. */
  const point = (e: Event): void => {
    const cell = e.target as HTMLElement, text = cell.dataset?.tip; tip.hidden = !text; if (!text) return;
    tip.textContent = text; const box_ = tip.parentElement!.getBoundingClientRect(), c = cell.getBoundingClientRect(), half = tip.offsetWidth / 2;
    tip.style.left = Math.max(half, Math.min(box_.width - half, c.left + c.width / 2 - box_.left)) + 'px'; tip.style.top = c.top - box_.top + 'px';
  };
  return h('div', { class: 'cal-row' },
    h('div', { class: 'cal-side', style: '--weeks:' + Math.ceil(cells.length / 7), onpointerover: point, onpointerleave: () => { tip.hidden = true; } }, tip, h('div', { class: 'cal-wrap' }, h('div', { class: 'cal-months', 'aria-hidden': 'true' }, months),
      h('div', { class: 'cal', role: 'img', 'aria-label': 'Votes cast on each day of the year, darker for more' }, cells)),
      h('p', { class: 'cal-key', 'aria-hidden': 'true' }, 'Fewer ', [0, 1, 2, 3, 4].map(l => h('i', { class: 'lv' + l })), ' More')),
    h('dl', { class: 'tiles' }, tile(cast, 'votes cast'), tile(active, active === 1 ? 'day with a vote' : 'days with a vote'), tile(missed, 'votes missed')));
}

/** A box that an address can point at: /us-va/issue/<id>#bills. */
const part = (id: string, ...kids: Parameters<typeof box>): HTMLElement => { const el = box(...kids); el.id = id; return el; };
/** One person's page: the same for everyone who holds or ran for an office. What they did in office depends on the office: a legislator's
 *  votes and bills, the panels of the office's powers (v3office.ts), or nothing for someone who holds none. */
async function profile(id: string, tab: string): Promise<View> {
  const seatsRun = await loadSeats(), run = politiciansOf(seatsRun).find(p => p.id === id || (!!p.member && p.member === id)), m = db.member.get(id) || (run && db.member.get(run.member));
  if (!m && !run) return notFound(['No politician with that id. ', link(govHref(), 'Find one in the money web'), '.']);
  const key = m?.id || run!.id, office = run && statewideNow(seatsRun, bodies().map(b => b.name), db.meta.names.terms_start).get(run.id), votes = m ? await legislator(m) : null;
  const [job, acts, funds, all, when] = await Promise.all([run ? get<Record<string, OfficeDTO>>('v3-offices').catch((): Record<string, OfficeDTO> => ({})).then((x): OfficeDTO | undefined => x[run.id]) : undefined, run ? actsOf(run.id) : {}, entry<Money>('money', key).catch(() => null), saidOf(key), get<QuartersDTO>('v3-quarters').catch(() => null)]);
  const name = m?.name || run!.name, party = m?.party || run?.party || '', raised = m && !office ? m.raised : funds?.total_raised ?? null, said = all.news, last = run && latest(run);
  const top = m?.top.length ? m.top : (funds?.top_funders || []).slice(0, 6).map((f): [string, string, number] => [f.id, f.name, f.total]);
  const fact = (what: string, value: Kid): HTMLElement => h('div', null, h('dt', null, what), h('dd', { class: 'mono' }, value));
  const col = h('aside', { class: 'pcol' }, m ? face(m, { link: false, large: true }) : h('span', { class: 'face' + ringOf(party), role: 'img', 'aria-label': name }, likeness({ id: key, name }, true)), photoCredit(m || { id: key }),
    h('h1', { tabindex: -1 }, name), h('p', { class: 'lede' }, office || (job?.until && !(m && !m.left) ? 'Former ' + job.office + ', ' + job.since.slice(0, 4) + ' to ' + job.until.slice(0, 4) : m ? (m.left ? 'Former ' + seatOf(m).replace(roleOf(m.body), r => r.toLowerCase()) : seatOf(m)) : ranAs(last!))),
      office && m?.left ? h('p', { class: 'sub' }, seatOf(m) + ' before that') : null, job && job.until && last && /^lost/.test(last.result) ? h('p', { class: 'sub' }, 'Lost: ' + seatName(last) + ', ' + last.cycle.slice(0, 4)) : null,
    h('p', null, h('span', { class: 'pchip' + ringOf(party) }, partyText(party))),
    h('dl', { class: 'facts' }, db.site.period ? fact('Raised, ' + moneyDates(), raised == null ? 'Not found' : usd(raised)) : null, votes?.facts.map(([what, value]) => fact(what, value)),
      job?.acts ? ACTS.map(([kind, what]) => fact('Bills: ' + what.toLowerCase(), num(billsBy(job.acts!, kind).length))) : null, job?.ties ? fact('Tied ' + job.presides + ' votes', num(job.ties.length)) : null), run && raised != null && (office || (m && !m.left)) ? missedNote(missedWin(run, db.site.period!.from)) : null,
    votes?.seats, top.length ? h('section', null, h('h2', null, 'Largest donors'), h('ol', { class: 'plain' }, top.map(([fid, who, total]) => h('li', { class: 'line' }, link(moneyHref(fid), who), h('span', { class: 'mono' }, usdK(total)))))) : null,
    db.site.period ? h('p', null, link(moneyHref(key), 'See them in the money web')) : null, run ? h('section', null, h('h2', null, 'Elections'), electionsView(run.runs)) : null);
  const money = (): Kid => funds ? [followMoney(key), when?.of[key] ? quarterly(when.first, when.of[key], run?.runs || []) : null, moneyView(funds)] : h('p', { class: 'blank' }, !db.site.period ? 'Campaign money is not on this site yet for ' + db.meta.names.place + '.' : 'We found no itemised gifts to a campaign committee of theirs in this period. That can be a gap in our matching, not a finding.');
  type Tab = [id: string, text: string, count: number | undefined, show: () => Kid | Promise<Kid>];
  const inOffice: Tab[] = job ? [['', 'Overview', undefined, () => officeOverview(job, key)], ...(job.acts ? [['actions', 'Actions on bills', new Set(job.acts.map(a => a[0])).size, () => actionsView(job)] as Tab] : []), ...officeTabs(acts)] : officeTabs(acts);
  const did: Tab[] = [...inOffice, ...(votes ? votes.tabs.map((t): Tab => job && !t[0] ? ['chamber', 'In the ' + m!.body, t[2], t[3]] : t) : [])]; // someone who sat in a chamber and then took such an office has both
  const shared: Tab[] = [['money', 'Money', undefined, money], ['news', 'News', said.length, () => newsList(said, name)]], has = did.length > 0;
  const names: Tab[] = votes && !job ? [...did.slice(0, 2), shared[0], ...did.slice(2), shared[1]] : [...did, ...(has ? shared : shared.map((t, i): Tab => i ? t : ['', ...t.slice(1)] as unknown as Tab))]; // nobody without an office has an overview: their money opens first
  const now = names.find(t => t[0] === tab) || names[0];
  return { title: name, body: [crumbs(['Money web', govHref()], [name]),
    h('div', { class: 'profile' }, col, h('div', { class: 'main' }, tabs(politicianHref(key), now[0], names.map(([to, text, count]) => count == null ? [to, text] : [to, text, count])), await now[3]()))] };
}
const sourceActs = (): HTMLElement => h('p', { class: 'source' }, 'From the bill histories of the ' + db.meta.session + ' that ', out(db.meta.source_url, db.meta.source_name), ' publishes.');
/** The panels of an office's powers, and what the law lets it do. */
function officeOverview(job: OfficeDTO, key: string): Kid {
  const row = (number: string): BillRow | undefined => db.bills.find(b => b[0] === number), vetoes = job.acts ? billsBy(job.acts, 'vetoed') : [];
  return [box(h('b', null, 'What this office does'), h('p', null, job.does, ' ', out(job.source, job.source_name)), job.untracked && !job.until ? h('p', { class: 'sub' }, job.untracked) : null),
    job.acts ? box(h('b', null, 'Vetoed ' + plural(vetoes.length, 'bill')), h('p', { class: 'sub' }, 'A veto or a signature is a decision on a finished bill, not a vote, so there is no party score here. ', link(politicianHref(key) + '/actions', 'See every action on a bill')),
      h('ul', { class: 'list' }, fold(vetoes.map(([n]) => row(n)).filter((b): b is BillRow => !!b).map(b => billRow(b)), 6, 'vetoes'))) : null,
    job.ties ? box(h('b', null, plural(job.ties.length, 'tied vote') + ' in the ' + job.presides), h('p', { class: 'sub' }, 'Votes of the whole ' + job.presides + ' where the ' + roleOf(job.presides!).toLowerCase() + 's split evenly, since ' + day(job.since, true) + (job.until ? ' and until ' + day(job.until, true) : '') + '. The files name the chair\'s own vote on ' + num(job.ties.filter(t => t[2]).length) + ' of them.'),
      job.ties.length ? h('ul', { class: 'list' }, fold([...job.ties].reverse().map(([n, date, vote, y, x, url, line]) => h('li', null,
        h('p', null, vote ? label('Voted ' + vote, undefined, vote) : label('Vote not found by us'), ' ', link(billHref(n), h('b', null, billName(n))), ' ', row(n)?.[2] || ''), h('small', null, day(date, true) + '. ' + line + '. '), out(url, 'Roll call'))), 8, 'tied votes')) : null) : null,
    job.acts || job.ties ? sourceActs() : null];
}
let actKind: ActKind = 'vetoed';
function actionsView(job: OfficeDTO): Kid {
  const list = billsBy(job.acts!, actKind), rows = list.flatMap(([n, date]) => { const b = db.bills.find(x => x[0] === n); if (!b) return []; const li = billRow(b); li.querySelector('div')!.append(h('small', null, ACTS.find(a => a[0] === actKind)![1] + ' ' + day(date, true))); return [li]; });
  return [h('div', { class: 'toolbar' }, filterBox('Find a bill', () => rows), seg('Action', ACTS.map(([k, text]): [ActKind, string] => [k, text + ' ' + num(billsBy(job.acts!, k).length)]), actKind, k => { actKind = k; route(); })),
    h('div', { class: 'box flush' }, h('ul', { class: 'list' }, fold(rows, 30, 'bills'))), h('p', { class: 'sub' }, 'A bill sent back for changes and later approved is under both.'), sourceActs()];
}
/** A legislator's own part of the page: the facts, the committee seats and the tabs about votes and bills. */
async function legislator(m: Member): Promise<{ facts: [string, string][]; seats: HTMLElement; tabs: [string, string, number | undefined, () => Kid | Promise<Kid>][] }> {
  const own = partyWord(m.party) + 's', agreed = cutWords(prefs.now.cut), session = db.meta.session.replace(' sessions', '');
  const [d, coms, asked] = await Promise.all([entry<MemberVotes>('v2/member', m.id), get<Committees>('v3-committees'), budgetOf(m.id)]), introduced = db.bills.filter(b => b[4] === m.id);
  const seats = Object.entries(coms).filter(([, c]) => c[3].includes(m.id)), subsOf = (id: string): string[] => seats.filter(([, c]) => c[2] === id).map(([, c]) => c[0]);
  const seatList = seats.length ? h('section', null, h('h2', null, 'Committees'), h('ul', { class: 'plain' }, seats.filter(([, c]) => !c[2]).map(([id, c]) =>
      h('li', null, link(committeeHref(id), c[0]), subsOf(id).length ? h('small', null, 'Subcommittees: ' + subsOf(id).join(', ')) : null))))
      : h('section', null, h('h2', null, 'Committees'), h('p', { class: 'sub' }, m.left ? 'None now: they left the ' + m.body + '.' : !Object.keys(coms).length && await notLoaded('committees') ? 'Not on this site yet.' : 'No seat found by us.'));
  const before = db.meta.sessions.map(([s, name]) => ({ name, on: Object.values(coms).filter(c => !c[2] && c[4][s]?.includes(m.id)).map(c => c[0]) })).filter(x => x.on.length);
  if (before.length) seatList.append(h('details', null, h('summary', null, 'Earlier sessions'), h('ul', { class: 'plain' }, before.map(x => h('li', null, h('b', null, x.name), h('small', null, ': ' + x.on.join(', ')))))));

  const overview = async (): Promise<Kid> => {
    const days = (await get<Days>('v3-days'))[m.id] || [];
    const leanings = db.site.directions.map((x, i) => ({ x, i, v: share(m, i), n: m.dirs[i][0] + m.dirs[i][1] })).filter(o => db.usable[o.i] && o.v != null).map(o => {
      const v = o.v!;
      return h('li', null, h('span', { class: 'line' }, link(directionHref(o.x, m), h('b', null, cap(v >= 0.5 ? o.x.side_1 : o.x.side_2))), h('span', { class: 'mono' }, pct(Math.max(v, 1 - v)) + ' of ' + o.n + ' votes')),
        track(pct(v) + ' toward ' + o.x.side_1 + '. ' + ticksSaid(o.i, m.body), [...partyTicks(o.i, m.body), ['at', v]], o.x));
    });
    const topicRows = d.topics.map(([tid, a, b]) => ({ t: db.topic.get(tid), a, b })).filter((o): o is { t: TopicCard; a: number; b: number } => !!o.t).sort((x, y) => y.a + y.b - x.a - x.b).map(({ t, a, b }) =>
      h('li', null, h('span', { class: 'line' }, link(topicHref(t.id), t.question), h('span', { class: 'mono' }, a + b)),
        h('small', null, plural(Math.max(a, b), 'vote') + ' toward: ' + (a >= b ? t.end_a : t.end_b) + (Math.min(a, b) ? '. ' + plural(Math.min(a, b), 'vote') + ' the other way.' : '.'))));
    return [
      box(h('b', null, 'Votes cast, day by day'), calendar(days)),
      leanings.length ? box(h('b', null, 'Which way they lean ', h('span', { class: 'count' }, leanings.length + (leanings.length === 1 ? ' axis' : ' axes'))), leanKey(m), h('ul', { class: 'leanings two' }, leanings)) : null,
      topicRows.length ? part('issues', [h('b', null, 'Issues voted on ', h('span', { class: 'count' }, topicRows.length)), filterBox('Find an issue', () => topicRows)], h('ul', { class: 'list tight' }, fold(topicRows, 8, 'issues'))) : null,
      sourceVotes(), topicRows.length || leanings.length ? sourceTopics() : null];
  };
  const compared = m.unity.length > 0; // none until measures are on issues, or for the only member of a party: a zero would read as a finding
  const breaks = (): Kid => {
    // The loneliest votes first: the fewer of their own party voted the same way, the higher.
    const mates = (b: Break): number => (b.by_party[m.party] || [0, 0])[b.vote === 'Y' ? 0 : 1];
    const rows = d.breaks.filter(b => { const split = b.by_party[m.party]; return reaches(Math.max(...split), split[0] + split[1], prefs.now.cut); }).sort((a, b) => mates(a) - mates(b)).map(b => {
      const [y, n] = b.by_party[m.party], t = db.topic.get(b.topic);
      return h('li', null, h('p', null, label('Voted ' + (b.vote === 'Y' ? 'yes' : 'no'), undefined, b.vote === 'Y' ? 'yes' : 'no'), ' ', link(billHref(b.number), h('b', null, b.number)), ' ', b.reason),
        h('small', null, 'Most ' + own + ' voted ' + (b.vote === 'Y' ? 'no' : 'yes') + ' (' + y + '–' + n + '). ', t ? ['Issue: ', link(topicHref(t.id), t.question), '.'] : null),
        h('a', { class: 'tally', href: b.roll_url, rel: 'noopener', title: 'Roll call on ' + db.meta.names.bills_site }, h('span', { class: 'mono' }, b.body + ' ' + b.yeas + '–' + b.nays), tallyBar(b)));
    });
    return [box(h('b', null, m.breaks ? 'Broke with ' + own + ' ' + times(m.breaks) : 'Never broke with ' + own),
      h('p', { class: 'sub' }, m.compared ? 'Out of ' + plural(m.compared, 'final vote') + ' where ' + agreed + ' of the party voted one way. You can change that share in Settings.' + (m.breaks ? ' The loneliest votes come first.' : '') : 'No final votes found by us.'),
      rows.length ? h('ul', { class: 'list' }, fold(rows, 12, 'votes')) : null), sourceVotes()];
  };
  const patroned = (): Kid => introduced.length ? [h('p', { class: 'sub' }, plural(introduced.length, 'bill or resolution', 'bills and resolutions') + ' that name them as ' + patronWord() + ', ' + db.meta.session + '; ' + (['became law', 'agreed to'].map(o => [introduced.filter(b => b[3] === o).length, o] as const).filter(([n]) => n).map(([n, o]) => num(n) + ' ' + o).join(', ') || 'none passed') + '.'),
    h('div', { class: 'box flush' }, h('ul', { class: 'list' }, fold(introduced.map(b => billRow(b)), 30, 'bills'))), sourceVotes()] : h('p', { class: 'blank' }, 'No bill names this member as ' + patronWord() + '.');
  return { facts: [...(m.party && compared ? [[session + ': voted with ' + own + ' when ' + agreed + ' agreed', m.compared ? withParty(m) : 'No votes'] as [string, string]] : []), [session + ': bills introduced', num(introduced.length)]], seats: seatList,
    tabs: [['', 'Overview', undefined, overview], ...(m.party && compared ? [['breaks', 'Broke with party', m.breaks, breaks] as [string, string, number, () => Kid]] : []), ['bills', 'Bills', introduced.length, patroned], ...(db.meta.names.budget ? [['budget', 'Budget requests', asked.length, () => budgetTab(asked, m)] as [string, string, number, () => Kid]] : [])] };
}

/** build/build_v3.py, quarters(): each politician's money by the quarter it was given, the first being `first` ('2024-1'). */
interface QuartersDTO { first: string; of: Record<string, number[]> }
/** A column for each quarter, with its amount; the quarters they stood in an election are named. */
function quarterly(first: string, xs: number[], runs: Run[]): HTMLElement {
  const [year, start] = first.split('-').map(Number), most = Math.max(1, ...xs), place = (cycle: string): number => (Number(cycle.slice(0, 4)) - year) * 4 + Math.floor((Number(cycle.slice(5, 7)) - 1) / 3) - (start - 1);
  const stood = new Set(runs.filter(r => /^(won|lost)/.test(r.result)).map(r => place(r.cycle)));
  return box(h('b', null, 'When it came in'), h('ol', { class: 'quarters', tabindex: 0, 'aria-label': 'Dollars raised in each quarter' }, xs.map((x, i) => { const q = (i + start - 1) % 4 + 1, y = year + Math.floor((i + start - 1) / 4); return h('li', { class: stood.has(i) ? 'stood' : '' },
      h('span', { class: 'mono' }, x > 0 ? usdK(x) : '–'), h('i', { 'aria-hidden': 'true', style: `height:${(100 * Math.max(0, x) / most).toFixed(1)}px` }), h('small', null, 'Q' + q, h('span', { class: q === 1 || !i ? '' : 'same' }, ' ' + y), h('b', null, stood.has(i) ? 'election' : ''))); })),
    h('p', { class: 'sub' }, 'By the date each gift was made. The last quarters may still grow as reports come in: the latest gift we have is from ' + day(db.site.period!.to) + ', ' + db.site.period!.to.slice(0, 4) + '.'));
}
const followMoney = (id: string): Kid => h('p', null, link(moneyHref(id), 'See them in the money web'));
/** One candidate's money: raised by kind of giver, the largest funders, and spending. Members and other politicians alike. */
function moneyView(f: Money): Kid {
  const max = f.top_funders[0]?.total || 1, k = f.by_kind;
  return [box(h('b', null, usd(f.total_raised) + ' from ' + plural(f.contributions, 'contribution')),
      f.total_raised ? kindsBar([k.individuals.total, k.businesses_and_organisations.total, k.political_committees.total], f.total_raised) : null,
      h('p', { class: 'sub' }, 'Counted: money given to ' + f.committees.map(c => c.name).join(' and ') + '.')),
    box(h('b', null, 'Largest donors'), h('ol', { class: 'list tight' }, f.top_funders.map(x => h('li', null, h('span', { class: 'line' }, link(moneyHref(x.id), x.name), h('span', { class: 'mono' }, usd(x.total))),
      bar(x.total, max), h('small', null, facts(x.kind, x.industry, plural(x.gifts, 'gift'))))))),
    f.spent?.payments ? box(h('b', null, 'Spent ' + usd(f.spent.total) + ' in ' + plural(f.spent.payments, 'payment')),
      h('ol', { class: 'list tight' }, f.spent.by_category.map(c => h('li', null, h('span', { class: 'line' }, h('span', null, c.name), h('span', { class: 'mono' }, usd(c.total))),
        bar(c.total, f.spent!.by_category[0].total), h('small', null, plural(c.payments, 'payment'))))),
      h('p', { class: 'sub' }, (f.spent.by_category.some(c => c.id) ? 'Categories: two AI raters each sorted every purpose the committees typed; where they differed, the site\'s editor ruled on the larger amounts and the rest are Unclear. ' : '') +
        usd(f.spent.to_committees) + ' went to payees whose name is a registered campaign committee or PAC.')) : null,
    f.spent?.payments ? box(h('b', null, 'Largest payees'),
      h('ol', { class: 'list tight' }, f.spent.top_payees.map(x => h('li', null, h('span', { class: 'line' }, h('span', null, x.name, x.committee ? [' ', label(x.committee === 'PAC' ? 'PAC' : x.committee + ' committee')] : null), h('span', { class: 'mono' }, usd(x.total))),
        bar(x.total, f.spent!.top_payees[0].total), h('small', null, facts(plural(x.payments, 'payment'), x.purposes.join('; '))))))) : null,
    sourceMoney()];
}

// ---- politicians ----
/** One card of the list. `m`: their record of votes, for whoever sat in this session. */
interface Listed { id: string; pid: string; name: string; party: string; /** 'Statewide' for an office everyone votes for. */ seat: Body; line: string; raised: number | null; from: Sources | null; now: Standing; m?: Member }
const loadSeats = (): Promise<SeatDTO[]> => get<SeatDTO[]>('v3-politicians').catch(() => []);
const seatName = (r: { office: string; district: string }): string => r.office + (r.district ? (/^\d/.test(r.district) ? ', district ' : ', ') + r.district : '');
const upFirst = (t: string): string => cap(t.replace(/ \(.*/, ''));
/** "Lost: Senator, district 4, 2022", or for a winner whose term is still ahead, the day it begins. */
const ranAs = (r: Run): string => { const from = startsLater(db.meta.names.terms_start, r); return from ? 'Elected: ' + seatName(r) + '. Term starts ' + day(from, true) : upFirst(r.result) + ': ' + seatName(r) + ', ' + r.cycle.slice(0, 4); };
/** Everyone, once: those who sat in the session by their seat, the rest by the election that says most about them. */
function everyone(seats: SeatDTO[]): Listed[] {
  const all = politiciansOf(seats), wide = statewideNow(seats, bodies().map(b => b.name), db.meta.names.terms_start), known = new Map(all.filter(p => p.member).map(p => [p.member, p]));
  const members = db.site.members.map((m): Listed => {
    const p = known.get(m.id), office = p && wide.get(p.id);
    return office ? { id: m.id, pid: p.id, name: m.name, party: m.party, seat: 'Statewide', line: office, raised: p.raised, from: p.from, now: 'office', m }
      : { id: m.id, pid: p?.id || m.id, name: m.name, party: m.party, seat: m.body, line: (m.left ? 'Left the ' : '') + m.body + (m.district && ' ' + m.district), raised: m.raised, from: m.kinds, now: !m.left ? 'office' : p ? standing(p, false) : 'other', m };
  });
  return [...members, ...all.filter(p => !db.member.has(p.member)).map((p): Listed => {
    const r = latest(p), office = wide.get(p.id);
    return { id: p.id, pid: p.id, name: p.name, party: p.party, seat: bodies().find(b => b.member === r.office)?.name || 'Statewide', line: office || ranAs(r), raised: p.raised, from: p.from, now: standing(p, !!office) };
  })];
}
const partyText = (party: string): string => party ? partyWord(party) : 'No party given';
/** The colour class of a party: only the two large ones have a colour of their own. */
const ringOf = (party: string): string => ' p' + (/^[DR]$/.test(party) ? party : 'I');
/** How often a member voted with the party; never rounded up to 100% for somebody who broke with it. */
const withParty = (m: { compared: number; breaks: number }): string => m.breaks && m.breaks / m.compared < 0.005 ? 'over 99%' : pct(1 - m.breaks / m.compared);
const electionsView = (runs: Run[]): HTMLElement => h('ul', { class: 'list' }, runs.map(r => h('li', null,
  h('span', { class: 'line' }, h('b', null, seatName(r)), h('span', null, (r.kind === 'special' ? 'special election, ' : '') + new Date(r.cycle + '-15T12:00:00').toLocaleDateString('en-US', { month: 'long', year: 'numeric' }))),
  h('small', null, r.source ? link(r.source, r.result + (r.votes != null ? ', ' + r.votes.toLocaleString() + ' votes' : '')) : r.result))));

// ---- topic ----
let topicBody: Body = '';
async function topic(id: string): Promise<View> {
  const [d, voters, tags, beside] = await Promise.all([entry<TopicPage>('topic', id), asked(), topicTags(id), measures()]), put = voters.get(id) || [], others = beside.rows.filter(b => b[6].includes(id) && !put.some(x => x.q.id === b[0])), t = d.topic, view = h('div', null);
  came.topic = id;
  const besideRow = (b: BillRow): HTMLElement => { const end = b[13][b[6].indexOf(id)]; return billRow(b, false, label(end === 'm' ? 'A and B' : 'Toward ' + end, undefined, 'e' + end)); };
  topicBody = bodyShown(topicBody);
  const draw = (): void => {
    const ch = d.chambers[topicBody];
    const placed = ch.members.map(r => ({ m: db.member.get(r.id), a: r.cells.filter(c => c === 'A').length, n: r.cells.filter(c => c === 'A' || c === 'B').length })).filter((o): o is { m: Member; a: number; n: number } => !!o.m && o.n > 0);
    view.replaceChildren(...flat([spectrum(placed.map(o => ({ m: o.m, at: 1 - o.a / o.n, note: o.a + ' of ' + o.n + ' votes toward A' })), ['Always voted toward A', 'Split', 'Always voted toward B'],
      plural(placed.length, 'member') + ' placed by the share of their votes that moved toward each end, over ' + plural(ch.bills.length, 'bill') + ' with a final vote in the ' + topicBody + '.', 'No ' + topicBody + ' member has a counted vote on this issue.', 'ab')]));
  };
  draw();
  const rows = d.bills.map(b => h('li', null,
    h('p', null, label(b.end === 'mixed' ? 'A and B' : 'Toward ' + b.end, undefined, 'e' + b.end), ' ', link(billHref(b.number), h('b', null, b.number)), ' ', b.reason),
    h('small', null, b.title, b.outcome ? '. ' + cap(b.outcome) : '', b.via ? ['. From the narrower issue ', link(topicHref(b.via.id), b.via.question)] : null),
    h('span', { class: 'tallies' }, bodies().map(({ name: body }) => b.votes[body] ? h('a', { class: 'tally', href: b.votes[body]!.lis_url, rel: 'noopener', title: 'Roll call on ' + db.meta.names.bills_site }, h('span', { class: 'mono' }, body + ' ' + b.votes[body]!.yeas + '–' + b.votes[body]!.nays), tallyBar(b.votes[body]!)) : null))));
  return { title: t.question, body: [
    h('header', { class: 'head' }, crumbs(...topicPath([id]).slice(0, -1), [t.question]), h('h1', { tabindex: -1 }, t.question),
      h('p', { class: 'labels' }, d.subjects.map(x => label(x.name, govHref('issues/' + x.id))), d.parent ? h('span', null, 'Part of ', link(topicHref(d.parent.id), d.parent.question)) : null)),
    h('div', { class: 'ends' }, h('div', { class: 'box' }, label('End A', undefined, 'eA'), h('p', null, cap(t.end_a)), tags.A.length ? h('p', { class: 'labels' }, h('small', null, 'Axis'), tags.A) : null), h('div', { class: 'box' }, label('End B', undefined, 'eB'), h('p', null, cap(t.end_b)), tags.B.length ? h('p', { class: 'labels' }, h('small', null, 'Axis'), tags.B) : null)),
    box([h('b', null, 'Where each member stands'), bodySwitch(topicBody, v => { topicBody = v; route(); })], view),
    part('bills', h('b', null, put.length + others.length ? 'Measures ' : 'Bills ', h('span', { class: 'count' }, put.length + others.length + d.bills.length)), h('ul', { class: 'list' }, put.map(askedRow), fold(others.map(besideRow), 5, 'orders and local questions'), fold(rows, 10, 'bills'))),
    d.children.length ? box(h('b', null, 'Narrower issues'), h('ul', { class: 'list tight' }, d.children.map(c => h('li', null, link(topicHref(c.id), c.question))))) : null,
    sourceVotes(), h('p', { class: 'source' }, 'The question, its two ends and which end each bill moves toward are drafts, agreed by two AI raters, or two of three, and not checked by a person. A and B are only labels.')] };
}

// Two columns, like a filter panel: subjects on the left, the chosen subject's topics on the right. A topic opens in place to its bills;
// that is the only thing that opens, so nothing is ever two folds deep.
const topicsState = { q: '', state: 'all' as 'all' | ReturnType<typeof standOf>, kind: '' as MeasureKind | '', origin: 'all', session: '', group: '' as Group, flat: false, open: new Set<string>() };
const NO_SUBJECT = 'none';
const UNPLACED: TopicCard = { id: 'unplaced', question: 'Not placed on an issue yet', end_a: '', end_b: '', subject_ids: ['unplaced'], parent_id: null, bills: {}, contested: {} };
const splitVote = (v: [number, number] | null): boolean => !!v && v[0] + v[1] > 0 && reaches(Math.min(...v), v[0] + v[1], prefs.now.close);
interface TopicHit { t: TopicCard; bills: BillRow[]; byBill: boolean }
type Group = '' | 'issue' | 'routine' | 'open';
const groupOf = (t: TopicCard): Group => t === UNPLACED ? 'open' : t.subject_ids[0] === ROUTINE_ID ? 'routine' : 'issue';
const endOf = (b: BillRow, t: TopicCard): string => b[13][b[6].indexOf(t.id)];
async function topics(arg: string): Promise<View> {
  const byCommittee = arg.startsWith(BY_COMMITTEE), byAxis = arg.startsWith(BY_AXIS), whole = byCommittee ? BY_COMMITTEE : byAxis ? BY_AXIS : 'all'; // the same panel, search and filters, with committees in the place of topics, or axes in the place of subjects
  const [beside, coms, onAxes] = await Promise.all([measures(), byCommittee ? committeeCards() : null, byAxis ? placements() : null]);
  const every = byCommittee ? db.bills : [...db.bills, ...beside.rows], byKey = new Map(every.map(b => [b[0], b])); // no committee sees the rest
  const axes: DirectionsDTO | null = onAxes && Object.fromEntries(Object.entries(onAxes).map(([d, placed]) => { const more = new Map((beside.axes[d] || []).map(p => [p[0], p])); return [d, placed.map(([t, a, one, two]): typeof placed[number] => [t, a, [...one, ...(more.get(t)?.[2] || [])], [...two, ...(more.get(t)?.[3] || [])]])]; }));
  const st = topicsState, ofKind = (b: BillRow): boolean => (!st.kind || kindOf(b) === st.kind) && (st.origin === 'all' || /^[A-Z]+ \d/.test(b[1]) && b[1][0] === st.origin) && (!st.session || (b[10].length === 4 ? st.session.startsWith(b[10]) : b[10] === st.session)); // a question or an order has a year, not a session
  const on = new Map<string, BillRow[]>();
  if (arg === ROUTINE_ID || arg === UNPLACED.id) { st.group = arg === ROUTINE_ID ? 'routine' : 'open'; arg = ''; } // the labels on bills lead here
  const axis = (id: string): (typeof db.site.directions)[number] | undefined => db.site.directions.find(d => BY_AXIS + '-' + d.id === id);
  if (axes) for (const p of Object.values(axes).flat()) on.set(p[0], [...p[2], ...p[3]].map(k => byKey.get(k)).filter((b): b is BillRow => !!b)); // a side provision, or a bill that goes both ways, is on no axis
  else for (const b of every) for (const id of coms ? [b[11] || coms.none.id] : b[6].length ? b[6] : [b[12] == null ? UNPLACED.id : ROUTINE_ID + '-' + b[12]]) { const mine = on.get(id); if (mine) mine.push(b); else on.set(id, [b]); }
  const apart = axes ? [] : coms ? [coms.none] : [...routineCards, UNPLACED].filter(t => on.has(t.id)); // bills listed like a topic's, under what is not one
  const all = coms ? coms.cards : [...db.topics.topics, ...apart], bare = !coms && !axes && every.some(b => !b[6].length && !b[14].length);
  const subjects = axes ? [{ id: whole, name: 'All axes' }, ...db.site.directions.map(d => ({ id: BY_AXIS + '-' + d.id, name: d.name }))] : coms ? [{ id: whole, name: 'All committees' }, ...coms.chambers] : [{ id: whole, name: 'All subjects' }, ...db.topics.subjects, ...(bare ? [{ id: NO_SUBJECT, name: 'No subject' }] : [])];
  let sub = arg || whole, limit = 40;
  if (!subjects.some(x => x.id === sub)) throw new Error('no subject');
  const nameOf = (id: string): string => subjects.find(x => x.id === id)!.name;
  const counted = new Map(Object.entries(axes || {}).map(([d, placed]) => [d, { topics: new Set(placed.map(p => p[0])), bills: new Set([...billsOn(placed, 1), ...billsOn(placed, 2)]) }]));
  /** The issues on an axis, without a bill that two of them put on opposite sides of it. */
  const onOne = (id: string, found: TopicHit[]): TopicHit[] => { const c = counted.get(axis(id)!.id); return !c ? [] : found.filter(x => c.topics.has(x.t.id)).map(x => ({ ...x, bills: x.bills.filter(b => c.bills.has(b[0])) })).filter(x => x.bills.length); };
  /** What of the rows found is under a subject. A topic is under its own; a bill on no topic is under the bill's. */
  const under = (found: TopicHit[], id: string): TopicHit[] => id === whole ? found : axes ? onOne(id, found) : coms || !found.length ? found.filter(x => x.t.subject_ids.includes(id)) : found.flatMap(x => {
    if (!apart.includes(x.t)) return x.t.subject_ids.includes(id) ? [x] : [];
    const bills = x.bills.filter(b => id === NO_SUBJECT ? !b[14].length : b[14].includes(id));
    return bills.length ? [{ ...x, bills }] : [];
  });
  const subjectHref = (id: string): string => govHref('issues/' + encodeURIComponent(id));

  const hits = (): TopicHit[] => {
    const words = st.q.toLowerCase().split(/\s+/).filter(Boolean), compact = st.q.toUpperCase().replace(/\s+/g, ''), has = (text: string): boolean => words.every(w => text.toLowerCase().includes(w));
    const named = (b: BillRow): boolean => b[15] ? b[1].replace(/ \(\d+\)$/, '').replace(/ /g, '') === compact : b[0].endsWith(compact) && /^(\d{4}-)?$/.test(b[0].slice(0, b[0].length - compact.length)), exact = /^[A-Z]+\d+(-\d+)?$/.test(compact) && every.some(named), passes = (b: BillRow): boolean => (st.state === 'all' || st.state === standOf(b)) && ofKind(b);
    return all.map((t): TopicHit => {
      const bills = (on.get(t.id) || []).filter(passes), byTopic = !exact && has(t.question);
      return { t, byBill: !byTopic, bills: byTopic ? bills : bills.filter(b => exact ? named(b) : has(b[2] + ' ' + (b[5] || '') + ' ' + b[0] + ' ' + b[1] + ' ' + billName(b[0]))) };
    }).filter(x => x.bills.length).sort((x, y) => +apart.includes(x.t) - +apart.includes(y.t) || +(x.t === UNPLACED) - +(y.t === UNPLACED) || y.bills.length - x.bills.length);
  };
  /** A topic's bills under the end each moves toward, with the directions that end stands for. */
  const byEnd = (t: TopicCard, bills: BillRow[]): Kid => {
    const tags = topicTags(t.id);
    return (['A', 'B', 'm'] as const).map(end => {
      const mine = bills.filter(b => endOf(b, t) === end), slot = h('span', { class: 'labels' });
      if (end !== 'm') void tags.then(x => slot.replaceChildren(...x[end]));
      return mine.length ? h('section', null, h('h3', null, h('span', null, h('b', { class: end === 'm' ? '' : end }, num(mine.length)), ' ', end === 'm' ? 'Parts move toward each end' : cap(end === 'A' ? t.end_a : t.end_b)), slot), h('ul', { class: 'list' }, parts(mine.length, i => billRow(mine[i], false), 'measures', 30))) : null;
    });
  };
  /** `sides`: how many of its bills go each way on the axis being shown. */
  const topicRow = ({ t, bills, byBill }: TopicHit, sides?: string[]): HTMLElement => {
    const law = bills.filter(adopted).length, close = bills.filter(b => splitVote(b[7]) || splitVote(b[8])).length, inside = h('div', { class: 'tbills', onclick: () => { came.topic = t.id; } }), issue = !coms && !apart.includes(t);
    const fill = (): void => { if (!inside.childNodes.length) inside.append(...flat([apart.includes(t) ? null : h('p', null, coms ? link(committeeHref(t.id), 'See who sits on this committee and who gave to them') : link(topicHref(t.id), 'See where each member stands on this issue')),
      issue ? byEnd(t, bills) : h('ul', { class: 'list' }, parts(bills.length, i => billRow(bills[i], !!coms || sub === whole), 'measures'))])); };
    const open = st.q ? byBill : st.open.has(t.id);
    if (open) fill();
    return h('details', { class: 'trow', open, ontoggle: (e: Event) => {
      const now = (e.target as HTMLDetailsElement).open;
      if (now) fill();
      if (!st.q) st.open[now ? 'add' : 'delete'](t.id); // so that coming back from a bill finds the topic still open
    } }, h('summary', null, h('span', null, h('b', null, t.question),
      h('small', null, facts(...[...(sides || []), sub === whole && issue ? t.subject_ids.map(nameOf).join('; ') : '', law ? num(law) + ' passed' : 'none passed', close ? close + ' split the chamber' : '']))),
      h('span', { class: 'count' }, plural(bills.length, 'measure'))), inside);
  };

  const list = h('div', { class: 'groups' }), split = h('div', { class: 'toolbar' }), heading = h('h2', null), count = h('p', { class: 'sub', role: 'status' });
  const choose = (id: string): void => { sub = id; limit = 40; history.pushState(null, '', subjectHref(id)); render(); if (panel.getBoundingClientRect().top < 0) panel.scrollIntoView(); };
  const items = subjects.map(x => { const n = h('span', { class: 'mono' }); return { id: x.id, n, el: h('a', { href: subjectHref(x.id), onclick: (e: MouseEvent) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return; // a new tab or window was asked for
    e.preventDefault(); choose(x.id);
  } }, h('span', null, x.name), n) }; });
  const pick = h('select', { onchange: () => choose(pick.value) }, subjects.map(x => h('option', { value: x.id }, x.name))) as HTMLSelectElement;
  const unique = (xs: TopicHit[]): number => new Set(xs.flatMap(x => x.bills)).size;
  const render = (): void => {
    const found = hits(), mine = under(found, sub), of = (g: Group): TopicHit[] => mine.filter(x => groupOf(x.t) === g), real = coms ? mine : of('issue');
    for (const i of items) { const xs = under(found, i.id), n = coms ? xs.filter(x => !apart.includes(x.t)).length : unique(xs); i.n.textContent = num(n); i.el.classList.toggle('none', !n); i.el.setAttribute('aria-current', String(i.id === sub)); }
    pick.value = sub; if (!coms && !axes) came.subject = sub;
    heading.textContent = nameOf(sub);
    if (axes) return onAxis(axes, mine);
    count.textContent = plural(real.filter(x => !coms || x.t !== coms.none).length, coms ? 'committee' : 'issue') + ', ' + plural(unique(mine), 'measure');
    const rows = (xs: TopicHit[], name?: string): Kid => xs.length ? h('section', null, name ? h('h3', null, name, ' ', h('span', { class: 'count' }, num(unique(xs)))) : null, h('div', { class: 'box flush' }, xs.slice(0, limit).map(x => topicRow(x)),
      xs.length > limit ? h('p', { class: 'morerow' }, h('button', { type: 'button', class: 'btn', onclick: () => { limit += 60; render(); } }, 'Show more of ' + num(xs.length))) : null)) : null;
    if (!coms) {
      const again = split.contains(document.activeElement);
      split.replaceChildren(seg<Group>('Shown', [['', 'All ' + num(unique(mine))], ['issue', 'On an issue ' + num(unique(real))], ['routine', 'Routine ' + num(unique(of('routine')))], ['open', 'Not on an issue yet ' + num(unique(of('open')))]], st.group, v => { st.group = v; limit = 40; history.replaceState(null, '', subjectHref(sub)); render(); }));
      if (again) split.querySelector<HTMLElement>('[aria-pressed=true]')?.focus();
    }
    const shown = (['issue', 'routine', 'open'] as Group[]).filter(g => !st.group || st.group === g);
    const parts = coms ? [rows(mine)] : shown.map(g => rows(of(g), g === 'issue' ? undefined : g === 'routine' ? 'Routine' : 'Not on an issue yet'));
    list.replaceChildren(...flat(parts.some(Boolean) ? parts : h('div', { class: 'box flush' }, h('p', { class: 'blank' }, 'No results'))));
  };
  /** The issues of one axis, lined up on its two sides and grouped by subject; or all axes, with where the parties stand. Side 2 is on the left, as on every track. */
  function onAxis(all: DirectionsDTO, mine: TopicHit[]): void {
    const d = axis(sub), again = split.contains(document.activeElement);
    count.textContent = (d ? plural(mine.length, 'issue') : db.site.directions.length + ' axes') + ', ' + plural(unique(mine), 'measure');
    split.replaceChildren(...!d ? [] : [seg('Show', [['', 'By issue'], ['bills', 'One by one']], st.flat ? 'bills' : '', v => { st.flat = !!v; render(); }), link(standsHref(d), 'See where each member stands')]);
    if (again) split.querySelector<HTMLElement>('[aria-pressed=true]')?.focus();
    if (!d) return list.replaceChildren(axesOverview(all));
    const placed = all[d.id] || [], bills = new Set(mine.flatMap(x => x.bills));
    if (st.flat) return list.replaceChildren(billsIn(d, placed, every.filter(b => bills.has(b))));
    const sided = mine.map(x => { const p = placed.find(q => q[0] === x.t.id)!; return { x, s1: x.bills.filter(b => toward(p, 1).includes(b[0])), s2: x.bills.filter(b => toward(p, 2).includes(b[0])) }; });
    const ways = ([left, right]: number[]): string[] => [num(left) + ' ←', '→ ' + num(right)];
    const groups = db.topics.subjects.map(s => ({ s, rows: sided.filter(r => r.x.t.subject_ids.includes(s.id)) })).filter(g => g.rows.length).map(g => ({ ...g, n: ([2, 1] as const).map(k => new Set(g.rows.flatMap(r => k === 1 ? r.s1 : r.s2)).size) })).sort((a, b) => b.n[0] + b.n[1] - a.n[0] - a.n[1]);
    list.replaceChildren(...groups.length ? [h('p', { class: 'poles axis' }, h('b', null, '← ' + cap(sideOf(d, 2))), h('b', null, cap(sideOf(d, 1)) + ' →')), ...groups.map(g => h('section', null,
      h('h3', { class: 'line' }, h('span', null, g.s.name), h('small', null, facts(...ways(g.n)))),
      h('div', { class: 'box flush' }, g.rows.map(r => topicRow(r.x, ways([r.s2.length, r.s1.length]))))))]
      : [h('div', { class: 'box flush' }, h('p', { class: 'blank' }, 'No results'))]);
  }
  const search = (e: Event): void => {
    const before = st.q;
    st.q = (e.target as HTMLInputElement).value.trim(); limit = 40;
    if (st.q && !before && sub !== whole && !axes) { sub = whole; history.replaceState(null, '', subjectHref(sub)); } // a search looks in every subject; the panel then narrows it
    render();
  };
  const inSession = every.filter(ofKind), ends = (x: ReturnType<typeof standOf>): number => inSession.filter(b => standOf(b) === x).length;
  const sort = h('select', { id: 'kind', onchange: () => { st.kind = sort.value as MeasureKind | ''; refocus = 'kind'; route(); } }, [['', 'Every kind'], ...MEASURES.filter(([k]) => every.some(b => kindOf(b) === k))].map(([v, name]) => h('option', { value: v, selected: v === st.kind }, name))) as HTMLSelectElement;
  const when = h('select', { id: 'session', onchange: () => { st.session = when.value; refocus = 'session'; route(); } }, [['', 'Every session'], ...db.meta.sessions].map(([v, name]) => h('option', { value: v, selected: v === st.session }, name))) as HTMLSelectElement;
  const panel = h('div', { class: 'slice' }, h('nav', { 'aria-label': coms ? 'Chambers' : axes ? 'Political axes' : 'Subjects' }, items.map(i => i.el)), h('div', { class: 'main' }, h('header', null, heading, count), split, list));
  render();
  return { title: 'Issues', body: [
    pageHead('Issues', coms && 'Each bill is under the first committee it was sent to; the other chamber\'s committee may have seen it later.'),
    h('div', { class: 'toolbar' }, seg('Arrange by', [['', 'By subject'], [BY_AXIS, 'By political axis'], [BY_COMMITTEE, 'By committee']], coms ? BY_COMMITTEE : axes ? BY_AXIS : '', v => visit(govHref('issues' + (v && '/' + v)))),
      h('label', { class: 'filter grow' }, icon('search'), h('span', { class: 'hide' }, 'Find an issue or bill'), h('input', { type: 'search', value: st.q, placeholder: 'Find an issue, or a bill by number, title or who introduced it', oninput: search })),
      h('label', { class: 'pick narrow' }, h('span', { class: 'hide' }, coms ? 'Chamber' : axes ? 'Political axis' : 'Subject'), pick),
      h('label', { class: 'pick' }, h('span', { class: 'hide' }, 'Kind'), sort), h('label', { class: 'pick' }, h('span', { class: 'hide' }, 'Session'), when),
      seg('Outcome', [['all', 'All ' + num(inSession.length)], ['law', 'Passed ' + num(ends('law'))], ['stopped', 'Vetoed or struck down ' + num(ends('stopped'))], ['not', 'Not passed ' + num(ends('not'))], ...(ends('open') || st.state === 'open' ? [['open', 'Not decided ' + num(ends('open'))] as ['open', string]] : [])], st.state, v => { st.state = v; route(); }),
      bodies().length > 1 ? seg('Started in', [['all', 'Both'], ...bodies().map((b): [string, string] => [b.letter, b.name])], st.origin, v => { st.origin = v; route(); }) : null),
    panel] };
}

let refocus = ''; // the id to put focus back on after a redraw

// ---- search ----
const q = document.getElementById('q') as HTMLInputElement, results = document.getElementById('results')!;
let folk: Listed[] = [], also: Hit[] = [], folkOf = ''; // every politician of the government in view, those in office first; read when the search box is first used
async function readFolk(): Promise<void> {
  if (folkOf === here.gov) return;
  folkOf = here.gov; folk = []; also = [];
  const [seats, found] = await Promise.all([loadSeats(), searchable().catch((): Hit[] => []), loadBills(), loadFunders()]);
  also = found; folk = everyone(seats).sort((a, b) => Number(b.now === 'office') - Number(a.now === 'office') || (b.raised || 0) - (a.raised || 0));
  if (q.value.trim()) showResults(); // typed before the list arrived
}
function find(text: string): Hit[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean), has = (t: string): boolean => words.every(w => t.toLowerCase().includes(w));
  if (!words.length) return [];
  const compact = text.toUpperCase().replace(/\s+/g, ''), hits: Hit[] = [];
  hits.push(...folk.filter(p => has(p.name + (p.seat === 'Statewide' && p.now === 'office' ? ' ' + p.line : ''))).slice(0, 8).map(p => ({ href: politicianHref(p.id), kind: p.seat !== 'Statewide' && p.now === 'office' ? roleOf(p.seat) : 'Politician', text: p.name, sub: partyText(p.party) + ', ' + p.line })));
  const named = db.bills.filter(b => b[0] === compact || b[0].endsWith('-' + compact)); // the same number in each session, latest first
  hits.push(...named.concat(db.bills.filter(b => !named.includes(b) && has(b[2])).slice(0, 3)).slice(0, 5).map(b => ({ href: billHref(b[0]), kind: 'Bill', text: billName(b[0]), sub: b[2] })));
  hits.push(...db.topics.topics.filter(t => has(t.question)).slice(0, 4).map(t => ({ href: topicHref(t.id), kind: 'Issue', text: t.question })));
  hits.push(...also.filter(x => has(x.kind + ' ' + x.text)).slice(0, 4));
  hits.push(...db.funders.filter(f => has(f[1])).slice(0, 4).map(f => ({ href: moneyHref(f[0]), kind: 'Donor', text: f[1], sub: usdK(f[3]) + ' to ' + plural(f[4], 'member') })));
  return hits;
}
function closeSearch(): void { results.hidden = true; q.value = ''; }
function showResults(): void {
  void readFolk();
  const hits = find(q.value);
  results.hidden = !q.value.trim();
  results.replaceChildren(...flat(hits.length ? hits.map(x => h('li', null, h('a', { href: x.href, onclick: closeSearch },
    h('small', null, x.kind), h('span', null, h('b', null, x.text), x.sub ? h('small', null, x.sub) : null))))
    : h('li', { class: 'none' }, 'Nothing matches. Try a last name, a bill number, or a donor.')));
}
q.addEventListener('input', showResults);
q.addEventListener('focus', () => { void readFolk(); if (q.value.trim()) showResults(); });
document.getElementById('search')!.addEventListener('submit', e => { e.preventDefault(); results.querySelector<HTMLElement>('a, button')?.click(); });
document.getElementById('search')!.addEventListener('keydown', e => {
  const items = [...results.querySelectorAll<HTMLElement>('a, button')], i = items.indexOf(document.activeElement as HTMLElement);
  if (e.key === 'Escape') { closeSearch(); q.blur(); }
  else if (e.key === 'ArrowDown' && items.length) { e.preventDefault(); items[Math.min(i + 1, items.length - 1)].focus(); }
  else if (e.key === 'ArrowUp' && items.length) { e.preventDefault(); (i <= 0 ? q : items[i - 1]).focus(); }
});
document.addEventListener('click', e => { if (!(e.target as Element).closest('#search')) results.hidden = true; });
document.addEventListener('keydown', e => { // "/" jumps to the search box, as on most tools
  if (e.key === '/' && !/^(INPUT|SELECT|TEXTAREA)$/.test((e.target as Element).tagName)) { e.preventDefault(); q.focus(); }
});

// ---- settings ----
const SETTINGS = 'trackva-settings';
const applyTheme = (): void => { const t = prefs.now.theme; if (t === 'system') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t; };
prefs.now = readSettings(localStorage.getItem(SETTINGS));
applyTheme();
for (const gone of ['trackva-pin', 'trackva-stars']) localStorage.removeItem(gone); // saved by features that were removed: address search, stars and lists
function change(x: Partial<Settings>): void {
  prefs.now = { ...prefs.now, ...x };
  localStorage.setItem(SETTINGS, JSON.stringify(prefs.now));
  applyTheme();
  if (x.cut) countBreaks();
  if (x.cut || x.close) route(); // the theme changes nothing that is drawn
}
/** System, light or dark. `show` marks the one in force; `after` runs with it. */
function themeChoice(after: () => void = () => {}): { el: HTMLElement; show: () => void } {
  const options: [Settings['theme'], string][] = [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']];
  const show = (): void => { [...el.children].forEach((b, i) => b.setAttribute('aria-pressed', String(options[i][0] === prefs.now.theme))); after(); };
  const el = seg('Theme', options, prefs.now.theme, v => { change({ theme: v }); show(); });
  return { el, show };
}
/** The menu at the right end of a government's top bar. Every setting has its own Reset. */
function settingsMenu(): HTMLElement {
  const reset = (name: string, onclick: () => void): HTMLButtonElement => h('button', { type: 'button', class: 'reset', 'aria-label': 'Reset ' + name.toLowerCase(), onclick }, 'Reset') as HTMLButtonElement;
  const row = (name: string, tip: HTMLElement | null, control: HTMLElement, back: HTMLElement): HTMLElement =>
    h('div', null, h('header', null, h('b', null, name), tip ? h('button', { type: 'button', class: 'info', 'aria-label': 'What this means', 'aria-describedby': tip.id }, icon('info')) : null, tip, back), control);
  const theme = themeChoice(() => { back.disabled = prefs.now.theme === DEFAULTS.theme; }), back = reset('Theme', () => { change({ theme: DEFAULTS.theme }); theme.show(); });
  theme.show();
  const percent = (key: keyof typeof RANGE, name: string, words: (v: number) => string): HTMLElement => {
    const [min, max] = RANGE[key], tip = h('span', { class: 'tip', role: 'tooltip', id: 'tip-' + key });
    const show = (): void => { input.value = String(prefs.now[key]); tip.textContent = words(prefs.now[key]); back.disabled = prefs.now[key] === DEFAULTS[key]; };
    const set = (v: number): void => { if (allowed(key, v) && v !== prefs.now[key]) change({ [key]: v }); show(); };
    // A number outside the range becomes the nearest one inside it; an empty box goes back to what was in force.
    const input = h('input', { type: 'number', min, max, step: 1, inputmode: 'numeric', 'aria-label': name + ', percent, ' + min + ' to ' + max, 'aria-describedby': tip.id,
      onchange: () => set(input.value === '' ? prefs.now[key] : Math.min(max, Math.max(min, Math.round(Number(input.value))))) }) as HTMLInputElement;
    const back = reset(name, () => set(DEFAULTS[key]));
    show();
    return row(name, tip, h('label', { class: 'percent' }, input, '%'), back);
  };
  const share = (v: number): string => v === 50 ? 'More than half' : v + '%';
  const menu = drop('settings', 'Settings', [icon('sliders'), h('span', null, 'Settings')], row('Theme', null, theme.el, back),
      percent('cut', 'Broke with party', v => share(v) + ' of the party must vote the other way for a politician\'s vote to be considered breaking with the party.'),
      percent('close', 'Split the chamber', v => 'The losing side must have at least ' + v + '% of the votes for a bill to be considered to have split the chamber.'),
      h('small', null, 'Saved in this browser only.'));
  menu.addEventListener('toggle', theme.show); // the front page's switch may have changed it
  return menu;
}
document.addEventListener('click', e => { const t = e.target as Element; if (t.isConnected) for (const m of document.querySelectorAll('.drop[open]')) if (!m.contains(t)) m.removeAttribute('open'); });

// ---- shell ----
// Addresses: / is the front page, with the governments, and /about says who we are (v3home.ts); /<government>/<page>/<id>/<tab> is a page of one government. The host answers each with index.html.
// Each uses the word on the page (the user, 2026-12-24): issue, donor and axis, where the code and the data say topic, funder and direction. Addresses from before that are gone, not forwarded.
const app = document.getElementById('app')!, nav = document.getElementById('nav')!, search = document.getElementById('search')!, where = document.getElementById('where')!;
const HOME: Record<string, string> = { '': '', money: '', donor: '', bill: 'issues', politician: '', committee: 'more', committees: 'more', ballot: 'issues', axis: 'issues', law: 'more', laws: 'more', issue: 'issues', issues: 'issues', transparency: 'transparency' };
/** The nouns that link politicians, donors and topics: a page each, one step below the main views. Opens under a mouse, and by click, touch or key. */
const more = drop('more', 'More', ['More', icon('chevron')], [['committees', 'Committees'], ['laws', 'Laws']].map(([p, name]) => h('a', { 'data-p': p }, name)));
{
  let leaving = 0, pointed = false; // pointed: a mouse opened it, so the click that follows must not close it
  more.addEventListener('pointerenter', e => { clearTimeout(leaving); if (e.pointerType === 'mouse' && !more.hasAttribute('open')) { more.setAttribute('open', ''); pointed = true; } });
  more.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') leaving = window.setTimeout(() => { more.removeAttribute('open'); pointed = false; }, 200); });
  more.querySelector('summary')!.addEventListener('click', e => { if (pointed) e.preventDefault(); pointed = false; });
  nav.append(more);
}
let govs: Gov[] = [], turn = 0, last = '', drawn = ''; // drawn: the path of the page on screen
const notFound = (lede: Kid): View => ({ title: 'Not found', body: h('header', { class: 'head' }, h('h1', { tabindex: -1 }, 'That page is not here.'), h('p', { class: 'lede' }, lede)) });
const menu = settingsMenu();
/** Which government is open, and the way to another. */
function govMenu(open: Gov): HTMLElement {
  const el = drop('govs', govName(open) + '. Switch government', [open.name, icon('chevron')], byState(govs, (g, ...text) => h('a', { href: '/' + g.id, 'aria-current': g === open ? 'true' : null }, text)), h('a', { href: '/' }, 'All governments'));
  el.classList.add('govlist');
  return el;
}
/** The top bar: a government's views and search inside one; the way into a report, who we are, the code and the theme everywhere else. */
function topBar(gov: Gov | undefined, name: string): void {
  nav.hidden = search.hidden = menu.hidden = !gov;
  for (const a of nav.querySelectorAll<HTMLAnchorElement>('a')) { a.href = govHref(a.dataset.p); a.setAttribute('aria-current', String(a.dataset.p === (HOME[name] ?? 'none') || (!!a.closest('#more') && a.dataset.p!.replace(/s$/, '') === name.replace(/s$/, '')))); }
  more.removeAttribute('open'); more.querySelector('summary')!.setAttribute('aria-current', String(HOME[name] === 'more'));
  where.replaceChildren(...flat(gov ? [govMenu(gov)] : [homeLinks(location.pathname.split('/')[1], govs), drop('theme', 'Theme', icon('theme'), themeChoice().el)]));
}
/** The larger lists a page cannot be drawn without. */
const NEEDS: Record<string, (() => Promise<void>)[]> = { ...Object.fromEntries(['politician', 'issues', 'committee', 'ballot', 'axis', 'laws', 'law'].map(p => [p, [loadBills]])), bill: [loadTopics], issue: [loadTopics], donor: [loadTopics, loadFunders], money: [loadFunders], '': [loadFunders] };
NEEDS.committee = [loadBills, loadFunders];
/** What a page asks for once it starts, fetched beside the shared files and not after them. */
const WEB = ['v3-gifts', 'v3-flows', 'network/graph'], AHEAD: Record<string, string[]> = { '': WEB, money: WEB, politician: ['v3-politicians'], transparency: ['v3-transparency'], donor: ['network/graph', 'v3-ran'], axis: ['v3-directions'], laws: ['v3-laws'] };
/** Show another address in place of this one: the reader's Back button skips the old one. */
const moveTo = (href: string): Promise<void> => { history.replaceState(null, '', href); return route(); };
async function route(): Promise<void> {
  const mine = ++turn, [, g = '', name = '', arg = '', extra = ''] = location.pathname.split('/').map(decodeURIComponent);
  const gov = govs.find(x => x.id === g);
  let view: View, loaded = false;
  try {
    if (!g) view = await home(govs);
    else if (g === 'about') view = about();
    else if (g === 'disclaimer') view = limits();
    else if (!gov) view = notFound(['No government with that id. ', link('/', 'See every government'), '.']);
    else {
      const base = load(gov.id), needs = Promise.all((NEEDS[name] || []).map(x => x())); needs.catch(() => {}); (AHEAD[name] || []).forEach(f => { get(f).catch(() => {}); });
      await base; await needs;
      loaded = true;
      if (Object.hasOwn(db.site.joined, arg)) return moveTo('/' + [g, name, encodeURIComponent(db.site.joined[arg]), extra].filter(Boolean).join('/'));
      view = name === 'politician' ? await profile(arg, extra) : name === 'donor' ? await funderPage(arg, extra) : name === 'bill' ? await bill(arg, extra) : name === 'issue' ? await topic(arg) : name === 'committee' ? await committeeView(arg) : name === 'committees' ? await committeesView() : name === 'ballot' ? await ballotView(arg) : name === 'axis' ? await directionView(arg, extra) : name === 'laws' ? await lawsView(arg) : name === 'law' ? await lawView(arg)
        : name === 'issues' ? await topics(arg) : name === 'transparency' && !arg ? await transparency(id => { refocus = id; void route(); }).then(x => { if (mine === turn) refocus ||= x.place; return x.view; }) : name === 'money' || name === '' ? await moneyWeb(arg) : (() => { throw new Error('no page'); })();
    }
  } catch {
    view = gov && !loaded ? notFound(['The data for ' + gov.name + ' has not been built or could not be loaded. ', link('/', 'See every government'), '.'])
      : notFound(['The link may be old. ', link(govHref(), 'Start from the money web'), ' or use the search above.']);
  }
  if (mine !== turn) return; // a newer page was asked for while this one loaded
  topBar(gov, name);
  const page = g + '/' + name + '/' + arg;
  const same = last === page; // a tab or a filter of the same page: stay where the reader is
  last = page; drawn = location.pathname;
  const swap = (): void => {
    results.hidden = true;
    app.classList.toggle('wide', !!view.wide);
    app.replaceChildren(...flat(view.body));
    document.title = view.title + ' | WatchThemBack';
    if (!same) { scrollTo(0, 0); app.querySelector<HTMLElement>('h1')?.focus({ preventScroll: true }); }
    if (!same && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView(); // the part of the page a link names was not drawn yet when the browser looked for it
    if (refocus) { document.getElementById(refocus)?.focus(); refocus = ''; }
    fitList();
  };
  if ('startViewTransition' in document && !same && !matchMedia('(prefers-reduced-motion: reduce)').matches) document.startViewTransition(swap); else swap();
}
/** The list on the left ends at the bottom of the window wherever the page is scrolled to, so its last line can always be reached. */
function fitList(): void {
  const list = app.querySelector<HTMLElement>('.slice > nav');
  if (list) list.style.maxHeight = Math.max(200, innerHeight - Math.max(list.getBoundingClientRect().top, parseFloat(getComputedStyle(list).top)) - 16) + 'px';
}
addEventListener('scroll', fitList, { passive: true });
addEventListener('resize', fitList);
document.addEventListener('click', e => { // the site's own links change the page in place; a new tab, a new window and other sites stay the browser's
  const a = (e.target as Element).closest<HTMLAnchorElement>('a[href^="/"]');
  if (!a || a.target || a.origin !== location.origin || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.defaultPrevented) return;
  e.preventDefault();
  if (a.pathname !== location.pathname) visit(a.pathname + a.hash);
});
fetch('/governments.json').then(r => r.json()).then((d: { governments: Gov[] }) => { govs = d.governments; search.after(menu);
  addEventListener('popstate', () => { if (!location.hash || location.pathname !== drawn) void route(); }); // any other # is a place on this page, such as 'Skip to the page'
  void route(); },
  () => app.replaceChildren(h('header', { class: 'head' }, h('h1', null, 'The list of governments could not be loaded.'), h('p', { class: 'lede' }, 'Reload the page to try again.'))));
