import pytest
import time
import asyncio
from unittest.mock import AsyncMock, patch
from core.auth import JWTManager
from api.errors import FFError

@pytest.mark.asyncio
async def test_token_fetch(mock_settings):
    """Verifies that get_token fetches and caches a new token if none exists."""
    manager = JWTManager()

    mock_resp = AsyncMock()
    mock_resp.status = 200
    mock_resp.json.return_value = {"jwt": "new.jwt.token", "expires_in": 3600}

    with patch("core.transport.transport.session.post") as mock_post:
        mock_post.return_value.__aenter__.return_value = mock_resp

        token = await manager.get_token()
        assert token == "new.jwt.token"
        assert manager._token == "new.jwt.token"
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_token_proactive_refresh(mock_settings):
    """Verifies that token is refreshed when close to expiry (within 60s)."""
    manager = JWTManager()
    manager._token = "old.token"
    # Set expiry to 30 seconds from now
    manager._expires_at = time.time() + 30

    mock_resp = AsyncMock()
    mock_resp.status = 200
    mock_resp.json.return_value = {"jwt": "refreshed.token", "expires_in": 3600}

    with patch("core.transport.transport.session.post") as mock_post:
        mock_post.return_value.__aenter__.return_value = mock_resp

        token = await manager.get_token()
        assert token == "refreshed.token"
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_auth_failed_raises_fferror(mock_settings):
    """Verifies that a non-200 response during refresh raises an FFError."""
    manager = JWTManager()

    mock_resp = AsyncMock()
    mock_resp.status = 401

    with patch("core.transport.transport.session.post") as mock_post:
        mock_post.return_value.__aenter__.return_value = mock_resp

        with pytest.raises(FFError) as exc:
            await manager.refresh()
        assert "authentication failed" in exc.value.message.lower()
