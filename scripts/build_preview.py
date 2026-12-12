"""Build a single self-contained HTML file that replays the recorded runs with no server.
Usage: python3 scripts/build_preview.py [out.html]"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
runs = {}
for name in ("demo-no-1password", "demo-1password"):
    runs[name] = [json.loads(l) for l in (ROOT / "runs" / f"{name}.jsonl").read_text().splitlines() if l.strip()]
data = json.dumps(runs, ensure_ascii=False).replace("</", "<\\/")
html = (ROOT / "dashboard" / "index.html").read_text()
html = html.replace("<script>\n{", f"<script>window.SANTA_RUNS = {data};</script>\n<script>\n{{", 1)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "preview.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html)
print(f"wrote {out} ({len(html)//1024} KB)")
