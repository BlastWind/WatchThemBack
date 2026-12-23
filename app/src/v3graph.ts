// The money network (static/data/<government>/network/graph.json). Pure functions, no DOM, so npm test can check them.
// Money mixes inside a committee, so nothing here works out what "reached" the end of a chain of payments, and nothing should.
export type NodeId = string;
export type Dollars = number;
type NodeIndex = number;
export interface GraphNode { id: NodeId; name: string; kind: 'committee' | 'organisation' | 'person'; ctype: string; code: string;
  funder_id: string; politician_id: string; member_id: string; in: Dollars; out: Dollars; ends: '' | 'no-filing' | 'not-disclosed' }
export type GraphEdge = [from: NodeIndex, to: NodeIndex, total: Dollars, gifts: number];
export interface Graph { period: { from: string; to: string }; source: string; floor: Dollars; nodes: GraphNode[]; edges: GraphEdge[] }
/** The graph with each node's payments out and in at hand. */
export interface Net { graph: Graph; byId: Map<NodeId, NodeIndex>; paid: Map<NodeIndex, GraphEdge>[]; got: Map<NodeIndex, GraphEdge>[] }
export function indexGraph(graph: Graph): Net {
  const paid = graph.nodes.map(() => new Map<NodeIndex, GraphEdge>()), got = graph.nodes.map(() => new Map<NodeIndex, GraphEdge>());
  for (const e of graph.edges) if (e[2] >= graph.floor && e[0] !== e[1]) { paid[e[0]].set(e[1], e); got[e[1]].set(e[0], e); }
  return { graph, byId: new Map(graph.nodes.map((n, i) => [n.id, i])), paid, got };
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
