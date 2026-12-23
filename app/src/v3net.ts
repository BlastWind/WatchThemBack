// The money network as the pages use it: its names, one name's payments, and the box that finds a name.
// Data: static/data/<government>/network/ (plan.md, "Money network and evidence search").
import { h, get, usdK, cap, out, type FundedPart, type Kid } from './v3lib.js';
import { indexGraph, findNames, type Graph, type GraphNode, type Net, type NodeId, type Dollars } from './v3graph.js';

export interface Row { id: NodeId; name: string; kind: string; ends: string; total: Dollars; gifts: number; first: string; last: string; report: string }
interface Side { total: Dollars; individuals_small: Dollars; rows: Row[] }
export interface NodePage { id: NodeId; name: string; kind: string; ctype: string; code: string; spellings: string[]; in: Side; out: Side; reported_out: Dollars | null; funded_by?: FundedPart[]; ends_source: string }
const nets = new WeakMap<Graph, Net>();
export async function network(): Promise<Net | null> {
  const graph = await get<Graph>('network/graph').catch(() => null);
  if (!graph) return null;
  if (!nets.has(graph)) nets.set(graph, indexGraph(graph));
  return nets.get(graph)!;
}
export const kindOf = (n: { kind: string; ctype: string }): string => cap(n.ctype ? n.ctype + (/PAC|committee/i.test(n.ctype) ? '' : ' committee') : n.kind);
export const sourcePayments = (g: Graph | null): Kid => h('p', { class: 'source' }, 'Payments: what each committee reported receiving, in its filings with the ', out('https://cfreports.elections.virginia.gov/', 'Virginia Department of Elections'),
  g ? ', ' + g.period.from + ' to ' + g.period.to : '', '. Names were matched by rule and have not been checked by a person.');

// ---- choosing a name ----
/** A text box that suggests names from the network. Arrow keys move, Enter takes one, Escape closes. */
export function nameBox(id: string, text: string, net: Net, start: GraphNode | undefined, pick: (n: GraphNode | undefined) => void): HTMLElement {
  let hits: GraphNode[] = [], at = -1;
  const list = h('ul', { id: id + '-list', role: 'listbox', 'aria-label': text, hidden: true });
  const input = h('input', { id, type: 'text', role: 'combobox', autocomplete: 'off', maxlength: 200, placeholder: 'Type a name', value: start?.name, 'aria-autocomplete': 'list', 'aria-expanded': 'false', 'aria-controls': id + '-list' }) as HTMLInputElement;
  const close = (): void => { list.hidden = true; at = -1; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); };
  const take = (n: GraphNode): void => { input.value = n.name; close(); pick(n); };
  const move = (to: number): void => {
    at = to;
    [...list.children].forEach((li, i) => { li.setAttribute('aria-selected', String(i === at)); if (i === at) li.scrollIntoView({ block: 'nearest' }); });
    input.setAttribute('aria-activedescendant', id + '-' + at);
  };
  const open = (): void => {
    hits = findNames(net.graph, input.value, 12);
    close();
    if (!input.value.trim()) return;
    list.replaceChildren(...(hits.length ? hits.map((n, i) => h('li', { id: id + '-' + i, role: 'option', 'aria-selected': 'false', onmousedown: (e: Event) => { e.preventDefault(); take(n); } },
      h('b', null, n.name), h('small', null, kindOf(n) + ' · ' + (n.ends ? '' : usdK(n.in) + ' in, ') + usdK(n.out) + ' out'))) : [h('li', { class: 'none', role: 'option', 'aria-disabled': 'true' }, 'No name in the network matches.')]));
    list.hidden = false;
    input.setAttribute('aria-expanded', 'true');
  };
  input.addEventListener('input', () => { pick(undefined); open(); });
  input.addEventListener('blur', close);
  input.addEventListener('keydown', e => {
    if (e.key === 'Escape') { close(); return; }
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && list.hidden) { e.preventDefault(); open(); return; }
    if (list.hidden || !hits.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); move((at + 1) % hits.length); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); move(at <= 0 ? hits.length - 1 : at - 1); }
    else if (e.key === 'Enter') { e.preventDefault(); take(hits[Math.max(at, 0)]); }
  });
  return h('div', { class: 'namebox' }, h('label', { for: id }, text), h('div', null, input, list));
}
export const NOTE = 'Money mixes inside a committee, so a path does not show that one donor\'s dollars reached the end.';
