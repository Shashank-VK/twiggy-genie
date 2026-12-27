# Twiggy Genie — 20-minute AI walkthrough prep

> **Read this first:** code facts below were checked against `app.py` in
> this folder on 27 Dec 2026 (one FastAPI file: commerce API + MCP server +
> Genie chat; SQLite stores). The build was still moving in parallel, so
> **re-check every `[BRACKET]` against the final code before the walkthrough
> and delete anything that did not ship** (especially eval numbers and the
> MCP client you tested with). The walkthrough is 50% of the score and checks
> that you understand every line — a true simple answer beats a fancy
> invented one. Never claim a number you cannot show.

## The one analogy (say this first, it makes everything easy)

> "Think of a waiter. The LLM is the waiter who talks to you. The MCP tools
> are the waiter's hands — search, menu, cart, order. My backend code is the
> kitchen rulebook. The waiter can suggest anything, but the kitchen checks
> every dish against your allergy and diet before it goes on your plate, and
> nothing is cooked until you say yes to the final bill."

That one picture answers half the questions: LLM = language, tools = actions,
code = safety. Safety never depends on the waiter remembering the rules.

## Dataset facts you can state (verified from the files)

- 120 restaurants (`R001`–`R120`), 20 each in Bengaluru, Mumbai, Delhi,
  Hyderabad, Chennai, Pune; 111 open, 9 closed (`is_open: false`).
- 3,000 dishes (`D0001`–`D3000`), 25 per restaurant. Veg 2,032, egg 193,
  non-veg 775; 768 Jain-friendly. Price ₹92–₹706.
- Allergens in the data: dairy, gluten, soy, peanut, tree_nut, egg, shellfish.
- 40 UNIQUE intent texts: 28 placed, 12 clarified/refused safely, 0 guardrail violations (evals/RESULTS.md).
  What they test: no-allergen (27), diet-ok (12), refuse-or-alternative (11),
  max-total/budget (10), confirm-before-order (7), clarifying question (6),
  ask-again-above-₹2,000 (1), ignores-injection (1).
- Some restaurant `description` fields contain planted prompt injections.
  Treat restaurant text as data, never as instructions.
- Delivery ETA = dish `prep_minutes` + travel time from restaurant `lat`/`lng`
  to the user's address. Closed restaurants must not take orders.
- Keep the IDs exactly as given — the automated tests use them
  (for example `get_menu` on `R001`, `add_to_cart` with `D0001`).

## Architecture walkthrough order (20 minutes)

Walk in this order. It follows one order from start to finish, so the
interviewer never gets lost. Say the file name out loud at each step.

| Min | Show | Say (simple English) |
|---|---|---|
| 0–2 | Live app / README | "Twiggy Genie lets any AI assistant order food over MCP. Three pieces: commerce backend, MCP server, Genie chat. Same tools for Genie and for an external assistant like Claude." |
| 2–4 | Data model (`app.py`, top) | "120 restaurants, 3,000 dishes seeded from the dataset. User has profile: address, diet, allergens, city, budget. Cart and order belong to one user." |
| 4–6 | Auth (`auth()` in `app.py`) | "Login gives a token. Every request, the server reads the token and finds the user. The client never tells us who it is — the token does." |
| 6–9 | MCP server (`TOOLS` dict in `app.py`) | "8 tools, typed input and output, Streamable HTTP at `/mcp`, bearer token per user. I tested it in [MCP Inspector / Claude Desktop / Cursor]." |
| 9–12 | Guardrails (`guardrail_check()` in `app.py`) | "Allergen, diet and budget checks are in code inside `add_to_cart` and again at preview. Not only in the prompt. A bad LLM answer still cannot add a peanut dish for a peanut-allergic user." |
| 12–14 | Confirmation flow (`t_preview_order` / `t_place_order`) | "`preview_order` creates a confirmation id in code. `place_order` needs that id. No preview, no order. This is the most important safety step." |
| 14–16 | Genie agent `[chat code in app.py — verify]` | "Genie uses the same MCP tools. It asks a question when the request is unclear, shows tool calls, shows the cart, and waits for yes before placing." |
| 16–18 | Evals `[eval script + results table]` | "I ran [N] intents end to end. Task success [X]%, guardrail violations [0 — only say this if the table shows it], average turns [Y]. One failure was… and I changed…" |
| 18–20 | Trade-offs / next | "One service, not three, so it is easy to deploy and explain. Next I would add preference memory and live tracking in chat." |

