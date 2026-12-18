"""FastAPI entry point. Run: uvicorn app.main:app --reload"""
from collections import defaultdict

from fastapi import FastAPI
from pydantic import BaseModel

from . import config, router

config.require_models()
app = FastAPI(title="RaNa Personal Assistant")

# Text-only history per session (kept short; tool calls are not replayed).
SESSIONS: dict[str, list] = defaultdict(list)
MAX_HISTORY = 10


class ChatIn(BaseModel):
    message: str
    session_id: str = "default"


class ChatOut(BaseModel):
    agent: str
    reply: str


@app.get("/health")
def health():
    return {"ok": True, "main_model": config.MAIN_MODEL_ID, "fast_model": config.FAST_MODEL_ID}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    history = SESSIONS[body.session_id]
    agent, reply = router.handle(body.message, history[-MAX_HISTORY:])
    history += [
        {"role": "user", "content": [{"text": body.message}]},
        {"role": "assistant", "content": [{"text": reply or "(no reply)"}]},
    ]
    return ChatOut(agent=agent, reply=reply)
