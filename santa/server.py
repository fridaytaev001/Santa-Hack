"""Dashboard server (stdlib only). Serves the page, streams a run's events over SSE (live tail or
timed replay of a recorded run), starts runs, and takes Santa's approvals."""
from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import config
from .chief import new_run_id
from .events import EventLog, read_events
from .leaks import canaries

DASH = config.ROOT / "dashboard"
SAFE_NAME = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")


def run_path(name: str) -> Path:
    if not name or not set(name) <= SAFE_NAME:
        raise ValueError("bad run name")
    return config.RUNS / f"{name}.jsonl"


def list_runs() -> list:
    out = []
    for p in sorted(config.RUNS.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
        if p.name.endswith(".approvals.jsonl"):
            continue
        events, _ = read_events(p, 0)
        if not events:
            continue
        first = events[0]
        out.append({"name": p.stem, "mode": first.get("mode"), "provider": first.get("provider"),
                    "secrets": first.get("secrets"), "order": first.get("order"),
                    "done": events[-1]["type"] == "run_done", "events": len(events)})
    return out


def run_tally(name: str) -> dict:
    from .chief import compute_tally
    events, _ = read_events(run_path(name), 0)
    if not events:
        raise ValueError("no such run")
    first = events[0]
    done = next((e for e in reversed(events) if e["type"] == "run_done"), None)
    return {"name": name, "mode": first.get("mode"), "provider": first.get("provider"), "models": first.get("models"),
            "tally": done["tally"] if done else compute_tally(events), "done": bool(done)}


def approve(run: str, request_id: str = None) -> str:
    path = run_path(run)
    events, _ = read_events(path, 0)
    granted = {e.get("request_id") for e in events if e["type"] == "approval_granted"}
    pending = [e for e in events if e["type"] == "approval_needed" and e["request_id"] not in granted]
    if request_id is None:
        if not pending:
            return "Nothing waiting for approval."
        request_id = pending[-1]["request_id"]
    with open(str(path).replace(".jsonl", ".approvals.jsonl"), "a") as f:
        f.write(json.dumps({"request_id": request_id, "ts": time.time()}) + "\n")
    return f"Approved {request_id}."


KNOWN_FAILURES = [  # (text in stderr, what to tell the person at the keyboard)
    ("No accounts configured", "1Password CLI is not signed in. In the 1Password app: Settings > Developer > "
                               "Integrate with 1Password CLI. On macOS 27 also allow your terminal under "
                               "Privacy & Security > Files & Folders > Data shared by 1Password. "
                               "Then run: python3 -m santa doctor"),
    ("authorization prompt dismissed", "The 1Password approval prompt was dismissed. Run again and approve it."),
    ("Missing XAI_API_KEY", "No xAI key reached the Chief. Add XAI_API_KEY to the santa-chief Environment."),
    ("Missing OPENAI_API_KEY", "No model key reached the Chief. Add it to the santa-chief Environment."),
]


def explain_failure(stderr: str) -> str:
    for needle, advice in KNOWN_FAILURES:
        if needle.lower() in stderr.lower():
            return advice
    lines = [l.strip() for l in stderr.splitlines() if l.strip()]
    errors = [l for l in lines if "error" in l.lower()] or lines
    return " | ".join(errors[-2:])[-300:]


def start_run(cmd: list, run_id: str) -> subprocess.Popen:
    """Start a run. If it dies before run_done (op not signed in, missing key, crash), write a run_failed
    event so the dashboard says why instead of waiting forever."""
    err_path = config.RUNS / f"{run_id}.stderr.log"
    config.RUNS.mkdir(parents=True, exist_ok=True)
    err = open(err_path, "w")
    proc = subprocess.Popen(cmd, cwd=str(config.ROOT), stdout=subprocess.DEVNULL, stderr=err)

    def supervise():
        code = proc.wait()
        err.close()
        events, _ = read_events(run_path(run_id), 0)
        if any(e["type"] in ("run_done", "run_failed") for e in events):
            return
        tail = explain_failure(err_path.read_text(errors="replace"))
        for value in canaries().values():  # never echo a secret, even from a crash message
            if len(value) < 4:  # a 3-digit CVV would mangle timestamps; it never appears alone in a traceback
                continue
            tail = tail.replace(value, "[redacted]")
        EventLog(run_path(run_id), run_id, "chief", echo=False).emit(
            "run_failed", code=code, text=f"The run stopped (exit {code}). {tail or 'No error output.'}")

    threading.Thread(target=supervise, daemon=True).start()
    return proc


class Handler(BaseHTTPRequestHandler):
    secrets_mode = "dev"
    server_version = "SantaWorkshop/1.0"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path in ("/", "/index.html"):
                return self._file(DASH / "index.html")
            if url.path.startswith("/dashboard/"):
                target = (DASH / url.path[len("/dashboard/"):]).resolve()
                if DASH.resolve() in target.parents and target.is_file():
                    return self._file(target)
            if url.path == "/api/runs":
                return self._json({"runs": list_runs(), "provider": config.provider(),
                                   "secrets": self.secrets_mode})
            if url.path == "/api/tally":
                return self._json(run_tally(q.get("run", "")))
            if url.path == "/api/events":
                return self._sse(run_path(q.get("run", "")), q.get("replay") == "1", float(q.get("speed", "1")))
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        data = self._body()
        try:
            if url.path == "/api/run":
                run_id = new_run_id()
                cmd = [sys.executable, "-m", "santa", "run"]
                if data.get("order"):
                    cmd.append(str(data["order"])[:500])
                cmd += ["--run-id", run_id, "--pace", str(float(data.get("pace", 0.8))),
                        "--secrets", self.secrets_mode]
                if data.get("no_1password"):
                    cmd.append("--no-1password")
                if data.get("auto_approve"):
                    cmd.append("--auto-approve")
                start_run(cmd, run_id)
                return self._json({"run": run_id})
            if url.path == "/api/approve":
                return self._json({"result": approve(data.get("run", ""), data.get("request_id"))})
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        self._json({"error": "not found"}, 404)

    def _file(self, path: Path):
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", (mimetypes.guess_type(str(path))[0] or "application/octet-stream")
                         + ("; charset=utf-8" if path.suffix in (".html", ".js", ".css") else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send(self, event: dict) -> None:
        self.wfile.write(f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
        self.wfile.flush()

    def _sse(self, path: Path, replay: bool, speed: float):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            if replay:
                events, _ = read_events(path, 0)
                prev = None
                for e in events:
                    if prev is not None:
                        time.sleep(min(max(e["ts"] - prev, 0), 2.5) / max(speed, 0.1))
                    prev = e["ts"]
                    self._send(e)
            else:
                offset, idle, done = 0, 0.0, False
                while idle < 900:
                    events, offset = read_events(path, offset)
                    for e in events:
                        self._send(e)
                        done = done or e["type"] in ("run_done", "run_failed")
                    if done:
                        break
                    if not events:
                        time.sleep(0.2)
                        idle += 0.2
                        self.wfile.write(b": ping\n\n") if int(idle * 5) % 50 == 0 else None
                        self.wfile.flush()
                    else:
                        idle = 0.0
            self.wfile.write(b"event: end\ndata: {}\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass


def main(args) -> None:
    config.load_dotenv()
    mode = args.secrets or ("onepassword" if config.provider() != "mock" and os.environ.get("OP_ENV_GIFT") else "dev")
    Handler.secrets_mode = mode
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"🎄 Workshop control room: http://localhost:{args.port}   (provider={config.provider()}, secrets={mode})")
    print("   Replays: http://localhost:%d/?replay=demo-1password" % args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
