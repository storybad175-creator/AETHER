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
        response = await ac.get("/player?uid=123456789&region=XYZ")
    assert response.status_code == 400
    assert "INVALID_REGION" in response.text

@pytest.mark.asyncio
async def test_batch_endpoint_mixed_results():
    # One invalid UID, one potentially valid but will likely fail in mock/real environment if not handled
    # For this test, we just check that the batch endpoint returns a list and handles the invalid one
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/batch?uids=123,4899748638&region=IND")
    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)
    assert len(results) == 2
    # First one should be error
    assert results[0]["error"]["code"] == "INVALID_UID"
