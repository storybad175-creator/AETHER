import asyncio
import time
import logging
from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, PlayerRequest
from config.regions import REGION_MAP
from config.settings import settings
from api.errors import FFError, ErrorCode

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/player", response_model=PlayerResponse)
async def get_player(
    uid: str = Query(..., description="Player Unique ID", min_length=5, max_length=13),
    region: str = Query(..., description="Region code (e.g., IND, SG, BR)")
):
    """Fetches full profile and statistics for a single Free Fire player."""
    return await fetch_player(uid, region)

@router.get("/batch", response_model=List[PlayerResponse])
async def get_players_batch(
    uids: str = Query(..., description="Comma-separated list of UIDs (max 10)"),
    region: str = Query(..., description="Region code for all UIDs")
):
    """
    Fetches data for multiple players concurrently using asyncio.gather.
    Limits input to 10 unique UIDs per request to ensure stability.
    """
    uid_list = list(dict.fromkeys([u.strip() for u in uids.split(",") if u.strip()]))[:10]

    if not uid_list:
        raise HTTPException(status_code=400, detail="At least one valid UID is required.")

    # Execute all fetches in parallel
    tasks = [safe_fetch(uid, region) for uid in uid_list]
    results = await asyncio.gather(*tasks)
    return results

async def safe_fetch(uid: str, region: str) -> PlayerResponse:
    """Helper to catch errors during batch fetch and return them as valid PlayerResponse objects."""
    try:
        return await fetch_player(uid, region)
    except FFError as e:
        return PlayerResponse(
            metadata={
                "request_uid": uid,
                "request_region": region,
                "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                "response_time_ms": 0,
                "api_version": settings.OB_VERSION,
                "cache_hit": False
            },
            error={
                "code": e.code,
                "message": e.message,
                "retryable": e.retryable,
                "extra": e.extra
            }
        )
    except Exception as e:
        logger.error(f"Batch fetch error for {uid}: {e}")
        return PlayerResponse(
            metadata={
                "request_uid": uid,
                "request_region": region,
                "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                "response_time_ms": 0,
                "api_version": settings.OB_VERSION,
                "cache_hit": False
            },
            error={
                "code": ErrorCode.SERVICE_UNAVAILABLE,
                "message": "An unexpected error occurred during batch fetch.",
                "retryable": False
            }
        )

@router.get("/health")
async def health_check():
    """Returns the API health status, OB version, and current system timestamp."""
    return {
        "status": "ok",
        "ob_version": settings.OB_VERSION,
        "api_version": "v3.0.0-unlimited",
        "regions_active": len(REGION_MAP),
        "timestamp": time.time()
    }

@router.get("/regions")
async def list_regions():
    """Lists all 14 supported Garena regions."""
    return list(REGION_MAP.keys())
