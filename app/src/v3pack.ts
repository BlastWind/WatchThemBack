// Where one donor, bill or person sits among the packed files (build/pack.py). Pure, no DOM, so npm test can check it.
/** For each folder: how many packs it has, and the ids too large for one, which have a file of their own. */
export type PackIndexDTO = Record<string, { n: number; own: string[] }>;
/** FNV-1a of the id's bytes, modulo the number of packs. build/pack.py must give the same number. */
export const slot = (id: string, n: number): number => new TextEncoder().encode(id).reduce((h, b) => Math.imul(h ^ b, 16777619) >>> 0, 2166136261) % n;
