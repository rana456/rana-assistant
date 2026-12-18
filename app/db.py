"""SQLite storage for recurring bills (phone, internet, EMI, insurance, HOA...)."""
import calendar
import sqlite3
from datetime import date, timedelta

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS bills (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL UNIQUE,
    amount    REAL,
    due_day   INTEGER NOT NULL CHECK (due_day BETWEEN 1 AND 31),
    category  TEXT,
    autopay   INTEGER NOT NULL DEFAULT 0,
    notes     TEXT
);
"""


def conn() -> sqlite3.Connection:
    c = sqlite3.connect(config.DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute(SCHEMA)
    return c


def next_due(due_day: int, today: date) -> date:
    """Next date on/after today that falls on due_day (clamped to month length)."""
    y, m = today.year, today.month
    for _ in range(2):
        d = date(y, m, min(due_day, calendar.monthrange(y, m)[1]))
        if d >= today:
            return d
        m = 1 if m == 12 else m + 1
        y = y + 1 if m == 1 else y
    return d


def add_bill(name: str, due_day: int, amount: float | None = None, category: str | None = None,
             autopay: bool = False, notes: str | None = None) -> dict:
    with conn() as c:
        c.execute(
            """INSERT INTO bills (name, amount, due_day, category, autopay, notes)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET amount=excluded.amount, due_day=excluded.due_day,
                 category=excluded.category, autopay=excluded.autopay, notes=excluded.notes""",
            (name.strip(), amount, int(due_day), category, int(bool(autopay)), notes),
        )
    return {"saved": name, "due_day": int(due_day)}


def list_bills() -> dict:
    with conn() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM bills ORDER BY due_day")]
    for r in rows:
        r["autopay"] = bool(r["autopay"])
    return {"bills": rows, "count": len(rows)}


def upcoming_bills(days: int = 7, today: date | None = None) -> dict:
    today = today or date.today()
    end = today + timedelta(days=int(days))
    items = []
    for b in list_bills()["bills"]:
        d = next_due(b["due_day"], today)
        if d <= end:
            items.append({**b, "next_due": d.isoformat(), "days_left": (d - today).days})
    items.sort(key=lambda x: x["days_left"])
    total = sum(i["amount"] or 0 for i in items)
    return {"window_days": int(days), "bills": items, "total_amount": round(total, 2)}


def delete_bill(name: str) -> dict:
    with conn() as c:
        n = c.execute("DELETE FROM bills WHERE name = ?", (name.strip(),)).rowcount
    return {"deleted": name if n else None, "found": bool(n)}
