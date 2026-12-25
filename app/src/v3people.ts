// Everyone who holds or ran for an office, and where they stand now. Pure functions, no DOM, so npm test can check them.
export type PoliticianId = string;
type Office = string;
/** Dollars raised from people, from businesses and groups, and from political committees. */
export type Sources = [people: number, groups: number, committees: number];
/** build/build_v3.py, politicians(): every candidate, by seat and election, elections already held first and latest first. */
export type SeatDTO = [office: Office, body: string, district: string, elections: [cycle: string, kind: string, people: CandidateDTO[]][]];
type CandidateDTO = [id: PoliticianId, name: string, party: string, member: string, result: string, votes: number | null, source: string, raised: number | null, from: Sources | null];
export interface Run { office: Office; district: string; cycle: string; kind: string; result: string; votes: number | null; source: string }
export interface Politician { id: PoliticianId; name: string; party: string; member: string; raised: number | null; from: Sources | null; runs: Run[] }
/** `lost`: not in office, and the latest result found was a loss. `other`: left office, or no result found. */
export type Standing = 'office' | 'lost' | 'other';

/** Filings spell a party out or give its letter; the letter is what the pages use. A small party keeps its name. */
export const partyOf = (filed: string): string => ({ Democratic: 'D', Republican: 'R', Independent: 'I' } as Record<string, string>)[filed] || filed;
export function politiciansOf(seats: SeatDTO[]): Politician[] {
  const all = seats.flatMap(([office, , district, elections]) => elections.flatMap(([cycle, kind, people]) => people.map(p => ({ p, run: { office, district, cycle, kind, result: p[4], votes: p[5], source: p[6] } }))));
  const by = all.reduce((m, x) => m.set(x.p[0], [...(m.get(x.p[0]) || []), x]), new Map<PoliticianId, typeof all>());
  return [...by].map(([id, xs]) => ({ id, name: xs[0].p[1], party: partyOf(xs[0].p[2]), member: xs[0].p[3], raised: xs[0].p[7], from: xs[0].p[8], runs: xs.map(x => x.run) }));
}
/** The years after one end of a range was changed: an end moved past the other takes the other with it. null is the whole period. */
export const yearsPicked = (from: string, to: string, late: boolean, [first, last]: [string, string]): [string, string] | null => { const [a, b] = from > to ? late ? [to, to] : [from, from] : [from, to]; return a === first && b === last ? null : [a, b]; };
const decided = (r: Run): boolean => /^(won|lost)/.test(r.result);
/** The run that says most about someone: the latest with a result, or else the latest of any. */
export const latest = (p: Politician): Run => { const held = p.runs.filter(decided); return [...(held.length ? held : p.runs)].sort((a, b) => b.cycle.localeCompare(a.cycle))[0]; };
/** The election that won someone their latest seat, when it was held before the money data starts; null otherwise. */
export const missedWin = (p: Politician, from: string): string | null => { const won = p.runs.filter(r => r.result.startsWith('won')).map(r => r.cycle).sort().at(-1); return won && won < from.slice(0, 7) ? won : null; };
/** The day the term someone won begins, while that day is still ahead; '' once it has come or where the government gives none (names.json, terms_start). `office` may end in its district. */
export const startsLater = (starts: Record<string, Record<Office, string>> | undefined, r: { office: string; cycle: string; result: string }, today = new Date().toISOString().slice(0, 10)): string => {
  const from = r.result.startsWith('won') && starts?.[r.cycle]?.[r.office.split(', ')[0]] || ''; return from > today ? from : '';
};
/** Who won each office last, in a term that has begun, that is not a seat in a voting body on this site: one everyone votes for, or a seat in a body whose votes we do not have, which can elect several at once. A seat with no body is of someone who does not sit there now (build_v3.py, politicians()). */
export const statewideNow = (seats: SeatDTO[], voting: string[], starts?: Record<string, Record<Office, string>>): Map<PoliticianId, Office> => new Map(seats.filter(([, body]) => body && !voting.includes(body)).flatMap(([office, , district, elections]) => {
  const won = elections.filter(([cycle]) => !startsLater(starts, { office, cycle, result: 'won' })).sort((a, b) => b[0].localeCompare(a[0])).map(e => e[2].filter(p => p[4].startsWith('won'))).find(ps => ps.length) || [];
  return won.map(p => [p[0], office + (district && ', ' + district)] as const);
}));
export const standing = (p: Politician, holds: boolean): Standing => holds ? 'office' : latest(p).result.startsWith('lost') ? 'lost' : 'other';
