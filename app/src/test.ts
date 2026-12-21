// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { checkAddress, lisId, lookup, staticFile, Roster } from './server';
import { checkAnswer, Item } from './decide';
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
