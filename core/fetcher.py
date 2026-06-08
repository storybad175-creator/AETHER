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

    # 1. Validation (Ensures UID and Region are correctly formatted)
    try:
        req_val = PlayerRequest(uid=str(uid), region=region)
        uid = req_val.uid
        region = req_val.region
    except Exception as e:
        # Pydantic validation errors are caught by middleware in API mode,
        # but for CLI/Direct calls, we wrap them if needed.
        raise

    # 2. Check Cache (Fast path)
    cached_data = cache.get(uid, region)
    if cached_data:
        return _build_response(uid, region, cached_data, start_time, cache_hit=True)

    # 3. Prevent Cache Stampede (Lock per UID/Region)
    lock = await cache.get_lock(uid, region)
    async with lock:
        # Double-check cache after acquiring lock
        cached_data = cache.get(uid, region)
        if cached_data:
            return _build_response(uid, region, cached_data, start_time, cache_hit=True)

        try:
            # 4. Prepare Request
            base_url = get_region_url(region)
            if not base_url:
                raise FFError(ErrorCode.INVALID_REGION, f"Region {region} URL not mapped.")

            url = f"{base_url}/api/v1/account"

            # 5. Encode (Protobuf) & Encrypt (AES)
            proto_bytes = encode_request(uid, region, settings.OB_VERSION)
            encrypted_payload = aes_encrypt(proto_bytes)

            # 6. Network Transport (HTTPS POST)
            raw_response = await transport.post(url, encrypted_payload)

            # 7. Decrypt & Decode (Protobuf to Pydantic)
            player_data = decode_player_data(raw_response)

            # 8. Update Cache
            cache.set(uid, region, player_data)

            return _build_response(uid, region, player_data, start_time, cache_hit=False)

        except FFError:
            raise
        except Exception as e:
            logger.exception(f"Unexpected error fetching {uid} [{region}]")
            raise FFError(
                ErrorCode.SERVICE_UNAVAILABLE,
                f"An unexpected error occurred during fetch: {str(e)}"
            )

def _build_response(uid, region, data, start_time, cache_hit) -> PlayerResponse:
    """Helper to construct the final PlayerResponse object."""
    duration_ms = int((time.monotonic() - start_time) * 1000)
    return PlayerResponse(
        metadata=ResponseMetadata(
            request_uid=uid,
            request_region=region,
            fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            response_time_ms=duration_ms,
            api_version=settings.OB_VERSION,
            cache_hit=cache_hit
        ),
        data=data
    )
