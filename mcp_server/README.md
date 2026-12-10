# GrantMind MCP Server

The MCP server exposes tools backed by the running FastAPI backend.

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
set GRANTMIND_BACKEND_URL=http://127.0.0.1:8000
python mcp_server/server.py
```

Available tools:

- `search_grants`
- `get_grant_details`
- `recommend_grants`
- `get_evaluation_metrics`
- `search_government_tenders`
