import asyncio
import time
import logging
from fastapi import APIRouter, Query
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata
from config.regions import REGION_MAP
from config.settings import settings
from api.errors import ErrorCode

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player UID (5-13 digits)"),
    region: str = Query(..., description="Region code (e.g. IND, SG, BR)")
):
    """Fetches full player data for a given UID and region."""
    return await fetch_player(uid, region)

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs (max 10)"),
    region: str = Query(..., description="Region code")
):
    """
    Fetches multiple players concurrently.
    Individual failures are captured in the list as PlayerResponse objects with error details.
    """
    # Clean and deduplicate UIDs while maintaining order
    raw_uids = [u.strip() for u in uids.split(",") if u.strip()]
    uid_list = list(dict.fromkeys(raw_uids))[:10]

    # Run all lookups concurrently, return exceptions as results
    results = await asyncio.gather(
        *[fetch_player(uid, region) for uid in uid_list],
        return_exceptions=True
    )

    final_responses = []
    for i, res in enumerate(results):
        uid = uid_list[i]
        if isinstance(res, Exception):
            # Map exception to a valid PlayerResponse with error block
            error_code = ErrorCode.SERVICE_UNAVAILABLE
            message = str(res)
            retryable = False

            from api.errors import FFError
            if isinstance(res, FFError):
                error_code = res.code
                message = res.message
                retryable = res.retryable

            final_responses.append(PlayerResponse(
                metadata=ResponseMetadata(
                    request_uid=uid,
                    request_region=region,
                    fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    response_time_ms=0,
                    api_version=settings.OB_VERSION,
                    cache_hit=False
                ),
                data=None,
                error={
                    "code": error_code,
                    "message": message,
                    "retryable": retryable
                }
            ))
        else:
            final_responses.append(res)

    return final_responses

@router.get("/health")
async def health_check():
    """Returns the API health status and version information."""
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
