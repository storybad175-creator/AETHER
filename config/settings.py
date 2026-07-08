from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.
    """
    # Garena guest credentials
    garena_guest_uid: str = Field(default="your_guest_uid_here", alias="GARENA_GUEST_UID")
    garena_guest_token: str = Field(default="your_guest_token_here", alias="GARENA_GUEST_TOKEN")

    # AES crypto constants (Hex strings)
    # These constants are typically extracted from the Free Fire APK binary
    # (specifically libil2cpp.so or via Frida instrumentation of the
    # C# network dispatcher). They must be valid hex strings.
    # AES_KEY: 32-byte hex (64 chars)
    # AES_IV: 16-byte hex (32 chars)
    aes_key: str = Field(default="your_32_byte_hex_key_here", alias="AES_KEY")
    aes_iv: str = Field(default="your_16_byte_hex_iv_here", alias="AES_IV")

    # Cache settings
    cache_ttl_seconds: int = Field(default=300, alias="CACHE_TTL_SECONDS")
    cache_max_entries: int = Field(default=500, alias="CACHE_MAX_ENTRIES")

    # API settings
    ob_version: str = Field(default="OB53", alias="OB_VERSION")
    server_port: int = Field(default=8080, alias="SERVER_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Rate limiting
    rate_limit_rpm: int = Field(default=30, alias="RATE_LIMIT_RPM")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
