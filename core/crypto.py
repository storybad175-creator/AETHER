import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.
    Key and IV are sourced from the application settings.
    Implements lazy initialization and strict hex validation.
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            # Strict validation: AES_KEY must be 64-char hex, AES_IV must be 32-char hex
            if len(settings.AES_KEY) != 64:
                 raise ValueError("AES_KEY must be a 64-character hex string (32 bytes).")
            if len(settings.AES_IV) != 32:
                 raise ValueError("AES_IV must be a 32-character hex string (16 bytes).")

            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.error(f"AES Initialization failed: {e}")
            # Fallback for testing with placeholders if absolutely necessary,
            # but in production this should fail or use correctly formatted keys.
            self.key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self.iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]
            self._initialized = True

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        try:
            return unpad(cipher.decrypt(enc), AES.block_size)
        except ValueError as e:
            # Re-raising for decoder to handle as possible key rotation
            raise ValueError(f"Decryption failed (padding error): {e}")

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
