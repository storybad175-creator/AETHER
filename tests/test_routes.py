import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_player_valid(mock_settings):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Mocking fetch_player to avoid network
        with patch("api.routes.fetch_player", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {
                "metadata": {
                    "request_uid": "4899748638",
                    "request_region": "IND",
                    "fetched_at": "2026-04-11T14:32:07Z",
                    "response_time_ms": 342,
                    "api_version": "OB53",
                    "cache_hit": False
                },
                "data": {
                    "account": {"uid": "4899748638", "nickname": "TestPlayer"},
                    "rank": {"battle_royale": {"rank_name": "Heroic"}, "clash_squad": {"rank_name": "Gold"}},
                    "stats": {"battle_royale": {"solo": {}, "duo": {}, "squad": {}}},
                    "social": {},
                    "cosmetics": {},
                    "pass": {},
                    "credit": {},
                    "ban": {}
                }
            }
            response = await ac.get("/player?uid=4899748638&region=IND")
    assert response.status_code == 200
    assert "TestPlayer" in response.text

@pytest.mark.asyncio
async def test_player_invalid_uid():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=123&region=IND")
    assert response.status_code == 400
    assert "INVALID_UID" in response.text

@pytest.mark.asyncio
async def test_batch_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        with patch("api.routes.fetch_player", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {"metadata": {"request_uid": "1", "request_region": "IND", "fetched_at": "", "response_time_ms": 0, "api_version": "", "cache_hit": False}}
            response = await ac.get("/batch?uids=4899748638,4899748639&region=IND")
    assert response.status_code == 200
    assert len(response.json()) == 2

@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
