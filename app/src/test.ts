// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { checkAddress, lisId, lookup, staticFile, Roster } from './server';
import { checkAnswer, Item } from './decide';
import { indexGraph, findRoutes, findNames, resolveNodes, step, Graph, GraphNode } from './v3graph';
import { treemap, grouped, stack, closeness, spread, Spot } from './v3spot';
import { around, bands, byName, place, top, Payment } from './v3flow';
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

  // New Money: nothing is lost in "more"; a politician's own committees are not donors; boxes fit; bands stay in their boxes.
  const pay = (id: string, amount: number): Payment => ({ id, name: id, note: '', amount });
  assert.deepEqual(top('x', [pay('p', 1), pay('q', 5), pay('r', 2), pay('s', 3)], 2).map(r => [r.key, r.amount]), [['x:q', 5], ['x:s', 3], ['x:rest', 3]]);
  assert.deepEqual(byName([{ id: 'p', total: 5, gifts: 1 }, { id: 'q', total: 1, gifts: 1 }, { id: 'p', total: 2, gifts: 3 }]), [{ id: 'p', total: 7, gifts: 4 }, { id: 'q', total: 1, gifts: 1 }]); // one donor, two committees of one politician
  assert.equal(top('x', [pay('p', 1), pay('q', 5), pay('r', 2)], 2).length, 3); // never a "1 more"
  const people = new Set(['m1']), wide = () => 10;
  const giver = around(net, { ids: ['a'], name: 'A', note: '', paidIn: [], paidOut: [pay('d', 100), pay('b', 500)], politician: false }, people, wide);
  assert.deepEqual([[...giver.lit], [...giver.via]], [[['m1', 100]], [['m1', 300]]]); // paid directly, and by a committee it paid: two numbers, never added
  const governor = indexGraph({ ...net.graph, nodes: net.graph.nodes.map(n => n.id === 'b' ? { ...n, politician_id: 'gov' } : n) });
  assert.deepEqual([...around(governor, { ids: ['a'], name: 'A', note: '', paidIn: [], paidOut: [pay('d', 100), pay('b', 500)], politician: false }, new Set(['m1', 'gov']), wide).lit], [['m1', 100], ['gov', 500]]); // a statewide candidate has a face, not a row
  const taker = around(net, { ids: ['d', 'e'], name: 'M', note: '', paidIn: [pay('b', 300), pay('c', 400), pay('e', 5000)], paidOut: [], politician: true }, people, wide);
  assert.deepEqual(taker.cols.map(c => c.rows.map(r => [r.key, r.amount])), [[['before:b', 900], ['before:c', 800], ['before:a', 500]], [['in:c', 400], ['in:b', 300]], [['me', 700]]]);
  const { boxes, scale } = place(giver.cols, 600), drawn = bands(giver.links, new Map([...boxes, ['m:m1', { y: 10, h: 20 }]]), scale);
  assert.ok(drawn.length === 3 && [...boxes.values()].every(b => b.y >= 0 && b.y + b.h <= 600.01));
  assert.ok(drawn.every(b => { const f = boxes.get(b.from)!, t = boxes.get(b.to) || { y: 10, h: 20 }; return b.y1 >= f.y - 0.01 && b.y1 + b.h1 <= f.y + f.h + 0.01 && b.y2 >= t.y - 0.01 && b.y2 + b.h2 <= t.y + t.h + 0.01; }));

  // Who funds whom: areas match dollars and fill the box; nothing is lost in "more"; shared donors put people near each other; faces do not overlap.
  const tiles = treemap([6, 6, 4, 3, 2, 2, 1].map(size => ({ item: size, size })), { x: 10, y: 20, w: 600, h: 400 });
  assert.ok(tiles.every(t => Math.abs(t.w * t.h - t.item * 10000) < 1e-6 && t.x >= 10 - 1e-6 && t.y >= 20 - 1e-6 && t.x + t.w <= 610.001 && t.y + t.h <= 420.001));
  assert.ok(tiles.every((a, i) => tiles.slice(i + 1).every(b => a.x + a.w <= b.x + 1e-6 || b.x + b.w <= a.x + 1e-6 || a.y + a.h <= b.y + 1e-6 || b.y + b.h <= a.y + 1e-6)));
  assert.deepEqual(treemap([{ item: 'x', size: 0 }], { x: 0, y: 0, w: 10, h: 10 }), []);
  const spot = (id: string, amount: number, group: string): Spot => ({ id, name: id, amount, group });
  const kinds = grouped([spot('a', 9, 'K'), spot('b', 5, 'L'), spot('c', 4, 'K'), spot('d', 1, 'K'), spot('e', 2, 'M'), spot('f', 2, 'N')], 3);
  assert.deepEqual(kinds.map(g => [g.name, g.total, g.shown.map(x => x.id), g.more, g.moreAmount]), [['K', 14, ['a', 'c'], 1, 1], ['L', 5, ['b'], 0, 0], ['Other kinds', 4, [], 2, 4]]);
  const rows = stack(kinds, 500, 30);
  assert.ok(rows.height === 500 && rows.rows.flat().every((y, i, all) => y >= 30 && y <= 475 && (!i || y > all[i - 1]))); assert.ok(stack(kinds, 50, 30).height > 50);
  const like = closeness([[[0, 100], [1, 100]], [[0, 50], [1, 80]], [[2, 100], [3, 100]], [[0, 10], [1, 10], [2, 10], [3, 10]]], 4);
  assert.ok(like[0][1] > 0.9 && like[0][2] === 0 && like[2][3] > 0.9); // the donor who gave to all four says nothing
  const at = spread(like, { w: 400, h: 300 }, { x: 50, y: 40 }), far = (i: number, j: number) => Math.hypot(at[i].x - at[j].x, at[i].y - at[j].y);
  assert.ok(far(0, 1) < far(0, 2) && far(2, 3) < far(1, 3) && at.every((a, i) => at.slice(i + 1).every(b => Math.abs(a.x - b.x) >= 49 || Math.abs(a.y - b.y) >= 39)));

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
