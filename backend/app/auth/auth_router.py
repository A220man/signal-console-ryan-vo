from fastapi import APIRouter, Depends, Request, Response, HTTPException, status
from fastapi.responses import RedirectResponse
import secrets
import base64

from app.core.config import settings
from app.auth.user import User, TokenResponse
from app.auth.token import authorize_url, exchange_code_for_tokens, fetch_user_info
from app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login", include_in_schema=False)
async def login(request: Request, response: Response):
    """Initiate OIDC Keycloak login - redirect to Keycloak authorization page."""
    # Generate CSRF state token
    state = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b'=').decode('ascii')
    # Store state in a cookie for later validation
    redirect_uri = settings.FRONTEND_URL + "/auth/callback"
    auth_url = await authorize_url(redirect_uri=redirect_uri, state=state)
    # Set state cookie (httponly=false so JS can read it for CSRF protection)
    response.set_cookie(
        key="sc_oauth_state",
        value=state,
        httponly=False,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=120,  # short-lived, matches OAuth state timeout
        path="/",
    )
    return RedirectResponse(url=auth_url)


@router.get("/callback", include_in_schema=False)
async def callback(
    request: Request,
    response: Response,
):
    """Handle Keycloak OAuth callback - exchange code for tokens, set session cookies."""
    code = request.query_params.get("code")
    state_from_query = request.query_params.get("state")
    state_from_cookie = request.cookies.get("sc_oauth_state")
    
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code missing",
        )
    
    # Validate state to prevent CSRF
    if not state_from_query or not state_from_cookie or state_from_query != state_from_cookie:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing CSRF state parameter",
        )
    
    # Exchange code for tokens
    tokens = await exchange_code_for_tokens(code=code, redirect_uri=settings.FRONTEND_URL + "/auth/callback")
    
    # Fetch user info using access token
    user = await fetch_user_info(access_token=tokens.access_token)
    
    # Set session cookie
    from datetime import timedelta, timezone
    
    # Session cookie settings
    session_max_age = 86400  # 24 hours
    session_cookie_max_age = session_max_age
    
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=tokens.access_token,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=session_max_age,
        path="/",
    )
    
    # Also set refresh token if present
    if tokens.refresh_token:
        response.set_cookie(
            key=settings.SESSION_COOKIE_NAME,
            value=tokens.refresh_token,
            httponly=True,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite=settings.SESSION_COOKIE_SAMESITE,
            max_age=session_max_age,
            path="/",
        )
    
    # Clear the state cookie
    response.set_cookie(
        key="sc_oauth_state",
        value="",
        httponly=False,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=0,
        path="/",
    )
    
    # Redirect to frontend dashboard
    return RedirectResponse(url=settings.FRONTEND_URL + "/")


@router.post("/logout", include_in_schema=False)
async def logout(response: Response):
    """Handle Keycloak OAuth logout - clear session cookies."""
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value="",
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=0,
        path="/",
    )
    # Also clear the CSRF state cookie if present
    response.set_cookie(
        key="sc_oauth_state",
        value="",
        httponly=False,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=0,
        path="/",
    )
    return {"detail": "Session cleared"}