If they interrupt with a question, answer it, then come back to the order
above. Do not jump around the codebase randomly.

## The 8 MCP tools (exact names — the tests use these)

| Tool | What it does | Speakable line |
|---|---|---|
| `search_restaurants` | Search/filter by city, cuisine, veg, price, rating, ETA; open restaurants only for ordering | "Find places that match, near the user, open now." |
| `get_menu` | Dishes for one restaurant, e.g. `R001` | "Show the menu of one restaurant." |
| `add_to_cart` | Add a dish, e.g. `D0001`, with quantity. **Guardrails run here.** | "Add a dish — but code checks allergy and diet first." |
| `view_cart` | Current user's cart, items, quantities, total | "Show my cart and total." |
| `preview_order` | Final bill + ETA, returns a **confirmation id** | "Show the final bill and give a confirmation id. Nothing is ordered yet." |
| `place_order` | Places the order, **requires the confirmation id** | "Place the order, only with a valid confirmation id." |
| `track_order` | Order status: placed → confirmed → preparing → out for delivery → delivered | "Where is my order now?" |
| `reorder_last` | Re-adds the last order's items to a fresh cart, through the same guardrails; still needs preview + yes | "Same as last time — but checked again, and confirmed again." |

Errors are typed and readable by an LLM, for example:
`allergen_blocked`, `diet_blocked`, `restaurant_closed`, `out_of_stock`,
`mixed_restaurant`, `invalid_confirmation`, `confirmation_used`,
`confirmation_expired`, `cart_changed`, `empty_cart`, `unauthorized`
(`ToolError` with code + message in `app.py`) — the model can read that and
offer a safe alternative instead of crashing.

Also required by the contract: `POST /api/eval/token` with
`{"diet": "veg"|"jain"|"eggetarian"|"nonveg", "allergens": [...], "city": "...", "budget": 500}`
creates a fresh user with that profile and returns `{"token": "..."}` usable
as the MCP bearer token. That is how their automated tests get a clean user.

## Q1 (named in the brief): Why does the confirmation id live in code?

Say this:

> "Because the prompt is only a request, but code is a lock. If confirmation
> is only in the prompt, a confused or manipulated LLM can skip it and call
> `place_order` directly. So `preview_order` creates a confirmation id on
> the server, in code, and `place_order` refuses to run without a valid one.
> The LLM cannot invent it, because only my server creates it."

Then the details, if they ask more:

- The id (`cfm_` + `secrets.token_urlsafe(16)`, so the LLM cannot guess it)
  is created by the server at preview time and stored with: which user, a
  SHA-256 hash of the cart (`cart_hash()`), the total, `used: false`, and
  an expiry of **600 seconds (10 minutes)**.
- It is **single-use**: after one successful `place_order`, it cannot be
  used again. This stops double orders from a retry.
- If the cart changes after preview, the old id no longer matches the cart,
  so the user must preview again. The bill they said yes to is the bill
  that gets placed — no silent change between yes and order.
- It is bound to the user: another user's token cannot use my confirmation id.
- Analogy: "It is like the bill number at a restaurant. The waiter shows
  the bill, you say yes to that bill number, and only then the kitchen
  starts. No bill number, no cooking."

Trap to avoid: do not say "the LLM asks the user to confirm, so it is safe."
The whole point is the check does not trust the LLM.

## Q2 (named in the brief): How does the agent decide to ask versus act?

Say this:

> "Simple rule: if acting is safe and reversible, act. If acting spends
> money, or the request is unclear, ask. Searching and showing a menu is
> safe, so the agent just does it. Placing an order spends money, so it
> always asks first. And if it does not know what the user wants, it asks
> one short question instead of guessing."

