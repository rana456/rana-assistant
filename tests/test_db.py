"""Unit tests for app/db.py: storage and due-date math."""
import sqlite3
from datetime import date

import pytest

from app import db


# ---------- next_due ----------

@pytest.mark.parametrize(
    "due_day, today, expected",
    [
        (12, date(2026, 12, 5), date(2026, 12, 12)),   # later this month
        (5, date(2026, 12, 5), date(2026, 12, 5)),     # due today counts
        (1, date(2026, 12, 18), date(2027, 1, 1)),     # December rolls into next year
        (31, date(2027, 2, 10), date(2027, 2, 28)),    # clamped to short month
        (30, date(2028, 2, 10), date(2028, 2, 29)),    # leap year
        (31, date(2026, 4, 30), date(2026, 4, 30)),    # April has 30 days
        (31, date(2026, 5, 1), date(2026, 5, 31)),
        (15, date(2026, 1, 31), date(2026, 2, 15)),
    ],
)
def test_next_due(due_day, today, expected):
    assert db.next_due(due_day, today) == expected


def test_next_due_never_in_the_past():
    for day in range(1, 32):
        for m in range(1, 13):
            today = date(2026, m, 28)
            d = db.next_due(day, today)
            assert d >= today
            assert (d - today).days <= 31


# ---------- add / list / delete ----------

def test_empty_db():
    assert db.list_bills() == {"bills": [], "count": 0}


def test_add_and_list():
    out = db.add_bill("AT&T phone", 12, amount=85, category="utilities", autopay=True)
    assert out == {"saved": "AT&T phone", "due_day": 12}
    bills = db.list_bills()
    assert bills["count"] == 1
    b = bills["bills"][0]
    assert b["name"] == "AT&T phone"
    assert b["amount"] == 85
    assert b["autopay"] is True
    assert b["category"] == "utilities"


def test_list_sorted_by_due_day():
    db.add_bill("HOA", 1)
    db.add_bill("Internet", 20)
    db.add_bill("Phone", 12)
    assert [b["name"] for b in db.list_bills()["bills"]] == ["HOA", "Phone", "Internet"]


def test_same_name_updates_instead_of_duplicating():
    db.add_bill("HOA", 1, amount=120)
    db.add_bill("HOA", 5, amount=130, autopay=True)
    bills = db.list_bills()["bills"]
    assert len(bills) == 1
    assert bills[0]["due_day"] == 5
    assert bills[0]["amount"] == 130
    assert bills[0]["autopay"] is True


def test_name_whitespace_is_stripped():
    db.add_bill("  HOA  ", 1)
    db.add_bill("HOA", 2)
    assert db.list_bills()["count"] == 1


def test_due_day_given_as_string_is_coerced():
    """Models sometimes send numbers as strings in tool calls."""
    db.add_bill("Phone", "12")
    assert db.list_bills()["bills"][0]["due_day"] == 12


@pytest.mark.parametrize("bad_day", [0, 32, -1])
def test_invalid_due_day_rejected(bad_day):
    with pytest.raises(sqlite3.IntegrityError):
        db.add_bill("Bad", bad_day)
    assert db.list_bills()["count"] == 0


def test_delete():
    db.add_bill("HOA", 1)
    assert db.delete_bill("HOA") == {"deleted": "HOA", "found": True}
    assert db.list_bills()["count"] == 0


def test_delete_missing():
    assert db.delete_bill("Nope") == {"deleted": None, "found": False}


def test_delete_is_case_sensitive():
    """Current behavior: names must match exactly. The model has to call list_bills first."""
    db.add_bill("AT&T phone", 12)
    assert db.delete_bill("at&t phone")["found"] is False
    assert db.list_bills()["count"] == 1


# ---------- upcoming_bills ----------

def _seed():
    db.add_bill("HOA", 1, amount=120)
    db.add_bill("Phone", 12, amount=85, autopay=True)
    db.add_bill("Internet", 20, amount=70)
    db.add_bill("Insurance", 25)  # no amount


def test_upcoming_window_and_order():
    _seed()
    out = db.upcoming_bills(days=10, today=date(2026, 12, 10))
    assert [b["name"] for b in out["bills"]] == ["Phone", "Internet"]
    assert [b["days_left"] for b in out["bills"]] == [2, 10]
    assert out["bills"][0]["next_due"] == "2026-12-12"
    assert out["total_amount"] == 155
    assert out["window_days"] == 10


def test_upcoming_crosses_year_end():
    _seed()
    out = db.upcoming_bills(days=7, today=date(2026, 12, 28))
    assert [b["name"] for b in out["bills"]] == ["HOA"]
    assert out["bills"][0]["next_due"] == "2027-01-01"


def test_upcoming_missing_amount_counts_as_zero():
    _seed()
    out = db.upcoming_bills(days=3, today=date(2026, 12, 23))
    assert [b["name"] for b in out["bills"]] == ["Insurance"]
    assert out["total_amount"] == 0


def test_upcoming_zero_days_is_only_today():
    _seed()
    out = db.upcoming_bills(days=0, today=date(2026, 12, 12))
    assert [b["name"] for b in out["bills"]] == ["Phone"]


def test_upcoming_empty():
    out = db.upcoming_bills(days=30, today=date(2026, 12, 1))
    assert out == {"window_days": 30, "bills": [], "total_amount": 0}
