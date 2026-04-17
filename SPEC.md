# Quipu — Spec

> Grafo de conocimiento tejido episodio a episodio.

## ¿Qué es?

Una webapp donde se explora un grafo interactivo de personajes/lugares/eventos/relaciones de una serie (arrancó con One Piece), que **crece episodio a episodio** sin spoilers. El usuario mueve un slider "hasta el episodio N" y ve solo lo que ya conoció a esa altura.

Live: **https://kvothesson.github.io/quipu**

## Foto final del producto

**Frontend (React + Vite + Cytoscape.js):**
- Slider "hasta ep N" con persistencia en `localStorage`
- Filtro por tipo de personaje (crew, villain, marine, etc.)
- Grafo force-directed con nodos coloreados por tipo y aristas coloreadas por relación
- Click en nodo → panel lateral con aliases, arco de aparición, relaciones entrantes/salientes
- Nodos muertos con borde punteado y cruz
- Indicador de nodos/aristas visibles
- Responsive (desktop + mobile)

**Backend (Python, local):**
- `ingest.py` — parsea `.srt`/`.ass` → JSON por episodio
- **Extracción manual vía chat de Claude Code** (no API) — leo el `.srt` y escribo el JSON estructurado
- `graph.py` — merge incremental al grafo global con resolución de aliases
- `nakama.py` — CLI unificador

**Deploy:**
- Push a `main` → GitHub Actions buildea la UI → publica en GitHub Pages
- `graph.json` viajado como artifact dentro del build

## Arquitectura de datos

```
.srt (de OpenSubtitles — Crunchyroll tiene DRM)
  ↓ ingest.py
data/episodes/epNNN.json  (líneas limpias + metadata)
  ↓ Claude Code (chat)
data/extracted/epNNN.json  (entidades estructuradas)
  ↓ graph.py
graph.json + ui/public/graph.json  (grafo acumulativo)
  ↓ git push
GitHub Pages
```

## Schemas

### `data/extracted/epNNN.json`

```json
{
  "characters": [
    {
      "name": "Monkey D. Luffy",
      "aliases": ["Luffy", "hombre de goma"],
      "type": "crew",
      "dies_in_episode": false
    }
  ],
  "places": [
    { "name": "Grand Line", "type": "otro" }
  ],
  "events": [
    { "description": "Luffy derrota a Alvida", "characters": ["Monkey D. Luffy", "Alvida"] }
  ],
  "relations": [
    { "from": "Monkey D. Luffy", "to": "Alvida", "relation": "derrota" }
  ]
}
```

### `graph.json` — Nodo

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | string | snake_case del nombre canónico |
| `canonical_name` | string | Nombre principal |
| `aliases` | string[] | Variantes detectadas |
| `type` | enum | `crew` · `villain` · `marine` · `ally` · `warlord` · `emperor` · `neutral` · `isla` · `ciudad` · `barco` · `otro` |
| `ep_introduced` | int | Primer episodio donde aparece |
| `arc_introduced` | string | Arco narrativo |
| `dead` | bool | Si murió en algún momento |
| `ep_died` | int\|null | Episodio de la muerte |
| `bio` | string | Biografía opcional |
| `is_place` | bool | `true` para lugares |

### `graph.json` — Arista

| Campo | Tipo | Descripción |
|---|---|---|
| `from` | string | ID del nodo origen |
| `to` | string | ID del nodo destino |
| `relation` | enum | `tripulación` · `derrota` · `aliado` · `enemigo` · `mata` · `hermano` · `padre` · `mentor` · `rival` · `protege` · `capturó` · `esclavizó` · `inspira` · `persigue` |
| `ep` | int | Episodio donde se establece |
| `confidence` | float | 0.0–1.0 (incrementa si se confirma en eps posteriores) |

### `state.json`

```json
{
  "last_processed": N,
  "total_available": N,
  "episodes": {
    "N": { "status": "pending|extracted|merged|partial", "processed_at": "ISO8601" }
  }
}
```

## Roadmap

- [x] Pipeline ep 1 funcionando end-to-end
- [x] UI con slider + filtros + panel de detalle
- [x] Deploy automático a GitHub Pages
- [ ] Extender a más episodios de One Piece
- [ ] Soportar múltiples series (Jujutsu, AOT, Kimetsu) — un toggle de serie
- [ ] Bios auto-generadas por personaje
- [ ] Timeline view (alternativa al grafo)
- [ ] Búsqueda por nombre
- [ ] Exportar subgrafo filtrado
