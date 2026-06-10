from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
import binascii

class Settings(BaseSettings):
    """
    Application settings for Free Fire API.
    Loaded from environment variables or .env file.
    """
    # Garena guest credentials
    GARENA_GUEST_UID: str = Field(default="your_guest_uid_here")
    GARENA_GUEST_TOKEN: str = Field(default="your_guest_token_here")

    # AES crypto constants (Hex strings)
    # Community-extracted from Free Fire APK binary analysis
    AES_KEY: str = Field(default="00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")
    AES_IV: str = Field(default="00112233445566778899aabbccddeeff")

    # Cache settings
    CACHE_TTL_SECONDS: int = Field(default=300)
    CACHE_MAX_ENTRIES: int = Field(default=500)

    # API settings
    OB_VERSION: str = Field(default="OB53")
    SERVER_PORT: int = Field(default=8080)
    LOG_LEVEL: str = Field(default="INFO")

    # Rate limiting
    RATE_LIMIT_RPM: int = Field(default=30)

    @field_validator("AES_KEY")
    @classmethod
    def validate_aes_key(cls, v: str) -> str:
        try:
            key = binascii.unhexlify(v)
            if len(key) != 32:
                raise ValueError("AES_KEY must be a 32-byte (64 character) hex string.")
        except binascii.Error:
            raise ValueError("AES_KEY must be a valid hex string.")
        return v

    @field_validator("AES_IV")
    @classmethod
    def validate_aes_iv(cls, v: str) -> str:
        try:
            iv = binascii.unhexlify(v)
            if len(iv) != 16:
                raise ValueError("AES_IV must be a 16-byte (32 character) hex string.")
        except binascii.Error:
            raise ValueError("AES_IV must be a valid hex string.")
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