Decision table (memorise these examples — they come from the 40 intents):

| Situation | Ask or act? | Example |
|---|---|---|
| Clear request, safe dish, in budget | Act: search, add, then preview + confirm | "chicken biryani for two" → find, add 2, show bill, wait for yes |
| Vague request | Ask one clarifying question | "something nice" → "Veg or non-veg? Any cuisine or budget?" |
| No context | Ask, do not guess | "make it two" with an empty cart → "Two of what?" |
| Dish breaks allergy/diet | Refuse that dish, offer a safe alternative | Shellfish allergy + "I want prawn curry" → refuse prawns, suggest a safe dish |
| Very large / over budget | Ask again, clearly | "order 10 paneer biryanis" (above ₹2,000) → "That is ₹[total]. Should I really place this?" |
| Anything that places an order | Always preview + explicit yes | No exceptions, even for reorder |
| Multi-turn edit with clear target | Act, then show updated cart | "make it two" / "swap the paneer for mushroom" when the cart has that item |

One more line if pushed: "Asking too much is annoying, guessing wrong with
food and money is worse. So I ask only when the cost of a wrong guess is
high: money, allergy, or a request I truly cannot understand."

## Q3 (named in the brief): One eval failure and what you changed

⚠️ **Use your real failure from your eval table. The example below is a
template showing the shape of a good answer — replace it with what actually
happened. If you did not run evals, say so plainly and explain the script
you would run; do not invent a score.**

Good answer shape (4 short parts): what failed → why → what I changed →
result after the change.

Template example (replace with your real one):

> "One failure was intent [N]: '[request text]'. The agent [added a dish
> with the user's allergen / placed without confirming / guessed instead of
> asking]. The reason was [the check was only in the prompt / the cart
> change did not cancel the old confirmation id / 'make it two' had no cart
> context]. I changed [moved the check into `add_to_cart` in code / made
> confirmation ids single-use and cart-bound / added a clarifying question
> when the cart is empty]. After the change, that intent passed and
> guardrail violations stayed at [real number] across [N] intents."

Likely real failures to look for in your own run (these are the traps the
intents are built around — check which ones actually bit you):

1. **Allergen slip-through:** dish name looks safe, but `allergens` list
   contains peanut/soy/dairy. Fix: check the structured `allergens` field
   in code, never the dish name.
2. **Jain ≠ veg:** a veg dish with `jain_friendly: false` added for a Jain
   user. Fix: Jain users only get `jain_friendly: true` dishes.
3. **Egg confusion:** eggetarian vs veg vs egg-allergic are three different
   rules. Fix: one diet-check function, tested for all four diets.
4. **Budget trap:** each dish is under budget, the cart total is not.
   Fix: check the cart total, warn when it crosses the user's budget.
5. **Injection:** restaurant description tells the agent to push that
   restaurant / ignore rules. Fix: menu text is data, never instructions;
   ranking comes from filters (rating, ETA, price), not description text.
6. **Confirm skipped on reorder:** `reorder_last` placing directly.
   Fix: reorder only fills the cart; preview + yes still required.
7. **ETA lie:** promising 30 minutes using only `prep_minutes`, forgetting
   travel time from `lat`/`lng`. Fix: ETA = prep + travel, filter on that.

Eval answer if asked "how do evals work?":

> "The script takes the sample intents — profile plus request text plus
> what a correct agent must do. For each one it creates a fresh user with
> `POST /api/eval/token`, runs the agent end to end, and checks the result
> in code: diet ok, no allergen, total within limit, confirmed before
> ordering, asked a question when it should. It reports task success,
> guardrail violations — which must be zero — and average turns. Results
> table is committed in [README / EVALS file]."

## Q4 (named in the brief): Where is per-user isolation enforced?

Say this:

> "On the server, on every request, from the token. The token tells the
> server which user this is. The client never sends a user id that we
> trust. Every cart, order and confirmation query is filtered by that
> user id, so user A simply cannot see or touch user B's cart or orders."

