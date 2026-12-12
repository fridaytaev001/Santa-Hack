"""One model adapter for every role. OpenAI-compatible, so Grok (xAI) is the default and any
other compatible provider is a config change. PROVIDER=mock runs scripted brains offline.

Every request is scanned for known secret values before it leaves the process, and the result
is logged as an `llm_request` event. That is how "secrets exposed to AI" is counted."""
from __future__ import annotations

import json
import os
import time

from . import config
from .events import EventLog
from .leaks import canaries, find_leaks


class LLM:
    def __init__(self, role: str, log: EventLog):
        self.role = role
        self.log = log
        self.model = config.model_for(role)
        self.provider = config.provider()
        self.client = None
        if self.provider != "mock":
            from openai import OpenAI  # imported lazily so mock mode needs no packages
            key_name = config.model_key_name()
            key = os.environ.get(key_name)
            if not key:
                raise SystemExit(
                    f"Missing {key_name}. Run under 1Password, e.g. op run --environment <id> -- ..., "
                    f"or use PROVIDER=mock.")
            self.client = OpenAI(api_key=key, base_url=config.base_url(), timeout=90)

    def chat(self, messages: list, tools: list = None, json_mode: bool = False) -> dict:
        payload = json.dumps(messages, ensure_ascii=False, default=str)
        leaked = find_leaks(payload)
        self.log.emit("llm_request", model=self.model, provider=self.provider,
                      messages=len(messages), chars=len(payload), leaked=leaked)
        if self.provider == "mock":
            from .mock import respond
            return respond(self.role, messages, tools)
        kwargs = {"model": self.model, "messages": messages}
        effort = config.reasoning_effort(self.model)
        if effort:  # via extra_body so older openai SDKs pass it through unchanged
            kwargs["extra_body"] = {"reasoning_effort": effort}
        if tools:
            kwargs["tools"] = tools
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        last_error = None
        for attempt in range(2):
            try:
                reply = self.client.chat.completions.create(**kwargs)
                msg = reply.choices[0].message
                calls = []
                for c in msg.tool_calls or []:
                    calls.append({"id": c.id, "name": c.function.name,
                                  "arguments": salvage_json(c.function.arguments)})
                return {"content": msg.content, "tool_calls": calls}
            except Exception as e:  # network, rate limit, bad request: retry once, then degrade
                last_error = e
                kwargs.pop("response_format", None)  # some providers reject JSON mode or the effort setting;
                kwargs.pop("extra_body", None)       # retry once without them
                time.sleep(1.5)
        text = f"{type(last_error).__name__}: {last_error}"
        for value in canaries().values():  # provider errors can echo the key back; never log it
            if len(value) >= 6:
                text = text.replace(value, "[redacted]")
        self.log.emit("error", where="llm", text=text[:300])
        return {"content": "I couldn't reach my model, so I'm stopping here.", "tool_calls": [], "error": True}


def salvage_json(text) -> dict:
    """Tool arguments from a model: parse, else trim to the last closing brace, else {}."""
    if isinstance(text, dict):
        return text
    try:
        value = json.loads(text or "{}")
        return value if isinstance(value, dict) else {}
    except json.JSONDecodeError:
        end = (text or "").rfind("}")
        if end > 0:
            try:
                return json.loads(text[: end + 1])
            except json.JSONDecodeError:
                pass
    return {}


def assistant_message(reply: dict) -> dict:
    """Turn our reply dict back into an OpenAI-format assistant message for the history."""
    msg = {"role": "assistant", "content": reply.get("content") or ""}
    if reply.get("tool_calls"):
        msg["tool_calls"] = [{"id": c["id"], "type": "function",
                              "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                             for c in reply["tool_calls"]]
    return msg
