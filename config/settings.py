from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.
    """
    # ── Garena guest credentials ──────────────────────────────────────
    GARENA_GUEST_UID: str = Field(default="your_guest_uid_here", alias="GARENA_GUEST_UID")
    GARENA_GUEST_TOKEN: str = Field(default="your_guest_token_here", alias="GARENA_GUEST_TOKEN")

    # ── AES crypto constants ──────────────────────────────────────────
    # Community-extracted from Free Fire APK binary analysis.
    # Key and IV are extracted from the APK's native libraries (libil2cpp.so or libunity.so).
    # These must be provided as 32-byte (key) and 16-byte (IV) hex strings in the .env file.
    AES_KEY: str = Field(default="your_32_byte_hex_key_here", alias="AES_KEY")
    AES_IV: str = Field(default="your_16_byte_hex_iv_here", alias="AES_IV")

    # ── Cache settings ────────────────────────────────────────────────
    CACHE_TTL_SECONDS: int = Field(default=300, alias="CACHE_TTL_SECONDS")
    CACHE_MAX_ENTRIES: int = Field(default=500, alias="CACHE_MAX_ENTRIES")

    # ── API settings ──────────────────────────────────────────────────
    OB_VERSION: str = Field(default="OB53", alias="OB_VERSION")
    SERVER_PORT: int = Field(default=8080, alias="SERVER_PORT")
    LOG_LEVEL: str = Field(default="INFO", alias="LOG_LEVEL")

    # ── Rate limiting ─────────────────────────────────────────────────
    RATE_LIMIT_RPM: int = Field(default=30, alias="RATE_LIMIT_RPM")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True
    )

settings = Settings()
