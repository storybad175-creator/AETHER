from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.
    """
    # Garena guest credentials
    GARENA_GUEST_UID: str = Field(default="your_guest_uid_here", alias="GARENA_GUEST_UID")
    GARENA_GUEST_TOKEN: str = Field(default="your_guest_token_here", alias="GARENA_GUEST_TOKEN")

    # AES crypto constants (Hex strings)
    # -------------------------------------------------------------------------
    # AES_KEY and AES_IV are presented as placeholder strings.
    # To obtain the real values, you must perform APK analysis on Garena Free Fire
    # binary (libil2cpp.so or libunity.so) using tools like Ghidra, Frida, or
    # community extraction scripts.
    #
    # KEY: Must be a 32-byte (64-character) hex string.
    # IV:  Must be a 16-byte (32-character) hex string.
    # -------------------------------------------------------------------------
    AES_KEY: str = Field(default="your_32_byte_hex_key_here", alias="AES_KEY")
    AES_IV: str = Field(default="your_16_byte_hex_iv_here", alias="AES_IV")

    # Cache settings
    CACHE_TTL_SECONDS: int = Field(default=300, alias="CACHE_TTL_SECONDS")
    CACHE_MAX_ENTRIES: int = Field(default=500, alias="CACHE_MAX_ENTRIES")

    # API settings
    OB_VERSION: str = Field(default="OB53", alias="OB_VERSION")
    SERVER_PORT: int = Field(default=8080, alias="SERVER_PORT")
    LOG_LEVEL: str = Field(default="INFO", alias="LOG_LEVEL")

    # Rate limiting
    RATE_LIMIT_RPM: int = Field(default=30, alias="RATE_LIMIT_RPM")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True
    )

settings = Settings()
