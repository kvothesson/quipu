"""
extract.py — Extrae entidades del episodio usando Claude API y actualiza state.json
"""
import json
import sys
import argparse
from pathlib import Path
from datetime import datetime, timezone

import anthropic
import jsonschema
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path("data")
EPISODES_DIR = DATA_DIR / "episodes"
EXTRACTED_DIR = DATA_DIR / "extracted"
GRAPH_FILE = Path("graph.json")
STATE_FILE = Path("state.json")

MODEL = "claude-sonnet-4-5"
MAX_RETRIES = 3

EXTRACTION_SCHEMA = {
    "type": "object",
    "required": ["characters", "places", "events", "relations"],
    "properties": {
        "characters": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "aliases", "type"],
                "properties": {
                    "name": {"type": "string"},
                    "aliases": {"type": "array", "items": {"type": "string"}},
                    "type": {"enum": ["crew", "villain", "marine", "ally", "warlord", "emperor", "neutral"]},
                    "dies_in_episode": {"type": "boolean"},
                },
            },
        },
        "places": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "type"],
                "properties": {
                    "name": {"type": "string"},
                    "type": {"enum": ["isla", "ciudad", "barco", "otro"]},
                },
            },
        },
        "events": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["description", "characters"],
                "properties": {
                    "description": {"type": "string"},
                    "characters": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "relations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["from", "to", "relation"],
                "properties": {
                    "from": {"type": "string", "minLength": 1},
                    "to": {"type": "string", "minLength": 1},
                    "relation": {"enum": [
                        "tripulación", "derrota", "aliado", "enemigo", "mata",
                        "hermano", "padre", "mentor", "rival", "protege",
                        "capturó", "esclavizó", "inspira", "persigue"
                    ]},
                },
            },
        },
    },
}


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"last_processed": 0, "total_available": 0, "episodes": {}}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def load_graph() -> dict:
    if GRAPH_FILE.exists():
        return json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
    return {"nodes": [], "edges": []}


def known_characters_summary(graph: dict) -> str:
    if not graph["nodes"]:
        return "No hay personajes conocidos aún."
    chars = [f"- {n['canonical_name']} (id: {n['id']}, aliases: {', '.join(n.get('aliases', []))})"
             for n in graph["nodes"] if n.get("type") not in ("place",)]
    return "\n".join(chars[:100])  # limitar contexto


def build_prompt(episode: dict, graph: dict, error_context: str = "") -> str:
    lines_text = "\n".join(episode["lines"])
    known = known_characters_summary(graph)

    error_section = ""
    if error_context:
        error_section = f"""
IMPORTANTE — El intento anterior falló con este error de validación:
{error_context}
Corregí específicamente ese problema en tu respuesta.
"""

    return f"""Sos un experto en One Piece. Analizá los subtítulos del episodio {episode['number']} ({episode.get('arc', '')}) y extraé toda la información estructurada.

PERSONAJES YA CONOCIDOS (no crear duplicados — usar el mismo nombre canónico):
{known}

SUBTÍTULOS:
{lines_text}
{error_section}
Respondé ÚNICAMENTE con un JSON válido con esta estructura exacta:
{{
  "characters": [
    {{"name": "Nombre Canónico", "aliases": ["alias1"], "type": "crew|villain|marine|ally|warlord|emperor|neutral", "dies_in_episode": false}}
  ],
  "places": [
    {{"name": "Nombre", "type": "isla|ciudad|barco|otro"}}
  ],
  "events": [
    {{"description": "Descripción corta", "characters": ["nombre1", "nombre2"]}}
  ],
  "relations": [
    {{"from": "personaje1", "to": "personaje2", "relation": "derrota|aliado|enemigo|mata|hermano|padre|mentor|rival|protege|capturó|esclavizó|inspira|persigue|tripulación"}}
  ]
}}

Solo el JSON. Sin markdown, sin explicaciones."""


def call_claude(prompt: str) -> str:
    client = anthropic.Anthropic()
    message = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def extract_json(text: str) -> dict:
    # Intenta parsear directo o extraer bloque JSON
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
    return json.loads(text)


def validate(data: dict):
    jsonschema.validate(instance=data, schema=EXTRACTION_SCHEMA)


def extract_episode(ep_number: int, force: bool = False) -> bool:
    import re

    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    state = load_state()
    ep_key = str(ep_number)
    ep_state = state["episodes"].get(ep_key, {})

    if ep_state.get("status") == "merged" and not force:
        print(f"  Ep {ep_number} ya está merged. Usá --force para reprocesar.")
        return True

    ep_file = EPISODES_DIR / f"ep{ep_number:03d}.json"
    if not ep_file.exists():
        print(f"  No encontré {ep_file}. Corré ingest.py primero.")
        return False

    episode = json.loads(ep_file.read_text(encoding="utf-8"))
    graph = load_graph()

    result = None
    error_ctx = ""
    for attempt in range(1, MAX_RETRIES + 1):
        print(f"  Extrayendo ep {ep_number} (intento {attempt}/{MAX_RETRIES})...")
        try:
            raw = call_claude(build_prompt(episode, graph, error_ctx))
            data = extract_json(raw)
            validate(data)
            result = data
            break
        except json.JSONDecodeError as e:
            error_ctx = f"JSON inválido: {e}"
            print(f"    JSON inválido: {e}")
        except jsonschema.ValidationError as e:
            error_ctx = f"Schema inválido: {e.message} en {list(e.path)}"
            print(f"    Schema inválido: {e.message}")
        except Exception as e:
            error_ctx = str(e)
            print(f"    Error: {e}")

    out_file = EXTRACTED_DIR / f"ep{ep_number:03d}.json"
    if result:
        status = "extracted"
        out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  OK → {out_file.name}")
    else:
        status = "partial"
        # Guarda lo que tengamos (puede ser None)
        out_file.write_text(json.dumps({"partial": True, "error": error_ctx}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  Guardado como parcial: {out_file.name}")

    state["episodes"][ep_key] = {
        "status": status,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }
    if result:
        state["last_processed"] = max(state.get("last_processed", 0), ep_number)
    save_state(state)
    return result is not None


def next_pending(state: dict) -> int | None:
    for ep_file in sorted(EPISODES_DIR.glob("ep*.json")):
        m = __import__("re").match(r"ep(\d+)\.json", ep_file.name)
        if m:
            n = int(m.group(1))
            if state["episodes"].get(str(n), {}).get("status") not in ("extracted", "merged"):
                return n
    return None


def main():
    parser = argparse.ArgumentParser(description="Extrae entidades de episodios con Claude")
    parser.add_argument("episodes", nargs="*", help="Números de episodio o rango (ej: 1 2 3 o 1-10)")
    parser.add_argument("--batch", type=int, default=1, help="Procesar N episodios pendientes")
    parser.add_argument("--force", action="store_true", help="Reprocesar aunque ya estén merged")
    args = parser.parse_args()

    state = load_state()

    targets = []
    for arg in args.episodes:
        if "-" in arg:
            a, b = arg.split("-", 1)
            targets.extend(range(int(a), int(b) + 1))
        else:
            targets.append(int(arg))

    if not targets:
        # Procesar N pendientes
        for _ in range(args.batch):
            n = next_pending(state)
            if n is None:
                print("No hay episodios pendientes.")
                break
            targets.append(n)
            state = load_state()  # reload por si cambió

    for n in targets:
        extract_episode(n, force=args.force)


if __name__ == "__main__":
    main()
