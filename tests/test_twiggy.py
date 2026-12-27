import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("TWIGGY_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="twiggy-test-"), "test.db"))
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
    h = token({"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1000})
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

def test_budget_hard_block_add():
    h = token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 10})
    menu = call(h, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    dish = menu["dishes"][0]
    r = call(h, "add_to_cart", {"dish_id": dish["id"], "qty": 1})
    assert r["isError"] is True
    cart = call(h, "view_cart")["structuredContent"]
    assert cart["items"] == []

def test_budget_lowered_after_add():
    h = token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000})
    menu = call(h, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    dish = menu["dishes"][0]
    call(h, "add_to_cart", {"dish_id": dish["id"], "qty": 1})
    from app import auth
    user = auth(h["Authorization"])
    user["budget"] = 10
    r_prev = call(h, "preview_order")
    assert r_prev["isError"] is True and "budget_exceeded" in r_prev["content"][0]["text"]
    user["budget"] = 1000
    prev = call(h, "preview_order")["structuredContent"]
    user["budget"] = 10
    r_place = call(h, "place_order", {"confirmation_id": prev["confirmation_id"]})
    assert r_place["isError"] is True and "budget_exceeded" in r_place["content"][0]["text"]
    user["budget"] = 1000

def test_sqlite_persistence_reload():
    h = token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000})
    menu = call(h, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    dish = menu["dishes"][0]
    call(h, "add_to_cart", {"dish_id": dish["id"], "qty": 1})
    prev = call(h, "preview_order")["structuredContent"]
    out = call(h, "place_order", {"confirmation_id": prev["confirmation_id"]})["structuredContent"]
    
    from app import reload_state, users, tokens, carts, orders, confirmations
    reload_state()
    assert out["order_id"] in orders
    assert confirmations[prev["confirmation_id"]]["used"] is True
    # token + user survive reload; replaying confirmation still blocked
    assert call(h, "track_order", {"order_id": out["order_id"]})["isError"] is False
    assert call(h, "place_order", {"confirmation_id": prev["confirmation_id"]})["isError"] is True
    # cart survives reload too
    menu2 = call(h, "get_menu", {"restaurant_id": "R001"})["structuredContent"]
    call(h, "add_to_cart", {"dish_id": menu2["dishes"][0]["id"], "qty": 1})
    reload_state()
    assert call(h, "view_cart")["structuredContent"]["items"]

def test_salt_uniqueness_and_auth():
    import uuid
    uid = uuid.uuid4().hex[:8]
    email1 = f"alice_{uid}@example.com"
    email2 = f"bob_{uid}@example.com"
    r1 = c.post("/api/auth/signup", json={"name": "AliceTest", "email": email1, "password": "pass123", "diet": "veg", "city": "Bengaluru"})
    assert r1.status_code == 200, r1.text
    r2 = c.post("/api/auth/signup", json={"name": "BobTest", "email": email2, "password": "pass123", "diet": "veg", "city": "Bengaluru"})
    assert r2.status_code == 200, r2.text
    
    from app import users
    u_alice = next(u for u in users.values() if u.get("email") == email1)
    u_bob = next(u for u in users.values() if u.get("email") == email2)
    assert u_alice["password_hash"] != u_bob["password_hash"]
    
    rl = c.post("/api/auth/login", json={"email": email1, "password": "pass123"})
    assert rl.status_code == 200
    assert "token" in rl.json()
    
    rw = c.post("/api/auth/login", json={"email": email1, "password": "wrongpassword"})
    assert rw.status_code == 400

def test_local_storage_strings_in_index():
    index_path = os.path.join(os.path.dirname(__file__), "../index.html")
    content = open(index_path).read()
    assert "twiggy_token" in content
    assert "twiggy_profile" in content
    assert "localStorage.getItem('twiggy_token')" in content
    assert "localStorage.setItem('twiggy_token'" in content

def test_cors_preflight_mcp():
    r = c.options("/mcp", headers={"Origin": "https://example.com",
                                    "Access-Control-Request-Method": "POST"})
    assert r.status_code in (200, 204)
    assert r.headers.get("access-control-allow-origin") == "*"

def test_intents_40_unique():
    import json
    intents = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "intents.json")))
    assert len(intents) == 40
    assert len({i["text"].strip().lower() for i in intents}) == 40
    assert len({i["id"] for i in intents}) == 40
