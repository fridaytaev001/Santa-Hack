"""santa doctor: check the setup before the demo. Prints names only, never secret values."""
from __future__ import annotations

import importlib.util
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
    print(f"   op {version}")
    for role, var in OP_ENV_VARS.items():
        env_id = os.environ.get(var)
        if not ok(bool(env_id), f"{var} set", f"Add {role}'s Environment ID to .env"):
            continue
        res = subprocess.run(["op", "environment", "secret", "list", env_id], capture_output=True, text=True)
        if res.returncode != 0:
            ok(False, f"read {role} Environment", res.stderr.strip()[:200])
            continue
        listing = res.stdout
        need = ROLES[role]["secrets"] + ["XAI_API_KEY" if config.provider() == "xai" else "OPENAI_API_KEY"]
        missing = [n for n in need if n not in listing]
        ok(not missing, f"{role}: has {', '.join(need)}", f"missing {', '.join(missing)}")
        if role == "tracker":
            ok("CARD_NUMBER" not in listing, "tracker does NOT hold CARD_NUMBER (that's the demo)",
               "Remove CARD_NUMBER from the tracker Environment")
