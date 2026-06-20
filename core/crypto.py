import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.

    NOTE ON AES_KEY and AES_IV:
    These constants are community-extracted from Free Fire APK binary analysis
    (e.g., via libil2cpp.so decompilation or Frida hooking on Garena's network modules).
    They must be 32-byte and 16-byte hex strings respectively.
    """
    def __init__(self):
        self._key = None
        self._iv = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        try:
            self._key = binascii.unhexlify(settings.AES_KEY)
            self._iv = binascii.unhexlify(settings.AES_IV)
            if len(self._key) != 32 or len(self._iv) != 16:
                raise ValueError("Invalid AES key or IV length")
        except (binascii.Error, ValueError) as e:
            logger.warning(f"Invalid AES keys in settings ({e}). Using placeholders for stability.")
            # Fallback for testing/placeholders
            self._key = settings.AES_KEY.encode('utf-8').ljust(32, b'\0')[:32]
            self._iv = settings.AES_IV.encode('utf-8').ljust(16, b'\0')[:16]

        self._initialized = True

    def encrypt(self, raw: bytes) -> bytes:
        """Encrypts raw bytes using AES-CBC with PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
        return cipher.encrypt(pad(raw, AES.block_size))

    def decrypt(self, enc: bytes) -> bytes:
        """Decrypts encrypted bytes using AES-CBC and removes PKCS7 padding."""
        self._ensure_initialized()
        cipher = AES.new(self._key, AES.MODE_CBC, self._iv)
        try:
            return unpad(cipher.decrypt(enc), AES.block_size)
        except ValueError as e:
            # Re-raise with more context for FFError
            raise ValueError(f"AES Decryption/Padding error: {str(e)}")

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
