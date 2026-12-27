"""Writes README.md and ARCHITECTURE.md, keeping your own evaluation results."""
import re
from pathlib import Path

old = Path("README.md").read_text(encoding="utf-8-sig") if Path("README.md").exists() else ""
found = re.search(r"<!-- evals -->.*?<!-- /evals -->", old, re.S)
evals = found[0] if found else "<!-- evals -->\nNot run yet.\n<!-- /evals -->"

readme = """# Twiggy Genie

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
    .\\.venv\\Scripts\\python -m pip install -r backend\\requirements.txt
    cd backend
    ..\\.venv\\Scripts\\python -m alembic upgrade head
    ..\\.venv\\Scripts\\python ..\\scripts\\seed.py
    ..\\.venv\\Scripts\\python -m uvicorn app.main:app --reload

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
    cd backend; ..\\.venv\\Scripts\\python -m pytest -q
    cd ..; .\\.venv\\Scripts\\python scripts\\evals.py --limit 25 --pause 30

""" + evals + """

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
Claude (Anthropic) wrote much of the code, the tests and these documents, and helped with debugging and deployment steps. I chose the features and design, ran and tested the app, reported bugs and deployed it.
"""

architecture = """# Architecture

```mermaid
flowchart LR
  Web[React app] -->|REST| API[FastAPI]
  Web -->|chat stream| Agent[Genie agent]
  Agent -->|MCP client| MCP[MCP server /mcp]
  External[Claude, Cursor, Inspector] -->|Streamable HTTP + bearer| MCP
  API --> Services[commerce.py and groups.py]
  MCP --> Services
  Services --> DB[(PostgreSQL)]
  Agent --> LLM[Groq]
```

REST and MCP call the same functions, so the rules exist once. Genie calls `/mcp` inside the same process with the user's token, like an outside client.

## Files
| File | Job |
|---|---|
| api/routes.py | signup, login, tokens, eval token, profile, favourites, REST |
| services/commerce.py | search, cart, preview, placing, tracking, cancel |
| safety.py | allergen and diet rules |
| mcp_server.py | eight tools and bearer check |
| agent.py | model loop, streaming, the yes step |
| groups.py | group orders, each dish checked against whoever added it |

## Safety
- Allergens, diet and closed restaurants are checked on add, preview and place.
- A confirmation id belongs to one user, matches one cart snapshot, lasts 5 minutes and works once.
- Restaurant descriptions never reach the model or MCP output.
- Genie is not given place_order. The server calls it after the user says yes, twice above Rs 2,000.

## Why the confirmation id is in code
A model can ignore a prompt or be talked around. A database check cannot be.

## Ask or act
Genie searches when the request gives it something to search for, and asks one short question when it does not. If it claims nothing exists without searching, the code makes it search.

## Data model
```mermaid
erDiagram
  restaurants ||--o{ dishes : has
  users ||--o{ tokens : has
  users ||--o{ cart_items : holds
  dishes ||--o{ cart_items : in
  users ||--o{ orders : places
  users ||--o{ groups : hosts
  groups ||--o{ group_items : contains
```
`orders` holds previews and placed orders, with a copy of items and prices.

## Hosting
```mermaid
flowchart LR
  Browser --> Pages[Cloudflare Pages]
  Pages -->|forwards /api and /mcp| Render[Render, FastAPI]
  Render --> Neon[(Neon PostgreSQL)]
  Render --> Groq
```

## Trade-offs
- Order status is worked out from the time placed: no background worker, but only a simulation.
- Random database tokens instead of JWT: easy to revoke, one lookup per request.
- One FastAPI app serves REST, MCP and the agent: simple to deploy, but they scale together.
- The API has no request rate limiting yet.

## Limits
- An outside MCP client can set confirm_high_value itself; the server cannot know what its user said.
- Going over budget is a warning, not a block.
"""

Path("README.md").write_text(readme, encoding="utf-8")
Path("ARCHITECTURE.md").write_text(architecture, encoding="utf-8")
print("DOCS WRITTEN")
