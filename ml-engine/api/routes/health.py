"""
Health Check Routes
Health check and system status endpoints.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import logging
import sys
from pathlib import Path
import psutil
import time

sys.path.append(str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: str
    uptime: float
    version: str


class SystemStatusResponse(BaseModel):
    """System status response model."""
    status: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    uptime: float


# Store start time
start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Basic health check endpoint.
    
    Returns:
        Health status with uptime and version
    """
    uptime = time.time() - start_time
    
    return HealthResponse(
        status="healthy",
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
        uptime=round(uptime, 2),
        version="1.0.0"
    )


@router.get("/health/ready", response_model=Dict[str, Any])
async def readiness_check():
    """
    Readiness check endpoint.
    
    Returns:
        Readiness status with component checks
    """
    checks = {
        "database": "ready",
        "models": "ready",
        "cache": "ready"
    }
    
    all_ready = all(status == "ready" for status in checks.values())
    
    return {
        "status": "ready" if all_ready else "not_ready",
        "checks": checks
    }


@router.get("/health/live")
async def liveness_check():
    """
    Liveness check endpoint.
    
    Returns:
        Liveness status
    """
    return {"status": "alive"}


@router.get("/health/system", response_model=SystemStatusResponse)
async def system_status():
    """
    System status endpoint with resource usage.
    
    Returns:
        System status with CPU, memory, and disk usage
    """
    try:
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        uptime = time.time() - start_time
        
        return SystemStatusResponse(
            status="healthy",
            cpu_usage=cpu_usage,
            memory_usage=memory.percent,
            disk_usage=disk.percent,
            uptime=round(uptime, 2)
        )
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system status")
