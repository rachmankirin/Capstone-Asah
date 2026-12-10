"""AI Service health check endpoint."""

from fastapi import APIRouter, Request

from app.schemas.health import HealthResponse
from app.services.health_service import get_health


router = APIRouter(
    tags=["Health"],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=200,
    summary="Check AI Service health",
)
async def health(request: Request) -> HealthResponse:
    result = await get_health(
        version=request.app.version,
    )

    return HealthResponse(**result)