const BASE = import.meta.env.BASE_URL || '/quipu/'

export async function loadGraph() {
  const res = await fetch(`${BASE}graph.json`)
  if (!res.ok) throw new Error('No se pudo cargar graph.json')
  return res.json()
}

export function filterGraph(graph, maxEp) {
  const nodes = graph.nodes.filter(n => n.ep_introduced <= maxEp)
  const nodeIds = new Set(nodes.map(n => n.id))
  const edges = graph.edges.filter(
    e => e.ep <= maxEp && nodeIds.has(e.from) && nodeIds.has(e.to)
  )
  return { nodes, edges }
}
