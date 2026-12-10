import os

import httpx
from mcp.server.fastmcp import FastMCP


BACKEND_URL = os.getenv("GRANTMIND_BACKEND_URL", "http://127.0.0.1:8000")
mcp = FastMCP("Taoyuan GrantMind")


def get_json(path: str, params: dict | None = None):
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{BACKEND_URL}{path}", params=params)
        response.raise_for_status()
        return response.json()


def post_json(path: str, payload: dict):
    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{BACKEND_URL}{path}", json=payload)
        response.raise_for_status()
        return response.json()


@mcp.tool()
def search_grants(query: str = "", department: str = "") -> list:
    """Search current GrantMind records; results may be simulated or unverified."""
    grants = get_json("/api/grants", {"limit": 100})
    if query:
        grants = [row for row in grants if query.lower() in str(row).lower()]
    if department:
        grants = [row for row in grants if department.lower() in str(row.get("issuing_department") or "").lower()]
    return grants


@mcp.tool()
def get_grant_details(grant_id: str) -> dict:
    """Retrieve one grant and any listed source URL; a URL is not proof of verification."""
    return get_json(f"/api/grants/{grant_id}")


@mcp.tool()
def recommend_grants(profile_id: str) -> list:
    """Run the actual GrantMind matching engine for a saved applicant profile."""
    return post_json("/api/matching/recommend", {"profile_id": profile_id})


@mcp.tool()
def get_evaluation_metrics() -> dict:
    """Retrieve database-derived extraction and matching evaluation metrics."""
    return get_json("/api/evaluation/metrics")


@mcp.tool()
def search_government_tenders() -> list:
    """Retrieve tender records from the real local tender model."""
    return get_json("/api/tenders")


if __name__ == "__main__":
    mcp.run(transport="stdio")
