# Architecture
```
External AI (Claude/Cursor/Inspector) --MCP JSON-RPC + Bearer--> POST /mcp --+
Genie web chat (index.html) --------POST /api/chat--------------------------+--> tool layer (app.py)
Eval harness -----------------------POST /api/eval/token -> token ----------+    guardrails in code
                                                                             v
                                              in-memory store: users/tokens/carts/orders/confirmations
                                              seed: data/restaurants.json (120), data/dishes.json (3000)
```
## Data model
User{id,name,email,password_hash,diet,allergens,city,budget,address}; Cart per user {dish_id:qty}
(single restaurant); Order{id,user,items,total,placed_at,restaurant}; Confirmation{id,user,
cart_hash,total,expires,used}.
## Key decisions / trade-offs
- Guardrails in the tool layer, not the prompt: allergen/diet/closed checks run inside
  add_to_cart, preview_order and place_order, so no client (LLM or human) can bypass them.
- Confirmation id lives in code: preview binds it to user + cart hash, 10-min expiry,
  single-use. place_order without it, with a changed cart, or reused, is rejected.
- Per-user isolation: token -> user id; every cart/order/confirmation lookup is scoped to it.
- Menu text is data: descriptions are sanitised (instruction-like sentences stripped) and
  never fed to the agent as instructions; the agent only acts on structured tool results.
- Deterministic Genie agent (no LLM key needed to demo) over the same tools; an LLM can be
  swapped in behind /api/chat without changing guardrails.
- In-memory store: zero-cost single-instance demo; swap for Postgres behind the same tool
  functions for production. Order lifecycle is an accelerated simulator.
- ETA = dish prep_minutes + haversine travel time (~25 km/h) from restaurant to city centre.
