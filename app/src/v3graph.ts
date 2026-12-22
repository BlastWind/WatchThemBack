// The money network (static/data/<government>/network/graph.json) and the search for routes through it.
// Pure functions, no DOM, so npm test can check them. A route is a chain of reported payments; each step keeps its
// own amount. Money mixes inside a committee, so nothing here works out what "reached" the end, and nothing should.
export type NodeId = string;
export type Dollars = number;
type NodeIndex = number;
export interface GraphNode { id: NodeId; name: string; kind: 'committee' | 'organisation' | 'person'; ctype: string; code: string;
  funder_id: string; politician_id: string; member_id: string; in: Dollars; out: Dollars; ends: '' | 'no-filing' | 'not-disclosed' }
export type GraphEdge = [from: NodeIndex, to: NodeIndex, total: Dollars, gifts: number];
export interface Graph { period: { from: string; to: string }; source: string; floor: Dollars; nodes: GraphNode[]; edges: GraphEdge[] }
/** The graph with each node's payments out and in at hand. */
export interface Net { graph: Graph; byId: Map<NodeId, NodeIndex>; paid: Map<NodeIndex, GraphEdge>[]; got: Map<NodeIndex, GraphEdge>[] }
/** One to three payments, each from where the one before it arrived. */
export type Route = GraphEdge[];

export function indexGraph(graph: Graph): Net {
  const paid = graph.nodes.map(() => new Map<NodeIndex, GraphEdge>()), got = graph.nodes.map(() => new Map<NodeIndex, GraphEdge>());
  for (const e of graph.edges) if (e[2] >= graph.floor && e[0] !== e[1]) { paid[e[0]].set(e[1], e); got[e[1]].set(e[0], e); }
  return { graph, byId: new Map(graph.nodes.map((n, i) => [n.id, i])), paid, got };
}

export const smallest = (r: Route): Dollars => Math.min(...r.map(e => e[2]));

/** Every route of at most three payments that visits no name twice: the direct one first, then by smallest step, largest first.
 *  Each payment in the graph is looked at once at most, so this stays fast however many routes there are. */
export function findRoutes(net: Net, from: NodeId, to: NodeId): Route[] {
  const a = net.byId.get(from), z = net.byId.get(to);
  if (a == null || z == null || a === z) return [];
  const last = net.got[z], direct = net.paid[a].get(z), longer: Route[] = [];
  for (const [b, one] of net.paid[a]) {
    if (b === z) continue;
    const end = last.get(b);
    if (end) longer.push([one, end]);
    for (const [c, two] of net.paid[b]) if (c !== a && c !== z && last.has(c)) longer.push([one, two, last.get(c)!]);
  }
  longer.sort((x, y) => smallest(y) - smallest(x) || x.length - y.length);
  return direct ? [[direct], ...longer] : longer;
}

const size = (n: GraphNode): Dollars => n.in + n.out;
/** Names holding every word typed, largest first. */
export function findNames(graph: Graph, text: string, most: number): GraphNode[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  return words.length ? graph.nodes.filter(n => words.every(w => n.name.toLowerCase().includes(w))).sort((a, b) => size(b) - size(a)).slice(0, most) : [];
}
/** The nodes an address may mean: a node's own id, or the id of a funder, member or politician (who may have several committees), largest first. */
export function resolveNodes(net: Net, id: string): GraphNode[] {
  const own = net.byId.get(id);
  return !id ? [] : own != null ? [net.graph.nodes[own]] : net.graph.nodes.filter(n => [n.funder_id, n.member_id, n.politician_id].includes(id)).sort((a, b) => size(b) - size(a));
}
/** The other nodes of the same person or group. */
export const siblings = (net: Net, n: GraphNode): GraphNode[] => net.graph.nodes.filter(x => x !== n &&
  ((!!n.politician_id && x.politician_id === n.politician_id) || (!!n.funder_id && x.funder_id === n.funder_id)));

/** The trail after a visit: going back to a name already on it drops what came after; a new start drops everything. */
export function step<T extends { id: NodeId }>(trail: T[], to: T, fresh: boolean): T[] {
  const i = trail.findIndex(t => t.id === to.id);
  return fresh ? [to] : i >= 0 ? trail.slice(0, i + 1) : [...trail, to];
}
