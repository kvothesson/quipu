"""
graph.py — Merge incremental de episodios extraídos al grafo acumulativo
"""
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone

EXTRACTED_DIR = Path("data/extracted")
EPISODES_DIR = Path("data/episodes")
GRAPH_FILE = Path("graph.json")
UI_GRAPH_FILE = Path("ui/public/graph.json")
STATE_FILE = Path("state.json")


def load_graph() -> dict:
    if GRAPH_FILE.exists():
        return json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
    return {"nodes": [], "edges": []}


def save_graph(graph: dict):
    data = json.dumps(graph, ensure_ascii=False, indent=2)
    GRAPH_FILE.write_text(data, encoding="utf-8")
    UI_GRAPH_FILE.parent.mkdir(parents=True, exist_ok=True)
    UI_GRAPH_FILE.write_text(data, encoding="utf-8")


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"last_processed": 0, "episodes": {}}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def to_id(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def merge_episode(graph: dict, extracted: dict, ep_number: int, arc: str) -> dict:
    node_ids = {n["id"] for n in graph["nodes"]}
    name_to_id: dict[str, str] = {}
    for n in graph["nodes"]:
        name_to_id[n["canonical_name"].lower()] = n["id"]
        for alias in n.get("aliases", []):
            name_to_id[alias.lower()] = n["id"]

    def resolve_or_create(name: str, ntype: str = "neutral") -> str:
        key = name.lower()
        if key in name_to_id:
            return name_to_id[key]
        nid = to_id(name)
        # Garantizar unicidad
        base = nid
        i = 2
        while nid in node_ids:
            nid = f"{base}_{i}"
            i += 1
        node = {
            "id": nid,
            "canonical_name": name,
            "aliases": [],
            "type": ntype,
            "ep_introduced": ep_number,
            "arc_introduced": arc,
            "dead": False,
            "ep_died": None,
            "bio": "",
        }
        graph["nodes"].append(node)
        node_ids.add(nid)
        name_to_id[key] = nid
        return nid

    # Personajes
    for char in extracted.get("characters", []):
        nid = resolve_or_create(char["name"], char.get("type", "neutral"))
        node = next(n for n in graph["nodes"] if n["id"] == nid)
        # Agregar aliases nuevos
        for alias in char.get("aliases", []):
            if alias not in node["aliases"]:
                node["aliases"].append(alias)
                name_to_id[alias.lower()] = nid
        if char.get("dies_in_episode"):
            node["dead"] = True
            node["ep_died"] = ep_number

    # Lugares
    for place in extracted.get("places", []):
        pid = to_id(place["name"])
        if pid not in node_ids:
            graph["nodes"].append({
                "id": pid,
                "canonical_name": place["name"],
                "aliases": [],
                "type": place.get("type", "otro"),
                "ep_introduced": ep_number,
                "arc_introduced": arc,
                "dead": False,
                "ep_died": None,
                "bio": "",
                "is_place": True,
            })
            node_ids.add(pid)
            name_to_id[place["name"].lower()] = pid

    # Aristas
    existing_edges = {(e["from"], e["to"], e["relation"]) for e in graph["edges"]}
    for rel in extracted.get("relations", []):
        frm = rel.get("from", "").strip()
        to = rel.get("to", "").strip()
        relation = rel.get("relation", "")
        if not frm or not to:
            continue
        fid = name_to_id.get(frm.lower()) or resolve_or_create(frm)
        tid = name_to_id.get(to.lower()) or resolve_or_create(to)
        key = (fid, tid, relation)
        if key not in existing_edges:
            graph["edges"].append({
                "from": fid,
                "to": tid,
                "relation": relation,
                "ep": ep_number,
                "confidence": 0.9,
            })
            existing_edges.add(key)
        else:
            # Incrementar confianza
            for e in graph["edges"]:
                if e["from"] == fid and e["to"] == tid and e["relation"] == relation:
                    e["confidence"] = min(1.0, e["confidence"] + 0.05)

    return graph


def run(ep_numbers: list[int] | None = None):
    graph = load_graph()
    state = load_state()

    if ep_numbers is None:
        # Todos los extracted no merged
        ep_numbers = []
        for f in sorted(EXTRACTED_DIR.glob("ep*.json")):
            m = re.match(r"ep(\d+)\.json", f.name)
            if m:
                n = int(m.group(1))
                if state["episodes"].get(str(n), {}).get("status") == "extracted":
                    ep_numbers.append(n)

    for n in sorted(ep_numbers):
        ext_file = EXTRACTED_DIR / f"ep{n:03d}.json"
        if not ext_file.exists():
            print(f"  No encontré {ext_file}")
            continue
        extracted = json.loads(ext_file.read_text(encoding="utf-8"))
        if extracted.get("partial"):
            print(f"  Ep {n} es parcial, saltando merge.")
            continue

        # Obtener arco del episodio ingestado
        ep_file = EPISODES_DIR / f"ep{n:03d}.json"
        arc = ""
        if ep_file.exists():
            arc = json.loads(ep_file.read_text(encoding="utf-8")).get("arc", "")

        graph = merge_episode(graph, extracted, n, arc)
        state["episodes"][str(n)] = {
            "status": "merged",
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        state["last_processed"] = max(state.get("last_processed", 0), n)
        print(f"  Merged ep {n} -> {len(graph['nodes'])} nodos, {len(graph['edges'])} aristas")

    save_graph(graph)
    save_state(state)
    print(f"\nGrafo guardado: {GRAPH_FILE} y {UI_GRAPH_FILE}")


if __name__ == "__main__":
    nums = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else None
    run(nums)
