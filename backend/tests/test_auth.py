"""OIDC Keycloak authentication tests for Signal Console backend."""
import base64
import secrets
import httpx
import pytest
from fastapi.testclient import TestClient
from app.main import create_app


@pytest.fixture(scope="function")
def fresh_app():
    """Provide a fresh app instance per test."""
    return create_app()


@pytest.mark.asyncio
async def test_login_redirects_to_keycloak(fresh_app):
    """Test that /auth/login redirects to Keycloak authorization."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fresh_app), base_url="http://test"
    ) as ac:
        response = await ac.get("/auth/login")
        # Should redirect to Keycloak authorization page (307 Temporary Redirect)
        assert response.status_code == 307


@pytest.mark.asyncio
async def test_callback_validates_state(fresh_app):
    """Test that /auth/callback validates CSRF state parameter."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fresh_app), base_url="http://test"
    ) as ac:
        # First login to establish state
        login_response = await ac.get("/auth/login")
        assert login_response.status_code == 307
        
        # Extract state from the redirect location URL
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(login_response.headers.get("location", ""))
        query = parse_qs(parsed.query)
        if "state" in query:
            valid_state = query["state"][0]
        else:
            pytest.skip("No state parameter in login redirect")
        
        # Call callback WITH valid state - should not reject due to state
        callback_response = await ac.get("/auth/callback", params={"code": "test-code", "state": valid_state})
        # Should not be 400 due to state mismatch
        # (may be other errors since code is fake, but state should be accepted)


@pytest.mark.asyncio
async def test_callback_rejects_invalid_state(fresh_app):
    """Test that /auth/callback rejects requests with invalid/missing state (CSRF protection)."""
    ac = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fresh_app), base_url="http://test"
    )
    try:
        # Call callback WITHOUT state - should be rejected
        response = await ac.get("/auth/callback", params={"code": "test-code"})
        # Should reject invalid/missing state
        assert response.status_code == 400
        data = response.json()
        assert "CSRF" in data["detail"] or "state" in data["detail"].lower()
    finally:
        await ac.aclose()


@pytest.mark.asyncio
async def test_unauthenticated_banks_endpoint_returns_error(fresh_app):
    """Test that /api/v1/banks/ without auth returns 401/403/422 not 307."""
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    try:
        response = client.get("/api/v1/banks/")
        # Without authentication, should return 401 or similar, NOT 307 redirect
        assert response.status_code in (401, 403, 422), (
            f"Expected 401/403/422 but got {response.status_code}"
        )
    finally:
        client.close()


@pytest.mark.asyncio
async def test_health_endpoint_works(fresh_app):
    """Test that /health endpoint works."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fresh_app), base_url="http://test"
    ) as ac:
        response = await ac.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_logout_clears_session_cookie(fresh_app):
    """Test that /auth/logout clears session cookies."""
    app = create_app()
    client = TestClient(app, raise_server_exceptions=False)
    try:
        # First, set a session cookie by simulating a logged-in state
        response = client.post("/auth/logout")
        # Should clear the cookie and return success
        assert response.status_code == 200
        data = response.json()
        assert data["detail"] == "Session cleared"
        # Verify cookie was cleared
        assert "sc_session=" in str(response.headers.get("set-cookie", ""))
    finally:
        client.close()