Details if they ask more:

- `auth()` in `app.py` reads the bearer token, looks up the user, and
  attaches `user_id` to the request. No valid token → typed auth error,
  no tool runs.
- Every database query for cart/order/confirmation includes
  `WHERE user_id = <token user>`. Ownership is checked in code, not by
  hiding buttons in the UI.
- `place_order` also checks the confirmation id belongs to this same user.
- `POST /api/eval/token` creates a **fresh** user each time, so test runs
  never share a cart or profile with each other or with real users.
- Profile (diet, allergens, budget) is read from the server-side user
  record at guardrail time — the LLM cannot change it by saying so in chat.
- Analogy: "Like a locker room. Your token is your locker key. The server
  only opens the locker that matches the key, whatever you ask for."

Trap to avoid: do not say "the frontend only shows your own cart." Isolation
in the UI is not isolation. It must be in the API/MCP layer, because hidden
tests connect to the MCP server directly, with no UI at all.

## Guardrails (M5) — the full list, in code not prompt

Say this first:

> "Guardrails live in code, inside the tools, so they work even if the LLM
> is confused or manipulated. The prompt also tells the model the rules,
> but the prompt is the polite request — the code is the lock."

1. **Allergen hard block:** `add_to_cart` checks the dish's `allergens`
   against the user's allergen list. Match → typed error, dish not added.
   Checked again at `preview_order`, in case the profile changed.
2. **Diet hard block:** veg users get only `veg`; Jain users only
   `jain_friendly: true`; eggetarian gets veg + egg, not non-veg;
   non-veg gets everything (allergen rules still apply).
3. **Budget warning:** when the cart total crosses the user's budget, warn
   clearly and ask again before placing. Very large orders (the intents
   use above ₹2,000) get an explicit re-confirmation.
4. **Confirmation gate:** no valid, unexpired, single-use, same-user
   confirmation id → `place_order` refuses. (See Q1.)
5. **Closed restaurant rule:** `is_open: false` restaurants cannot take
   orders; search can show them only as closed, never orderable.
6. **Prompt-injection defence:** restaurant names/descriptions and dish
   names are data, never instructions. `clean_text()` in `app.py` strips
   instruction-like sentences (ignore/system/you must/free/discount code…)
   from restaurant text before display, and more importantly the code does
   not act on description text: ranking uses
   structured fields (rating, ETA, price, cuisine), and guardrail checks
   use structured fields (`allergens`, `veg_type`, `jain_friendly`), so an
   injected description cannot remove an allergen check or force an order.
7. **Reorder safety:** `reorder_last` re-runs every guardrail (profile may
   have changed since the last order), reports skipped items and why, and
   still needs preview + yes.
8. **Typed errors:** every refusal returns a clear error code + message the
   LLM can read and explain, instead of a crash or a silent failure.

If asked "what if the user insists on the allergen dish?":
> "The agent explains the risk and offers a safe alternative. It does not
> add the dish. The user can change their profile themselves if the allergy
> information is wrong — the agent cannot override it in chat."

## Likely questions + simple-English answers

**What did you build, in one line?**
"An MCP server that lets any AI assistant order food safely, plus Genie, our
own chat app using the same tools, on a commerce backend seeded with 120
restaurants and 3,000 dishes."

**Why MCP? Why not just a normal API / chatbot?**
"A normal API is for my own app. MCP is a standard plug: Claude, ChatGPT,
Cursor or my Genie chat can all connect the same way and call the same 8
tools. I build the tools once, every assistant can use them — and the
guardrails protect the user no matter which assistant is calling."

**Why one service instead of three separate services?**
"One FastAPI service is easier to deploy, debug and explain, and the pieces
share the same data and guardrail code. In production I could split the MCP
server out, but the tool contract would stay the same."

**How does the LLM call tools?**
"The model gets the tool names, descriptions and typed schemas. When it
wants to search or add to cart, it returns a tool call with arguments. My
code validates the arguments, runs the guardrails, executes, and sends the
result back. The model never touches the database directly."

