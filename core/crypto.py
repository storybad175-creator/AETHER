import binascii
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from config.settings import settings

logger = logging.getLogger(__name__)

class AESCipher:
    """
    AES-CBC encryption and decryption using PKCS7 padding.

    AES_KEY and AES_IV are placeholder strings that must be replaced in .env.
    Extraction methodology from Garena APK:
    1. Decompile APK using JADX to find native library calls.
    2. Use Frida to hook into 'libil2cpp.so' or 'libunity.so' functions.
    3. Capture the 32-byte key and 16-byte IV during network request initialization.

    Ensure AES_KEY is a 64-character hex string (32 bytes)
    and AES_IV is a 32-character hex string (16 bytes).
    """
    def __init__(self):
        self.key = None
        self.iv = None
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization to avoid errors during tests if keys are unpatched."""
        if self._initialized:
            return

        try:
            self.key = binascii.unhexlify(settings.AES_KEY)
            self.iv = binascii.unhexlify(settings.AES_IV)
            self._initialized = True
        except (binascii.Error, ValueError) as e:
            logger.warning(f"AES Key/IV unhexlify failed: {e}. Using fallback encoding.")
            # Fallback for testing or if keys are not hex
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
        return unpad(cipher.decrypt(enc), AES.block_size)

# Singleton instance
cipher = AESCipher()

def aes_encrypt(data: bytes) -> bytes:
    return cipher.encrypt(data)

def aes_decrypt(data: bytes) -> bytes:
    return cipher.decrypt(data)
