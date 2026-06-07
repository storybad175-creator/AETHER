import asyncio
import time
import logging
from fastapi import APIRouter, Query
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata, ErrorDetail
from api.errors import FFError, ErrorCode
from config.regions import REGION_MAP
from config.settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)

async def safe_fetch(uid: str, region: str) -> PlayerResponse:
    """Wrapper for fetch_player to ensure batch requests don't fail entirely on one error."""
    try:
        return await fetch_player(uid, region)
    except FFError as e:
        return PlayerResponse(
            metadata=ResponseMetadata(
                request_uid=uid,
                request_region=region,
                fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                response_time_ms=0,
                api_version=settings.OB_VERSION,
                cache_hit=False
            ),
            error=ErrorDetail(
                code=e.code,
                message=e.message,
                retryable=e.retryable,
                extra=e.extra
            )
        )
    except Exception as e:
        logger.exception(f"Unexpected error in safe_fetch for {uid}")
        return PlayerResponse(
            metadata=ResponseMetadata(
                request_uid=uid,
                request_region=region,
                fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                response_time_ms=0,
                api_version=settings.OB_VERSION,
                cache_hit=False
            ),
            error=ErrorDetail(
                code=ErrorCode.SERVICE_UNAVAILABLE,
                message="An unexpected error occurred during batch fetch.",
                retryable=False
            )
        )

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player UID (5-13 digits)"),
    region: str = Query(..., description="Region code (e.g. IND, SG, BR)")
):
    """Fetches full player data for a given UID and region."""
    return await fetch_player(uid, region)

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs"),
    region: str = Query(..., description="Region code")
):
    """Fetches multiple players concurrently (max 10 UIDs)."""
    # Clean and de-duplicate UIDs
    uid_list = list(dict.fromkeys([u.strip() for u in uids.split(",") if u.strip()]))[:10]

    if not uid_list:
        raise FFError(ErrorCode.INVALID_UID, "No valid UIDs provided in batch request.")

    # Concurrently execute all fetches
    tasks = [safe_fetch(uid, region) for uid in uid_list]
    return await asyncio.gather(*tasks)

@router.get("/health")
async def health_check():
    """Returns the API health status and OB version."""
    return {
        "status": "ok",
        "ob_version": settings.OB_VERSION,
        "api_version": "v3.0-unlimited",
        "timestamp": time.time(),
        "active_regions": list(REGION_MAP.keys())
    }

@router.get("/regions")
async def list_regions():
    """Lists all 14 supported Garena regions."""
    return list(REGION_MAP.keys())
