"""Roles, least-privilege policy, model settings. No secret values live here."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORLD = ROOT / "world"
RUNS = ROOT / "runs"
DEV_SECRETS = ROOT / "dev" / "secrets.dev.env"

MODEL_KEY_NAMES = ("XAI_API_KEY", "OPENAI_API_KEY", "MODEL_API_KEY")

# Which secrets each role's 1Password Environment holds. This IS the least-privilege policy.
ROLES = {
    "chief": {"name": "Chief of Staff", "secrets": []},
    "gift": {
        "name": "Gift Elf",
        "secrets": ["STORE_USERNAME", "STORE_PASSWORD", "CARD_NUMBER", "CARD_EXPIRY",
                    "CARD_CVV", "SHIP_NAME", "SHIP_ADDRESS"],
    },
    "tracker": {"name": "Tracker Elf", "secrets": ["CARRIER_API_KEY"]},
    "oncall": {"name": "On-Call Elf", "secrets": ["LOGS_TOKEN", "OPS_RESTART_TOKEN"]},
}
ELVES = ("gift", "tracker", "oncall")
ALL_SECRETS = sorted({s for r in ROLES.values() for s in r["secrets"]})

# 1Password Environment ID per role, read from .env / process env.
OP_ENV_VARS = {"chief": "OP_ENV_CHIEF", "gift": "OP_ENV_GIFT",
               "tracker": "OP_ENV_TRACKER", "oncall": "OP_ENV_ONCALL"}

KRAMPUS_DOMAIN = "krampus.north"
APPROVAL_LIMIT = 50.0


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Load non-secret config from .env without overriding the real environment.
    Refuses to load secret names: those belong in 1Password."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key in ALL_SECRETS or key in MODEL_KEY_NAMES:
            print(f"⚠️  .env contains {key}. Secrets belong in 1Password, ignoring it.")
            continue
        os.environ.setdefault(key, value)


def read_env_file(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        out[key.strip()] = value.strip().strip('"').strip("'")
    return out


def dev_secrets() -> dict:
    """The fake test values. Also used as canaries by the leak scanner."""
    return read_env_file(DEV_SECRETS)


def provider() -> str:
    return os.environ.get("PROVIDER", "xai").lower()


def model_for(role: str) -> str:
    if provider() == "mock":
        return "mock-elf" if role != "chief" else "mock-chief"
    if provider() == "openai":
        default_chief, default_elf = "gpt-4.1", "gpt-4.1-mini"
    else:
        default_chief, default_elf = "grok-4.7", "grok-4.20-0309-non-reasoning"
    if role == "chief":
        return os.environ.get("CHIEF_MODEL", default_chief)
    return os.environ.get("ELF_MODEL", default_elf)


def base_url() -> str | None:
    if os.environ.get("MODEL_BASE_URL"):
        return os.environ["MODEL_BASE_URL"]
    return {"xai": "https://api.x.ai/v1", "openai": None}.get(provider(), None)


def model_key_name() -> str:
    for name in ("MODEL_API_KEY",) + (("XAI_API_KEY",) if provider() == "xai" else ("OPENAI_API_KEY",)):
        if os.environ.get(name):
            return name
    return "XAI_API_KEY" if provider() == "xai" else "OPENAI_API_KEY"


# grok-4.7 defaults to "high" reasoning, which is slow on stage. xAI recommends "low" for
# latency-sensitive agentic use and simple tool calling. Override with REASONING_EFFORT.
EFFORT_MODELS = ("grok-4.7", "grok-4.6", "grok-4.5", "grok-4.3")


def reasoning_effort(model: str) -> str | None:
    if provider() != "xai" or not model.startswith(EFFORT_MODELS):
        return None
    value = os.environ.get("REASONING_EFFORT", "low").strip().lower()
    return None if value in ("", "default") else value
