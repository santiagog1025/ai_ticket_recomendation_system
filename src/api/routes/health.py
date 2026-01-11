"""
Health check API routes.
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from src.core.config import settings

router = APIRouter()


@router.get("/", summary="Health check", response_class=JSONResponse)
async def health_check():
    """
    Comprehensive health check endpoint.

    Returns:
        JSON response with application health status
    """
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "services": {
            "api": "operational",
            # Will be expanded with actual service checks
            # "database": await check_database_health(),
            # "vector_store": await check_vector_store_health(),
            # "cache": await check_cache_health(),
        },
    }


@router.get("/ready", summary="Readiness probe")
async def readiness_check():
    """
    Kubernetes readiness probe endpoint.

    Checks if the application is ready to serve requests.
    """
    # TODO: Add actual readiness checks
    return {"ready": True}


@router.get("/live", summary="Liveness probe")
async def liveness_check():
    """
    Kubernetes liveness probe endpoint.

    Checks if the application is alive and should not be restarted.
    """
    return {"alive": True}
