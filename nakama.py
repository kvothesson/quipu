#!/usr/bin/env python3
"""
nakama — CLI principal
Uso: nakama run 47 | nakama run 1-10 | nakama run next | nakama status | nakama deploy
"""
import subprocess
import sys
import json
from pathlib import Path

STATE_FILE = Path("state.json")
EPISODES_DIR = Path("data/episodes")


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"last_processed": 0, "episodes": {}}


def cmd_status():
    state = load_state()
    eps = state.get("episodes", {})
    by_status: dict[str, list] = {}
    for n, info in sorted(eps.items(), key=lambda x: int(x[0])):
        s = info.get("status", "unknown")
        by_status.setdefault(s, []).append(n)

    print(f"Último procesado: ep {state.get('last_processed', 0)}")
    for status in ["merged", "extracted", "partial", "pending"]:
        nums = by_status.get(status, [])
        if nums:
            print(f"  {status:12s}: {', '.join(nums)}")

    # Episodios ingestados pero no en state
    ingested = sorted(EPISODES_DIR.glob("ep*.json"))
    pending = []
    for f in ingested:
        import re
        m = re.match(r"ep(\d+)\.json", f.name)
        if m:
            n = m.group(1)
            if n not in eps:
                pending.append(n)
    if pending:
        print(f"  {'pendiente':12s}: {', '.join(pending)} (ingestados, no procesados)")


def cmd_run(target: str):
    import re

    if target == "next":
        args = []
    elif re.match(r"^\d+-\d+$", target):
        args = [target]
    else:
        args = [target]

    # Ingestar si hay .srt nuevos
    subprocess.run([sys.executable, "ingest.py"], check=False)

    # Extraer
    result = subprocess.run([sys.executable, "extract.py"] + args, check=False)
    if result.returncode != 0:
        print("Error en extracción.")
        return

    # Merge
    subprocess.run([sys.executable, "graph.py"], check=False)

    # Deploy
    cmd_deploy()


def cmd_deploy():
    print("Commiteando y pusheando...")
    subprocess.run(["git", "add", "graph.json", "ui/public/graph.json", "state.json"], check=False)
    subprocess.run(["git", "commit", "-m", "nakama: update graph"], check=False)
    subprocess.run(["git", "push"], check=False)
    print("Deploy iniciado. GitHub Actions publicará la UI en minutos.")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return

    cmd = args[0]
    if cmd == "status":
        cmd_status()
    elif cmd == "run":
        target = args[1] if len(args) > 1 else "next"
        cmd_run(target)
    elif cmd == "deploy":
        cmd_deploy()
    else:
        print(f"Comando desconocido: {cmd}")
        print("Uso: nakama run <ep|rango|next> | nakama status | nakama deploy")


if __name__ == "__main__":
    main()
