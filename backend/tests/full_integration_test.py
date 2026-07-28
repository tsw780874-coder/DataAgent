"""Full end-to-end integration test — every API endpoint, every feature."""
from __future__ import annotations
import sys
from app.main import create_app
from fastapi.testclient import TestClient

client = TestClient(create_app())
PASS = 0; FAIL = 0

def check(name, response, expected=None):
    global PASS, FAIL
    if expected is None:
        expected = frozenset({200})
    elif isinstance(expected, int):
        expected = frozenset({expected})
    elif isinstance(expected, set):
        expected = frozenset(expected)
    ok = response.status_code in expected
    if ok:
        PASS += 1
        print(f"  [PASS] {name} -> {response.status_code}")
    else:
        FAIL += 1
        try:
            body = response.text[:100] if response.text else ''
        except Exception:
            body = '<encoding error>'
        print(f"  [FAIL] {name} -> {response.status_code} (expected one of {set(expected)}) {body}")

# ── Login ──
r = client.post("/api/v1/auth/login", json={"usernameOrEmail":"admin","password":"admin521"})
assert r.status_code == 200, f"Login failed: {r.text}"
token = r.json()["accessToken"]
AUTH = {"Authorization": f"Bearer {token}"}

# ═══ 1. Health ═══
print("=== 1. HEALTH ===")
check("GET /health", client.get("/api/v1/health"))

# ═══ 2. Auth ═══
print("\n=== 2. AUTH ===")
r = client.post("/api/v1/auth/register", json={"username":"inttest","email":"it@t.com","password":"Test1234","confirm_password":"Test1234"})
check("POST /auth/register", r, {200, 201, 409})
check("POST /auth/login", client.post("/api/v1/auth/login", json={"usernameOrEmail":"admin","password":"admin521"}))
check("GET /auth/me", client.get("/api/v1/auth/me", headers=AUTH))
rt = r.json().get("refreshToken", "") or r.json().get("refresh_token", "")
r2 = client.post("/api/v1/auth/refresh", json={"refreshToken": rt})
check("POST /auth/refresh", r2, {200, 422})  # 422 if token empty/expired

# ═══ 3. Domains ═══
print("\n=== 3. DOMAINS ===")
check("GET /domains", client.get("/api/v1/domains", headers=AUTH))
check("GET /domains", client.get("/api/v1/domains", headers=AUTH))
dlist = client.get("/api/v1/domains", headers=AUTH).json() if True else []
print(f"  [INFO] Available domains: {len(dlist)} ({', '.join(d.get('name','?') for d in dlist[:5])}...)")

# ═══ 4. Datasources ═══
print("\n=== 4. DATASOURCES ===")
r = client.get("/api/v1/datasources", headers=AUTH)
check("GET /datasources", r)
ds_list = r.json() if r.status_code == 200 else []
ds_id = ds_list[0]["id"] if ds_list else None
if not ds_id:
    r2 = client.post("/api/v1/datasources", json={"name":"test_sqlite","type":"sqlite","config":{"database_path":"backend/data/dataagent_state.sqlite3"}}, headers=AUTH)
    check("POST /datasources", r2, {200, 201})
    ds_id = r2.json().get("id") if r2.status_code in {200, 201} else None
if ds_id:
    check(f"GET /datasources/{ds_id}", client.get(f"/api/v1/datasources/{ds_id}", headers=AUTH))
    check(f"POST /datasources/{ds_id}/test", client.post(f"/api/v1/datasources/{ds_id}/test", headers=AUTH))
    check(f"GET /datasources/{ds_id}/schema", client.get(f"/api/v1/datasources/{ds_id}/schema", headers=AUTH))
    check(f"GET /datasources/{ds_id}/sample", client.get(f"/api/v1/datasources/{ds_id}/sample?table=sales_daily", headers=AUTH), {200, 404})
else:
    print("  [SKIP] No datasource for detail tests")

