"""Routes: auth, eval token, MCP Streamable HTTP, Genie chat, UI."""
import hashlib, hmac, json, os, secrets
from fastapi import Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from app import TOOLS, ToolError, app, auth, call_tool, issue_token, new_user, users
from agent import run_agent

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"],
                   expose_headers=["Mcp-Session-Id", "MCP-Protocol-Version"])

sessions = {}


def pw_hash(pw):
    salt = secrets.token_bytes(16)
    salt_hex = salt.hex()
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 60_000).hex()
    return f"{salt_hex}${h}"


def pw_verify(pw, stored):
    if not stored:
        return False
    if "$" in stored:
        try:
            salt_hex, hash_hex = stored.split("$", 1)
            salt = bytes.fromhex(salt_hex)
            h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 60_000).hex()
            return hmac.compare_digest(h, hash_hex)
        except Exception:
            return False
    else:
        legacy_hash = hashlib.pbkdf2_hmac("sha256", pw.encode(), b"twiggy", 60_000).hex()
        return hmac.compare_digest(legacy_hash, stored)


@app.exception_handler(ToolError)
async def tool_error_handler(_, e):
    status = 401 if e.code == "unauthorized" else 400
    return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=status)


@app.post("/api/eval/token")
async def eval_token(req: Request):
    profile = await req.json()
    user, token = new_user(profile)
    return {"token": token, "user": {k: user[k] for k in
            ("id", "diet", "allergens", "city", "budget")}}


@app.post("/api/auth/signup")
async def signup(req: Request):
    body = await req.json()
    if any(u.get("email") == body.get("email") for u in users.values()):
        raise ToolError("email_exists", "Account exists. Log in instead.")
    body["password_hash"] = pw_hash(body.pop("password", ""))
    user, token = new_user(body)
    return {"token": token, "user": {"id": user["id"], "name": user["name"],
            "diet": user["diet"], "allergens": user["allergens"],
            "city": user["city"], "budget": user["budget"], "address": user["address"]}}


@app.post("/api/auth/login")
async def login(req: Request):
    body = await req.json()
    for u in users.values():
        if u.get("email") == body.get("email") and u.get("password_hash") and \
                pw_verify(body.get("password", ""), u.get("password_hash")):
            token = issue_token(u["id"])
            return {"token": token, "user": {"id": u["id"], "name": u["name"],
                    "diet": u["diet"], "allergens": u["allergens"], "city": u["city"],
                    "budget": u["budget"], "address": u["address"]}}
    raise ToolError("invalid_login", "Wrong email or password.")


@app.get("/api/me")
async def me(authorization: str = Header(None)):
    u = auth(authorization)
    return {k: u[k] for k in ("id", "name", "diet", "allergens", "city", "budget", "address")}


@app.post("/api/chat")
async def chat(req: Request, authorization: str = Header(None)):
    user = auth(authorization)
    body = await req.json()
    state = sessions.setdefault(user["id"], {})
    return run_agent(user, body.get("message", ""), state)


def tool_schemas():
    out = []
    for name, spec in TOOLS.items():
        props, required = spec[2], (spec[3] if len(spec) > 3 else [])
        out.append({"name": name, "description": spec[1],
                    "inputSchema": {"type": "object", "properties": props,
                                    "required": required}})
    return out


@app.get("/mcp")
async def mcp_info():
    return {"server": "twiggy-genie", "transport": "streamable-http",
            "protocol": "JSON-RPC 2.0 over POST /mcp",
            "auth": "Bearer token from POST /api/eval/token or login",
            "tools": [t["name"] for t in tool_schemas()]}


@app.options("/mcp")
async def mcp_options():
    return {}


@app.post("/mcp")
async def mcp(req: Request, authorization: str = Header(None)):
    body = await req.json()
    mid, method, params = body.get("id"), body.get("method"), body.get("params") or {}

    def result(payload):
        return {"jsonrpc": "2.0", "id": mid, "result": payload}

    def rpc_error(code, message, data=None):
        return JSONResponse({"jsonrpc": "2.0", "id": mid,
                             "error": {"code": code, "message": message, "data": data}})

    if method == "initialize":
        return result({"protocolVersion": params.get("protocolVersion", "2025-03-26"),
                       "capabilities": {"tools": {}},
                       "serverInfo": {"name": "twiggy-genie", "version": "1.0.0"}})
    if method in ("notifications/initialized", "ping"):
        return result({})
    try:
        user = auth(authorization)
    except ToolError as e:
        return rpc_error(-32001, e.message, {"code": e.code})
    if method == "tools/list":
        return result({"tools": tool_schemas()})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        try:
            out = call_tool(user, name, args)
            return result({"content": [{"type": "text", "text": json.dumps(out)}],
                           "structuredContent": out, "isError": False})
        except ToolError as e:
            return result({"content": [{"type": "text",
                            "text": json.dumps({"code": e.code, "message": e.message})}],
                           "isError": True})
    return rpc_error(-32601, f"Method not found: {method}")


@app.get("/health")
async def health():
    return {"ok": True, "tools": list(TOOLS)}


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML


HTML = open(os.path.join(os.path.dirname(__file__), "index.html")).read() \
    if os.path.exists(os.path.join(os.path.dirname(__file__), "index.html")) else "<h1>Twiggy Genie</h1>"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
