import { useEffect, useRef } from 'react'
import cytoscape from 'cytoscape'
import { TYPE_COLORS } from './App.jsx'

const RELATION_COLORS = {
  tripulación: '#3b82f6',
  derrota: '#ef4444',
  aliado: '#22c55e',
  enemigo: '#dc2626',
  mata: '#7f1d1d',
  hermano: '#8b5cf6',
  padre: '#a78bfa',
  mentor: '#06b6d4',
  rival: '#f97316',
  protege: '#10b981',
  capturó: '#b45309',
  esclavizó: '#92400e',
  inspira: '#fbbf24',
  persigue: '#f43f5e',
}

export default function Graph({ nodes, edges, selected, onSelect }) {
  const containerRef = useRef(null)
  const cyRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current) return

    const cy = cytoscape({
      container: containerRef.current,
      style: [
        {
          selector: 'node',
          style: {
            'background-color': (ele) => TYPE_COLORS[ele.data('type')] || '#6b7280',
            'label': 'data(label)',
            'color': '#fff',
            'font-size': 11,
            'text-valign': 'bottom',
            'text-margin-y': 4,
            'width': 28,
            'height': 28,
            'border-width': (ele) => ele.data('dead') ? 3 : 0,
            'border-color': '#fff',
            'border-style': (ele) => ele.data('dead') ? 'dashed' : 'solid',
          },
        },
        {
          selector: 'node:selected',
          style: {
            'border-width': 3,
            'border-color': '#f59e0b',
            'border-style': 'solid',
          },
        },
        {
          selector: 'edge',
          style: {
            'width': 2,
            'line-color': (ele) => RELATION_COLORS[ele.data('relation')] || '#4b5563',
            'target-arrow-color': (ele) => RELATION_COLORS[ele.data('relation')] || '#4b5563',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'label': 'data(relation)',
            'font-size': 9,
            'color': '#94a3b8',
            'text-rotation': 'autorotate',
            'opacity': 0.7,
          },
        },
      ],
      elements: [],
      layout: { name: 'cose', animate: false },
    })

    cy.on('tap', 'node', (evt) => {
      onSelect(evt.target.data('raw'))
    })
    cy.on('tap', (evt) => {
      if (evt.target === cy) onSelect(null)
    })

    cyRef.current = cy
    return () => cy.destroy()
  }, [])

  // Actualizar elementos cuando cambian nodos/aristas
  useEffect(() => {
    const cy = cyRef.current
    if (!cy) return

    cy.elements().remove()

    const elements = [
      ...nodes.map(n => ({
        data: {
          id: n.id,
          label: n.canonical_name,
          type: n.type,
          dead: n.dead,
          raw: n,
        },
      })),
      ...edges.map((e, i) => ({
        data: {
          id: `e_${i}`,
          source: e.from,
          target: e.to,
          relation: e.relation,
        },
      })),
    ]

    cy.add(elements)
    cy.layout({
      name: 'cose',
      animate: false,
      nodeRepulsion: 8000,
      idealEdgeLength: 80,
    }).run()
  }, [nodes, edges])

  // Highlight seleccionado
  useEffect(() => {
    const cy = cyRef.current
    if (!cy) return
    cy.nodes().unselect()
    if (selected) {
      cy.getElementById(selected.id).select()
    }
  }, [selected])

  return (
    <div
      ref={containerRef}
      style={{ flex: 1, background: '#0f1117' }}
    />
  )
}
