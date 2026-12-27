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
Test login: `demo@twiggy.app` / `demo12345` (public demo account, created by the seed script).
Automated client check: `python scripts/mcp_check.py`. MCP Inspector: `npx @modelcontextprotocol/inspector`, transport Streamable HTTP, URL `/mcp`, same header.

Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order` (needs the confirmation id), `track_order`, `cancel_order`.

## Tests and evaluation
    cd backend; python -m pytest -q
    python scripts/evals.py --limit 25

Results are written to `docs/eval_results.md` and copied below by the script.

<!-- evals -->
Run 27 Dec 2026 13:11 on 32 intents.

- Task success: 28/32
- Constraint violations: 0
- Model or server errors: 0
- Average tool calls: 1.3
- Average latency per intent: 1.4 s
- Estimated LLM cost: $0.0201 ($0.15/M input, $0.6/M output)
Full table: docs/eval_results.md
<!-- /evals -->

## Feature status
- Working locally: sign up and log in, search and filters, ETA, cart, orders, tracking, cancellation, MCP, Genie, guardrails.
- Bonus: voice, Hinglish and Indian languages (quality depends on model and browser voices).
- Group ordering by shared link, also through Genie. Streaming replies and a live cart in the chat.
- Not built: multiple saved addresses, weather suggestions.

## AI usage log
Built with Claude (Anthropic): planning, code, tests and debugging. I ran and checked it on my machine.

Food photos are illustrations; see `frontend/public/photos/credits.html`.
