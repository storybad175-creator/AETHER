import pytest
from httpx import AsyncClient, ASGITransport
from main import app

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
    assert "INVALID_UID" in response.text

@pytest.mark.asyncio
async def test_player_invalid_region():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/player?uid=12345678&region=INVALID")
    assert response.status_code == 400
    assert "INVALID_REGION" in response.text

@pytest.mark.asyncio
async def test_batch_endpoint_basic():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/batch?uids=123,45678910&region=IND")
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 2
    # One is invalid, one might be valid but will fail in mock environment if not mocked
    # But safe_fetch should catch it
    assert results[0]["error"]["code"] == "INVALID_UID"
