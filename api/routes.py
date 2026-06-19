import asyncio
import time
import logging
from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata
from config.regions import REGION_MAP
from config.settings import settings
from api.errors import FFError, ErrorCode

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player Unique ID"),
    region: str = Query(..., description="Region code (e.g. IND, SG)")
):
    """Fetches full player data for a given UID and region."""
    return await fetch_player(uid, region)

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs"),
    region: str = Query(..., description="Region code")
):
    """
    Fetches multiple players concurrently.
    Limits to 10 UIDs to prevent server-side resource exhaustion.
    Handles individual UID failures gracefully.
    """
    # Deduplicate and limit to 10
    uid_list = list(dict.fromkeys([uid.strip() for uid in uids.split(",") if uid.strip()]))[:10]

    if not uid_list:
        return []

    # Use return_exceptions=True to ensure one failure doesn't crash the entire batch
    results = await asyncio.gather(*[fetch_player(uid, region) for uid in uid_list], return_exceptions=True)

    final_responses = []
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            uid = uid_list[i]
            logger.error(f"Batch item failed for {uid}: {res}")

            # Convert internal exception to a PlayerResponse object with error detail
            if isinstance(res, FFError):
                error_detail = {"code": res.code, "message": res.message, "retryable": res.retryable}
            else:
                error_detail = {"code": "SERVICE_UNAVAILABLE", "message": str(res), "retryable": False}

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
                error=error_detail
            ))
        else:
            final_responses.append(res)

    return final_responses

@router.get("/health")
async def health_check():
    """Returns the API health status and version metadata."""
    return {
        "status": "ok",
        "ob_version": settings.OB_VERSION,
        "api_version": "v3.0-unlimited",
        "timestamp": time.time(),
        "active_regions": len(REGION_MAP)
    }

@router.get("/regions")
async def list_regions():
    """Lists all 14 supported Garena regions."""
    return sorted(list(REGION_MAP.keys()))
