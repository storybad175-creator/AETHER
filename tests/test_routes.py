import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from main import app
from core.fetcher import fetch_player
from api.schemas import PlayerResponse, ResponseMetadata, PlayerData
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_regions_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/regions")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert "IND" in response.json()

@pytest.mark.asyncio
async def test_player_invalid_uid():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=123&region=IND")
    assert response.status_code == 400
    assert "INVALID_UID" in response.text
    assert "metadata" in response.json()

@pytest.mark.asyncio
async def test_batch_endpoint_partial_success():
    # Mock fetch_player to succeed for one and fail for another
    with patch("api.routes.fetch_player", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = [
            AsyncMock(), # Success will be handled by the actual PlayerResponse if we mock it right
            Exception("Network error")
        ]

        # Actually we need to return valid PlayerResponse or let it raise
        # Let's mock it more carefully

        async def side_effect(uid, region):
            if uid == "1234567":
                return PlayerResponse(
                    metadata=ResponseMetadata(
                        request_uid=uid, request_region=region,
                        fetched_at="now", response_time_ms=10,
                        api_version="OB53", cache_hit=False
                    ),
                    data=None # Simplified
                )
            else:
                raise Exception("Test Error")

        mock_fetch.side_effect = side_effect

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/batch?uids=1234567,9999999&region=IND")

        assert response.status_code == 200
        results = response.json()
        assert len(results) == 2
        assert results[0]["error"] is None
        assert results[1]["error"]["code"] == "SERVICE_UNAVAILABLE"
