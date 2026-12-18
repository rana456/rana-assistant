"""Check that both models answer and that MAIN can call a tool.

Usage: python scripts/smoke_test.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config  # noqa: E402
from app.llm import chat, run_agent, text_of  # noqa: E402
from app.tools import Tool  # noqa: E402

config.require_models()

for label, model in {"MAIN": config.MAIN_MODEL_ID, "FAST": config.FAST_MODEL_ID}.items():
    resp = chat(model, "Answer in one short sentence.",
                [{"role": "user", "content": [{"text": "Say hello to RaNa."}]}], max_tokens=60)
    usage = resp.get("usage", {})
    print(f"[{label}] {model}: {text_of(resp['output']['message'])}  (tokens in/out: "
          f"{usage.get('inputTokens')}/{usage.get('outputTokens')})")

called = {}
add = Tool("add_numbers", "Add two numbers.",
           {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"]},
           lambda a, b: called.setdefault("sum", {"sum": a + b}))
answer = run_agent(config.MAIN_MODEL_ID, "Use tools for arithmetic.", "What is 1234 + 5678?", [add])
print(f"\n[tool test] called tool: {bool(called)} | answer: {answer}")
print("PASS" if called else "WARN: MAIN model did not call the tool - try a different MAIN_MODEL_ID")
