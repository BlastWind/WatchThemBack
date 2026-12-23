// What a reader can change (the Settings menu), kept in this browser only. A setting changes how strict a view is or how it
// looks, never what the record says: who is one person, how a group is labelled and how money is counted are not settings.
export type Theme = 'system' | 'light' | 'dark';
export type Percent = number; // a whole number of percent
export interface Settings { theme: Theme;
  /** How much of a party must vote one way before a vote against it is a break. */ cut: Percent;
  /** How much of the vote the losing side needs before a bill counts as having split the chamber. */ close: Percent }
export const DEFAULTS: Settings = { theme: 'system', cut: 75, close: 40 };
/** What can be typed. Below 50% the "party's side" would be the smaller one; the losing side never has more than half. */
export const RANGE = { cut: [50, 100], close: [1, 50] } as const;
/** The settings in force. The page reads what is stored into this once, and after each change. */
export const prefs = { now: DEFAULTS };

export const allowed = (key: keyof typeof RANGE, v: unknown): v is Percent => Number.isInteger(v) && (v as number) >= RANGE[key][0] && (v as number) <= RANGE[key][1];
/** What localStorage held, checked: anything missing or malformed is the default. */
export function readSettings(raw: string | null): Settings {
  let s: Record<string, unknown>;
  try { s = JSON.parse(raw || '{}') ?? {}; } catch { s = {}; }
  return { theme: (['system', 'light', 'dark'] as unknown[]).includes(s.theme) ? s.theme as Theme : DEFAULTS.theme,
    cut: allowed('cut', s.cut) ? s.cut : DEFAULTS.cut, close: allowed('close', s.close) ? s.close : DEFAULTS.close };
}
/** "at least 75%", for the sentences that must say which cut-off they use. An even split has no party side, so 50 is "more than half". */
export const cutWords = (cut: Percent): string => cut === 50 ? 'more than half' : cut === 100 ? 'all' : 'at least ' + cut + '%';
export const reaches = (part: number, whole: number, percent: Percent): boolean => 100 * part >= percent * whole;
/** Votes compared with the party, and votes against it, when at least `cut` percent of it voted one way. */
export const countAt = (unity: [percent: Percent, of: number, broke: number][], cut: Percent): [of: number, broke: number] =>
  unity.filter(r => r[0] >= cut).reduce<[number, number]>(([of, broke], r) => [of + r[1], broke + r[2]], [0, 0]);
