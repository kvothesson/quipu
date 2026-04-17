"""
ingest.py — Parsea archivos .srt/.ass y genera episodes/epNNN.json
"""
import re
import json
import sys
from pathlib import Path

DATA_DIR = Path("data")
SUBS_DIR = DATA_DIR / "subs"
EPISODES_DIR = DATA_DIR / "episodes"


def parse_srt(text: str) -> list[str]:
    # Elimina índices, timestamps y tags HTML
    text = re.sub(r"^\d+\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return lines


def parse_ass(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        if line.startswith("Dialogue:"):
            # Formato: Dialogue: layer,start,end,style,name,...,text
            parts = line.split(",", 9)
            if len(parts) == 10:
                dialogue = parts[9]
                # Elimina códigos ASS como {\an8}
                dialogue = re.sub(r"\{[^}]+\}", "", dialogue).strip()
                if dialogue:
                    lines.append(dialogue)
    return lines


def extract_metadata(filename: str) -> dict:
    """Infiere número y arco del nombre de archivo: ep001_east_blue.srt"""
    stem = Path(filename).stem
    m = re.match(r"ep(\d+)_?(.*)?", stem, re.IGNORECASE)
    if m:
        number = int(m.group(1))
        arc = m.group(2).replace("_", " ").title() if m.group(2) else "Unknown"
    else:
        number = 0
        arc = "Unknown"
    return {"number": number, "arc": arc}


def ingest_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    ext = path.suffix.lower()
    if ext == ".srt":
        lines = parse_srt(text)
    elif ext == ".ass":
        lines = parse_ass(text)
    else:
        raise ValueError(f"Formato no soportado: {ext}")

    meta = extract_metadata(path.name)
    return {
        "number": meta["number"],
        "arc": meta["arc"],
        "source": path.name,
        "lines": lines,
    }


def run(targets: list[Path] | None = None):
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    files = targets or sorted(SUBS_DIR.glob("*.srt")) + sorted(SUBS_DIR.glob("*.ass"))

    if not files:
        print("No hay archivos de subtítulos en data/subs/")
        return

    for f in files:
        ep = ingest_file(f)
        out = EPISODES_DIR / f"ep{ep['number']:03d}.json"
        out.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  Ingestado: {f.name} -> {out.name} ({len(ep['lines'])} lineas)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args:
        run([Path(a) for a in args])
    else:
        run()
