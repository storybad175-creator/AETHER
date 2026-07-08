import asyncio
import time
from fastapi import APIRouter, Query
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
    uids: str = Query(..., description="Comma-separated list of UIDs"),
    region: str = Query(..., description="Region code")
):
    """Fetches multiple players concurrently (max 10)."""
    uid_list = list(dict.fromkeys([uid.strip() for uid in uids.split(",") if uid.strip()]))[:10]
    tasks = [fetch_player(uid, region) for uid in uid_list]

    # Handle individual failures gracefully
    results = await asyncio.gather(*tasks, return_exceptions=True)

    final_responses = []
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            # Convert internal exception to a PlayerResponse object with error details
            from api.errors import FFError
            error_code = res.code if isinstance(res, FFError) else "SERVICE_UNAVAILABLE"
            final_responses.append(PlayerResponse(
                metadata={
                    "request_uid": uid_list[i],
                    "request_region": region,
                    "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    "response_time_ms": 0,
                    "api_version": settings.ob_version,
                    "cache_hit": False
                },
                data=None,
                error={
                    "code": error_code,
                    "message": str(res),
                    "retryable": getattr(res, "retryable", False)
                }
            ))
        else:
            final_responses.append(res)

    return final_responses

@router.get("/health")
async def health_check():
    """Returns the API health status and version."""
    return {
        "status": "ok",
        "ob_version": settings.ob_version,
        "api_version": "v3.0-unlimited",
        "timestamp": time.time()
    }

@router.get("/regions")
async def list_regions():
    """Lists all supported Garena regions."""
    return list(REGION_MAP.keys())
