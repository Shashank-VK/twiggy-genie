import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fastapi.testclient import TestClient
from main import app
c = TestClient(app)

def token(profile=None):
    r = c.post("/api/eval/token", json=profile or
               {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}

def mcp(h, method, params=None):
    r = c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert r.status_code == 200, r.text
    return r.json()

def call(h, name, args=None):
    return mcp(h, "tools/call", {"name": name, "arguments": args or {}})["result"]

def test_eval_token_and_tools_list():
    h = token()
    names = [t["name"] for t in mcp(h, "tools/list")["result"]["tools"]]
    assert names == ["search_restaurants", "get_menu", "add_to_cart", "view_cart",
                     "preview_order", "place_order", "track_order", "reorder_last"]

def test_full_order_flow():
    h = token()
    menu = call(h, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    dish = menu["dishes"][0]
    assert call(h, "add_to_cart", {"dish_id": dish["id"], "qty": 1})["isError"] is False
    prev = call(h, "preview_order")["structuredContent"]
    out = call(h, "place_order", {"confirmation_id": prev["confirmation_id"]})["structuredContent"]
    assert out["status"] == "placed"
    # confirmation single-use
    assert call(h, "place_order", {"confirmation_id": prev["confirmation_id"]})["isError"] is True
    track = call(h, "track_order", {"order_id": out["order_id"]})["structuredContent"]
    assert track["status"] in track["lifecycle"]
    re = call(h, "reorder_last")["structuredContent"]
    assert re["added"]

def test_place_without_confirmation_blocked():
    h = token()
    assert call(h, "place_order", {"confirmation_id": "cfm_fake"})["isError"] is True

def test_allergen_and_diet_blocked():
    from app import DISHES
    peanut = next(d for d in DISHES.values() if "peanut" in d["allergens"])
    h = token({"diet": "nonveg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 5000})
    r = call(h, "add_to_cart", {"dish_id": peanut["id"]})
    assert r["isError"] is True and "allergen_blocked" in r["content"][0]["text"]
    nonveg = next(d for d in DISHES.values() if d["veg_type"] == "nonveg")
    h2 = token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000})
    r2 = call(h2, "add_to_cart", {"dish_id": nonveg["id"]})
    assert r2["isError"] is True and "diet_blocked" in r2["content"][0]["text"]

def test_per_user_isolation():
    h1, h2 = token(), token()
    menu = call(h1, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    call(h1, "add_to_cart", {"dish_id": menu["dishes"][0]["id"]})
    assert call(h2, "view_cart")["structuredContent"]["items"] == []

def test_unauthorized():
    r = mcp({}, "tools/list")
    assert "error" in r

def test_chat_order_and_confirm():
    h = token()
    r = c.post("/api/chat", headers=h, json={"message": "spicy paneer under 400"}).json()
    assert r["cart"]["items"], r
    r = c.post("/api/chat", headers=h, json={"message": "make it two"}).json()
    assert r["cart"]["items"][-1]["qty"] == 2
    r = c.post("/api/chat", headers=h, json={"message": "confirm"}).json()
    assert "Preview" in r["reply"]
    r = c.post("/api/chat", headers=h, json={"message": "confirm"}).json()
    assert "Order placed" in r["reply"], r

def test_search_filters():
    h = token()
    out = call(h, "search_restaurants", {"cuisine": "South Indian", "limit": 5})["structuredContent"]
    assert out["restaurants"] and all("eta_minutes" in r for r in out["restaurants"])
