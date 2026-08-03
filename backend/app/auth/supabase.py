"""Supabase client for authentication"""

import logging
from typing import Any

import httpx
from app.config import get_settings

logger = logging.getLogger(__name__)

# Supabase auth endpoint helpers
SUPABASE_AUTH_URL = "/auth/v1"


class SupabaseAuthClient:
    """Lightweight Supabase Auth client for token verification"""

    def __init__(self, supabase_url: str, supabase_anon_key: str):
        self.supabase_url = supabase_url.rstrip("/")
        self.supabase_anon_key = supabase_anon_key
        self._user_cache: dict[str, Any] = {}

    def verify_token(self, token: str) -> dict[str, Any] | None:
        """
        Verify a Supabase JWT token and return user info.
        
        Uses the /auth/v1/user endpoint to validate the token.
        """
        if not token:
            return None

        # Check cache first (5 minute TTL)
        cache_key = token[:32]
        if cache_key in self._user_cache:
            cached = self._user_cache[cache_key]
            if cached.get("_cached_at", 0) > (self._get_timestamp() - 300):
                return cached.get("_user_data")

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    f"{self.supabase_url}{SUPABASE_AUTH_URL}/user",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "apikey": self.supabase_anon_key,
                    },
                )

            if response.status_code == 200:
                user_data = response.json()
                # Cache the result
                self._user_cache[cache_key] = {
                    "_cached_at": self._get_timestamp(),
                    "_user_data": user_data,
                }
                return user_data
            else:
                logger.debug(f"Token verification failed: {response.status_code}")
                return None

        except httpx.TimeoutException:
            logger.warning("Supabase token verification timed out")
            return None
        except httpx.RequestError as e:
            logger.error(f"Supabase token verification request error: {e}")
            return None

    def _get_timestamp(self) -> float:
        import time
        return time.time()

    def invalidate_cache(self, token: str | None = None) -> None:
        """Invalidate cached token data"""
        if token:
            cache_key = token[:32]
            self._user_cache.pop(cache_key, None)
        else:
            self._user_cache.clear()


# Global client instance (lazy initialization)
_supabase_client: SupabaseAuthClient | None = None


def get_supabase_client() -> SupabaseAuthClient | None:
    """Get or create the Supabase client instance"""
    global _supabase_client
    
    if _supabase_client is not None:
        return _supabase_client
    
    settings = get_settings()
    
    if not settings.supabase_url or not settings.supabase_anon_key:
        logger.warning("Supabase credentials not configured - auth disabled")
        return None
    
    _supabase_client = SupabaseAuthClient(
        supabase_url=settings.supabase_url,
        supabase_anon_key=settings.supabase_anon_key,
    )
    return _supabase_client


def reset_supabase_client() -> None:
    """Reset the global client (for testing)"""
    global _supabase_client
    _supabase_client = None