"""
Rate Limiting Middleware
Implements rate limiting for API endpoints.
"""

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using sliding window algorithm.
    """
    
    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000
    ):
        """
        Initialize rate limiting middleware.
        
        Args:
            app: ASGI application
            requests_per_minute: Maximum requests per minute per IP
            requests_per_hour: Maximum requests per hour per IP
        """
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        
        # Store request timestamps per IP
        self.request_history: Dict[str, list] = defaultdict(list)
        
        logger.info(f"Rate limiting initialized: {requests_per_minute}/min, {requests_per_hour}/hour")
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request with rate limiting.
        
        Args:
            request: Incoming request
            call_next: Next middleware or route handler
            
        Returns:
            Response or rate limit error
        """
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Check rate limits
        if not self._check_rate_limit(client_ip):
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "error": "Rate limit exceeded",
                    "detail": f"Maximum {self.requests_per_minute} requests per minute allowed"
                }
            )
        
        # Record request
        self._record_request(client_ip)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = self._get_remaining_requests(client_ip)
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(self._get_reset_time(client_ip))
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Get client IP address from request.
        
        Args:
            request: Incoming request
            
        Returns:
            Client IP address
        """
        # Check for forwarded headers (behind proxy)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to direct connection
        return request.client.host if request.client else "unknown"
    
    def _check_rate_limit(self, client_ip: str) -> bool:
        """
        Check if request is within rate limits.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            True if within limits, False otherwise
        """
        now = datetime.utcnow()
        history = self.request_history[client_ip]
        
        # Clean old requests (older than 1 hour)
        history[:] = [t for t in history if t > now - timedelta(hours=1)]
        
        # Check minute limit
        minute_ago = now - timedelta(minutes=1)
        recent_requests = [t for t in history if t > minute_ago]
        
        if len(recent_requests) >= self.requests_per_minute:
            return False
        
        # Check hour limit
        if len(history) >= self.requests_per_hour:
            return False
        
        return True
    
    def _record_request(self, client_ip: str):
        """
        Record a request for rate limiting.
        
        Args:
            client_ip: Client IP address
        """
        now = datetime.utcnow()
        self.request_history[client_ip].append(now)
    
    def _get_remaining_requests(self, client_ip: str) -> int:
        """
        Get remaining requests for current minute.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            Number of remaining requests
        """
        now = datetime.utcnow()
        history = self.request_history[client_ip]
        
        minute_ago = now - timedelta(minutes=1)
        recent_requests = [t for t in history if t > minute_ago]
        
        return max(0, self.requests_per_minute - len(recent_requests))
    
    def _get_reset_time(self, client_ip: str) -> int:
        """
        Get Unix timestamp when rate limit resets.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            Unix timestamp
        """
        now = datetime.utcnow()
        history = self.request_history[client_ip]
        
        if not history:
            return int((now + timedelta(minutes=1)).timestamp())
        
        # Find oldest request in current minute window
        minute_ago = now - timedelta(minutes=1)
        recent_requests = [t for t in history if t > minute_ago]
        
        if recent_requests:
            oldest = min(recent_requests)
            reset_time = oldest + timedelta(minutes=1)
        else:
            reset_time = now + timedelta(minutes=1)
        
        return int(reset_time.timestamp())
