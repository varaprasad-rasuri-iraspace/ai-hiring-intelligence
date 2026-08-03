"""Authentication dependencies for FastAPI"""

import logging
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.supabase import get_supabase_client

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthUser:
    """Authenticated user data from Supabase"""
    id: str
    email: str | None = None
    role: str | None = None
    raw_user: dict | None = None


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthUser | None:
    """
    Get the current authenticated user from the request token.
    
    Returns None if no auth is configured (for development) or if no token provided.
    Raises HTTPException 401 if token is invalid.
    """
    # If no token provided, return None (optional auth mode)
    if credentials is None:
        return None
    
    token = credentials.credentials
    
    # Get Supabase client
    supabase = get_supabase_client()
    
    # If Supabase is not configured, skip auth (development mode)
    if supabase is None:
        logger.debug("Supabase not configured - skipping auth validation")
        return None
    
    # Verify the token
    user_data = supabase.verify_token(token)
    
    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract user info
    user_id = user_data.get("id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get email from user metadata or session
    email = None
    if user_data.get("email"):
        email = user_data.get("email")
    elif user_data.get("user_metadata", {}).get("email"):
        email = user_data["user_metadata"]["email"]
    
    return AuthUser(
        id=user_id,
        email=email,
        role=user_data.get("role"),
        raw_user=user_data,
    )


async def require_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthUser:
    """
    Require authentication - raises 401 if not authenticated.
    
    Use this dependency for endpoints that require authentication.
    """
    user = await get_current_user(credentials)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


# Type aliases for cleaner route signatures
CurrentUser = Annotated[AuthUser | None, Depends(get_current_user)]
RequireAuth = Annotated[AuthUser, Depends(require_auth)]