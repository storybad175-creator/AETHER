# Free Fire UID Verification API — APEX v3.0 UNLIMITED

A high-performance, asynchronous Python API and CLI for fetching comprehensive player data across all 14 Garena regions. Optimized for OB53 (April 2026).

## Features

- **All 14 Regions Supported**: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA.
- **Deep Data Retrieval**: Account info, BR/CS ranks, detailed stats (Solo/Duo/Squad), Guild info, Pet details, equipped cosmetics, and ban status.
- **Robust Architecture**:
  - AES-CBC payload encryption/decryption (Reverse-engineered Garena pipeline).
  - Protobuf Strategy B (Raw binary parsing without schema dependency).
  - JWT lifecycle management with auto-refresh via Garena MajorLogin.
  - TTL In-memory cache with LRU eviction and stampede protection.
  - Exponential backoff and retry logic for network stability.
- **Dual Interface**: FastAPI web server and a colorized CLI with batch support.

## Installation

### Standard Setup
```bash
git clone https://github.com/your-repo/ff-api.git
cd ff-api
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials
```

### Termux (Android)
```bash
pkg update && pkg upgrade
pkg install python rust binutils
pip install -r requirements.txt
```

## Configuration (.env)

1. **Garena Guest Credentials**: Use Frida or a proxy (like Burp/Proxyman) to capture the `MajorLogin` request from the Free Fire app to get your guest UID and Token.
2. **AES Constants**: Key and IV are extracted from the APK's native libraries (`libil2cpp.so` or `libunity.so`). They must be provided as hex strings in `.env`.
3. **OB Version**: Update `OB_VERSION` in `.env` when a new game update is released (Current: `OB53`).

## Usage

### Web Server
```bash
python main.py --port 8080
```
Endpoints:
- `GET /player?uid={uid}&region={region}`: Single player lookup.
- `GET /batch?uids={u1,u2}&region={region}`: Concurrent lookup for up to 10 UIDs.
- `GET /health`: System health and version info.
- `GET /regions`: List all 14 supported regions.

### CLI
```bash
# Single lookup
python cli.py --uid 4899748638 --region IND

# Compact JSON output
python cli.py --uid 4899748638 --region IND --format compact

# Batch lookup from file (prints results as JSONL)
python cli.py --batch uids.txt --region SG

# Health check
python cli.py --health
```

## Testing
```bash
# Run all tests
python -m pytest

# Run specific test modules
python -m pytest tests/test_decode.py
python -m pytest tests/test_auth.py
```

## Failure Modes & Recovery

- **401 Unauthorized**: Handled by `JWTManager` which automatically refreshes the token and retries.
- **404 Player Not Found**: Suggests checking other regions (SG, IND, BR, ID).
- **429 Rate Limit**: Respects `Retry-After` headers and applies exponential backoff.
- **AES Key Rotation**: Detected during decryption; raises a `DECODE_ERROR` with specific instructions to update `.env`.

## Disclaimer
This project is for educational and research purposes only. Use responsibly and respect Garena's Terms of Service.
