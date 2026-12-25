// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { isPage, staticFile } from './server';
import { billsBy } from './v3office';
import { countAt, cutWords, DEFAULTS, reaches, readSettings } from './v3settings';
import { checkAnswer, Item } from './decide';
import { checkEdit, withEdit } from './edit';
import { indexGraph, findNames, resolveNodes, Graph, GraphNode } from './v3graph';
import { slot } from './v3pack';
import { latest, missedWin, partyOf, politiciansOf, standing, startsLater, yearsPicked, statewideNow, SeatDTO } from './v3people';
import { covered, lacking, publishedIn, shortIn, yearsBy, standing as standingIn } from './v3years';
import { adopted, standOf, stopped, byTopic, givenTo, kindOf, votesToward } from './v3sums';
import { addPeriods, filesFor, fitCell, nest, pack, type PeriodDTO } from './v3flow';

(async () => {
  // A direction: a no on a bill counts toward the side opposite the bill's; a bill on two topics counts once; a bill not voted on counts nowhere.
  assert.deepEqual(votesToward([['t1', 1, ['HB1', 'HB2'], ['HB3']], ['t2', 2, ['HB1'], ['HB4']]], { Y: ['HB1', 'HB3'], N: ['HB2'] }),
    { 1: [{ bill: 'HB1', yes: true, side: 1 }], 2: [{ bill: 'HB2', yes: false, side: 1 }, { bill: 'HB3', yes: true, side: 2 }] });
  // The money of a range of years: what is dated in it, both ends included, and null, not nothing, when no gift is.
  assert.deepEqual([covered(['1994', '2026'], ['2000', '2026']), covered(['2012', '2026'], ['2000', '2010']), covered(undefined, ['2000', '2026'])], [27, 0, 0]);
  const lacks = [{ text: 'names, in # votes', by: { 2024: 1, 2025: 8 } }, { text: '# of dollars', by: { 2024: 1, 2025: 0 }, of: { 2024: 20, 2025: 80 } }, { text: 'late 2026', years: ['2026', '2026'] as [string, string] }];
  assert.deepEqual([['2023', '2023'], ['2024', '2024'], ['2024', '2025'], ['2025', '2026']].map(([a, b]) => shortIn(lacks, [a, b])), ['', 'names, in 1 vote; 5% of dollars', 'names, in 9 votes; 1% of dollars', 'names, in 8 votes; late 2026']);
  assert.deepEqual([['2000', '2026'], ['2012', '2025'], ['2025', '2026'], ['2011', '2026']].map(([a, b]) => lacking({ here: ['2012', '2025'], short: 'x' }, [a, b])), ['2000 → 2011, 2026; x', 'x', '2026; x', '2011, 2026; x']);
  assert.equal(standingIn({ status: 'file', here: ['2012', '2026'] }, ['2012', '2026']), 'held');
  const ways: Parameters<typeof publishedIn>[0] = [['bulk', ['2023', '2026']], ['pages', ['1994', '2022']]], modes = (a: string, b: string) => publishedIn(ways, [a, b]).map(([m]) => m).join();
  assert.deepEqual([modes('2000', '2026'), modes('2024', '2026'), modes('2000', '2010'), publishedIn([['pages']], ['2000', '2001']).length, publishedIn(undefined, ['2000', '2001']).length], ['bulk,pages', 'bulk', 'pages', 1, 0]);
  assert.deepEqual(yearsBy({ here: ['2012', '2025'], state: ['2005', '2025'] }, ['2000', '2026']), { ours: '2012 → 2025', theirs: '2005 → 2011', none: '2000 → 2004, 2026' });
  const gifts = { status: 'file', here: ['2012', '2026'], state: ['1999', '2026'] } as const, inYears = (x: object, a: string, b: string) => standingIn(x, [a, b]);
  assert.deepEqual([inYears(gifts, '2000', '2026'), inYears(gifts, '2000', '2005'), inYears({ ...gifts, state: undefined }, '2000', '2005'), inYears({ ...gifts, short: 'x' }, '2012', '2026'), inYears({ status: 'not-found' }, '2023', '2026'), inYears({ status: 'pages' }, '2000', '2001')], ['partial', 'waiting', 'missing', 'partial', 'missing', 'held']);
  assert.deepEqual([yearsPicked('2020', '2018', false, ['2012', '2026']), yearsPicked('2020', '2018', true, ['2012', '2026']), yearsPicked('2012', '2026', true, ['2012', '2026'])], [['2020', '2020'], ['2018', '2018'], null]);
  // index.html names every script of the page, so that they are fetched together.
  assert.deepEqual([...readFileSync(join(__dirname, '../static/index.html'), 'utf8').matchAll(/modulepreload" href="\/(\w+)\.js/g)].map(m => m[1]).sort(), readdirSync(join(__dirname, '../src')).filter(f => /^v3\w*\.ts$/.test(f)).map(f => f.slice(0, -3)).sort());
  // Settings: what is stored is checked, field by field.
  for (const raw of [null, 'not json', 'null', '{"theme":"pink","cut":0.75,"close":"40"}', '{"cut":49,"close":51}', '{"cut":101,"close":0}']) assert.deepEqual(readSettings(raw), DEFAULTS);
  assert.deepEqual(readSettings('{"theme":"dark","cut":66}'), { theme: 'dark', cut: 66, close: 40 });
  assert.deepEqual([50, 66, 100].map(cutWords), ['more than half', 'at least 66%', 'all']);
  assert.ok(reaches(40, 100, 40) && reaches(16, 40, 40) && !reaches(39, 100, 40) && reaches(29, 100, 29));
  assert.deepEqual([50, 75, 76, 100].map(c => countAt([[50, 4, 2], [75, 3, 1], [100, 9, 0]], c)), [[16, 3], [12, 1], [9, 0], [9, 0]]);

  // What someone did in office: a bill counts once in each kind, at its first date, latest first.
  assert.deepEqual(billsBy([['HB2', '2026-04-11', 'recommended amendments'], ['HB2', '2026-04-13', 'recommended a substitute'], ['HB2', '2026-05-20', 'approved'], ['HB10', '2026-04-11', 'recommended amendments'], ['SB1', '2026-05-01', 'recommended amendments']], 'changes'), [['SB1', '2026-05-01'], ['HB2', '2026-04-11'], ['HB10', '2026-04-11']]);
  assert.deepEqual(billsBy([['HB2', '2026-05-20', 'approved']], 'vetoed'), []);

  // The money network: payments under the floor and to oneself are left out; names are found by any of their words, largest first.
  const nodes = ['a', 'b', 'c', 'd', 'e', 'f'].map((id): GraphNode => ({ id, name: 'Name ' + id, kind: 'committee', ctype: '', code: '', funder_id: '', politician_id: '', member_id: id === 'd' || id === 'e' ? 'm1' : '', in: 0, out: id === 'e' ? 9 : 0, ends: '' }));
  const graph: Graph = { period: { from: '', to: '' }, source: '', floor: 100, nodes, edges: [
    [0, 3, 100, 1], [0, 1, 500, 1], [1, 3, 300, 1], [1, 2, 900, 1], [2, 3, 400, 1], [2, 1, 800, 1], [1, 0, 700, 1], [3, 0, 700, 1], [0, 0, 999, 1], [0, 4, 99, 1], [4, 3, 5000, 1]] };
  const net = indexGraph(graph);
  assert.deepEqual([[...net.paid[0].keys()], [...net.got[3].keys()]], [[3, 1], [0, 1, 2, 4]]);
  assert.deepEqual([findNames(graph, 'E  name', 5).map(n => n.id), findNames(graph, ' ', 5), resolveNodes(net, 'm1').map(n => n.id), resolveNodes(net, '')], [['e', 'a', 'b', 'c', 'd'], [], ['e', 'd'], []]);

  // The money web: bubbles never overlap, an opened one holds its own, nothing leaves the space, area follows dollars; every face fits.
  // A range of months: whole years come as one file, the rest month by month, and their sums keep what null and -1 mean.
  const ms = ['2024-11', '2024-12', '2025-01', '2025-02', '2025-03'];
  assert.deepEqual([filesFor(ms, '2024-11', '2025-02'), filesFor(ms, '2024-12', '2024-12'), filesFor(ms, '2024-11', '2025-03')], [['v3-year-2024', 'v3-month-2025-01', 'v3-month-2025-02'], ['v3-month-2024-12'], ['v3-year-2024', 'v3-year-2025']]);
  const p1: PeriodDTO = { people: ['a', 'b'], raised: [5, 0], to: { f: [[0, 5]] }, flow: { f: [1, 0, 0, null], g: [0, 0, 0, 4] }, small: { k: [2, [[0, 1]], [1, 0, 0, 0]] }, within: { k: 1 }, edges: [1, 0] }, p2: PeriodDTO = { people: ['a', 'b'], raised: [1, 2], to: { f: [[1, 2], [0, 1]] }, flow: { f: [2, 0, 3, null], g: [0, 0, 0, 5], h: [0, 0, 0, -1] }, small: { k: [2, [[0, 2]], [0, 0, 0, 0]] }, within: {}, edges: [1, 7] };
  assert.deepEqual(addPeriods([p1, p2]), { people: ['a', 'b'], raised: [6, 2], to: { f: [[0, 6], [1, 2]] }, flow: { f: [3, 0, 3, null], g: [0, 0, 0, 9], h: [0, 0, 0, -1] }, small: { k: [null, [[0, 3]], [1, 0, 0, 0]] }, within: { k: 1 }, edges: [2, 7] });
  const back: PeriodDTO = { ...p2, raised: [-5, 0], to: { f: [[0, -5]] }, small: {} }; // a gift refunded in a later month
  assert.deepEqual([addPeriods([p1, back]).to, addPeriods([back]).to, addPeriods([p1, back]).raised], [{}, {}, [0, 0]]);
  type Ring = { x: number; y: number; r: number };
  const clear = (cs: Ring[]) => cs.every((c, i) => cs.slice(i + 1).every(d => Math.hypot(c.x - d.x, c.y - d.y) >= c.r + d.r + 3.99));
  assert.ok(clear(pack([30, 5, 12, 12, 40, 8, 8, 21, 3], { w: 2, h: 1 }))); assert.deepEqual(pack([], { w: 1, h: 1 }), []);
  const bubble = (key: string, amount: number) => ({ key, amount }), ks = [bubble('a', 4e6), { ...bubble('b', 9e6), inside: ['x', 'y', 'z'].map((k, i) => bubble(k, 1e6 * (i + 1))) }, bubble('c', 1e6), bubble('d', 0)];
  const { circles, height } = nest(ks, { w: 600, h: 500 }, 20), c = (k: string) => circles.get(k)!;
  assert.ok(height === 500 && clear(['a', 'b', 'c', 'd'].map(c)) && clear(['x', 'y', 'z'].map(c)) && c('d').r === 20);
  assert.ok(['x', 'y', 'z'].every(k => Math.hypot(c(k).x - c('b').x, c(k).y - c('b').y) + c(k).r <= c('b').r) && [...circles.values()].every(o => o.x - o.r >= -0.01 && o.y - o.r >= -0.01 && o.x + o.r <= 600.01 && o.y + o.r <= 500.01));
  assert.ok(Math.abs(c('a').r / c('c').r - 2) < 1e-6 && Math.abs(c('a').r / c('x').r - 2) < 1e-6); // four times the dollars, twice the radius, inside and out
  assert.ok(nest(Array.from({ length: 40 }, (_, i) => bubble('n' + i, 1)), { w: 300, h: 100 }, 20).height > 100); // too many to fit: the space grows
  assert.equal(fitCell([10, 10], { w: 200, h: 200 }, 0, () => 0), 40); assert.equal(fitCell([151], { w: 100, h: 50 }, 0, () => 0), 20);

  // A committee: each donor once, only its members' money. A donor's topics: only where three of its members voted, widest gap first.
  assert.deepEqual(givenTo({ f: [[0, 5], [1, 7]], g: [[1, 9]], h: [[0, 20], [2, 1]] }, ['a', 'b', 'c'], new Set(['a', 'c'])), [{ id: 'h', total: 21, to: 2 }, { id: 'f', total: 5, to: 1 }]);
  const side = (t: string, a: number, b: number): [string, number, number] => [t, a, b], votes = { a: [side('t', 4, 0), side('u', 2, 2)], b: [side('t', 4, 0), side('u', 2, 2)], c: [side('t', 4, 0), side('u', 2, 2)], d: [side('t', 0, 12), side('v', 9, 9)] };
  assert.deepEqual(byTopic(votes, new Set(['a', 'b', 'c'])).map(x => [x.topic, x.a, x.b, x.allB]), [['t', 12, 0, 12], ['u', 6, 6, 6]]);
  assert.deepEqual(byTopic(votes, new Set(['a', 'b'])), []);
  // Politicians: once each; in office beats a loss; the latest result decides, not a filing or an election still to come.
  const ran = (id: string, result: string, member = ''): SeatDTO[3][0][2][0] => [id, id, 'D', member, result, null, '', null, null];
  const seats: SeatDTO[] = [['Governor', 'statewide', '', [['2025-11', 'general', [ran('g', 'won'), ran('x', 'lost')]], ['2021-11', 'general', [ran('old', 'won')]]]],
    ['Delegate', 'House', '1', [['2025-11', 'general', [ran('m', 'won', 'M1'), ran('out', 'lost')]], ['2023-11', 'general', [ran('out', 'won'), ran('m', 'lost', 'M1')]], ['2027-11', 'general', [ran('out', 'election not held yet'), ran('new', 'election not held yet')]]]]];
  const folk = new Map(politiciansOf(seats).map(p => [p.id, p])), stand = (id: string, holds = false) => standing(folk.get(id)!, holds);
  assert.deepEqual([...folk.keys()], ['g', 'x', 'old', 'm', 'out', 'new']); assert.deepEqual([...statewideNow(seats, ['House'])], [['g', 'Governor']]);
  const board: SeatDTO = ['Board Member', 'School Board', 'At Large', [['2023-11', 'general', [ran('b1', 'won'), ran('b2', 'won'), ran('b0', 'lost')]], ['2019-11', 'general', [ran('b0', 'won')]]]];
  assert.deepEqual([...statewideNow([board], ['House'])], [['b1', 'Board Member, At Large'], ['b2', 'Board Member, At Large']]); // several seats filled at once, in a body whose votes we do not have
  const later = { '2026-11': { Governor: '2027-01-20', Judge: '' } }, race: SeatDTO = ['Governor', 'statewide', '', [['2026-11', 'general', [ran('next', 'won')]], ['2022-11', 'general', [ran('now', 'won')]]]]; // elected, not yet seated
  assert.deepEqual([startsLater(later, { office: 'Governor', cycle: '2026-11', result: 'won' }, '2027-01-19'), startsLater(later, { office: 'Governor', cycle: '2026-11', result: 'won' }, '2027-01-20'), startsLater(later, { office: 'Governor', cycle: '2026-11', result: 'lost' }, '2026-12-25'), startsLater(undefined, { office: 'Governor', cycle: '2026-11', result: 'won' }, '2026-12-25')], ['2027-01-20', '', '', '']);
  assert.deepEqual([...statewideNow([race], ['House'], { '2026-11': { Governor: '9999-01-01' } }).keys()], ['now']); assert.deepEqual([...statewideNow([race], ['House']).keys()], ['next']);
  assert.deepEqual([...statewideNow([['Judge', '', 'At Large', [['2022-11', 'general', [ran('gone', 'won')]]]]], ['House'])], []); // won, and does not sit there now
  assert.deepEqual([stand('g', true), stand('x'), stand('x', true), stand('old'), stand('m'), stand('out'), stand('new')], ['office', 'lost', 'office', 'other', 'other', 'lost', 'other']);
  assert.deepEqual(['D', 'Democratic', 'Republican', 'Independent', 'Green', ''].map(partyOf), ['D', 'D', 'R', 'I', 'Green', '']);
  const ran2 = (...cycles: [string, string][]) => ({ ...folk.get('g')!, runs: cycles.map(([cycle, result]) => ({ ...folk.get('g')!.runs[0], cycle, result })) });
  assert.equal(missedWin(ran2(['2023-11', 'won'], ['2027-11', 'election not held yet']), '2024-01-01'), '2023-11'); assert.equal(missedWin(ran2(['2023-11', 'won'], ['2025-01', 'won']), '2024-01-01'), null); assert.equal(missedWin(ran2(['2023-11', 'lost']), '2024-01-01'), null);
  assert.deepEqual([latest(folk.get('out')!).cycle, latest(folk.get('new')!).cycle], ['2025-11', '2027-11']);

  // Measures: what counts as adopted, for every kind; a question struck down by a court did not take effect.
  const m = (number: string, outcome: string, kind?: 'ballot' | 'order') => ({ 1: number, 3: outcome, 15: kind });
  assert.deepEqual([m('HB 1', 'became law'), m('HJ 1', 'agreed to'), m('Ballot question', 'approved by voters', 'ballot'), m('Executive order 1', 'signed', 'order'), m('SB 1', 'vetoed'), m('Ballot question', 'approved by voters, then struck down in court', 'ballot')].map(b => adopted(b) ? 'passed' : stopped(b) ? 'stopped' : 'not'), ['passed', 'passed', 'passed', 'passed', 'stopped', 'stopped']);
  assert.ok(!adopted(m('HB 2', 'died in committee')) && !stopped(m('HB 2', 'died in committee')));
  assert.deepEqual(['put off, not found again', 'still pending', 'defeated on the floor', '', 'vetoed', 'agreed to'].map(o => standOf(m('HB 3', o))), ['open', 'open', 'not', 'not', 'stopped', 'law']); // undecided is never "not passed"
  assert.deepEqual([m('HB 1', ''), m('SR 2', ''), m('Ballot question', '', 'ballot')].map(kindOf), ['bill', 'resolution', 'ballot']);

  // Packs: the page and build/pack.py agree on where an id is (FNV-1a's published value for "a").
  assert.deepEqual([slot('a', 2 ** 32), slot('a', 256), slot('é', 1)], [0xe40c292c, 0x2c, 0]);

  // Decision page: only a known question, one of its own answers or none, and a short note are stored.
  const qs = new Map<string, Item>([['pair_a_b', { id: 'pair_a_b', options: [{ value: 'same', label: 'Same' }] }]]);
  assert.deepEqual(checkAnswer({ id: 'pair_a_b', value: 'same', note: ' x ' }, qs), { id: 'pair_a_b', value: 'same', note: 'x' });
  assert.ok(checkAnswer({ id: 'pair_a_b', value: '', note: '' }, qs));
  for (const bad of [null, 'x', {}, { id: 'nope', value: 'same', note: '' }, { id: '__proto__', value: '', note: '' },
    { id: 'pair_a_b', value: 'other', note: '' }, { id: 'pair_a_b', value: 'same', note: 'n'.repeat(2001) }, { id: 'pair_a_b', value: 'same' }])
    assert.equal(checkAnswer(bad, qs), null);

  // Edit mode: the latest text for a place wins, text put back leaves the list, and only an address with two texts is stored.
  const ed = (now: string, was = 'a', page = '/') => ({ page, was, now });
  assert.deepEqual(withEdit([ed('b'), ed('x', 'other')], ed('c')), [ed('x', 'other'), ed('c')]); assert.deepEqual(withEdit([ed('b')], ed('a')), []);
  assert.equal(withEdit([ed('b')], ed('b', 'a', '/about')).length, 2); assert.deepEqual(checkEdit(ed('b')), ed('b'));
  for (const bad of [null, {}, ed('b', ''), ed('b', 'a', 'about'), { page: '/', was: 'a' }]) assert.equal(checkEdit(bad), null);

  // Static files: only plain names with a known type, never outside app/static.
  assert.ok(staticFile('/')?.endsWith('index.html') && staticFile('/data/topic/T01.json') && staticFile('/v3.js'));
  for (const p of ['/favicon.ico', '/favicon.svg', '/site.webmanifest', '/brand/logo-header-on-dark.svg']) assert.ok(staticFile(p), p);
  for (const p of ['/../package.json', '/data/../../package.json', '/.env', '/data/.x.json', '//etc/passwd', '/a%2e%2e/b.json', '/trackva.db', '', '/data/'])
    assert.equal(staticFile(p), null, p);
  assert.ok(isPage('/us-va') && isPage('/us-va/politician/va-member-S0102/money') && isPage('/us-va/issues/') && isPage('/disclaimer') && isPage('/us-va/law/40.1-28.6'));
  for (const p of ['/', '/v3.js', '/data/us-va/none', '/.env', '//etc', '/us-va/../x']) assert.ok(!isPage(p), p);

  console.log('all server checks pass');
})();
