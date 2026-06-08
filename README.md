# Free Fire UID Verification API — APEX v3.0 UNLIMITED

A high-performance, asynchronous Python API and CLI for fetching comprehensive player data across all 14 Garena regions. Optimized for OB53 (April 2026).

## Features

- **All 14 Regions Supported**: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA.
- **Deep Data Retrieval**: Account info, BR/CS ranks, detailed stats (Solo/Duo/Squad), Guild info, Pet details, equipped cosmetics, and ban status.
- **Robust Architecture**:
  - AES-CBC payload encryption/decryption (PKCS7).
  - Dual Protobuf strategy (Compiled / Raw Binary recursive fallback).
  - JWT lifecycle management with proactive refresh (60s window).
  - TTL In-memory cache with LRU eviction and per-key locking.
  - Exponential backoff (1s, 3s, 7s) and automatic 401/429 retries.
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

1. **Garena Guest Credentials**: Use Frida or a proxy (like Burp/Proxyman) to capture the `MajorLogin` request from the Free Fire app to get your guest UID and Token.
2. **AES Constants**: Key and IV are extracted from the APK's native libraries (`libil2cpp.so` or `libunity.so`).
3. **OB Version**: Update `OB_VERSION` in `.env` when a new game update is released (currently `OB53`).

## Usage

### Web Server
```bash
python main.py --port 8080
```
Endpoints:
- `GET /player?uid={uid}&region={region}`
- `GET /batch?uids={u1,u2}&region={region}` (Supports up to 10 concurrent lookups)
- `GET /health`
- `GET /regions`

### CLI
```bash
# Single lookup
python cli.py --uid 123456789 --region IND

# Batch lookup from file (processes concurrently in chunks of 10)
python cli.py --batch uids.txt --region SG

# List regions
python cli.py --regions

# Health check (verifies Garena JWT status)
python cli.py --health
```

## Testing
```bash
python -m pytest
```

## Disclaimer
This project is for educational and research purposes only. Use responsibly and respect Garena's Terms of Service.
