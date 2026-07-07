import pytest
from httpx import ASGITransport, AsyncClient
from main import app
from unittest.mock import AsyncMock, patch

@pytest.fixture
def transport():
    return ASGITransport(app=app)

@pytest.mark.asyncio
async def test_health_endpoint(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_regions_endpoint(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/regions")
    assert response.status_code == 200
    assert "IND" in response.json()

@pytest.mark.asyncio
async def test_player_endpoint_invalid_uid(transport):
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/player?uid=123&region=IND")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_UID"

@pytest.mark.asyncio
async def test_player_endpoint_success(transport, mock_player_data_dict):
    with patch("api.routes.fetch_player", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.return_value = {
            "metadata": {
                "request_uid": "4899748638", "request_region": "IND", "fetched_at": "...",
                "response_time_ms": 100, "api_version": "OB53", "cache_hit": False
            },
            "data": mock_player_data_dict,
            "error": None
        }
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/player?uid=4899748638&region=IND")

        assert response.status_code == 200
        assert response.json()["data"]["account"]["nickname"] == "Ƭɴɪᴛᴀᴄʜɪ"
        assert "X-Request-ID" in response.headers
