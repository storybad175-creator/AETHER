from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.

    To obtain Garena credentials:
    1. Set up a proxy (Burp Suite, Proxyman) or use Frida on a mobile device.
    2. Open Free Fire and login as a Guest.
    3. Capture the HTTPS POST request to 'https://loginbp.ggblueshark.com/MajorLogin'.
    4. Extract the 'uid' and 'token' from the request body.

    To obtain AES constants:
    1. Decompile the Free Fire APK.
    2. Analyze 'libil2cpp.so' or 'libunity.so' using a tool like Ghidra or IDA Pro.
    3. Search for community-documented AES key/IV extraction patterns.
    """
    # Garena guest credentials
    GARENA_GUEST_UID: str = Field(default="your_guest_uid_here")
    GARENA_GUEST_TOKEN: str = Field(default="your_guest_token_here")

    # AES crypto constants (Hex strings)
    AES_KEY: str = Field(default="your_32_byte_hex_key_here")
    AES_IV: str = Field(default="your_16_byte_hex_iv_here")

    # Cache settings
    CACHE_TTL_SECONDS: int = Field(default=300)
    CACHE_MAX_ENTRIES: int = Field(default=500)

    # API settings
    OB_VERSION: str = Field(default="OB53")
    SERVER_PORT: int = Field(default=8080)
    LOG_LEVEL: str = Field(default="INFO")

    # Rate limiting
    RATE_LIMIT_RPM: int = Field(default=30)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
