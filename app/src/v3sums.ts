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
