from datetime import date

from .. import config
from ..llm import run_agent

SYSTEM = (
    "You are RaNa's personal assistant. RaNa is a senior software engineer in Texas focused on "
    "mobile and AI/agentic systems. Be concise and practical. Today is {today}. "
    "If asked about bills or payments, say the Bills agent handles those."
)


def handle(message: str, history: list | None = None) -> str:
    return run_agent(config.FAST_MODEL_ID, SYSTEM.format(today=f"{date.today():%B %d, %Y}"),
                     message, tools=[], history=history)
