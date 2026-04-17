---
name: quipu
description: Activar al trabajar en el repo kvothesson/quipu — grafo de conocimiento de anime tejido episodio a episodio. Usar cuando el usuario pida "procesar episodio X", "extraer ep N", "agregar sub", "mergear al grafo", "iterar UI", o mencione "quipu", "nakama", "One Piece grafo", "grafo de anime".
---

# Quipu — Skill

Grafo de conocimiento acumulativo de anime. Cada episodio suma personajes/lugares/eventos/relaciones al grafo.

## Flujo por episodio

1. **Usuario trae `.srt`** (de OpenSubtitles — Crunchyroll tiene DRM, no sirve yt-dlp).
2. **Copiar a** `data/subs/epNNN_arco.srt`
3. **Ingestar:** `python ingest.py` → genera `data/episodes/epNNN.json`
4. **Extraer (yo desde este chat, NO vía API):** leer el `.srt`, identificar entidades, escribir `data/extracted/epNNN.json` siguiendo el schema de abajo.
5. **Actualizar `state.json`:** marcar ep como `"extracted"`
6. **Mergear:** `python graph.py N` → actualiza `graph.json` y `ui/public/graph.json`
7. **Commit + push** → GitHub Actions deploya a kvothesson.github.io/quipu

## Schema de `data/extracted/epNNN.json`

```json
{
  "characters": [
    {
      "name": "Nombre canónico",
      "aliases": ["alias1", "alias2"],
      "type": "crew|villain|marine|ally|warlord|emperor|neutral",
      "dies_in_episode": false
    }
  ],
  "places": [
    { "name": "Nombre", "type": "isla|ciudad|barco|otro" }
  ],
  "events": [
    { "description": "Descripción corta", "characters": ["nombre1"] }
  ],
  "relations": [
    {
      "from": "personaje1",
      "to": "personaje2",
      "relation": "tripulación|derrota|aliado|enemigo|mata|hermano|padre|mentor|rival|protege|capturó|esclavizó|inspira|persigue"
    }
  ]
}
```

## Reglas de extracción

- **No duplicar personajes:** antes de agregar uno nuevo, revisar `graph.json` por nombre canónico y aliases.
- **Usar nombre canónico completo** (ej: "Monkey D. Luffy", no "Luffy").
- **Aliases:** variantes que aparecen en el sub ("Luffy-san", "hombre de goma").
- **Tipo `type`:** `crew` = tripulación de los Sombrero de Paja; `neutral` si aparece pero todavía no se sabe de qué lado.
- **`dies_in_episode`:** solo `true` si efectivamente muere on-screen en ese episodio.
- **Relaciones:** direccionales. `from → to`. Preferir la más específica (ej: `mata` > `derrota` > `enemigo`).
- **Evitar ruido:** no generar relaciones por menciones triviales. Solo si el episodio lo establece como hecho.

## Campos de nodos en `graph.json` (post-merge)

```json
{
  "id": "snake_case_del_nombre",
  "canonical_name": "Nombre Canónico",
  "aliases": [],
  "type": "...",
  "ep_introduced": N,
  "arc_introduced": "Nombre del arco",
  "dead": false,
  "ep_died": null,
  "bio": "",
  "is_place": false
}
```

## Campos de aristas

```json
{
  "from": "id_nodo",
  "to": "id_nodo",
  "relation": "...",
  "ep": N,
  "confidence": 0.9
}
```

## Iteraciones típicas

- **"Procesá el ep N"** → flujo completo arriba.
- **"Agregá tipo X a los personajes"** → actualizar schema en SKILL.md + ingest/extract/graph si hace falta + re-validar `graph.json`.
- **"Cambiá el color de X"** → `ui/src/App.jsx` (TYPE_COLORS) o `ui/src/Graph.jsx` (RELATION_COLORS).
- **"Nuevo tipo de relación"** → agregar al enum en SKILL.md + agregar color en `Graph.jsx` (RELATION_COLORS) + emoji en `NodePanel.jsx` (RELATION_LABELS).
- **"Agregá filtro/botón/layout"** → `ui/src/App.jsx` o `Graph.jsx`. Layout de Cytoscape: `cose`, `concentric`, `circle`, `grid`, `breadthfirst`.
- **"Deploy"** → commit + push. Actions se encarga.

## Archivos críticos

| Archivo | Rol |
|---|---|
| `ingest.py` | Parsea `.srt`/`.ass` → `data/episodes/epNNN.json` |
| `graph.py` | Merge incremental al grafo. Resuelve duplicados por alias. |
| `nakama.py` | CLI: `run / status / deploy` |
| `state.json` | Estado por episodio: `pending | extracted | merged | partial` |
| `graph.json` | Grafo acumulativo (fuente de verdad) |
| `ui/public/graph.json` | Copia para la UI (sincronizada por `graph.py`) |
| `ui/src/App.jsx` | Slider, filtros, colores por tipo |
| `ui/src/Graph.jsx` | Render de Cytoscape |
| `ui/src/NodePanel.jsx` | Panel lateral de detalle |
| `ui/vite.config.js` | `base: '/quipu/'` |
| `.github/workflows/deploy.yml` | CI/CD a GitHub Pages |

## Convenciones

- `extract.py` existe pero **no se usa** — la extracción la hago yo desde el chat leyendo el `.srt`.
- Nunca agregar el `.srt` a git (ya está en `.gitignore`).
- El grafo es **acumulativo**: un personaje nuevo en ep N no invalida info de eps anteriores.
- Si detecto que un personaje ya existe con otro nombre, usar el nombre más canónico y agregar el otro como alias.

## CHANGELOG — registro de campos y cambios de schema

- **ep001 (2026-04-17):** schema inicial. Tipos: crew, villain, marine, ally, warlord, emperor, neutral. Relaciones: tripulación, derrota, aliado, enemigo, mata, hermano, padre, mentor, rival, protege, capturó, esclavizó, inspira, persigue.
