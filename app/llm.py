"""Thin wrapper over the Bedrock Converse API with a tool-calling loop.

Converse gives one request/response shape for every Bedrock model, so switching
between Qwen, gpt-oss, Mistral, etc. is only a change of model ID.
With LLM_PROVIDER=ollama the same Converse-shaped calls go to a local Ollama model instead.
"""
import boto3
from botocore.config import Config

from . import config
from .tools import Tool

_client = None


def client():
    global _client
    if _client is None:
        _client = boto3.client(
            "bedrock-runtime",
            region_name=config.AWS_REGION,
            config=Config(retries={"max_attempts": 3, "mode": "adaptive"}, read_timeout=120),
        )
    return _client


def chat(model_id: str, system: str, messages: list, tools: list[Tool] | None = None,
         max_tokens: int = 1024, temperature: float = 0.2) -> dict:
    if config.LLM_PROVIDER == "ollama":
        from .ollama import converse
        return converse(model_id, system, messages, tools, max_tokens, temperature)
    kwargs = {
        "modelId": model_id,
        "messages": messages,
        "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature},
    }
    if system:
        kwargs["system"] = [{"text": system}]
    if tools:
        kwargs["toolConfig"] = {"tools": [t.spec() for t in tools]}
    return client().converse(**kwargs)


def text_of(message: dict) -> str:
    return "".join(part.get("text", "") for part in message.get("content", [])).strip()


def run_agent(model_id: str, system: str, user_text: str, tools: list[Tool],
              history: list | None = None) -> str:
    """Send the user's message, run any tools the model asks for, return the final text."""
    messages = list(history or []) + [{"role": "user", "content": [{"text": user_text}]}]
    by_name = {t.name: t for t in tools}

    for _ in range(config.MAX_TOOL_ROUNDS):
        resp = chat(model_id, system, messages, tools)
        msg = resp["output"]["message"]
        messages.append(msg)
        if resp.get("stopReason") != "tool_use":
            return text_of(msg)

        results = []
        for part in msg["content"]:
            if "toolUse" not in part:
                continue
            call = part["toolUse"]
            tool = by_name.get(call["name"])
            try:
                out = tool.fn(**(call.get("input") or {})) if tool else {"error": f"unknown tool {call['name']}"}
            except Exception as exc:  # report the error back so the model can recover
                out = {"error": str(exc)}
            if not isinstance(out, dict):
                out = {"result": out}
            results.append({"toolResult": {"toolUseId": call["toolUseId"], "content": [{"json": out}]}})
        messages.append({"role": "user", "content": results})

    return "Sorry, I couldn't finish that within the tool-call limit."
