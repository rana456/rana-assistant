"""Chat with the assistant in your terminal: python cli.py"""
from app import config, router

config.require_models()
history: list = []
print("RaNa assistant - type 'exit' to quit.\n")
while True:
    try:
        msg = input("you> ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if msg.lower() in {"exit", "quit"}:
        break
    if not msg:
        continue
    agent, reply = router.handle(msg, history[-10:])
    print(f"[{agent}] {reply}\n")
    history += [{"role": "user", "content": [{"text": msg}]},
                {"role": "assistant", "content": [{"text": reply or '(no reply)'}]}]
