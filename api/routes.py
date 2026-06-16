import asyncio
import time
from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse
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

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs (max 10)"),
    region: str = Query(..., description="Region code")
):
    """Fetches multiple players concurrently (max 10 UIDs)."""
    # Clean and limit UIDs
    uid_list = list(dict.fromkeys([uid.strip() for uid in uids.split(",") if uid.strip()]))

    if len(uid_list) > 10:
        uid_list = uid_list[:10]
        # We could also raise an error, but trimming is often more user-friendly
        # as long as it's documented.

    tasks = [fetch_player(uid, region) for uid in uid_list]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Process results to handle exceptions within the list
    final_results = []
    for uid, res in zip(uid_list, results):
        if isinstance(res, Exception):
            # Convert unexpected exceptions to a structured PlayerResponse with error
            from api.errors import FFError, ErrorCode
            error_code = res.code if isinstance(res, FFError) else ErrorCode.SERVICE_UNAVAILABLE
            final_results.append(PlayerResponse(
                metadata={
                    "request_uid": uid,
                    "request_region": region,
                    "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    "response_time_ms": 0,
                    "api_version": settings.OB_VERSION,
                    "cache_hit": False
                },
                error={
                    "code": error_code,
                    "message": str(res),
                    "retryable": getattr(res, 'retryable', False)
                }
            ))
        else:
            final_results.append(res)

    return final_results

@router.get("/health")
async def health_check():
    """Returns the API health status and version."""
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
