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
    Handles validation, caching, encryption, transport, and decoding.
    """
    start_time = time.monotonic()

    # 1. Validation (via Pydantic model)
    try:
        req = PlayerRequest(uid=uid, region=region)
        uid = req.uid
        region = req.region
    except Exception as e:
        # Pydantic validation errors are typically caught by FastAPI middleware,
        # but for direct calls (CLI), we re-raise as FFError.
        if isinstance(e, FFError):
            raise
        raise FFError(ErrorCode.INVALID_UID, str(e))

    # 2. Fast cache check (pre-lock)
    cached_data = cache.get(uid, region)
    if cached_data:
        duration = int((time.monotonic() - start_time) * 1000)
        return PlayerResponse(
            metadata=ResponseMetadata(
                request_uid=uid,
                request_region=region,
                fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                response_time_ms=duration,
                api_version=settings.OB_VERSION,
                cache_hit=True
            ),
            data=cached_data
        )

    # 3. Lock per key to prevent cache stampede
    lock = await cache.get_lock(uid, region)
    async with lock:
        # Check cache again after acquiring lock
        cached_data = cache.get(uid, region)
        if cached_data:
            duration = int((time.monotonic() - start_time) * 1000)
            return PlayerResponse(
                metadata=ResponseMetadata(
                    request_uid=uid,
                    request_region=region,
                    fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    response_time_ms=duration,
                    api_version=settings.OB_VERSION,
                    cache_hit=True
                ),
                data=cached_data
            )

        try:
            # 4. Build Endpoint URL
            base_url = get_region_url(region)
            if not base_url:
                raise FFError(ErrorCode.INVALID_REGION, f"Region {region} URL not found.")
            url = f"{base_url}/api/v1/account"

            # 5. Encode & Encrypt Request
            proto_bytes = encode_request(uid, region, settings.OB_VERSION)
            encrypted_payload = aes_encrypt(proto_bytes)

            # 6. Perform Request
            raw_response = await transport.post(url, encrypted_payload)

            # 7. Decrypt & Decode Response
            player_data = decode_player_data(raw_response)

            # 8. Store in Cache
            cache.set(uid, region, player_data)

            duration = int((time.monotonic() - start_time) * 1000)
            return PlayerResponse(
                metadata=ResponseMetadata(
                    request_uid=uid,
                    request_region=region,
                    fetched_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    response_time_ms=duration,
                    api_version=settings.OB_VERSION,
                    cache_hit=False
                ),
                data=player_data
            )

        except FFError:
            raise
        except Exception as e:
            logger.exception(f"Unexpected orchestrator error for {uid} ({region})")
            raise FFError(
                ErrorCode.SERVICE_UNAVAILABLE,
                f"An unexpected error occurred during fetch: {str(e)}"
            )
