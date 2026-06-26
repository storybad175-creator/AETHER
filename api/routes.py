import asyncio
import time
import logging
from fastapi import APIRouter, Query
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata, ErrorDetail
from config.regions import REGION_MAP
from config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player UID", min_length=5, max_length=13),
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
    uid_list = [uid.strip() for uid in uids.split(",") if uid.strip()]
    uid_list = list(dict.fromkeys(uid_list))[:10] # Deduplicate and limit

    tasks = [fetch_player(uid, region) for uid in uid_list]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    final_responses = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            uid = uid_list[i]
            logger.error(f"Batch error for {uid}: {result}")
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
                error=ErrorDetail(
                    code="BATCH_ITEM_ERROR",
                    message=str(result),
                    retryable=True
                )
            ))
        else:
            final_responses.append(result)

    return final_responses

@router.get("/health")
async def health_check():
    """Returns the API health status and version information."""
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
    return list(REGION_MAP.keys())
