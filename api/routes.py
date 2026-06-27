import asyncio
import time
import logging
from fastapi import APIRouter, Query
from typing import List, Optional, Any
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata
from api.errors import FFError, ErrorCode
from config.regions import REGION_MAP
from config.settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player Unique ID"),
    region: str = Query(..., description="Garena Region Code (e.g. IND, BR)")
):
    """
    Fetches comprehensive player data for a single UID and region.
    Returns the PlayerResponse model containing data and metadata.
    """
    return await fetch_player(uid, region)

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of player UIDs (Max 10)"),
    region: str = Query(..., description="Garena Region Code")
):
    """
    Fetches data for multiple UIDs concurrently.
    Maximum of 10 UIDs per request to prevent abuse and server strain.
    Handles individual failures gracefully without failing the entire batch.
    """
    uid_list = list(dict.fromkeys([u.strip() for u in uids.split(",") if u.strip()]))[:10]

    if not uid_list:
        return []

    # Run lookups concurrently
    results = await asyncio.gather(
        *[fetch_player(uid, region) for uid in uid_list],
        return_exceptions=True
    )

    final_responses = []
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            logger.error(f"Batch lookup failed for {uid_list[i]}: {res}")
            # Convert unexpected exceptions to standardized PlayerResponse errors
            err = res if isinstance(res, FFError) else FFError(ErrorCode.SERVICE_UNAVAILABLE, str(res))

            final_responses.append(PlayerResponse(
                metadata=ResponseMetadata(
                    request_uid=uid_list[i],
                    request_region=region,
                    fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    response_time_ms=0,
                    api_version=settings.OB_VERSION,
                    cache_hit=False
                ),
                data=None,
                error={
                    "code": err.code,
                    "message": err.message,
                    "retryable": getattr(err, "retryable", False),
                    "extra": getattr(err, "extra", None)
                }
            ))
        else:
            final_responses.append(res)

    return final_responses

@router.get("/health")
async def health_check():
    """Returns the API health status, OB version, and uptime information."""
    return {
        "status": "ok",
        "ob_version": settings.OB_VERSION,
        "api_version": "v3.0-unlimited",
        "timestamp": time.time(),
        "active_regions": len(REGION_MAP)
    }

@router.get("/regions")
async def list_regions():
    """Returns a list of all 14 supported Garena region codes."""
    return sorted(list(REGION_MAP.keys()))
