import pytest
import time
from unittest.mock import AsyncMock, patch
from core.auth import JWTManager
from api.errors import FFError

@pytest.mark.asyncio
async def test_token_fetch(mock_settings):
    manager = JWTManager()

    mock_resp = AsyncMock()
    mock_resp.__aenter__.return_value.status = 200
    mock_resp.__aenter__.return_value.json.return_value = {"jwt": "new.token", "expires_in": 3600}

    with patch("core.transport.transport.session.post", return_value=mock_resp):
        token = await manager.get_token()
        assert token == "new.token"
        assert manager._token == "new.token"

@pytest.mark.asyncio
async def test_token_proactive_refresh(mock_settings):
    manager = JWTManager()
    manager._token = "old.token"
    # Expires in 30 seconds
    manager._expires_at = time.time() + 30

    mock_resp = AsyncMock()
    mock_resp.__aenter__.return_value.status = 200
    mock_resp.__aenter__.return_value.json.return_value = {"jwt": "refreshed.token", "expires_in": 3600}

    with patch("core.transport.transport.session.post", return_value=mock_resp):
        token = await manager.get_token()
        assert token == "refreshed.token"

@pytest.mark.asyncio
async def test_force_refresh(mock_settings):
    manager = JWTManager()
    manager._token = "cached.token"
    manager._expires_at = 9999999999

    manager.force_refresh()
    assert manager._token is None
    assert manager._expires_at == 0

@pytest.mark.asyncio
async def test_auth_failure_raises_fferror(mock_settings):
    manager = JWTManager()
    mock_resp = AsyncMock()
    mock_resp.__aenter__.return_value.status = 401

    with patch("core.transport.transport.session.post", return_value=mock_resp):
        with pytest.raises(FFError):
            await manager.refresh()