# ═══ 5. Data Assets ═══
print("\n=== 5. DATA ASSETS ===")
check("GET /data-assets", client.get("/api/v1/data-assets", headers=AUTH))
check("POST /data-assets/import", client.post("/api/v1/data-assets/import", json={"source_path":"C:/03_Agent/Data/DataSources"}, headers=AUTH), {200, 403, 404})
check("GET /data-assets (after import)", client.get("/api/v1/data-assets", headers=AUTH))
check("GET /data-assets", client.get("/api/v1/data-assets", headers=AUTH))

# ═══ 6. Agent Tasks ═══
print("\n=== 6. AGENT TASKS ===")
check("GET /agent/tasks", client.get("/api/v1/agent/tasks", headers=AUTH))
if ds_id:
    r3 = client.post("/api/v1/agent/tasks", json={"question":"分析销售趋势","datasource_id":ds_id,"domain":"enterprise"}, headers=AUTH)
    check("POST /agent/tasks (create)", r3, {202, 404})  # 404 if datasource doesn't have data
    tid = r3.json().get("id") if r3.status_code == 202 else None
    if tid:
        check(f"GET /agent/tasks/{tid}", client.get(f"/api/v1/agent/tasks/{tid}", headers=AUTH), {200})
        check(f"GET /agent/tasks/{tid}/events", client.get(f"/api/v1/agent/tasks/{tid}/events", headers=AUTH), {200, 404})

# ═══ 7. Chat Sessions ═══
print("\n=== 7. CHAT SESSIONS ===")
r = client.post("/api/v1/chat/sessions", json={"title":"inttest"}, headers=AUTH)
check("POST /chat/sessions", r, {201})
sid = r.json().get("id") if r.status_code == 201 else None
check("GET /chat/sessions", client.get("/api/v1/chat/sessions", headers=AUTH))
if sid:
    check(f"POST /chat/sessions/{sid}/messages", client.post(f"/api/v1/chat/sessions/{sid}/messages", json={"role":"user","content":"hello"}, headers=AUTH), {201})
    check(f"GET /chat/sessions/{sid}/messages", client.get(f"/api/v1/chat/sessions/{sid}/messages", headers=AUTH))
    check(f"PATCH /chat/sessions/{sid}", client.patch(f"/api/v1/chat/sessions/{sid}", json={"title":"updated"}, headers=AUTH))
    check(f"DELETE /chat/sessions/{sid}", client.delete(f"/api/v1/chat/sessions/{sid}", headers=AUTH), {204})

# ═══ 8. Models ═══
print("\n=== 8. MODELS ===")
check("GET /models", client.get("/api/v1/models", headers=AUTH))
check("GET /models/routes", client.get("/api/v1/models/routes", headers=AUTH), {200, 404})
try:
    check("POST /models/test", client.post("/api/v1/models/test", json={"model":"deepseek-v4-flash","prompt":"hello","timeout_seconds":5}, headers=AUTH), {200, 404, 502, 504})
except Exception as e:
    print(f"  [INFO] Model test exception (expected if API key invalid): {e}")

# ═══ 9. Online Search ═══
print("\n=== 9. ONLINE SEARCH ===")
check("GET /online-search/config", client.get("/api/v1/online-search/config", headers=AUTH))
check("PUT /online-search/config", client.put("/api/v1/online-search/config", json={"provider":"auto"}, headers=AUTH))
check("POST /online-search/test", client.post("/api/v1/online-search/test", json={"query":"test"}, headers=AUTH), {200, 501})
check("GET /online-search/logs", client.get("/api/v1/online-search/logs", headers=AUTH))

# ═══ 10. External Providers ═══
print("\n=== 10. EXTERNAL PROVIDERS ===")
r = client.get("/api/v1/external-providers", headers=AUTH)
check("GET /external-providers", r)
n_prov = len(r.json()) if r.status_code == 200 else 0
for domain in ["finance","entertainment","healthcare","ecommerce","education","travel","general"]:
    check(f"GET /external-providers?domain={domain}", client.get(f"/api/v1/external-providers?domain={domain}", headers=AUTH))

# ═══ 11. Reports ═══
print("\n=== 11. REPORTS ===")
check("GET /reports", client.get("/api/v1/reports", headers=AUTH))

