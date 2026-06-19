import time
import logging
import asyncio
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
    Implements validation, caching, encryption, network transport, and decoding.

    Ensures thread-safety during concurrent same-UID requests via per-key locking.
    """
    start_time = time.monotonic()
    request_id = f"{region}-{uid}"

    # 1. Validation (Ensures UID and Region follow strict constraints)
    try:
        req = PlayerRequest(uid=uid, region=region)
        uid = req.uid
        region = req.region
    except Exception as e:
        # Re-raising for global middleware to catch and format
        raise

    # 2. Fast Cache Check (Non-blocking)
    cached_data = cache.get(uid, region)
    if cached_data:
        duration = int((time.monotonic() - start_time) * 1000)
        logger.info(f"[{request_id}] Cache HIT in {duration}ms")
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

    # 3. Concurrency Lock (Prevents Cache Stampede/Thundering Herd)
    lock = await cache.get_lock(uid, region)
    async with lock:
        # Double-check cache after acquiring lock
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
            logger.info(f"[{request_id}] Cache MISS. Fetching from Garena...")

            # 4. Resolve Regional Endpoint
            base_url = get_region_url(region)
            if not base_url:
                raise FFError(ErrorCode.INVALID_REGION, f"No endpoint mapping found for region: {region}")

            url = f"{base_url}/api/v1/account"

            # 5. Encode Request Message (Protobuf Strategy B)
            proto_bytes = encode_request(uid, region, settings.OB_VERSION)

            # 6. Encrypt Payload (AES-CBC)
            encrypted_request = aes_encrypt(proto_bytes)

            # 7. Secure Network Transport (JWT + Retries + Backoff)
            raw_response = await transport.post(url, encrypted_request)

            # 8. Decrypt & Decode Response (AES + Protobuf Strategy B)
            player_data = decode_player_data(raw_response)

            # 9. Populate Cache for Future Requests
            cache.set(uid, region, player_data)

            duration = int((time.monotonic() - start_time) * 1000)
            logger.info(f"[{request_id}] Successfully fetched in {duration}ms")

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
            # Pass through typed errors
            raise
        except Exception as e:
            logger.exception(f"[{request_id}] Unhandled orchestrator failure")
            raise FFError(
                ErrorCode.SERVICE_UNAVAILABLE,
                f"An unexpected system error occurred: {str(e)}"
            )
