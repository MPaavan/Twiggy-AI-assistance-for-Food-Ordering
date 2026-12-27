# Architecture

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
