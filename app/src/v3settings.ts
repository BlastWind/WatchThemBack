// What a reader can change (the Settings menu), kept in this browser only. A setting changes how strict a view is or how it
// looks, never what the record says: who is one person, how a group is labelled and how money is counted are not settings.
export type Theme = 'system' | 'light' | 'dark';
/** The share of a party that must vote one way before a vote against it is a break. Same list, same order as CUTS in build/build_v2.py. */
export const CUTS = [0.5, 0.75, 0.9] as const;
/** The share of the votes the losing side needs before a vote counts as having split the chamber. */
export const CLOSE = [0.1, 0.25, 0.4] as const;
export interface Settings { theme: Theme; cut: typeof CUTS[number]; close: typeof CLOSE[number]; /** The government to open on, or '' for the list of them. */ start: string }
export const DEFAULTS: Settings = { theme: 'system', cut: 0.75, close: 0.1, start: '' };
/** The settings in force. The page reads what is stored into this once, and after each change. */
export const prefs = { now: DEFAULTS };

/** What localStorage held, checked: anything missing or malformed is the default. */
export function readSettings(raw: string | null): Settings {
  let s: Record<string, unknown>;
  try { s = JSON.parse(raw || '{}') ?? {}; } catch { s = {}; }
  const one = <T>(v: unknown, allowed: readonly T[], or: T): T => allowed.includes(v as T) ? v as T : or;
  return { theme: one(s.theme, ['system', 'light', 'dark'], DEFAULTS.theme), cut: one(s.cut, CUTS, DEFAULTS.cut), close: one(s.close, CLOSE, DEFAULTS.close),
    start: typeof s.start === 'string' && /^[a-z0-9-]{1,64}$/.test(s.start) ? s.start : '' };
}
/** "75% or more", for the sentences that must say which cut-off they use. */
export const cutWords = (cut: Settings['cut']): string => cut === 0.5 ? 'more than half' : 100 * cut + '% or more';
