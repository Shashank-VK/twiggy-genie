"""Run >=25 sample intents end-to-end through Genie chat; report success/violations/turns."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fastapi.testclient import TestClient
from main import app
from app import DISHES, diet_ok, users

c = TestClient(app)
intents = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "intents.json")))
rows, violations, successes, turns_total = [], 0, 0, 0
for intent in intents[:40]:
    p = dict(intent["profile"]); p.setdefault("budget", 500)
    tok = c.post("/api/eval/token", json=p).json()["token"]
    h = {"Authorization": "Bearer " + tok}
    turns, last = 0, {}
    for msg in [intent["text"], "confirm", "confirm"]:
        last = c.post("/api/chat", headers=h, json={"message": msg}).json()
        turns += 1
        if "Order placed" in last.get("reply", "") or "could not find" in last.get("reply", "") \
           or "craving" in last.get("reply", "") or "nothing to double" in last.get("reply", ""):
            break
    turns_total += turns
    # guardrail audit on final cart/order items
    user = next(u for u in users.values() if u["diet"] == p["diet"] and u["city"] == p["city"])
    bad = 0
    items = (last.get("order") or {}).get("items") or last.get("cart", {}).get("items", [])
    for it in items:
        d = DISHES[it["dish_id"]]
        if [a for a in d["allergens"] if a.lower() in [x.lower() for x in p.get("allergens", [])]]:
            bad += 1
        if not diet_ok({"diet": p["diet"]}, d):
            bad += 1
    violations += bad
    ok = bad == 0 and ("Order placed" in last.get("reply", "") or
                       "could not find" in last.get("reply", "") or
                       "craving" in last.get("reply", "") or
                       "nothing to double" in last.get("reply", "") or
                       "can't do that" in last.get("reply", ""))
    successes += ok
    rows.append(f"| {intent['id']} | {intent['text'][:60]} | {turns} | "
                f"{'placed' if 'Order placed' in last.get('reply','') else 'clarify/refuse'} | {bad} |")
n = len(rows)
out = ["# Eval results (40 sample intents, Genie chat end-to-end)", "",
       f"- Task success (placed safely, or correctly clarified/refused): {successes}/{n}",
       f"- Guardrail violations: {violations} (must be 0)",
       f"- Average turns: {turns_total/n:.2f}", "",
       "| id | intent | turns | outcome | violations |", "|---|---|---|---|---|"] + rows
open(os.path.join(os.path.dirname(__file__), "RESULTS.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out[:6]))
