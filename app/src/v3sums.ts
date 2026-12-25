// The sums behind the views of a committee and of a donor's topics (v3more.ts). Pure functions, no DOM, so npm test can check them.
export type Dollars = number;
export type FunderId = string;
export type MemberId = string;
/** What every donor gave to a set of members, largest first. Each donor once, with how many of the members it paid. */
export function givenTo(gifts: Record<FunderId, [member: number, amount: Dollars][]>, members: MemberId[], on: Set<MemberId>): { id: FunderId; total: Dollars; to: number }[] {
  return Object.entries(gifts).map(([id, to]) => { const mine = to.filter(([i, x]) => x > 0 && on.has(members[i])); return { id, total: mine.reduce((a, [, x]) => a + x, 0), to: mine.length }; })
    .filter(d => d.to > 0).sort((a, b) => b.total - a.total);
}
export type TopicVotesDTO = Record<MemberId, [topic: string, a: number, b: number][]>;
export interface Compared { topic: string; members: number; a: number; b: number; allA: number; allB: number }
/** For each topic, the votes of the members in `on` toward each end beside everyone's; furthest from everyone first. Only topics where at least three of them voted. */
export function byTopic(votes: TopicVotesDTO, on: Set<MemberId>): Compared[] {
  const sums = new Map<string, Compared>();
  for (const [m, rows] of Object.entries(votes)) for (const [topic, a, b] of rows) {
    const s = sums.get(topic) || { topic, members: 0, a: 0, b: 0, allA: 0, allB: 0 }, mine = on.has(m);
    sums.set(topic, { topic, members: s.members + Number(mine), a: s.a + (mine ? a : 0), b: s.b + (mine ? b : 0), allA: s.allA + a, allB: s.allB + b });
  }
  const gap = (s: Compared): number => Math.abs(s.a / (s.a + s.b) - s.allA / (s.allA + s.allB));
  return [...sums.values()].filter(s => s.members >= 3 && s.a + s.b >= 10).sort((x, y) => gap(y) - gap(x));
}

// ---- directions ----
export type BillKey = string;
export type Side = 1 | 2;
/** One topic a direction was put on: the side its end A stands on, and its bills toward each side. */
export type Placed = [topic: string, endA: Side, one: BillKey[], two: BillKey[]];
export type FinalVotesDTO = Record<'Y' | 'N', BillKey[]>;
export const SIDES: Side[] = [1, 2];
export const toward = (p: Placed, s: Side): BillKey[] => s === 1 ? p[2] : p[3];
export const billsOn = (placed: Placed[], s: Side): Set<BillKey> => new Set(placed.flatMap(p => toward(p, s)));
/** A member's final votes, by the side each one moved toward: a no counts for the other side from the bill's own. */
export function votesToward(placed: Placed[], votes: FinalVotesDTO): Record<Side, { bill: BillKey; yes: boolean; side: Side }[]> {
  const yes = new Set(votes.Y), no = new Set(votes.N), out_: ReturnType<typeof votesToward> = { 1: [], 2: [] };
  for (const s of SIDES) for (const bill of billsOn(placed, s)) if (yes.has(bill) || no.has(bill)) out_[yes.has(bill) ? s : s === 1 ? 2 : 1].push({ bill, yes: yes.has(bill), side: s });
  return out_;
}

// ---- measures ----
/** Every kind of measure: what is decided by a vote, by the voters or by a governor's order. The word for all of them together. */
export type MeasureKind = 'bill' | 'resolution' | 'honor' | 'ballot' | 'order';
export const MEASURES: [MeasureKind, string][] = [['bill', 'Bills'], ['resolution', 'Resolutions'], ['honor', 'Resolutions honoring someone'], ['ballot', 'Ballot questions'], ['order', 'Executive orders']];
export const kindOf = (b: { 1: string; 15?: MeasureKind }): MeasureKind => b[15] || (b[1][1] === 'B' ? 'bill' : 'resolution');
/** Passed and in effect: became law, agreed to, approved by voters or signed. One that passed and was then vetoed or struck down is `stopped`, never "not passed". */
export const adopted = (b: { 3: string | null }): boolean => ['became law', 'agreed to', 'approved by voters', 'signed'].includes(b[3] || '');
/** Neither passed nor not passed: nothing has decided it, or the body put it off and we found no later decision. */
export const undecided = (b: { 3: string | null }): boolean => /^(still pending|put off)/.test(b[3] || '');
/** Which of the Issues page's outcomes a measure counts under. */
export const standOf = (b: { 3: string | null }): 'law' | 'stopped' | 'open' | 'not' => adopted(b) ? 'law' : stopped(b) ? 'stopped' : undecided(b) ? 'open' : 'not';
export const stopped = (b: { 3: string | null }): boolean => /^vetoed|struck down/.test(b[3] || '');
