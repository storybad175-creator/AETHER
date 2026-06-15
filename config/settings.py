from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.
    """
    # Garena guest credentials
    GARENA_GUEST_UID: str = Field(default="your_guest_uid_here")
    GARENA_GUEST_TOKEN: str = Field(default="your_guest_token_here")

    # AES crypto constants (Hex strings)
    # -------------------------------------------------------------------------
    # IMPORTANT: These are community-extracted constants from the Free Fire APK.
    # They are typically found in libil2cpp.so or libunity.so via static analysis.
    # To obtain real values, search community documentation (e.g. GitHub/Discord)
    # for "Free Fire AES KEY OB53".
    # AES_KEY must be a 32-byte hex string (64 chars).
    # AES_IV must be a 16-byte hex string (32 chars).
    # -------------------------------------------------------------------------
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
