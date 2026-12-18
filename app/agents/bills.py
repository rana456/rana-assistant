from datetime import date

from .. import config, db
from ..llm import run_agent
from ..tools import Tool

TOOLS = [
    Tool(
        name="add_bill",
        description="Save or update a recurring monthly bill (phone, internet, mortgage EMI, insurance, HOA, etc.).",
        parameters={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Short unique name, e.g. 'AT&T phone'"},
                "due_day": {"type": "integer", "description": "Day of month it is due, 1-31"},
                "amount": {"type": "number", "description": "Usual amount in USD, if known"},
                "category": {"type": "string", "description": "utilities, housing, insurance, loan, subscription, other"},
                "autopay": {"type": "boolean", "description": "True if it is paid automatically"},
                "notes": {"type": "string"},
            },
            "required": ["name", "due_day"],
        },
        fn=db.add_bill,
    ),
    Tool(
        name="list_bills",
        description="List every saved recurring bill.",
        parameters={"type": "object", "properties": {}},
        fn=db.list_bills,
    ),
    Tool(
        name="upcoming_bills",
        description="Bills due within the next N days, with due dates and total.",
        parameters={
            "type": "object",
            "properties": {"days": {"type": "integer", "description": "Look-ahead window in days, default 7"}},
        },
        fn=db.upcoming_bills,
    ),
    Tool(
        name="delete_bill",
        description="Remove a saved bill by its exact name.",
        parameters={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        fn=db.delete_bill,
    ),
]


def system_prompt() -> str:
    return (
        f"You are the Bills agent of RaNa's personal assistant. Today is {date.today():%A, %B %d, %Y}.\n"
        "You track recurring bills: phone, internet, mortgage EMI, home and car insurance, HOA and similar.\n"
        "Always use the tools to read or change bill data; never invent bills, amounts or dates.\n"
        "If a required detail (like the due day) is missing, ask for it instead of guessing.\n"
        "Keep answers short. Flag bills that are NOT on autopay and due within 3 days."
    )


def handle(message: str, history: list | None = None) -> str:
    return run_agent(config.MAIN_MODEL_ID, system_prompt(), message, TOOLS, history)
