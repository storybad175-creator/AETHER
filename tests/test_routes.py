import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from unittest.mock import AsyncMock, patch
from api.schemas import PlayerResponse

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
    assert "IND" in response.json()

@pytest.mark.asyncio
async def test_player_invalid_uid():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=123&region=IND")
    assert response.status_code == 400
    # Error handler should return INVALID_INPUT from ValidationError
    assert response.json()["error"]["code"] == "INVALID_INPUT"

@pytest.mark.asyncio
async def test_batch_endpoint_mock():
    # Mock fetch_player to avoid network
    mock_resp = PlayerResponse(
        metadata={
            "request_uid": "123456", "request_region": "IND",
            "fetched_at": "now", "response_time_ms": 1,
            "api_version": "OB53", "cache_hit": False
        },
        data=None,
        error=None
    )
    with patch("api.routes.fetch_player", return_value=mock_resp):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/batch?uids=123456,789012&region=IND")
        assert response.status_code == 200
        assert len(response.json()) == 2
