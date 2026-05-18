import asyncio
import time
from fastapi import APIRouter, Query
from typing import List
from pydantic import ValidationError
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, PlayerRequest, ResponseMetadata, ErrorDetail
from api.errors import FFError, ErrorCode
from config.regions import REGION_MAP
from config.settings import settings

router = APIRouter()

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player UID"),
    region: str = Query(..., description="Region code (e.g. IND, SG)")
):
    """Fetches full player data for a given UID and region."""
    return await fetch_player(uid, region)

async def safe_fetch(uid: str, region: str) -> PlayerResponse:
    """Safely fetches player data, catching errors to allow partial batch success."""
    try:
        # Re-validate here to catch formatting errors before network calls
        try:
            req = PlayerRequest(uid=uid, region=region)
            uid, region = req.uid, req.region
        except ValidationError as e:
            # Map validation error to FFError for consistent batch response
            msg = e.errors()[0]["msg"]
            code = ErrorCode.INVALID_REGION if "region" in msg.lower() else ErrorCode.INVALID_UID
            raise FFError(code, msg)

        return await fetch_player(uid, region)
    except Exception as e:
        # Determine error code and metadata
        code = e.code if isinstance(e, FFError) else ErrorCode.SERVICE_UNAVAILABLE
        message = e.message if isinstance(e, FFError) else "An unexpected error occurred during batch fetch."
        retryable = getattr(e, 'retryable', False)
        extra = getattr(e, 'extra', None)

        return PlayerResponse(
            metadata=ResponseMetadata(
                request_uid=uid,
                request_region=region,
                fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                response_time_ms=0,
                api_version=settings.OB_VERSION,
                cache_hit=False
            ),
            data=None,
            error=ErrorDetail(
                code=code,
                message=message,
                retryable=retryable,
                extra=extra
            )
        )

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs"),
    region: str = Query(..., description="Region code")
):
    """Fetches multiple players concurrently (max 10). Handles individual failures."""
    uid_list = [uid.strip() for uid in uids.split(",") if uid.strip()][:10]
    tasks = [safe_fetch(uid, region) for uid in uid_list]
    return await asyncio.gather(*tasks)

@router.get("/health")
async def health_check():
    """Returns the API health status and version."""
    return {
        "status": "ok",
        "ob_version": settings.OB_VERSION,
        "api_version": "v3.0-unlimited",
        "timestamp": time.time()
    }

@router.get("/regions")
async def list_regions():
    """Lists all supported Garena regions."""
    return list(REGION_MAP.keys())
