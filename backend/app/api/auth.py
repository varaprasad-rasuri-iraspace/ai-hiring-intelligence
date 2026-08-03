"""Authentication API endpoints"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.auth.dependencies import AuthUser, CurrentUser, require_auth
from app.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
async def get_me(user: CurrentUser) -> dict:
    """
    Get current authenticated user info.
    
    Returns user details if authenticated, null if not.
    """
    settings = get_settings()
    
    if not settings.supabase_url or not settings.supabase_anon_key:
        # Auth not configured - return mock response for development
        return {
            "authenticated": False,
            "user": None,
            "message": "Authentication not configured",
        }
    
    if user is None:
        return {
            "authenticated": False,
            "user": None,
            "message": "Not authenticated",
        }
    
    return {
        "authenticated": True,
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
        },
    }


@router.get("/config")
async def get_auth_config() -> dict:
    """
    Get authentication configuration status.
    
    Frontend uses this to determine if auth is enabled.
    """
    settings = get_settings()
    
    auth_enabled = bool(settings.supabase_url and settings.supabase_anon_key)
    
    return {
        "enabled": auth_enabled,
        "providers": ["email"] if auth_enabled else [],
        "message": "Supabase Auth" if auth_enabled else "Auth not configured",
    }


@router.post("/logout")
async def logout(user: CurrentUser) -> dict:
    """
    Logout endpoint - invalidate current session.
    
    Note: Actual token invalidation should be handled client-side
    by removing the stored token. This endpoint is for logging/audit.
    """
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    
    logger.info(f"User {user.id} logged out")
    
    return {
        "success": True,
        "message": "Logged out successfully",
    }