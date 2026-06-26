# Free Fire UID Verification API — APEX v3.0 UNLIMITED

A high-performance, asynchronous Python API and CLI for fetching comprehensive player data across all 14 Garena regions. Optimized for OB53 (April 2026).

## Features

- **All 14 Regions Supported**: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA.
- **Deep Data Retrieval**: Account info, BR/CS ranks, detailed stats (Solo/Duo/Squad), Guild info, Pet details, equipped cosmetics, and ban status.
- **Robust Architecture**:
  - AES-CBC payload encryption/decryption (Strategy B recursive parsing).
  - Dual Protobuf strategy (Compiled / Raw Binary fallback).
  - JWT lifecycle management with auto-refresh and proactive expiry handling.
  - TTL In-memory cache with LRU eviction and stampede protection.
  - Exponential backoff and retry logic (4 attempts).
- **Dual Interface**: FastAPI web server and a powerful CLI.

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

1. **Garena Guest Credentials**: Use Frida or a proxy (like Burp/Proxyman) to capture the `MajorLogin` request from the Free Fire app to get your `GARENA_GUEST_UID` and `GARENA_GUEST_TOKEN`.
2. **AES Constants**: `AES_KEY` (32-byte hex) and `AES_IV` (16-byte hex) are extracted from the APK's native libraries.
3. **OB Version**: Update `OB_VERSION` in `.env` when a new game update is released.

## Usage

### Web Server
```bash
python main.py --port 8080
```
Endpoints:
- `GET /player?uid={uid}&region={region}`: Single player lookup.
- `GET /batch?uids={u1,u2}&region={region}`: Up to 10 players concurrently.
- `GET /health`: System health and version.
- `GET /regions`: List supported region codes.

### CLI
```bash
# Single lookup
python cli.py --uid 123456789 --region IND

# Batch lookup from file (JSONL output)
python cli.py --batch uids.txt --region SG

# List regions
python cli.py --regions
```

## Testing
```bash
python -m pytest
```

## Disclaimer
This project is for educational and research purposes only. Use responsibly and respect Garena's Terms of Service.
