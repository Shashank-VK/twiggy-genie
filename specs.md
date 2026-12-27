# Twiggy Genie — specs (BUILDER-OS, Auto-Mode from AccioJob brief)
Deadline: 27 Dec 2026 23:59 IST. Live until 31 Jan 2027.
## Features (UPHILL first)
F1 Guardrails in code: allergen/diet hard block, budget warn, closed restaurant, injection-as-data.
F2 MCP Streamable HTTP JSON-RPC: initialize/tools/list/tools/call, bearer per-user, exact 8 tools, typed errors.
F3 Eval contract: POST /api/eval/token {diet,allergens,city,budget} -> {token}.
F4 Confirmation flow: preview_order -> confirmation_id bound to user+cart hash, single-use, expiry; place_order requires it.
F5 Commerce: search filters+ETA, menu, cart qty edits, order lifecycle simulator, reorder.
F6 Auth/profile: signup/login, address/diet/allergens/budget, per-user isolation.
F7 Genie chat UI: multi-turn edits, clarifying question, explicit confirm, visible tool trace, live cart panel.
F8 Evals: >=25 intents end-to-end, success/violations/avg turns, committed results.
Verify: pytest green + live real action (eval token -> MCP order flow) on deployed URL.

## Hardening v2 (27 Dec, after Gemini attack verified)
F10 Budget HARD block in guardrail_check(prospective)/preview/place: budget_exceeded, no mutation on reject.
F11 SQLite persistence users/tokens/carts/orders/confirmations (TWIGGY_DB_PATH, default data/twiggy.db gitignored), single-instance; chat sessions in-memory.
F12 Evals: 40 UNIQUE intent texts, rerun, honest numbers.
F13 Random per-user PBKDF2 salt (salt$hash), legacy static-salt verify.
F14 Guest token+profile in localStorage, stale token cleared.
Keep: exact 8 MCP tools, single-use confirmation_id, CORS.
