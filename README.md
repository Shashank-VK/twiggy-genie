---
title: Twiggy Genie
emoji: 🧞
colorFrom: orange
colorTo: yellow
sdk: gradio
app_file: main.py
pinned: false
---
# Twiggy Genie — order food from any AI assistant, over MCP
Twiggy commerce backend + remote MCP server + Genie chat app, in one FastAPI service.
Seeded from the brief dataset: 120 restaurants, 3,000 dishes (synthetic data). Evals: 40 unique intent texts.

## Live demo
Open the Space URL, set diet/allergens/city/budget, chat: "spicy paneer under 300",
"make it two", "confirm", "confirm", "track my order". Tool calls and live cart are visible.

## MCP server (remote, Streamable HTTP)
- Endpoint: `POST /mcp` (JSON-RPC 2.0: initialize, tools/list, tools/call)
- Auth: `Authorization: Bearer <token>`; get a token:
  `curl -X POST $BASE/api/eval/token -H 'Content-Type: application/json' -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'`
- Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order
  (returns confirmation_id), place_order (requires confirmation_id), track_order, reorder_last.
- MCP Inspector / Cursor: add a Streamable HTTP server with URL `$BASE/mcp` and the
  Authorization header above. Claude Desktop: use an MCP remote bridge (e.g. mcp-remote)
  pointing at `$BASE/mcp` with the same header.
- Errors are typed: {code, message} e.g. allergen_blocked, diet_blocked,
  restaurant_closed, invalid_confirmation, cart_changed.

## Guardrails (in code, not prompt)
Allergen/diet/BUDGET hard blocks in add/preview/place (over-budget cart total is rejected
with budget_exceeded, cart unchanged); closed-restaurant block; single-use confirmation_id
bound to user+cart hash; menu text sanitised as data. Genie chat is a DETERMINISTIC
rule-based agent (no LLM in this repo); external AI assistants connect over MCP and hit
the same guardrails.

## Auth & profile
POST /api/auth/signup, /api/auth/login, GET /api/me. Profile: address, diet
(veg/jain/eggetarian/nonveg), allergens, budget. Passwords: PBKDF2 with random per-user
salt (salt$hash). Guest token+profile persist in browser localStorage across reloads.
State (users/tokens/carts/orders/confirmations) persists in SQLite
(TWIGGY_DB_PATH, default data/twiggy.db, gitignored) and survives process restart on the
same disk; single-instance only (ephemeral host filesystems reset it on redeploy).
No secrets in repo; see .env.example.

## Run locally
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt httpx pytest
.venv/bin/python main.py            # http://localhost:7860
.venv/bin/python -m pytest tests -q # 15 tests
.venv/bin/python evals/run_evals.py # writes evals/RESULTS.md
```
## Feature status
M1 auth/profile ✓ · M2 commerce API ✓ · M3 MCP ✓ · M4 Genie multi-turn+confirm ✓ ·
M5 guardrails ✓ (allergen/diet/budget hard blocks) · M6 evals ✓ (40 unique intents: 28 placed, 12 clarified/refused, 0 violations, evals/RESULTS.md) · SQLite persistence ✓ ·
G1 visible tool trace ✓ · G2 reorder usual ✓ · G3 tracking in chat ✓ (poll) ·
Bonus: why-this-dish via safe-dish counts/profile grounding in search results.
## AI usage log
Built with AI coding assistance (Muse) on 27 Dec 2026 from the brief; dataset as provided.
Architecture and trade-offs: ARCHITECTURE.md. Walkthrough prep: WALKTHROUGH.md.
