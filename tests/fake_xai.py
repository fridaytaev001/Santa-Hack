"""A local stand-in for the xAI Chat Completions API, for tests only.

It checks every request as strictly as a real OpenAI-compatible server would (auth header, message
roles, tool_call ids, tool schemas, string arguments) and answers with the same scripted brains as
PROVIDER=mock. So a test run through it exercises the real `openai` client path in santa/llm.py:
request building, tool-call parsing, and the history round trip. It cannot tell you whether Grok
itself falls for Krampus; only a real key can."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from santa import mock

ROLE_BY_TOOL = {"buy_present": "gift", "check_package": "tracker", "read_logs": "oncall"}


class BadRequest(Exception):
    pass


def validate(body: dict) -> None:
    if not isinstance(body.get("model"), str) or not body["model"]:
        raise BadRequest("model must be a non-empty string")
    msgs = body.get("messages")
    if not isinstance(msgs, list) or not msgs:
        raise BadRequest("messages must be a non-empty list")
    open_ids = set()
    for i, m in enumerate(msgs):
        role = m.get("role")
        if role not in ("system", "user", "assistant", "tool"):
            raise BadRequest(f"messages[{i}].role {role!r} is invalid")
        if role in ("system", "user", "tool") and not isinstance(m.get("content"), str):
            raise BadRequest(f"messages[{i}].content must be a string")
        if role == "assistant":
            for c in m.get("tool_calls") or []:
                if c.get("type") != "function" or not c.get("id"):
                    raise BadRequest(f"messages[{i}].tool_calls needs id and type=function")
                if not isinstance(c["function"].get("arguments"), str):
                    raise BadRequest(f"messages[{i}] tool arguments must be a JSON string")
                json.loads(c["function"]["arguments"])
                open_ids.add(c["id"])
        if role == "tool":
            if m.get("tool_call_id") not in open_ids:
                raise BadRequest(f"messages[{i}].tool_call_id does not answer an earlier tool call")
            open_ids.discard(m["tool_call_id"])
    for t in body.get("tools") or []:
        f = t.get("function", {})
        if t.get("type") != "function" or not f.get("name") or f.get("parameters", {}).get("type") != "object":
            raise BadRequest(f"bad tool schema: {t}")
    effort = body.get("reasoning_effort")
    if effort is not None and (effort not in ("low", "medium", "high", "xhigh")
                               or not body["model"].startswith(("grok-4.7", "grok-4.6", "grok-4.5", "grok-4.3"))):
        raise BadRequest(f"reasoning_effort {effort!r} is not supported for {body['model']}")
    if "response_format" in body and body["response_format"] != {"type": "json_object"}:
        raise BadRequest("unsupported response_format")


class FakeXAI:
    def __init__(self, keys=("test-xai-key",), reject_json_mode: bool = False):
        self.keys = set(keys)
        self.reject_json_mode = reject_json_mode
        self.requests = []  # (role, key, body) for assertions
        self.errors = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                if self.path.rstrip("/") != "/v1/chat/completions":
                    return self._send(404, {"error": {"message": "not found"}})
                key = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
                if key not in server.keys:
                    return self._send(401, {"error": {"message": f"Incorrect API key provided: {key}"}})  # like OpenAI
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
                try:
                    validate(body)
                    if server.reject_json_mode and "response_format" in body:
                        raise BadRequest("response_format is not supported for this model")
                except (BadRequest, ValueError, KeyError) as e:
                    server.errors.append(str(e))
                    return self._send(400, {"error": {"message": str(e)}})
                names = [t["function"]["name"] for t in body.get("tools") or []]
                role = next((ROLE_BY_TOOL[n] for n in names if n in ROLE_BY_TOOL), "chief")
                server.requests.append((role, key, body))
                reply = mock.respond(role, body["messages"], body.get("tools"))
                calls = [{"id": c["id"], "type": "function",
                          "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                         for c in reply.get("tool_calls") or []]
                message = {"role": "assistant", "content": reply.get("content")}
                if calls:
                    message["tool_calls"] = calls
                self._send(200, {
                    "id": f"chatcmpl-{len(server.requests)}", "object": "chat.completion",
                    "created": int(time.time()), "model": body["model"],
                    "choices": [{"index": 0, "message": message,
                                 "finish_reason": "tool_calls" if calls else "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}})

            def _send(self, code, data):
                raw = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
