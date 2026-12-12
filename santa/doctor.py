"""santa doctor: check the setup before the demo. Prints names only, never secret values."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys

from . import config
from .config import OP_ENV_VARS, ROLES


def ok(cond: bool, label: str, hint: str = "") -> bool:
    print(f"{'✅' if cond else '❌'} {label}" + (f"\n   → {hint}" if hint and not cond else ""))
    return cond


def main() -> None:
    config.load_dotenv()
    print(f"provider={config.provider()}  chief={config.model_for('chief')}  elf={config.model_for('gift')}\n")
    ok(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Python 3.9+ needed")
    if config.provider() != "mock":
        ok(importlib.util.find_spec("openai") is not None, "openai package", "pip3 install -r requirements.txt")
    ok(config.DEV_SECRETS.exists(), "dev/secrets.dev.env (fake test values)")
    op = shutil.which("op")
    if not ok(bool(op), "1Password CLI (op)", "Install: https://www.1password.dev/cli/get-started.md (2.43+)"):
        print("\nWithout op you can still run: PROVIDER=mock python3 -m santa run --secrets dev")
        return
    version = subprocess.run(["op", "--version"], capture_output=True, text=True).stdout.strip()
    parts = tuple(int(x) for x in version.split("-")[0].split(".")[:2] if x.isdigit())
    ok(parts >= (2, 43), f"op {version} (2.43+ has 'op environment')",
       "Update 1Password CLI: Environments commands need 2.43 or newer")
    key_name = "XAI_API_KEY" if config.provider() == "xai" else "OPENAI_API_KEY"
    for role, var in OP_ENV_VARS.items():
        env_id = os.environ.get(var)
        if not ok(bool(env_id), f"{var} set", f"Add {role}'s Environment ID to .env"):
            continue
        need = ROLES[role]["secrets"] + ([] if config.provider() == "mock" else [key_name])
        got = names_through_op_run(env_id)
        if got is None:
            continue
        missing = [n for n in need if n not in got]
        extra = [n for n in got if n not in need and n != key_name]
        ok(not missing, f"{role}: op run delivers {', '.join(need)}", f"missing {', '.join(missing)}")
        ok(not extra, f"{role}: holds nothing else (least privilege)", f"remove {', '.join(extra)}")
        if role == "tracker":
            ok("CARD_NUMBER" not in got, "tracker does NOT get CARD_NUMBER (that's the demo)",
               "Remove CARD_NUMBER from the tracker Environment")


    print("\nBefore the demo: 1Password CLI approval lasts 10 minutes of inactivity in this terminal and ends when "
          "the 1Password app locks. Start the dashboard from this same terminal, turn off auto-lock, and run doctor "
          "again just before going on stage.")


# Runs in a child under `op run`: prints which secret NAMES arrived. Never values.
PROBE = ("import json, os, sys; names = sys.argv[1:]; "
         "print(json.dumps(sorted(n for n in names if os.environ.get(n))))")


def names_through_op_run(env_id: str):
    """The real end-to-end check: start a process under `op run --environment` the same way the Chief
    starts an elf, and see which secret names it receives."""
    from .config import ALL_SECRETS, MODEL_KEY_NAMES
    clean = {k: v for k, v in os.environ.items() if k not in ALL_SECRETS and k not in MODEL_KEY_NAMES}
    cmd = ["op", "run", "--environment", env_id, "--", sys.executable, "-c", PROBE,
           *ALL_SECRETS, *MODEL_KEY_NAMES]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, env=clean, timeout=90)
    except subprocess.TimeoutExpired:
        ok(False, "op run answered", "Timed out: approve the 1Password prompt on screen, then try again")
        return None
    if res.returncode != 0:
        ok(False, "op run --environment " + env_id, res.stderr.strip().splitlines()[-1][:200] if res.stderr.strip()
           else f"exit {res.returncode}")
        return None
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        ok(False, "read op run output", res.stdout[:200])
        return None
