# RaNa Personal Assistant — Phase 1 (Amazon Bedrock serverless)

A router plus two agents (Bills, General) on open-weight models served by Amazon Bedrock.
You pay per token, with no servers or GPUs to run.

```
you ──► FastAPI /chat or cli.py
          │
          ▼
       router.py  (keywords first, then FAST model as a classifier)
          │
   ┌──────┴───────┐
   ▼              ▼
 Bills agent    General agent
 (MAIN model    (FAST model)
  + tools)
   │
   ▼
 SQLite (bills table)
```

---

## Step 1 — Lock down your AWS account (15 min)

Use a **personal** AWS account, not a work account.

1. Sign in as root and turn on **MFA** for root.
2. **Billing → Budgets → Create budget**: create a monthly cost budget of $25 with email alerts at 40% ($10) and 100%.
3. Stop using root after this step.

## Step 2 — Create a least-privilege IAM user (10 min)

1. **IAM → Users → Create user**, named `rana-assistant-dev`. It does not need console access.
2. **Add permissions → Create inline policy → JSON**, then paste `iam-policy.json` from this folder.
3. **Security credentials → Create access key → "Local code"**.
4. On your machine, install the AWS CLI v2 and run:
   ```bash
   aws configure --profile rana-assistant
   # region: us-west-2   output: json
   aws sts get-caller-identity --profile rana-assistant   # should show rana-assistant-dev
   ```
   Never commit these keys. `.env` and `~/.aws` stay out of git.

## Step 3 — Pick your models (10 min)

1. In the AWS console, switch to **US West (Oregon) us-west-2**. Any Region with the models you want will work.
2. **Bedrock → Playgrounds → Chat**: try a couple of open models (Qwen3, gpt-oss) with a sample question to get a feel for them.
   Some providers ask you to accept terms the first time. Do that here.
3. After Step 4, run `python scripts/list_models.py` to get the exact model IDs.
4. Suggested starting pair:
   - **MAIN** (tool calling): a Qwen3 32B or gpt-oss-120b model ID
   - **FAST** (routing, small talk): a gpt-oss-20b model ID, or another small model

## Step 4 — Set up the project (10 min)

```bash
cd rana-assistant
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # then fill MAIN_MODEL_ID and FAST_MODEL_ID
python scripts/list_models.py
```

## Step 5 — Smoke test (2 min)

```bash
python scripts/smoke_test.py
```
You should see a hello from both models, then `PASS`, which means the MAIN model called a tool.
- `WARN` means that model's tool calling is weak, so try a different MAIN_MODEL_ID.
- *"on-demand throughput isn't supported"* means you should use the **inference profile ID** that `list_models.py` prints (for example, it starts with `us.`).
- `AccessDeniedException` usually means the model's terms haven't been accepted (Step 3.2), or the policy wasn't attached.

### No Bedrock access yet? Run a local model with Ollama

New AWS accounts sometimes start with Bedrock quotas at 0 (every call returns `ThrottlingException`).
While AWS Support fixes that, the same code can run on a free local model:

```bash
brew install ollama && brew services start ollama   # or install the Ollama app
ollama pull qwen3:8b                                 # ~5 GB, fits a 16 GB Mac
```
In `.env` set `LLM_PROVIDER=ollama`, `MAIN_MODEL_ID=qwen3:8b`, `FAST_MODEL_ID=qwen3:8b`, then run the smoke test.
Switch back with `LLM_PROVIDER=bedrock` once Bedrock works.

## Step 6 — Talk to it

Terminal:
```bash
python cli.py
you> add my AT&T phone bill, $85, due on the 12th, autopay on
you> add HOA $120 due on the 1st, not on autopay
you> what bills are due in the next 10 days?
you> give me a 3-line plan to study for AI interviews this week
```

API (later, for your React Native app):
```bash
uvicorn app.main:app --reload
curl -s localhost:8000/chat -H 'content-type: application/json' \
     -d '{"message":"what bills are due this week?"}'
```

## Step 7 — Before moving on

- [ ] Add all of your real recurring bills: phone, internet, EMI, home and car insurance, HOA
- [ ] After a few days, check **Billing → Cost Explorer → Bedrock** to see what this really costs
- [ ] Write 15–20 test prompts with expected behavior in `evals.md` (this becomes your evaluation set)

---

## What comes next (Phase 2+)

| Order | Add | Notes |
|---|---|---|
| 1 | Morning brief (scheduled) | Cron or EventBridge → bills due, calendar, trash day, news |
| 2 | Career agent | Job-match digest, achievement log for promotion, interview practice |
| 3 | Home agent | Trash day, lawn calendar, car service, repair log |
| 4 | Google Calendar + Gmail tools | OAuth; school and practice events, bill emails |
| 5 | RAG over your documents | Bedrock Knowledge Bases, or pgvector + Titan/Cohere embeddings |
| 6 | Deploy | Lambda + API Gateway (or App Runner); DynamoDB instead of SQLite |
| 7 | Mobile app | React Native client calling `/chat` |

Privacy rule from day one: don't put account numbers, SSNs, or immigration document numbers into
prompts or the database. Store references such as "Chase checking" instead.

## Project layout

```
app/config.py        settings from .env
app/llm.py           Bedrock Converse wrapper + tool-calling loop
app/ollama.py        local Ollama backend in the same Converse shape
app/tools.py         Tool definition helper
app/db.py            SQLite bill storage + due-date math
app/router.py        rules-first router
app/agents/bills.py  Bills agent (4 tools)
app/agents/general.py General agent
app/main.py          FastAPI app
cli.py               terminal chat
scripts/             list_models.py, smoke_test.py
iam-policy.json      least-privilege policy for Step 2
```
