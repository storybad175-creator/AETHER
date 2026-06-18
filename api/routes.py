import asyncio
import time
from fastapi import APIRouter, Query
from typing import List, Optional, Any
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

    # Use return_exceptions=True so one failure doesn't crash the whole batch
    results = await asyncio.gather(*tasks, return_exceptions=True)

    final_results = []
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            # Convert internal exception to PlayerResponse with error
            from api.errors import FFError, ErrorCode
            from api.schemas import ResponseMetadata, ErrorDetail

            exc = res if isinstance(res, FFError) else FFError(ErrorCode.SERVICE_UNAVAILABLE, str(res))
            final_results.append(PlayerResponse(
                metadata=ResponseMetadata(
                    request_uid=uid_list[i],
                    request_region=region,
                    fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    response_time_ms=0,
                    api_version=settings.OB_VERSION,
                    cache_hit=False
                ),
                data=None,
                error=ErrorDetail(
                    code=exc.code,
                    message=exc.message,
                    retryable=exc.retryable,
                    extra=exc.extra
                )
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
