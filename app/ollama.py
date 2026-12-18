"""Local models through Ollama, speaking the same request/response shape as Bedrock Converse.

llm.chat() calls converse() when LLM_PROVIDER=ollama, so the router, agents and tool loop
don't change. Only the standard library is used (no extra dependency).
"""
import json
import re
import urllib.error
import urllib.request
import uuid

from . import config

_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def _to_ollama(system: str, messages: list) -> list:
    out = [{"role": "system", "content": system}] if system else []
    names = {}  # toolUseId -> tool name, so tool results can be labelled
    for m in messages:
        texts, calls, results = [], [], []
        for part in m.get("content", []):
            if "text" in part:
                texts.append(part["text"])
            elif "toolUse" in part:
                tu = part["toolUse"]
                names[tu["toolUseId"]] = tu["name"]
                calls.append({"function": {"name": tu["name"], "arguments": tu.get("input") or {}}})
            elif "toolResult" in part:
                tr = part["toolResult"]
                body = [c.get("json", c.get("text")) for c in tr.get("content", [])]
                results.append({"role": "tool", "tool_name": names.get(tr["toolUseId"], ""),
                                "content": json.dumps(body[0] if len(body) == 1 else body, default=str)})
        if results:
            out.extend(results)
        if texts or calls:
            msg = {"role": m["role"], "content": "\n".join(texts)}
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
    return out


def _tool_spec(t) -> dict:
    return {"type": "function",
            "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}


def converse(model_id: str, system: str, messages: list, tools=None,
             max_tokens: int = 1024, temperature: float = 0.2) -> dict:
    body = {
        "model": model_id,
        "messages": _to_ollama(system, messages),
        "stream": False,
        "think": False,  # skip Qwen3's long reasoning; much faster for short tasks
        "options": {"num_predict": max_tokens, "temperature": temperature},
    }
    if tools:
        body["tools"] = [_tool_spec(t) for t in tools]
    req = urllib.request.Request(f"{config.OLLAMA_URL}/api/chat", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Ollama error {e.code}: {e.read().decode(errors='replace')}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Can't reach Ollama at {config.OLLAMA_URL}. Is the Ollama app running?") from e

    msg = data.get("message", {})
    content = []
    text = _THINK.sub("", msg.get("content") or "").strip()
    if text:
        content.append({"text": text})
    for call in msg.get("tool_calls") or []:
        fn = call.get("function", {})
        args = fn.get("arguments") or {}
        if isinstance(args, str):
            args = json.loads(args or "{}")
        content.append({"toolUse": {"toolUseId": f"call_{uuid.uuid4().hex[:12]}",
                                    "name": fn.get("name", ""), "input": args}})
    return {
        "output": {"message": {"role": "assistant", "content": content}},
        "stopReason": "tool_use" if any("toolUse" in c for c in content) else "end_turn",
        "usage": {"inputTokens": data.get("prompt_eval_count"), "outputTokens": data.get("eval_count")},
    }
