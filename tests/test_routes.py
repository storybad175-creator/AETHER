import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from api.routes import router
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from api.schemas import PlayerResponse

@pytest.fixture
def app():
    from main import app
    return app

@pytest.mark.asyncio
async def test_health_endpoint(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_regions_endpoint(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/regions")
    assert response.status_code == 200
    assert "IND" in response.json()
    assert len(response.json()) == 14

@pytest.mark.asyncio
async def test_invalid_uid_validation(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=123&region=IND")
    assert response.status_code == 400
    # Our middleware might convert ValidationError to INVALID_UID or INVALID_INPUT
    assert response.json()["error"]["code"] in ["INVALID_INPUT", "INVALID_UID"]

@pytest.mark.asyncio
async def test_invalid_region_validation(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=123456789&region=XYZ")
    assert response.status_code == 400
    assert response.json()["error"]["code"] in ["INVALID_INPUT", "INVALID_REGION", "INVALID_UID"]

@pytest.mark.asyncio
async def test_batch_endpoint_concurrent(app):
    # Create a dummy valid response that matches the schema
    dummy_data = {
        "metadata": {
            "request_uid": "123456789",
            "request_region": "IND",
            "fetched_at": "2026-04-11T14:32:07Z",
            "response_time_ms": 100,
            "api_version": "OB53",
            "cache_hit": False
        },
        "data": {
            "account": {"uid": "123456789"},
            "rank": {
                "battle_royale": {"rank_name": "Bronze I"},
                "clash_squad": {"rank_name": "Bronze I"}
            },
            "stats": {
                "battle_royale": {"solo": {}, "duo": {}, "squad": {}},
                "clash_squad": {"ranked": {}}
            },
            "social": {"guild": None},
            "pet": None,
            "cosmetics": {},
            "pass": {"booyah_pass_level": 0},
            "credit": {"score": 100},
            "ban": {"is_banned": False}
        },
        "error": None
    }
    valid_resp = PlayerResponse(**dummy_data)

    with patch("api.routes.fetch_player", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.return_value = valid_resp
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/batch?uids=123456789,987654321&region=IND")
        assert response.status_code == 200
        assert len(response.json()) == 2
        assert mock_fetch.call_count == 2
