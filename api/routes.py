import asyncio
import time
from fastapi import APIRouter, Query
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse
from config.regions import REGION_MAP
from config.settings import settings
from api.errors import FFError, ErrorCode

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
    # Deduplicate and limit to 10
    uid_list = list(dict.fromkeys([u.strip() for u in uids.split(",") if u.strip()]))[:10]

    # Run concurrently but handle individual failures gracefully
    tasks = [fetch_player(uid, region) for uid in uid_list]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    final_results = []
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            # Convert exception to standardized PlayerResponse error
            code = ErrorCode.INTERNAL_ERROR
            msg = str(res)
            if isinstance(res, FFError):
                code = res.code
                msg = res.message

            final_results.append(PlayerResponse(
                metadata={
                    "request_uid": uid_list[i],
                    "request_region": region,
                    "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    "response_time_ms": 0,
                    "api_version": settings.OB_VERSION,
                    "cache_hit": False
                },
                data=None,
                error={
                    "code": code,
                    "message": msg,
                    "retryable": False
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
        "timestamp": time.time()
    }

@router.get("/regions")
async def list_regions():
    """Lists all supported Garena regions."""
    return list(REGION_MAP.keys())
