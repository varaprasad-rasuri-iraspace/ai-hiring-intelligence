"""Request ID middleware for tracing requests across services."""

import uuid
import time
import logging
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.datastructures import Headers

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds a unique request ID to every request.
    
    The request ID is:
    - Generated if not provided (UUID)
    - Stored in request.state for use in handlers
    - Added to response headers for client correlation
    - Included in all log messages
    """
    
    HEADER_NAME = "X-Request-ID"
    
    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        # Get or generate request ID
        request_id = request.headers.get(self.HEADER_NAME) or str(uuid.uuid4())
        
        # Store in request state for use in handlers
        request.state.request_id = request_id
        
        # Record start time
        start_time = time.perf_counter()
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            # Log request summary (JSON format for structured logging)
            log_data = {
                "event": "request_completed",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "client_ip": request.client.host if request.client else None,
            }
            
            if response.status_code >= 500:
                logger.error(log_data)
            elif response.status_code >= 400:
                logger.warning(log_data)
            else:
                logger.info(log_data)
            
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error({
                "event": "request_error",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "duration_ms": round(duration_ms, 2),
                "error": str(e),
                "error_type": type(e).__name__,
            })
            raise
        
        # Add request ID to response headers
        response.headers[self.HEADER_NAME] = request_id
        
        return response


def get_request_id(request: Request) -> str:
    """Get the request ID from a request, or generate one if missing."""
    if hasattr(request.state, "request_id"):
        return request.state.request_id
    return str(uuid.uuid4())


def format_log(request: Request, **extra) -> dict:
    """Format a log message with request context."""
    log_data = {
        "request_id": get_request_id(request),
        "method": request.method,
        "path": request.url.path,
    }
    log_data.update(extra)
    return log_data