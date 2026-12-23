// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { checkAddress, lisId, lookup, staticFile, Roster } from './server';
import { checkAnswer, Item } from './decide';
import { indexGraph, findNames, resolveNodes, Graph, GraphNode } from './v3graph';
import { slot } from './v3pack';
import { latest, partyOf, politiciansOf, standing, statewideNow, SeatDTO } from './v3people';
import { byName, fitCell, nest, pack } from './v3flow';
import { readStars, toggleStar, addList, toggleInList, dropList } from './v3stars';

const CAPITOL = '1000 Bank St, Richmond, VA 23219';
const roster: Roster = { H0212: { id: 'va-member-H0212', name: 'Betsy B. Carr' }, S0114: { id: 'va-member-S0114', name: 'Lamont Bagby' } };
const geo = (state: string) => ({ result: { addressMatches: [{ addressComponents: { state }, coordinates: { x: -77.43, y: 37.54 } }] } });
const upstream = (state: string, whosmy: unknown) => async (url: string) => (url.includes('census.gov') ? geo(state) : whosmy);
const both = { delegate: { member_key: 'H0212' }, senator: { member_key: 'S114' } };

(async () => {
  // Stars and lists of governments, as on GitHub. What localStorage holds is checked, not trusted.
  assert.deepEqual(readStars(null), { stars: [], lists: [] });
  assert.deepEqual(readStars('not json'), { stars: [], lists: [] });
  assert.deepEqual(readStars('{"stars":["us-va","us-va","<b>",3],"lists":[{"name":" Mine ","ids":["us-va"]},{"name":"mine","ids":[]},{"name":"","ids":[]},null]}'),
    { stars: ['us-va'], lists: [{ name: 'Mine', ids: ['us-va'] }] });
  const one = toggleInList(addList(addList({ stars: [], lists: [] }, 'Watch'), 'watch'), 'Watch', 'us-va');
  assert.deepEqual(one, { stars: ['us-va'], lists: [{ name: 'Watch', ids: ['us-va'] }] }); // a list name once, case aside; filing it stars it
  assert.deepEqual(toggleInList(one, 'Watch', 'us-va').stars, ['us-va']); // out of the list, still starred
  assert.deepEqual(toggleStar(one, 'us-va'), { stars: [], lists: [{ name: 'Watch', ids: [] }] }); // unstarring empties it from every list
  assert.deepEqual(dropList(one, 'WATCH'), { stars: ['us-va'], lists: [] });
  assert.equal(toggleInList(one, 'nope', 'us-va'), one);

  // The money network: payments under the floor and to oneself are left out; names are found by any of their words, largest first.
  const nodes = ['a', 'b', 'c', 'd', 'e', 'f'].map((id): GraphNode => ({ id, name: 'Name ' + id, kind: 'committee', ctype: '', code: '', funder_id: '', politician_id: '', member_id: id === 'd' || id === 'e' ? 'm1' : '', in: 0, out: id === 'e' ? 9 : 0, ends: '' }));
  const graph: Graph = { period: { from: '', to: '' }, source: '', floor: 100, nodes, edges: [
    [0, 3, 100, 1], [0, 1, 500, 1], [1, 3, 300, 1], [1, 2, 900, 1], [2, 3, 400, 1], [2, 1, 800, 1], [1, 0, 700, 1], [3, 0, 700, 1], [0, 0, 999, 1], [0, 4, 99, 1], [4, 3, 5000, 1]] };
  const net = indexGraph(graph);
  assert.deepEqual([[...net.paid[0].keys()], [...net.got[3].keys()]], [[3, 1], [0, 1, 2, 4]]);
  assert.deepEqual([findNames(graph, 'E  name', 5).map(n => n.id), findNames(graph, ' ', 5), resolveNodes(net, 'm1').map(n => n.id), resolveNodes(net, '')], [['e', 'a', 'b', 'c', 'd'], [], ['e', 'd'], []]);

  // The money web: bubbles never overlap, an opened one holds its own, nothing leaves the space, area follows dollars; every face fits.
  assert.deepEqual(byName([{ id: 'p', total: 5, gifts: 1 }, { id: 'q', total: 1, gifts: 1 }, { id: 'p', total: 2, gifts: 3 }]), [{ id: 'p', total: 7, gifts: 4 }, { id: 'q', total: 1, gifts: 1 }]); // one donor, two committees of one politician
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

  // Politicians: once each; in office beats a loss; the latest result decides, not a filing or an election still to come.
  const ran = (id: string, result: string, member = ''): SeatDTO[3][0][2][0] => [id, id, 'D', member, result, null, '', null];
  const seats: SeatDTO[] = [['Governor', 'statewide', '', [['2025-11', 'general', [ran('g', 'won'), ran('x', 'lost')]], ['2021-11', 'general', [ran('old', 'won')]]]],
    ['Delegate', 'House', '1', [['2025-11', 'general', [ran('m', 'won', 'M1'), ran('out', 'lost')]], ['2023-11', 'general', [ran('out', 'won'), ran('m', 'lost', 'M1')]], ['2027-11', 'general', [ran('out', 'election not held yet'), ran('new', 'election not held yet')]]]]];
  const folk = new Map(politiciansOf(seats).map(p => [p.id, p])), stand = (id: string, holds = false) => standing(folk.get(id)!, holds);
  assert.deepEqual([...folk.keys()], ['g', 'x', 'old', 'm', 'out', 'new']); assert.deepEqual([...statewideNow(seats)], [['g', 'Governor']]);
  assert.deepEqual([stand('g', true), stand('x'), stand('x', true), stand('old'), stand('m'), stand('out'), stand('new')], ['office', 'lost', 'office', 'other', 'other', 'lost', 'other']);
  assert.deepEqual(['D', 'Democratic', 'Republican', 'Independent', 'Green', ''].map(partyOf), ['D', 'D', 'R', 'I', 'Green', '']);
  assert.deepEqual([latest(folk.get('out')!).cycle, latest(folk.get('new')!).cycle], ['2025-11', '2027-11']);

  // Packs: the page and build/pack.py agree on where an id is (FNV-1a's published value for "a").
  assert.deepEqual([slot('a', 2 ** 32), slot('a', 256), slot('é', 1)], [0xe40c292c, 0x2c, 0]);

  // Decision page: only a known question, one of its own answers or none, and a short note are stored.
  const qs = new Map<string, Item>([['pair_a_b', { id: 'pair_a_b', options: [{ value: 'same', label: 'Same' }] }]]);
  assert.deepEqual(checkAnswer({ id: 'pair_a_b', value: 'same', note: ' x ' }, qs), { id: 'pair_a_b', value: 'same', note: 'x' });
  assert.ok(checkAnswer({ id: 'pair_a_b', value: '', note: '' }, qs));
  for (const bad of [null, 'x', {}, { id: 'nope', value: 'same', note: '' }, { id: '__proto__', value: '', note: '' },
    { id: 'pair_a_b', value: 'other', note: '' }, { id: 'pair_a_b', value: 'same', note: 'n'.repeat(2001) }, { id: 'pair_a_b', value: 'same' }])
    assert.equal(checkAnswer(bad, qs), null);

  // Static files: only plain names with a known type, never outside app/static.
  assert.ok(staticFile('/')?.endsWith('index.html') && staticFile('/data/topic/T01.json') && staticFile('/v3.js'));
  for (const p of ['/../package.json', '/data/../../package.json', '/.env', '/data/.x.json', '//etc/passwd', '/a%2e%2e/b.json', '/trackva.db', '', '/data/'])
    assert.equal(staticFile(p), null, p);

  // Address input and the member_key mapping.
  assert.equal(checkAddress('  1000 Bank St,  Richmond, VA 23219 '), CAPITOL);
  for (const a of [null, 5, '', 'abc', 'x'.repeat(201), '1 Main St <script>', '1 Main St\x00']) assert.equal(checkAddress(a), null);
  assert.deepEqual([lisId('H0212'), lisId('S114'), lisId('X1'), lisId('__proto__')], ['H0212', 'S0114', '', '']);

  // Lookup outcomes, with stubbed upstreams.
  const never = async () => { throw new Error('must not be called'); };
  assert.equal((await lookup('<bad>', roster, never))[0], 400);
  const down = await lookup(CAPITOL, roster, async () => { throw new Error('down'); });
  assert.equal(down[0], 502);
  assert.ok('error' in down[1] && down[1].error.includes('Census') && !down[1].error.includes('Bank'));
  assert.deepEqual(await lookup(CAPITOL, roster, upstream('VA', both)), [200, { delegate: roster.H0212, senator: roster.S0114 }]);
  assert.equal((await lookup(CAPITOL, roster, upstream('MD', both)))[0], 404);
  assert.equal((await lookup(CAPITOL, roster, upstream('VA', {})))[0], 502);
  assert.equal((await lookup(CAPITOL, roster, upstream('VA', { delegate: { member_key: 'H9999' }, senator: { member_key: 'S114' } })))[0], 404);
  assert.equal((await lookup(CAPITOL, roster, async () => ({ result: { addressMatches: [] } })))[0], 404);
  console.log('all server checks pass');
})();
