"""A tiny OpenAI-compatible server that plays the model, for offline end-to-end runs.

It answers OpenMinion's internal calls (task extraction, freshness classifier,
closure judge) and MinionTriage's own turns with fixed data. It tests the
plumbing, not model quality.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPRO = {
    "has_version": True,
    "has_environment": True,
    "has_steps": True,
    "has_expected_actual": True,
    "has_evidence": False,
    "missing": ["Attach logs"],
}
REPORT = {
    "issue": "octo/demo#7",
    "title": "Path is re-prefixed on absolute reads",
    "kind": "bug",
    "severity": "medium",
    "summary": "Absolute paths are prefixed twice. Reads then fail.",
    "repro": REPRO,
    "repro_score": 0,
    "suspected_files": [],
    "related_issues": [],
    "suggested_labels": ["bug"],
    "next_action": "Ask for logs.",
    "reply_draft": "Thanks for the report! Could you attach logs?",
}
COORDINATOR = "You are MinionTriage"
CHECKER = "reproducible by a maintainer"


def fenced(data: dict) -> str:
    return "```json\n" + json.dumps(data) + "\n```"


def tool_call(name: str, args: dict) -> dict:
    call = {"name": name, "arguments": json.dumps(args)}
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [{"id": f"call-{time.time_ns()}", "type": "function", "function": call}],
    }


def fill(node: dict, root: dict):
    """Smallest value that satisfies a JSON Schema node."""
    if "$ref" in node:
        return fill(root["$defs"][node["$ref"].split("/")[-1]], root)
    if "anyOf" in node:
        return fill(node["anyOf"][0], root)
    if "enum" in node:
        return node["enum"][0]
    if node.get("type") == "object":
        required = node.get("required", [])
        return {k: fill(v, root) for k, v in node.get("properties", {}).items() if k in required}
    return {"array": [], "boolean": False, "integer": 0, "number": 0.9}.get(node.get("type"), "x")


def reply(request: dict) -> dict:
    messages = request.get("messages", [])
    tools = {t["function"]["name"]: t["function"] for t in request.get("tools", [])}
    text = "\n".join(str(m.get("content")) for m in messages)
    has_tool_result = any(m["role"] == "tool" for m in messages)
    final = REPORT if COORDINATOR in text else REPRO if CHECKER in text else None

    if "submit_output" in tools:
        schema = tools["submit_output"]["parameters"]
        if schema.get("title") == "ClosureJudgment":
            answer = fenced(final) if final else "The comment was posted."
            return tool_call("submit_output", {"satisfied": True, "next_action": "close", "final_answer": answer})
        if schema.get("title") == "UserMessageCandidateReport":
            return tool_call("submit_output", {"session_id": "s", "agent_id": "a", "items": []})
        return tool_call("submit_output", fill(schema, schema))
    if "post_triage_comment" in tools and not has_tool_result:
        return tool_call("post_triage_comment", {"number": 7})
    if "fetch_issue" in tools and not has_tool_result:
        return tool_call("fetch_issue", {"number": 7})
    return {"role": "assistant", "content": fenced(final) if final else "Done."}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass

    def do_POST(self) -> None:
        request = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        self.server.requests.append(request)
        message = reply(request)
        finish = "tool_calls" if message.get("tool_calls") else "stop"
        body = {
            "id": "fake",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": request.get("model"),
            "choices": [{"index": 0, "message": message, "finish_reason": finish}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def start() -> ThreadingHTTPServer:
    """Serve on a free local port in a background thread. Requests are kept in `.requests`."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.requests = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