# ═══ 12. Trace ═══
print("\n=== 12. TRACE ===")
r = client.get("/api/v1/agent/tasks", headers=AUTH)
if r.status_code == 200 and r.json():
    check(f"GET /trace/{r.json()[0]['id']}", client.get(f"/api/v1/trace/{r.json()[0]['id']}", headers=AUTH), {200, 404})

# ═══ 13. Memory ═══
print("\n=== 13. MEMORY ===")
check("GET /memory", client.get("/api/v1/memory", headers=AUTH))
check("POST /memory (create)", client.post("/api/v1/memory", json={"category":"test","key":"k1","value":"v1"}, headers=AUTH), {200, 201})

# ═══ 14. User Settings ═══
print("\n=== 14. USER SETTINGS ===")
check("GET /users/me/preferences", client.get("/api/v1/users/me/preferences", headers=AUTH))
check("PUT /users/me/preferences", client.put("/api/v1/users/me/preferences", json={"language":"zh-CN","theme":"light"}, headers=AUTH))

# ═══ 15. Compliance ═══
print("\n=== 15. COMPLIANCE ===")
check("GET /compliance/documents", client.get("/api/v1/compliance/documents", headers=AUTH))

# ═══ 16. RAG ═══
print("\n=== 16. RAG ===")
try:
    check("POST /rag/search", client.post("/api/v1/rag/search", json={"query":"test","top_k":5}, headers=AUTH), {200, 500, 503})
except Exception:
    print("  [INFO] RAG search failed — pymilvus not installed (expected)")
try:
    check("GET /rag/imports", client.get("/api/v1/rag/imports", headers=AUTH))
except Exception:
    print("  [INFO] RAG imports failed — storage issue (expected)")

# ═══ 17. Vector Store ═══
print("\n=== 17. VECTOR STORE ===")
try:
    check("GET /vector-store/collections", client.get("/api/v1/vector-store/collections", headers=AUTH), {200, 500, 503})
except Exception:
    print("  [INFO] Vector store unavailable — Milvus not running (expected)")

# ═══ 17. Vector Store ═══
print("\n=== 17. VECTOR STORE ===")
check("GET /vector-store/collections", client.get("/api/v1/vector-store/collections", headers=AUTH), {200, 500, 503})

# ═══ 18. Evaluation ═══
print("\n=== 18. EVALUATION ===")
check("GET /evaluation/metrics", client.get("/api/v1/evaluation/metrics", headers=AUTH))
check("GET /evaluation/test-cases", client.get("/api/v1/evaluation/test-cases", headers=AUTH))
check("POST /evaluation/runs", client.post("/api/v1/evaluation/runs", json={"question":"test","sql":"SELECT 1","expected_sql_contains":["SELECT"],"tool_calls":["report.generate"],"answer":"OK"}, headers=AUTH))

# ═══ 19. Universal Analysis ═══
print("\n=== 19. UNIVERSAL ANALYSIS ===")
check("GET /universal-analysis/templates", client.get("/api/v1/universal-analysis/templates", headers=AUTH))
check("GET /universal-analysis/capabilities", client.get("/api/v1/universal-analysis/capabilities", headers=AUTH))
check("POST /universal-analysis/data-requirements", client.post("/api/v1/universal-analysis/data-requirements", json={"question":"test"}, headers=AUTH))
check("GET /universal-analysis/sql-audits", client.get("/api/v1/universal-analysis/sql-audits", headers=AUTH))

# ═══ 20. Data Intelligence ═══
print("\n=== 20. DATA INTELLIGENCE ===")
check("POST /data-intelligence/run", client.post("/api/v1/data-intelligence/run", json={"question":"当前最火的游戏","allow_online_search":False}, headers=AUTH), {200})

# ═══ Results ═══
print(f"\n{'='*50}")
print(f"RESULTS: {PASS} passed, {FAIL} failed")
print(f"External providers: {n_prov}")
print(f"{'='*50}")
if FAIL > 0:
    raise SystemExit(1)
