import pytest
from fastapi.testclient import TestClient
from main import app
from unittest.mock import AsyncMock, patch, MagicMock
from api.schemas import PlayerResponse

# Use a function-scoped client to avoid state bleed
@pytest.fixture
def client():
    return TestClient(app)

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_regions_endpoint(client):
    response = client.get("/regions")
    assert response.status_code == 200
    assert len(response.json()) == 14

@patch("api.routes.fetch_player", new_callable=AsyncMock)
def test_player_endpoint_success(mock_fetch, client, mock_player_data):
    mock_fetch.return_value = PlayerResponse(
        metadata={
            "request_uid": "12345",
            "request_region": "IND",
            "fetched_at": "2026-04-11T14:32:07Z",
            "response_time_ms": 100,
            "api_version": "OB53",
            "cache_hit": False
        },
        data=mock_player_data
    )

    response = client.get("/player?uid=4899748638&region=IND")
    assert response.status_code == 200
    assert response.json()["data"]["account"]["uid"] == "4899748638"

def test_player_endpoint_invalid_uid(client):
    # This triggers FastAPI Query validation (min_length/max_length/pattern)
    # Our schemas.py also has @field_validator but that's in fetch_player.
    # FastAPI's Annotated Query params trigger 422.
    response = client.get("/player?uid=123&region=IND")
    assert response.status_code == 422

def test_rate_limit_middleware(client):
    # We need to ensure settings.RATE_LIMIT_RPM is low
    with patch("api.middleware.settings.RATE_LIMIT_RPM", 2):
        # Fresh visits for each test is hard because it's on the app object
        # But we can try to hit it many times.
        responses = [client.get("/health") for _ in range(5)]
        status_codes = [r.status_code for r in responses]
        assert 429 in status_codes
