# Twiggy Genie
Order food from any AI assistant over MCP. Commerce API, remote MCP server and the Genie web agent (FastAPI, PostgreSQL, React).

**Live app:** not deployed yet.

## Setup (Windows PowerShell)
Needs Python 3.12, Node 24 LTS, PostgreSQL 17. Copy `.env.example` to `.env`, then add `GROQ_API_KEY`.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt
    cd backend
    ..\.venv\Scripts\python -m alembic upgrade head
    ..\.venv\Scripts\python ..\scripts\seed.py
    ..\.venv\Scripts\python -m uvicorn app.main:app --reload

Second terminal: `cd frontend; npm install; npm run dev`, then open http://localhost:5173.

| Variable | Meaning |
|---|---|
| DATABASE_URL | PostgreSQL or Neon connection string |
| GROQ_API_KEY | LLM key |
| GROQ_MODEL, GROQ_FALLBACK_MODEL | Optional model override |

## Test token and MCP
    $body = '{"profile":{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}}'
    Invoke-RestMethod http://127.0.0.1:8000/api/eval/token -Method Post -ContentType application/json -Body $body

Connect an MCP client (Streamable HTTP) to `/mcp` with header `Authorization: Bearer <token>`.
Web test login: use "Sign up" with any email and an 8+ character password.
Automated client check: `python scripts/mcp_check.py`.

Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order` (needs the confirmation id), `track_order`, `cancel_order`.

## Tests and evaluation
    cd backend; python -m pytest -q
    python scripts/evals.py --limit 25

Results are written to `docs/eval_results.md`. **Not yet run against the real model, so no scores are claimed.**

## Feature status
- Working locally: sign up and log in, search and filters, ETA, cart, orders, tracking, cancellation, MCP, Genie, guardrails.
- Bonus: voice, Hinglish and Indian languages (quality depends on model and browser voices).
- Not built: shared-link group ordering, token-by-token streaming (tool steps do stream), saved address book.

## AI usage log
Built with Claude (Anthropic): planning, code, tests and debugging. I ran and checked it on my machine.

Food photos are illustrations; see `frontend/public/photos/credits.html`.