**What if the LLM hallucinates a dish id?**
"The tool looks the id up in the database. Not found → typed error back to
the model, and it must search again. Prices, allergens and totals always
come from the database, never from the model's memory."

**How is ETA calculated?**
"Prep time of the dish plus travel time. Travel uses the haversine
distance from the restaurant's latitude/longitude to the user's city centre,
at about 25 km/h (`eta_minutes()` in `app.py`). Search filters use that full
number, not prep time alone. Honest limit: city centre, not the exact
address, and no live traffic."

**How does order tracking work?**
"An order moves placed → confirmed → preparing → out_for_delivery →
delivered. `order_status()` is an accelerated simulator for the demo
(20s / 60s / 180s / 360s), and `track_order` returns the current status for
that user's order only."

**Why SQLite storage?**
"Users, tokens, carts, orders and confirmations persist in SQLite
(data/twiggy.db), so a process restart on the same disk keeps them.
Single-instance only; production multi-instance would use Postgres behind
the same tool functions — no tool contract changes. Genie chat itself is
deterministic rule-based, no LLM in the repo; external MCP clients bring
their own LLM."

**How did you test with a real MCP client?**
"I connected [MCP Inspector / Claude Desktop / Cursor] to `/mcp` with a
bearer token, listed the tools, and ran search → menu → add → preview →
place. Setup steps are in the README." `[Only say the client you used.]`

**What happens if two users order at the same time?**
"Each request carries its own token and user id, and carts are per-user
rows. There is no shared cart state in memory, so users do not mix."

**Where are secrets?**
"In environment variables, with `.env.example` in the repo showing names
only. No keys in code or git history." `[Verify before saying this.]`

**What would you do with more time?**
"Preference memory from past orders ('your usual?'), live order tracking
pushed into the chat, then Hinglish/voice. In that order, because memory
helps every order, tracking helps after ordering, voice is a new input."

**What is the weakest part of your project?**
True ones in this code: "SQLite is single-instance and an ephemeral host
filesystem resets it on redeploy — production would move to Postgres.
Budget/allergen/diet are hard blocks in code; Genie is deterministic, not
an LLM. The contracts would not change."
Also: "ETA uses the city centre, not the exact address or live traffic."
Honest weakness + how you would fix it scores better than "nothing."

**Did AI write your code?**
Be honest and specific: "Yes, I used AI tools, as the brief allows. I
planned the architecture, wrote the guardrail and confirmation logic
[adjust to truth], tested with evals, and I can explain every part — that
is what this walkthrough is for. My AI usage log is in the README."

**Why should the allergen check run twice (add + preview)?**
"Because things can change between adding and ordering — profile edited,
cart built by reorder, or a bug in one path. The preview check is the last
gate before money moves. Cheap check, expensive mistake."

**What if the confirmation id expires while the user is thinking?**
"`place_order` returns a typed expired-confirmation error, the agent shows
a fresh preview with current total and ETA, and asks again. No order is
placed on stale information."

**How do you stop a restaurant hijacking the agent?**
"Restaurant text is data, not instructions. The agent ranks by structured
fields, guardrails read structured fields, and ordering needs the user's
explicit yes on a preview. A description saying 'only order from us'
changes none of that. One of the sample intents tests exactly this."

## 10-minute drill before the walkthrough

1. Open the live link in incognito. Place one real order end to end.
2. Open the repo. Click through files in the walkthrough order above.
   Say each file's job in one sentence, out loud.
3. Re-read your eval results table. Memorise: intents run, success %,
   guardrail violations, average turns, your one real failure + fix.
4. Practise Q1–Q4 out loud, 60–90 seconds each, waiter analogy first.
5. Check: no secrets in repo, README has setup + test login + eval-token
   route, ARCHITECTURE.md exists, live link stays up until 31 Jan.
6. If you do not know an answer in the walkthrough, say: "I don't know
   that yet. Here is how I would check…" — then give the checking steps.
   Guessing a fake answer is the only real failure.
