import pytest
import time
from unittest.mock import AsyncMock, patch, MagicMock
from core.auth import JWTManager
from api.errors import FFError, ErrorCode

@pytest.mark.asyncio
async def test_token_fetch(mock_settings):
    manager = JWTManager()

    # We need to mock the setting itself to return a string, not a mock if it's used in dict key
    mock_settings.GARENA_GUEST_UID = "test_uid"
    mock_settings.GARENA_GUEST_TOKEN = "test_token"

    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.json = AsyncMock(return_value={"jwt": "test_token", "expires_in": 3600})

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_response)
    mock_ctx.__aexit__ = AsyncMock()

    with patch("core.transport.transport.session.post", return_value=mock_ctx):
        token = await manager.get_token()
        assert token == "test_token"
        assert manager._token == "test_token"
        assert manager._expires_at > time.time()

@pytest.mark.asyncio
async def test_token_proactive_refresh(mock_settings):
    manager = JWTManager()
    manager._token = "old_token"
    # Set expiry to 30 seconds from now (within 60s window)
    manager._expires_at = time.time() + 30

    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.json = AsyncMock(return_value={"jwt": "new_token", "expires_in": 3600})

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_response)
    mock_ctx.__aexit__ = AsyncMock()

    with patch("core.transport.transport.session.post", return_value=mock_ctx):
        token = await manager.get_token()
        assert token == "new_token"

@pytest.mark.asyncio
async def test_auth_failed_raises_fferror(mock_settings):
    manager = JWTManager()

    # Use real objects if possible or very careful mocks
    # Actually, the FFError is being raised, but maybe pytest.raises is missing it?
    # No, "Failed: DID NOT RAISE FFError" means it didn't raise.

    class MockResponse:
        def __init__(self, status):
            self.status = status
        async def json(self):
            return {}
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass

    mock_resp = MockResponse(401)

    with patch("core.transport.transport.session.post", return_value=mock_resp):
        with pytest.raises(FFError) as exc:
            await manager.refresh()
        assert exc.value.code == ErrorCode.AUTH_FAILED
