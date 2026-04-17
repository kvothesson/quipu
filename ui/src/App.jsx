import { useState, useEffect } from 'react'
import { loadGraph, filterGraph } from './data.js'
import Graph from './Graph.jsx'
import NodePanel from './NodePanel.jsx'

const STORAGE_KEY = 'nakama_cursor'

const TYPE_COLORS = {
  crew: '#3b82f6',
  villain: '#ef4444',
  marine: '#22c55e',
  ally: '#14b8a6',
  warlord: '#f59e0b',
  emperor: '#a855f7',
  neutral: '#6b7280',
  isla: '#84cc16',
  ciudad: '#84cc16',
  barco: '#fb923c',
  otro: '#6b7280',
}

export { TYPE_COLORS }

export default function App() {
  const [graph, setGraph] = useState(null)
  const [maxEp, setMaxEp] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY)
    return saved ? parseInt(saved, 10) : 1
  })
  const [selected, setSelected] = useState(null)
  const [filter, setFilter] = useState('all')
  const [error, setError] = useState(null)

  useEffect(() => {
    loadGraph()
      .then(setGraph)
      .catch(e => setError(e.message))
  }, [])

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, String(maxEp))
  }, [maxEp])

  if (error) return (
    <div style={{ padding: 40, color: '#ef4444' }}>
      Error: {error}<br />
      <small>Corré el pipeline primero para generar graph.json</small>
    </div>
  )

  if (!graph) return <div style={{ padding: 40 }}>Cargando grafo...</div>

  const maxAvailable = graph.nodes.length
    ? Math.max(...graph.nodes.map(n => n.ep_introduced))
    : 1

  const filtered = filterGraph(graph, maxEp)
  const displayNodes = filter === 'all'
    ? filtered.nodes
    : filtered.nodes.filter(n => n.type === filter)
  const displayNodeIds = new Set(displayNodes.map(n => n.id))
  const displayEdges = filtered.edges.filter(
    e => displayNodeIds.has(e.from) && displayNodeIds.has(e.to)
  )

  const types = ['all', ...new Set(graph.nodes.map(n => n.type))]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* Header */}
      <header style={{
        padding: '10px 20px',
        background: '#1a1f2e',
        borderBottom: '1px solid #2d3748',
        display: 'flex',
        alignItems: 'center',
        gap: 20,
        flexShrink: 0,
      }}>
        <h1 style={{ fontSize: 18, fontWeight: 700, color: '#f59e0b' }}>⚓ Nakama</h1>

        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flex: 1 }}>
          <span style={{ fontSize: 13, color: '#94a3b8', whiteSpace: 'nowrap' }}>
            Hasta ep
          </span>
          <input
            type="range"
            min={1}
            max={maxAvailable || 1}
            value={maxEp}
            onChange={e => setMaxEp(Number(e.target.value))}
            style={{ flex: 1, maxWidth: 400 }}
          />
          <span style={{
            background: '#f59e0b',
            color: '#000',
            borderRadius: 6,
            padding: '2px 10px',
            fontWeight: 700,
            fontSize: 14,
          }}>
            {maxEp}
          </span>
          <button
            onClick={() => setMaxEp(maxAvailable)}
            style={{
              background: '#2d3748',
              border: 'none',
              color: '#e2e8f0',
              borderRadius: 6,
              padding: '4px 10px',
              cursor: 'pointer',
              fontSize: 12,
            }}
          >
            Ver todo
          </button>
        </div>

        {/* Filtros por tipo */}
        <div style={{ display: 'flex', gap: 6 }}>
          {types.map(t => (
            <button
              key={t}
              onClick={() => setFilter(t)}
              style={{
                background: filter === t ? (TYPE_COLORS[t] || '#3b82f6') : '#2d3748',
                border: 'none',
                color: '#fff',
                borderRadius: 6,
                padding: '3px 10px',
                cursor: 'pointer',
                fontSize: 12,
                fontWeight: filter === t ? 700 : 400,
              }}
            >
              {t}
            </button>
          ))}
        </div>

        <span style={{ fontSize: 12, color: '#64748b' }}>
          {displayNodes.length} nodos · {displayEdges.length} aristas
        </span>
      </header>

      {/* Main */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <Graph
          nodes={displayNodes}
          edges={displayEdges}
          selected={selected}
          onSelect={setSelected}
        />
        {selected && (
          <NodePanel
            node={selected}
            edges={filtered.edges}
            nodes={filtered.nodes}
            onClose={() => setSelected(null)}
          />
        )}
      </div>
    </div>
  )
}
