# Free Fire UID Verification API — APEX v3.0 UNLIMITED

A high-performance, asynchronous Python API and CLI for fetching comprehensive player data across all 14 Garena regions. Optimized for OB53 (April 2026).

## Features

- **All 14 Regions Supported**: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA.
- **Deep Data Retrieval**: Account info, BR/CS ranks, detailed stats (Solo/Duo/Squad), Guild info, Pet details, equipped cosmetics, and ban status.
- **Robust Architecture**:
  - AES-CBC payload encryption/decryption (PKCS7).
  - Dual Protobuf strategy (Compiled / Recursive Raw Binary fallback).
  - JWT lifecycle management with auto-refresh and proactive 60s window.
  - TTL In-memory cache with LRU-ish eviction and concurrency locks.
  - Exponential backoff and retry logic (1s, 3s, 7s).
- **Dual Interface**: FastAPI web server and a powerful colorized CLI.
- **Type Safety**: Full Pydantic v2 schemas with `Annotated` validation.

## Installation

### Standard Setup
```bash
git clone https://github.com/your-repo/ff-api.git
cd ff-api
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Garena credentials and AES constants
```

### Termux (Android)
```bash
pkg update && pkg upgrade
pkg install python rust binutils
pip install -r requirements.txt
cp .env.example .env
```

## Configuration (.env)

1. **Garena Guest Credentials**: Capture the `MajorLogin` request from the Free Fire app using Frida or a proxy (Burp/Proxyman) to get your `GARENA_GUEST_UID` and `GARENA_GUEST_TOKEN`.
2. **AES Constants**: `AES_KEY` (32-byte hex) and `AES_IV` (16-byte hex) are extracted from the APK's native libraries (`libil2cpp.so`).
3. **OB Version**: Update `OB_VERSION` in `.env` (e.g., `OB53`) when a new game update drops.

## Usage

### Web Server
```bash
python main.py --port 8080
```
Endpoints:
- `GET /player?uid={uid}&region={region}`
- `GET /batch?uids={u1,u2}&region={region}`
- `GET /health`
- `GET /regions`

### CLI
```bash
# Single lookup
python cli.py --uid 123456789 --region IND

# Batch lookup from file
python cli.py --batch uids.txt --region SG

# JSONL compact format
python cli.py --uid 123456789 --region BR --format compact

# List regions and health check
python cli.py --regions
python cli.py --health
```

## Testing
```bash
python -m pytest
```

## Disclaimer
This project is for educational and research purposes only. Use responsibly and respect Garena's Terms of Service.
