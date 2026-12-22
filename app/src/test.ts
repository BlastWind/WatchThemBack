// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { checkAddress, lisId, lookup, staticFile, Roster } from './server';
import { checkAnswer, Item } from './decide';
import { indexGraph, findRoutes, findNames, resolveNodes, step, Graph, GraphNode } from './v3graph';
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

  // Money paths: routes of one to three payments, direct first, then by smallest step; no name twice; nothing under the floor.
  const nodes = ['a', 'b', 'c', 'd', 'e', 'f'].map((id): GraphNode => ({ id, name: 'Name ' + id, kind: 'committee', ctype: '', code: '', funder_id: '', politician_id: '', member_id: id === 'd' || id === 'e' ? 'm1' : '', in: 0, out: id === 'e' ? 9 : 0, ends: '' }));
  const graph: Graph = { period: { from: '', to: '' }, source: '', floor: 100, nodes, edges: [
    [0, 3, 100, 1], [0, 1, 500, 1], [1, 3, 300, 1], [1, 2, 900, 1], [2, 3, 400, 1], [2, 1, 800, 1], [1, 0, 700, 1], [3, 0, 700, 1], [0, 0, 999, 1], [0, 4, 99, 1], [4, 3, 5000, 1]] };
  const net = indexGraph(graph), names = (from: string, to: string) => findRoutes(net, from, to).map(r => nodes[r[0][0]].id + r.map(e => nodes[e[1]].id).join(''));
  assert.deepEqual(names('a', 'd'), ['ad', 'abcd', 'abd']); // direct first though smallest; then 400 before 300; a-e is under the floor
  assert.deepEqual(names('b', 'a'), ['ba', 'bcda', 'bda']); // two and three steps, around the b-c cycle
  assert.deepEqual([names('a', 'f'), names('a', 'a'), names('a', 'zz'), names('a', 'e')], [[], [], [], []]);
  assert.deepEqual(findRoutes(net, 'a', 'd')[2].map(e => e[2]), [500, 300]); // each step keeps its own amount
  assert.deepEqual([findNames(graph, 'E  name', 5).map(n => n.id), findNames(graph, ' ', 5), resolveNodes(net, 'm1').map(n => n.id), resolveNodes(net, '')], [['e', 'a', 'b', 'c', 'd'], [], ['e', 'd'], []]);
  const [x, y, z] = ['x', 'y', 'z'].map(id => ({ id }));
  assert.deepEqual([step([x, y, z], y, false), step([x], y, false), step([x, y], z, true)], [[x, y], [x, y], [z]]);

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
