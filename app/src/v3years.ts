// What a record on the Transparency tab covers in the years a reader chose. Pure functions, no DOM, so npm test can check them.
export type Year = string;
export type Years = [from: Year, to: Year];
export type Status = 'file' | 'pages' | 'choice' | 'partial' | 'not-found' | 'unreachable' | 'not-recorded' | 'not-kept';
/** `waiting`: the government has it online for the years shown, and we have not loaded those. That gap is ours. */
export type Standing = 'missing' | 'waiting' | 'partial' | 'held';
export const ABSENT: Partial<Record<Status, string>> = { 'not-recorded': 'Not recorded', 'not-kept': 'Not kept', unreachable: 'Behind a CAPTCHA', 'not-found': 'Not found by us' };
/** One thing missing from a record. `years`: the years it is missing for; without them, all. `by`: how many are missing, by year, put where the text says #; with `of`, the share they are of that total. */
export interface Short { text: string; years?: Years; by?: Record<Year, number>; of?: Record<Year, number> }
/** How a record is published: 'bulk', a file for all of it, or 'pages', web pages or PDFs to be scraped; without years, for all of them. */
export type Published = [mode: 'bulk' | 'pages', years?: Years];
/** How many of the years shown a record covers. */
export const covered = (x: Years | undefined, [from, to]: Years): number => x ? Math.max(0, Math.min(Number(x[1]), Number(to)) - Math.max(Number(x[0]), Number(from)) + 1) : 0;
/** The ways a record is published that cover some of the years shown. */
export const publishedIn = (ways: Published[] | undefined, shown: Years): Published[] => (ways || []).filter(([, years]) => !years || covered(years, shown));
/** What is missing from a record in the years shown, in words; '' when nothing is. */
export const shortIn = (short: string | Short[] | undefined, shown: Years): string => typeof short === 'string' ? short : (short || []).flatMap(p => {
  if (p.years && !covered(p.years, shown)) return [];
  if (!p.by) return [p.text];
  const sum = (x: Record<Year, number>): number => Object.entries(x).reduce((a, [y, n]) => a + (y >= shown[0] && y <= shown[1] ? n : 0), 0), n = sum(p.by);
  if (!n) return [];
  if (p.of) { const share = Math.round(100 * n / sum(p.of)); return [p.text.replace('#', share ? share + '%' : 'under 1%')]; }
  return [p.text.replace(/# (\w+)s\b/, (_, one: string) => n.toLocaleString('en-US') + ' ' + one + (n === 1 ? '' : 's'))];
}).join('; ');
/** The years shown, by whether we have them (`ours`), only the government has them online (`theirs`), or neither: each as runs, '2000 → 2011'. */
export function yearsBy(r: { here?: Years; state?: Years }, [from, to]: Years): Record<'ours' | 'theirs' | 'none', string> {
  const runs: Record<'ours' | 'theirs' | 'none', [number, number][]> = { ours: [], theirs: [], none: [] };
  for (let y = Number(from); y <= Number(to); y++) {
    const one: Years = [String(y), String(y)], of = runs[covered(r.here, one) ? 'ours' : covered(r.state, one) ? 'theirs' : 'none'], last = of[of.length - 1];
    if (last && last[1] === y - 1) last[1] = y; else of.push([y, y]);
  }
  const say = (x: [number, number][]): string => x.map(([a, b]) => a === b ? String(a) : a + ' → ' + b).join(', ');
  return { ours: say(runs.ours), theirs: say(runs.theirs), none: say(runs.none) };
}
/** Everything missing from a record in the years shown: the years it does not cover, then what is missing within them. '' when it is complete. */
export const lacking = (r: { here?: Years; short?: string | Short[] }, shown: Years): string => [r.here ? yearsBy({ state: r.here }, shown).none : '', shortIn(r.short, shown)].filter(Boolean).join('; ');
/** In the years shown: held only when nothing is missing, every year included (the user, 2026-12-24). */
export const standing = (r: { status?: Status; here?: Years; state?: Years; short?: string | Short[]; unsearched?: true }, shown: Years): Standing => r.status && r.status in ABSENT ? 'missing'
  : r.here && !covered(r.here, shown) ? !r.status || r.unsearched || covered(r.state, shown) ? 'waiting' : 'missing' : lacking(r, shown) ? 'partial' : 'held';
