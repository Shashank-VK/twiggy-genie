"""Genie agent: deterministic natural-language ordering over the same MCP tools.

No LLM key needed to demo; every action goes through call_tool so guardrails
in the tool layer apply identically to Genie and external MCP clients.
"""
import re
from app import DISHES, RESTAURANTS, ToolError, call_tool, cart_view, diet_ok

CUISINES = sorted({r["cuisine"] for r in RESTAURANTS.values()}, key=len, reverse=True)
DISH_WORDS = ["dosa", "biryani", "paneer", "pizza", "burger", "pasta", "noodles", "momos",
              "idli", "vada", "thali", "curry", "kebab", "sandwich", "salad", "soup",
              "fried rice", "manchurian", "chaat", "samosa", "paratha", "roti", "dal",
              "chicken", "prawn", "fish", "egg", "mushroom", "aloo", "masala"]


def find_dish(user, text, max_price=None, spicy=False):
    words = [w for w in DISH_WORDS if w in text]
    best = None
    for d in DISHES.values():
        r = RESTAURANTS[d["restaurant_id"]]
        if r["city"] != user["city"] or not r["is_open"]:
            continue
        if not diet_ok(user, d):
            continue
        if [a for a in d["allergens"] if a.lower() in user["allergens"]]:
            continue
        if max_price and d["price"] > max_price:
            continue
        score = sum(3 for w in words if w in d["name"].lower())
        score += sum(2 for c in CUISINES if c.lower() in text and c == r["cuisine"])
        if spicy and d["spice_level"] >= 4:
            score += 2
        if "jain" in text and d["jain_friendly"]:
            score += 2
        score += d["rating"] / 10
        if best is None or score > best[0]:
            best = (score, d)
    return best[1] if best and best[0] > 0.5 else None


def run_agent(user, message, state):
    """state: dict kept per user session {pending_confirmation, last_dish}"""
    text = message.lower().strip()
    trace = []

    def tool(name, **args):
        try:
            out = call_tool(user, name, args)
            trace.append({"tool": name, "args": args, "ok": True})
            return out
        except ToolError as e:
            trace.append({"tool": name, "args": args, "ok": False, "error": e.code})
            raise

    def reply(msg, **extra):
        return {"reply": msg, "tool_trace": trace, "cart": cart_view(user), **extra}

    try:
        if re.search(r"\b(track|where is my order|status)\b", text):
            o = tool("track_order")
            return reply(f"Your order {o['order_id']} from {o['restaurant']} is "
                         f"**{o['status'].replace('_', ' ')}** (Rs {o['total']}).")
        if "reorder" in text or "usual" in text or "same again" in text:
            out = tool("reorder_last")
            state["pending"] = None
            return reply(f"Added your usual back: {', '.join(out['added']) or 'nothing'}."
                         + (f" Skipped: {out['skipped']}" if out["skipped"] else "")
                         + " Say 'confirm' after I preview, or edit the cart.")
        if text in ("confirm", "yes", "place order", "yes confirm", "confirm order"):
            if not state.get("pending"):
                prev = tool("preview_order")
                state["pending"] = prev["confirmation_id"]
                s = prev["summary"]
                lines = ", ".join(f"{i['qty']}x {i['name']}" for i in s["items"])
                warn = s.get("budget_warning", "")
                return reply(f"Preview: {lines}. Total Rs {s['total']}. {warn} "
                             "Reply 'confirm' to place this order, or tell me what to change.",
                             confirmation_id=prev["confirmation_id"])
            out = tool("place_order", confirmation_id=state.pop("pending"))
            return reply(f"Order placed! {out['order_id']} from {out['restaurant']}, "
                         f"Rs {out['total']}. Ask me to track it anytime.", order=out)
        if re.search(r"make it (two|2|three|3)|double", text):
            cart = cart_view(user)
            if not cart["items"]:
                return reply("Your cart is empty, so there is nothing to double. "
                             "What would you like to order?")
            item = cart["items"][-1]
            target = 3 if re.search(r"three|3", text) else 2
            if target > item["qty"]:
                tool("add_to_cart", dish_id=item["dish_id"], qty=target - item["qty"])
            state["pending"] = None
            return reply(f"Done, {target}x {item['name']}. Cart total "
                         f"Rs {cart_view(user)['total']}. Say 'confirm' to preview.")
        swap = re.search(r"swap .*?for (\w+)|replace .*?with (\w+)", text)
        if swap:
            want = swap.group(1) or swap.group(2)
            cart = cart_view(user)
            if cart["items"]:
                from app import carts
                carts[user["id"]].pop(cart["items"][-1]["dish_id"], None)
            dish = find_dish(user, want)
            if not dish:
                return reply(f"I could not find a safe {want} dish for your profile in "
                             f"{user['city']}. Try another dish?")
            tool("add_to_cart", dish_id=dish["id"], qty=1)
            state["pending"] = None
            return reply(f"Swapped to {dish['name']} (Rs {dish['price']}) from "
                         f"{RESTAURANTS[dish['restaurant_id']]['name']}. Say 'confirm' to preview.")
        if re.search(r"\b(something|anything) (nice|tasty|good)\b", text) or text in ("hi", "hello", "hey"):
            return reply("Happy to help! What are you craving: a cuisine (North Indian, "
                         "Chinese, South Indian), a dish (biryani, dosa, paneer), "
                         "and any budget? I already respect your diet and allergens.")
        budget_m = re.search(r"under (?:rs\.? ?)?(\d+)", text)
        max_price = int(budget_m.group(1)) if budget_m else user["budget"]
        cuisine = next((c for c in CUISINES if c.lower() in text), None)
        if "search" in text or "restaurants" in text:
            out = tool("search_restaurants", cuisine=cuisine, query="",
                       max_price=max_price, limit=5)
            names = "; ".join(f"{r['name']} ({r['cuisine']}, {r['rating']}*, "
                              f"~{r['eta_minutes']} min)" for r in out["restaurants"] if r["is_open"])
            return reply(f"Open near you in {user['city']}: {names or 'none found'}. "
                         "Tell me a dish and I will add the best safe match.")
        dish = find_dish(user, text, max_price=max_price,
                         spicy="spicy" in text)
        if not dish:
            return reply("I could not find a dish that is safe for your diet/allergens"
                         + (f" under Rs {max_price}" if max_price else "")
                         + f" in {user['city']}. Try a cuisine or raise the budget?")
        qty_m = re.search(r"\b(\d+)\s*(x|plates?|portions?)?\b", text)
        qty = min(int(qty_m.group(1)), 10) if qty_m and int(qty_m.group(1)) < 100 else 1
        tool("search_restaurants", cuisine=cuisine, limit=3)
        tool("get_menu", restaurant_id=dish["restaurant_id"])
        out = tool("add_to_cart", dish_id=dish["id"], qty=qty)
        state["pending"] = None
        warn = out["cart"].get("budget_warning", "")
        return reply(f"Added {qty}x {dish['name']} (Rs {dish['price']}) from "
                     f"{RESTAURANTS[dish['restaurant_id']]['name']}. "
                     f"Cart total Rs {out['cart']['total']}. {warn} "
                     "Say 'make it two', ask to swap, or 'confirm' to preview the order.")
    except ToolError as e:
        return reply(f"I can't do that: {e.message}", error=e.code)
