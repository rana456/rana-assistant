"""Tests for app/router.py. The FAST-model classifier is faked, so no Bedrock calls are made."""
import pytest

from app import router


class FakeClassifier:
    """Stands in for llm.chat. Records calls and returns a fixed answer."""

    def __init__(self, answer="general", error=None):
        self.answer, self.error, self.calls = answer, error, []

    def __call__(self, model_id, system, messages, **kw):
        self.calls.append(messages[0]["content"][0]["text"])
        if self.error:
            raise self.error
        return {"output": {"message": {"role": "assistant", "content": [{"text": self.answer}]}}}


@pytest.fixture
def classifier(monkeypatch):
    fake = FakeClassifier()
    monkeypatch.setattr(router, "chat", fake)
    return fake


# ---------- keyword path (should not call the model) ----------

@pytest.mark.parametrize("msg", [
    "add my AT&T phone bill, $85, due on the 12th, autopay on",
    "add HOA $120 due on the 1st, not on autopay",
    "what bills are due in the next 10 days?",
    "Is my car INSURANCE on autopay?",
    "remind me about the EMI",
    "when is the mortgage due",
])
def test_bill_keywords_route_to_bills(classifier, msg):
    assert router.route(msg) == "bills"
    assert classifier.calls == []


def test_keyword_needs_word_boundary(classifier):
    # "billion" and "paying" contain bill/pay but are not whole-word matches.
    router.route("how many billion parameters does gpt-oss have")
    router.route("I'm paying attention")
    assert len(classifier.calls) == 2


# ---------- classifier fallback ----------

def test_no_keyword_uses_classifier(classifier):
    classifier.answer = "general"
    assert router.route("give me a 3-line plan to study for AI interviews") == "general"
    assert classifier.calls == ["give me a 3-line plan to study for AI interviews"]


def test_classifier_can_pick_bills(classifier):
    classifier.answer = "Bills"
    assert router.route("how much do I spend each month on utilities?") == "bills"


def test_classifier_noisy_answer(classifier):
    classifier.answer = "The agent is: bills."
    assert router.route("what do I owe AT&T?") == "bills"


def test_classifier_unknown_answer_falls_back_to_general(classifier):
    classifier.answer = "weather"
    assert router.route("will it rain tomorrow") == "general"


def test_classifier_error_falls_back_to_general(monkeypatch):
    monkeypatch.setattr(router, "chat", FakeClassifier(error=RuntimeError("AccessDenied")))
    assert router.route("tell me a joke") == "general"


def test_handle_dispatches_to_agent(monkeypatch, classifier):
    seen = {}
    monkeypatch.setitem(router.AGENTS, "bills", lambda m, h: seen.setdefault("bills", (m, h)) and "ok")
    agent, reply = router.handle("list my bills", history=[])
    assert agent == "bills"
    assert reply == "ok"
    assert seen["bills"] == ("list my bills", [])


# ---------- over-broad keywords (known issue) ----------
# These messages are NOT about RaNa's bills, but a keyword grabs them before the
# classifier gets a chance. They are marked xfail(strict=True): they "pass" as
# expected failures today, and pytest will flag them as XPASS once the router is
# fixed, so you know to remove the marker.

OVER_BROAD = [
    ("what's the pay range for a senior AI engineer in Texas?", "pay"),
    ("my homework is due friday, help me plan", "due"),
    ("the project demo is due next week, give me a checklist", "due"),
    ("what internet speed do I need for remote work video calls?", "internet"),
    ("explain how the payment service in my system design should handle retries", "payment"),
    ("compare term vs whole life insurance for me", "insurance"),
    ("how does Apple Pay work under the hood?", "pay"),
    ("summarize the senate bill on AI regulation", "bill"),
    ("how do I pay attention better in long meetings?", "pay"),
]


@pytest.mark.parametrize("msg, keyword", OVER_BROAD, ids=[k for _, k in OVER_BROAD])
def test_over_broad_keyword_is_currently_matched(classifier, msg, keyword):
    """Documents today's behavior: these go to bills via a keyword, without the classifier."""
    assert router.route(msg) == "bills"
    assert classifier.calls == []


@pytest.mark.xfail(strict=True, reason="bills keywords are over-broad (see test above)")
@pytest.mark.parametrize("msg, keyword", OVER_BROAD, ids=[k for _, k in OVER_BROAD])
def test_non_bill_messages_should_reach_general(classifier, msg, keyword):
    classifier.answer = "general"
    assert router.route(msg) == "general"
