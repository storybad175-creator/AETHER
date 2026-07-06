import time
import logging
from typing import Optional
from config.settings import settings
from config.regions import get_region_url
from core.proto import encode_request
from core.crypto import aes_encrypt
from core.transport import transport
from core.decoder import decode_player_data
from core.cache import cache
from api.schemas import PlayerResponse, ResponseMetadata, PlayerRequest
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

async def fetch_player(uid: str, region: str) -> PlayerResponse:
    """
    High-level orchestrator to fetch player data.
    Handles validation, caching, encryption, network, and decoding.
    """
    start_time = time.monotonic()

    # 1. Validation (via PlayerRequest model)
    try:
        req = PlayerRequest(uid=uid, region=region)
        uid = req.uid
        region = req.region
    except Exception:
        raise # Let Pydantic ValidationError bubble up to middleware

    # 2. Cache Check
    cached_data = cache.get(uid, region)
    if cached_data:
        return _build_response(uid, region, cached_data, start_time, True)

    # 3. Lock per UID/Region to prevent stampede
    lock = await cache.get_lock(uid, region)
    async with lock:
        # Double-check cache after acquiring lock
        cached_data = cache.get(uid, region)
        if cached_data:
            return _build_response(uid, region, cached_data, start_time, True)

        try:
            # 4. Build Request
            base_url = get_region_url(region)
            if not base_url:
                raise FFError(ErrorCode.INVALID_REGION, f"Region {region} not mapped to URL.")

            url = f"{base_url}/api/v1/account"

            # 5. Encode & Encrypt
            proto_bytes = encode_request(uid, region, settings.OB_VERSION)
            encrypted_request = aes_encrypt(proto_bytes)

            # 6. Network Transport
            try:
                raw_response = await transport.post(url, encrypted_request)
            except FFError as e:
                if e.code == ErrorCode.PLAYER_NOT_FOUND:
                    e.message = f"Player {uid} not found in {region}. Note: Player may exist in other regions like SG, IND, BR, or ID."
                raise

            # 7. Decrypt & Decode
            player_data = decode_player_data(raw_response)

            # 8. Update Cache
            cache.set(uid, region, player_data)

            return _build_response(uid, region, player_data, start_time, False)

        except FFError:
            raise
        except Exception as e:
            logger.exception(f"Unexpected orchestrator error: {uid} ({region})")
            raise FFError(
                ErrorCode.SERVICE_UNAVAILABLE,
                "The verification service encountered an internal error."
            )

def _build_response(uid: str, region: str, data: any, start_time: float, cache_hit: bool) -> PlayerResponse:
    duration = int((time.monotonic() - start_time) * 1000)
    return PlayerResponse(
        metadata=ResponseMetadata(
            request_uid=uid,
            request_region=region,
            fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            response_time_ms=duration,
            api_version=settings.OB_VERSION,
            cache_hit=cache_hit
        ),
        data=data
    )
