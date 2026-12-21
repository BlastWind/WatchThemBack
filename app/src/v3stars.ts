// Stars and lists of governments, as on GitHub: star one, and file it in lists of your own. Kept in this browser
// only (there are no accounts), so nothing here leaves the reader's machine. Pure functions; the page stores the result.
export interface Stars { stars: string[]; lists: { name: string; ids: string[] }[] }

const ID = /^[a-z0-9-]{1,64}$/; // government ids, as in static/governments.json
const ids = (v: unknown): string[] => Array.isArray(v) ? [...new Set(v.filter((x): x is string => typeof x === 'string' && ID.test(x)))] : [];
export const listName = (text: string): string => text.replace(/\s+/g, ' ').trim().slice(0, 40);
const sameName = (a: string, b: string): boolean => a.toLowerCase() === b.toLowerCase();

/** What localStorage held, checked: anything malformed is dropped, never trusted. */
export function readStars(raw: string | null): Stars {
  let s: { stars?: unknown; lists?: unknown };
  try { s = JSON.parse(raw || '{}') ?? {}; } catch { s = {}; }
  const lists = (Array.isArray(s.lists) ? s.lists : [])
    .filter((l): l is { name: string; ids: unknown } => typeof l?.name === 'string' && !!listName(l.name))
    .map(l => ({ name: listName(l.name), ids: ids(l.ids) }));
  return { stars: ids(s.stars), lists: lists.filter((l, i) => lists.findIndex(m => sameName(m.name, l.name)) === i) };
}

/** Unstarring also takes the government out of every list, as GitHub does. */
export const toggleStar = (s: Stars, id: string): Stars => s.stars.includes(id)
  ? { stars: s.stars.filter(x => x !== id), lists: s.lists.map(l => ({ ...l, ids: l.ids.filter(x => x !== id) })) }
  : { ...s, stars: [...s.stars, id] };

export function addList(s: Stars, name: string): Stars {
  const n = listName(name);
  return !n || s.lists.some(l => sameName(l.name, n)) ? s : { ...s, lists: [...s.lists, { name: n, ids: [] }] };
}

/** Filing a government in a list stars it, as GitHub does; taking it out leaves the star. */
export function toggleInList(s: Stars, name: string, id: string): Stars {
  const list = s.lists.find(l => sameName(l.name, name));
  if (!list) return s;
  const adding = !list.ids.includes(id);
  return { stars: adding && !s.stars.includes(id) ? [...s.stars, id] : s.stars,
    lists: s.lists.map(l => l !== list ? l : { ...l, ids: adding ? [...l.ids, id] : l.ids.filter(x => x !== id) }) };
}

export const dropList = (s: Stars, name: string): Stars => ({ ...s, lists: s.lists.filter(l => !sameName(l.name, name)) });
