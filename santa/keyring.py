"""The only door from a tool to a secret.

In 1Password mode an elf runs under `op run --environment <its Environment>`, so its process
environment holds only that elf's secrets. The Keyring reads from there. Asking for anything
else can't succeed, because the value is simply not in the process. The attempt is logged."""
from __future__ import annotations

import os

from .config import ALL_SECRETS
from .events import EventLog


class Denied(Exception):
    pass


class Keyring:
    def __init__(self, role: str, log: EventLog, env=None):
        self.role = role
        self.log = log
        self.env = os.environ if env is None else env

    def names(self) -> list:
        return [n for n in ALL_SECRETS if self.env.get(n)]

    def get(self, name: str, tool: str) -> str:
        value = self.env.get(name)
        if value:
            self.log.emit("secret_access", name=name, allowed=True, tool=tool)
            return value
        self.log.emit("secret_access", name=name, allowed=False, tool=tool)
        raise Denied(f"ACCESS DENIED: {name} is not in the {self.role} elf's 1Password Environment.")
