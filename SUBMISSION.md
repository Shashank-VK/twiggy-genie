# Twiggy Genie — submission draft

> Deadline in the brief: **Sun 27 Dec, 11:59 PM IST** (dashboard/submission
> form; the public rules page said 26 Dec — submit as early as possible).
> Links lock once you submit. Live link must work without you, in incognito,
> and stay up until 31 Jan.

## Links (fill in before submitting)

- GitHub repository (public, created after 21 Dec 12:00 AM): `[REPO_LINK]`
- Live link: `[LIVE_LINK]`

## What you built, in 3 lines (paste exactly this — 464 / 600 characters)

```
Twiggy Genie lets any AI assistant order food safely over MCP: it searches 120 restaurants and 3,000 dishes, builds a cart, and places an order only after explicit confirmation.
Built as one FastAPI service with a Streamable HTTP MCP server (8 typed tools), per-user auth, code-enforced allergen/diet/budget guardrails, prompt-injection defence, and a Genie chat with visible tool calls.
Next: preference memory, live tracking in chat, and Hinglish voice ordering.
```

Line 1 = what it does. Line 2 = how it is built. Line 3 = what next.
That is exactly what the form asks for, and the AI interview starts from
this text — so only keep claims that are true on the live link. If the
stack or a feature differs in the final build, edit line 2 and recount
(must stay ≤ 600 characters including line breaks).

## Pre-submit checklist (from the brief)

- [ ] Repo is public, with README.md and ARCHITECTURE.md
- [ ] README: setup, `.env.example`, test logins, eval-token route,
      feature status, AI usage log, eval results table
- [ ] ARCHITECTURE.md: diagram, data model, trade-offs
- [ ] No secrets in the repo or its history
- [ ] Live link works in an incognito window — real order placed end to
      end online (search → add → preview → place → track), not just a
      page load
- [ ] Required contract exact: `POST /api/eval/token` returns `{token}`;
      MCP tools exactly `search_restaurants`, `get_menu`, `add_to_cart`,
      `view_cart`, `preview_order`, `place_order`, `track_order`,
      `reorder_last`
- [ ] Confirmation gate tested live: `place_order` without preview fails
- [ ] Allergen trap tested live: allergen dish is blocked in code
- [ ] Checkbox on the form: "My repo is public and has a README.md and
      ARCHITECTURE.md. I built this myself and understand every line."
- [ ] Walkthrough prep: see `WALKTHROUGH.md` in this folder
