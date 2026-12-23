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
/** The share of the money that came from one kind of giver; -1 with no money, so they sort last. */
export const shareFrom = (from: Sources | null | undefined, kind: 0 | 1 | 2): number => { const all = from ? from[0] + from[1] + from[2] : 0; return all > 0 ? from![kind] / all : -1; };
const decided = (r: Run): boolean => /^(won|lost)/.test(r.result);
/** The run that says most about someone: the latest with a result, or else the latest of any. */
export const latest = (p: Politician): Run => { const held = p.runs.filter(decided); return [...(held.length ? held : p.runs)].sort((a, b) => b.cycle.localeCompare(a.cycle))[0]; };
/** The election that won someone their latest seat, when it was held before the money data starts; null otherwise. */
export const missedWin = (p: Politician, from: string): string | null => { const won = p.runs.filter(r => r.result.startsWith('won')).map(r => r.cycle).sort().at(-1); return won && won < from.slice(0, 7) ? won : null; };
/** Who won each statewide office (one with no district) last. */
export const statewideNow = (seats: SeatDTO[]): Map<PoliticianId, Office> => new Map(seats.filter(([, , district]) => !district).flatMap(([office, , , elections]) => {
  const won = [...elections].sort((a, b) => b[0].localeCompare(a[0])).flatMap(e => e[2]).find(p => p[4].startsWith('won'));
  return won ? [[won[0], office] as const] : [];
}));
export const standing = (p: Politician, holds: boolean): Standing => holds ? 'office' : latest(p).result.startsWith('lost') ? 'lost' : 'other';
