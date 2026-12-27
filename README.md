# Twiggy Genie

Order food on the web, by talking to Genie, or from any MCP client.

- Website: https://twiggy-ai-assistance-for-food-ordering.pages.dev
- API: https://twiggy-ai-assistance-for-food-ordering.onrender.com
- MCP: https://twiggy-ai-assistance-for-food-ordering.onrender.com/mcp

The backend runs on a free plan. After an idle spell the first request can take about a minute.

## Test login
Email `demo@twiggy.app`, password `demo12345` (public demo account).

## Built with
React, TypeScript, Vite and Tailwind. FastAPI, SQLAlchemy and PostgreSQL. The official MCP Python SDK. Groq for the model. Cloudflare Pages, Render and Neon.

## Setup (Windows PowerShell)
Needs Python 3.12, Node 24 and PostgreSQL 17. Create a database called `twiggy`, copy `.env.example` to `.env`, then add `DATABASE_URL` and `GROQ_API_KEY`.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt
    cd backend
    ..\.venv\Scripts\python -m alembic upgrade head
    ..\.venv\Scripts\python ..\scripts\seed.py
    ..\.venv\Scripts\python -m uvicorn app.main:app --reload

In a second terminal: `cd frontend`, `npm.cmd install`, `npm.cmd run dev`, then open http://localhost:5173.

## Get a test token
    $api = "https://twiggy-ai-assistance-for-food-ordering.onrender.com"
    $body = '{"profile":{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}}'
    $t = (Invoke-RestMethod -Method Post "$api/api/eval/token" -ContentType application/json -Body $body).token

Diet is `veg`, `jain`, `eggetarian` or `nonveg`.

## Use it over MCP
Streamable HTTP with the header `Authorization: Bearer <token>`.

    npx @modelcontextprotocol/inspector --cli "$api/mcp" --transport http --header "Authorization: Bearer $t" --method tools/list

Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.

## Tests and evals
    cd backend; ..\.venv\Scripts\python -m pytest -q
    cd ..; .\.venv\Scripts\python scripts\evals.py --limit 25 --pause 30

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

## Features
| Feature | Status |
|---|---|
| Signup, login, profile, one delivery address | Working |
| Search, menus, cart, ordering, tracking, cancel with reason | Working |
| MCP server with eight tools | Working |
| Genie chat with visible tool steps and live cart | Working |
| Allergy, diet and confirmation rules in code | Working |
| Favourites and past-order suggestions | Working |
| Voice and Indian languages (bonus) | Depends on browser and microphone |
| Group orders by shared link (bonus) | Working |
| Time-of-day suggestions (bonus) | Basic: the time is given to the model |
| Weather suggestions, wake word, several saved addresses | Not built |

## Limits
- Order status is simulated from the time the order was placed.
- The free model has daily and per-minute limits.
- Delivery time is an estimate from the city centre.
- Photos are from Wikimedia Commons and only illustrate. They are not of the listed restaurants. See `/image_credits.json` and `/photos/credits.html`.

## AI usage log
I used Claude as a development assistant to help with code generation, debugging, test creation and documentation. I was responsible for understanding the problem statement, planning the project features, defining the requirements, guiding the implementation, integrating the components, testing the application, identifying issues and verifying the results. I also reviewed the generated code and worked through the deployment process to bring the project together.
