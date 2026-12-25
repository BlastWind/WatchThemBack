// What someone did in an office that does more than vote on bills. One panel for each power, not for each title, so an office in
// another government shows the panels its powers call for (governments/<id>/offices.json names them). Pure functions, no DOM.
type BillNumber = string;
type IsoDate = string;
export type Act = [bill: BillNumber, date: IsoDate, action: string];
export type Tie = [bill: BillNumber, date: IsoDate, vote: 'yes' | 'no' | '', yeas: number, nays: number, url: string, line: string];
/** build/build_v3.py, offices(): one for each person who holds or held such an office. `until`: '' for whoever holds it now. `acts` and `ties` are there only when the office has that power. */
export interface OfficeDTO { office: string; since: IsoDate; until: IsoDate | ''; does: string; source: string; source_name: string; untracked: string; acts?: Act[]; ties?: Tie[]; /** The body whose ties it breaks. */ presides?: string }

export type ActKind = 'vetoed' | 'changes' | 'approved';
export const ACTS: [ActKind, string][] = [['vetoed', 'Vetoed'], ['changes', 'Asked for changes'], ['approved', 'Approved']];
export const kindOfAct = (action: string): ActKind => action === 'vetoed' || action === 'approved' ? action : 'changes';
/** Each bill once in each kind, with the first date, latest first. A bill sent back for changes and then approved is in both. */
export const billsBy = (acts: Act[], kind: ActKind): [BillNumber, IsoDate][] =>
  [...acts.filter(a => kindOfAct(a[2]) === kind).reduce((m, [bill, date]) => m.has(bill) && m.get(bill)! <= date ? m : m.set(bill, date), new Map<BillNumber, IsoDate>())].sort((a, b) => b[1].localeCompare(a[1]) || a[0].localeCompare(b[0], undefined, { numeric: true }));
