"""Rules-first router: cheap keyword match, then a small-model classifier as fallback."""
import re

from . import config
from .agents import bills, general
from .llm import chat, text_of

AGENTS = {
    "bills": bills.handle,
    "general": general.handle,
}

KEYWORDS = {
    "bills": r"\b(bill|bills|due|autopay|emi|mortgage|hoa|insurance|internet|phone bill|payment|pay)\b",
}

CLASSIFIER_PROMPT = (
    "Classify the user's request into exactly one agent name from this list: {names}.\n"
    "bills = recurring bills, due dates, payments, EMI, insurance, HOA.\n"
    "general = anything else.\nReply with the agent name only."
)


def route(message: str) -> str:
    text = message.lower()
    for name, pattern in KEYWORDS.items():
        if re.search(pattern, text):
            return name
    try:
        resp = chat(config.FAST_MODEL_ID, CLASSIFIER_PROMPT.format(names=", ".join(AGENTS)),
                    [{"role": "user", "content": [{"text": message}]}], max_tokens=10, temperature=0)
        guess = text_of(resp["output"]["message"]).lower()
        for name in AGENTS:
            if name in guess:
                return name
    except Exception:
        pass
    return "general"


def handle(message: str, history: list | None = None) -> tuple[str, str]:
    agent = route(message)
    return agent, AGENTS[agent](message, history)
