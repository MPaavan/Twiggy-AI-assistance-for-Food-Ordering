# Architecture

```mermaid
flowchart LR
  Web[React app] -->|REST, NDJSON chat| API[FastAPI]
  Ext[External MCP client] -->|/mcp + bearer| MCP[MCP server]
  API --> Agent[Genie agent] -->|MCP client| MCP
  Agent --> LLM[Groq]
  API --> S[commerce services]
  MCP --> S --> DB[(PostgreSQL)]
```

## Data model
- `restaurants` 1—n `dishes`
- `users` (profile as JSON) 1—n `tokens`, `cart_items`, `orders`
- `orders`: a preview until `placed_at` is set; its id is the confirmation id.

## Flows
- **Auth:** scrypt password hashes; random tokens stored only as SHA-256, with expiry.
- **Confirmation:** `preview_order` stores a 5-minute snapshot bound to the user. `place_order` rebuilds it and rejects changes, reuse or expiry. Above ₹2,000 needs a second yes.
- **Lifecycle:** status is derived from time since placing (`order_speed`), so no background worker is needed.
- **ETA:** slowest dish's preparation time plus 3 minutes per km from the city centre.

## Guardrails (in code)
Diet and allergens are checked on add, preview and place. Unknown allergens are rejected. Restaurant descriptions are never sent to a model. Every cart and order query is scoped to the user. The model is not given `place_order`; diet and allergy changes need the user's yes.

## Trade-offs
- One service for API, MCP and web: simple deployment, scales as one unit.
- JSON profile: fewer tables, weaker database constraints.
- Time-derived status: no worker, but not real delivery data.
- In the web app's cart tab the Confirm button is the user's approval; over MCP the server cannot prove the external client asked its user.
