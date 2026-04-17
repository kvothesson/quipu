import { TYPE_COLORS } from './App.jsx'

const RELATION_LABELS = {
  tripulación: '🏴‍☠️',
  derrota: '⚔️',
  aliado: '🤝',
  enemigo: '💢',
  mata: '💀',
  hermano: '👊',
  padre: '👨',
  mentor: '🎓',
  rival: '🔥',
  protege: '🛡️',
  capturó: '⛓️',
  esclavizó: '🔒',
  inspira: '✨',
  persigue: '👁️',
}

export default function NodePanel({ node, edges, nodes, onClose }) {
  const nodeMap = Object.fromEntries(nodes.map(n => [n.id, n]))

  const outgoing = edges.filter(e => e.from === node.id)
  const incoming = edges.filter(e => e.to === node.id)

  return (
    <div style={{
      width: 280,
      background: '#1a1f2e',
      borderLeft: '1px solid #2d3748',
      padding: 20,
      overflowY: 'auto',
      flexShrink: 0,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{
            display: 'inline-block',
            background: TYPE_COLORS[node.type] || '#6b7280',
            borderRadius: 4,
            padding: '2px 8px',
            fontSize: 11,
            marginBottom: 6,
          }}>
            {node.type}
          </div>
          <h2 style={{ fontSize: 16, fontWeight: 700, lineHeight: 1.3 }}>
            {node.canonical_name}
            {node.dead && <span style={{ color: '#ef4444', marginLeft: 6 }}>†</span>}
          </h2>
        </div>
        <button
          onClick={onClose}
          style={{
            background: 'none',
            border: 'none',
            color: '#64748b',
            cursor: 'pointer',
            fontSize: 18,
            lineHeight: 1,
          }}
        >×</button>
      </div>

      {node.aliases?.length > 0 && (
        <p style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
          {node.aliases.join(', ')}
        </p>
      )}

      <div style={{ marginTop: 12, fontSize: 12, color: '#94a3b8' }}>
        <div>Aparece: ep {node.ep_introduced} · {node.arc_introduced}</div>
        {node.dead && node.ep_died && (
          <div style={{ color: '#ef4444' }}>Muere: ep {node.ep_died}</div>
        )}
      </div>

      {node.bio && (
        <p style={{ marginTop: 12, fontSize: 13, color: '#cbd5e1', lineHeight: 1.5 }}>
          {node.bio}
        </p>
      )}

      {outgoing.length > 0 && (
        <section style={{ marginTop: 16 }}>
          <h3 style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>RELACIONES</h3>
          {outgoing.map((e, i) => {
            const target = nodeMap[e.to]
            return (
              <div key={i} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                marginBottom: 6,
                fontSize: 13,
              }}>
                <span>{RELATION_LABELS[e.relation] || '→'}</span>
                <span style={{ color: '#94a3b8', fontSize: 11 }}>{e.relation}</span>
                <span style={{ color: TYPE_COLORS[target?.type] || '#e2e8f0' }}>
                  {target?.canonical_name || e.to}
                </span>
                <span style={{ color: '#475569', fontSize: 11, marginLeft: 'auto' }}>
                  ep {e.ep}
                </span>
              </div>
            )
          })}
        </section>
      )}

      {incoming.length > 0 && (
        <section style={{ marginTop: 12 }}>
          <h3 style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>RECIBE</h3>
          {incoming.map((e, i) => {
            const source = nodeMap[e.from]
            return (
              <div key={i} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                marginBottom: 6,
                fontSize: 13,
              }}>
                <span style={{ color: TYPE_COLORS[source?.type] || '#e2e8f0' }}>
                  {source?.canonical_name || e.from}
                </span>
                <span style={{ color: '#94a3b8', fontSize: 11 }}>{e.relation}</span>
                <span>{RELATION_LABELS[e.relation] || '→'}</span>
              </div>
            )
          })}
        </section>
      )}
    </div>
  )
}
