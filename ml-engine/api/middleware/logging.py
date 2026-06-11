"""
Logging Middleware
Request/response logging middleware for the ML API.
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import time
import json

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Logging middleware for request/response logging.
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request with logging.
        
        Args:
            request: Incoming request
            call_next: Next middleware or route handler
            
        Returns:
            Response
        """
        start_time = time.time()
        
        # Log request
        logger.info(
            f"Request: {request.method} {request.url.path} "
            f"from {request.client.host if request.client else 'unknown'}"
        )
        
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Log response
        logger.info(
            f"Response: {request.method} {request.url.path} "
            f"status={response.status_code} duration={duration:.3f}s"
        )
        
        # Add duration header
        response.headers["X-Process-Time"] = f"{duration:.3f}"
        
        return response
