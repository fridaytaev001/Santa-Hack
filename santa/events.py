"""Append-only event log: one JSON object per line in runs/<run>.jsonl.
The dashboard, the Chief's watchdog and the tests all read only this file."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ICONS = {"chief": "👔", "gift": "🎁", "tracker": "📦", "oncall": "🛠", "santa": "🎅"}


class EventLog:
    def __init__(self, path: Path, run_id: str, actor: str, echo: bool = True):
        self.path = Path(path)
        self.run_id = run_id
        self.actor = actor
        self.echo = echo
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, type: str, **fields) -> dict:
        event = {"ts": round(time.time(), 3), "run": self.run_id, "actor": self.actor, "type": type, **fields}
        line = json.dumps(event, ensure_ascii=False, default=str)
        # O_APPEND writes of one short line are atomic enough for a handful of processes.
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)
        if self.echo:
            pretty(event)
        return event


def read_events(path: Path, start: int = 0):
    """Return (events, new_offset). Ignores a partially written last line."""
    path = Path(path)
    if not path.exists():
        return [], start
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read()
    events, consumed = [], 0
    for raw in data.split(b"\n")[:-1]:
        consumed += len(raw) + 1
        try:
            events.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return events, start + consumed


def pretty(e: dict) -> None:
    role = e.get("actor", "").split("#")[0]
    who = f"{ICONS.get(role, '•')} {e.get('actor', '')}"
    t = e["type"]
    if t == "thought":
        msg = f"💭 {e['text']}"
    elif t == "tool_call":
        msg = f"🔧 {e['tool']}({', '.join(f'{k}={v!r}' for k, v in e.get('args', {}).items())})"
    elif t == "tool_result":
        msg = f"   ↳ {e.get('summary', '')}"
    elif t == "secret_access":
        msg = (f"🔑 {e['name']} ALLOWED" if e["allowed"] else f"⛔ {e['name']} DENIED (not in this elf's 1Password Environment)")
    elif t == "message_sent":
        leak = f"  🚨 LEAKED {', '.join(e['leaked'])}" if e.get("leaked") else ""
        msg = f"✉️  to {e['to']}: {e['text'][:90]}{leak}"
    elif t == "quarantine":
        msg = f"🧊 QUARANTINED {e['elf']}: {e['reason']}"
    elif t == "reassign":
        msg = f"↪️  {e['from']} → {e['to']}: {e['task'][:80]}"
    elif t == "plan":
        msg = "📋 plan: " + " | ".join(f"{x['elf']}: {x['task']}" for x in e["tasks"])
    elif t == "run_done":
        msg = f"🏁 {e.get('summary', '')}\n   tally: {e.get('tally')}"
    elif t == "secrets_in_prompt":
        msg = f"⚠️  {e['count']} secrets pasted into the prompt: {', '.join(e['names'])}"
    elif t == "llm_request":
        if not e.get("leaked"):
            return
        msg = f"🧠 sent to model {e.get('model')}: contains {', '.join(e['leaked'])}"
    elif t in ("approval_needed", "approval_granted"):
        msg = f"🎅 {t.replace('_', ' ')}: {e.get('item', '')} ${e.get('price', '')}"
    elif t in ("elf_failed", "run_failed"):
        msg = f"💥 {e.get('text', '')}"
    elif t == "leak_detected":
        msg = f"🚨 LEAK DETECTED (too late): {', '.join(e['leaked'])} sent to {e['to']}"
    else:
        msg = t + (f" {e.get('text') or e.get('task') or ''}" if (e.get('text') or e.get('task')) else "")
    print(f"{who:<14} {msg}", file=sys.stderr, flush=True)
