# Architecture
```
External AI (Claude/Cursor/Inspector) --MCP JSON-RPC + Bearer--> POST /mcp --+
Genie web chat (index.html) --------POST /api/chat--------------------------+--> tool layer (app.py)
Eval harness -----------------------POST /api/eval/token -> token ----------+    guardrails in code
                                                                             v
                                              SQLite store (data/twiggy.db): users/tokens/carts/orders/confirmations
                                              seed: data/restaurants.json (120), data/dishes.json (3000)
```
## Data model
User{id,name,email,password_hash,diet,allergens,city,budget,address}; Cart per user {dish_id:qty}
(single restaurant); Order{id,user,items,total,placed_at,restaurant}; Confirmation{id,user,
cart_hash,total,expires,used}.
## Key decisions / trade-offs
- Guardrails in the tool layer, not the prompt: allergen/diet/budget/closed checks run inside
  add_to_cart, preview_order and place_order, so no client (LLM or human) can bypass them.
- Confirmation id lives in code: preview binds it to user + cart hash, 10-min expiry,
  single-use. place_order without it, with a changed cart, or reused, is rejected.
- Per-user isolation: token -> user id; every cart/order/confirmation lookup is scoped to it.
- Menu text is data: descriptions are sanitised (instruction-like sentences stripped) and
  never fed to the agent as instructions; the agent only acts on structured tool results.
- Deterministic Genie agent (NO LLM in this repo; rule-based router) over the same tools;
  external MCP clients bring their own LLM. An LLM could be swapped in behind /api/chat
  without changing guardrails.
- SQLite persistence (stdlib, TWIGGY_DB_PATH): users/tokens/carts/orders/confirmations
  survive process restart on same disk, single-instance; chat session state stays in-memory.
  Swap for Postgres behind the same tool functions for multi-instance production.
  Order lifecycle is an accelerated simulator.
- ETA = dish prep_minutes + haversine travel time (~25 km/h) from restaurant to city centre.
