// Checks for the server, without touching the network. Run: npm test
import assert from 'node:assert/strict';
import { checkAddress, lisId, lookup, staticFile, Roster } from './server';
import { checkAnswer, Item } from './decide';

const CAPITOL = '1000 Bank St, Richmond, VA 23219';
const roster: Roster = { H0212: { id: 'va-member-H0212', name: 'Betsy B. Carr' }, S0114: { id: 'va-member-S0114', name: 'Lamont Bagby' } };
const geo = (state: string) => ({ result: { addressMatches: [{ addressComponents: { state }, coordinates: { x: -77.43, y: 37.54 } }] } });
const upstream = (state: string, whosmy: unknown) => async (url: string) => (url.includes('census.gov') ? geo(state) : whosmy);
const both = { delegate: { member_key: 'H0212' }, senator: { member_key: 'S114' } };

(async () => {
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
