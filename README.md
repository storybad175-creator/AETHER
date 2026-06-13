# FREE FIRE UID VERIFICATION API — APEX v3.0 UNLIMITED

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-green.svg)](https://fastapi.tiangolo.com/)
[![OB Version](https://img.shields.io/badge/OB_Version-OB53-orange.svg)](#)

The definitive, production-ready implementation for fetching comprehensive Free Fire player data across all 14 Garena regions. Engineered for high performance, low-spec compatibility, and long-term maintainability.

## 🚀 Key Features

- **Multi-Region Support**: Full coverage for all 14 Garena regions (IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA).
- **Deep Data Extraction**: Retrieves 60+ fields including account info, BR/CS rankings, detailed combat stats, guild data, pets, and cosmetics.
- **Advanced Architecture**:
  - **AES-CBC Encryption**: Correct wire-protocol encryption using community-extracted keys.
  - **Recursive Protobuf Strategy**: Dual-mode decoding (Compiled fallback to Raw Binary) for maximum reliability.
  - **JWT Lifecycle Manager**: Automated authentication with proactive token refresh.
  - **High-Performance Transport**: Asynchronous `aiohttp` stack with exponential backoff and retry logic.
  - **Thread-Safe TTL Cache**: In-memory caching with LRU eviction to minimize API latency.
- **Developer First**:
  - **Dual Interface**: Fully featured FastAPI web server and a powerful argparse CLI.
  - **Type Safety**: Pydantic v2 models for all requests and responses.
  - **Robust Error Handling**: Typed error codes (e.g., `INVALID_UID`, `PLAYER_NOT_FOUND`) with actionable metadata.

## 🛠 Installation

### Standard Environment
```bash
git clone https://github.com/your-repo/ff-api.git
cd ff-api
pip install -r requirements.txt
cp .env.example .env
```

### Termux (Android)
```bash
pkg update && pkg upgrade
pkg install python rust binutils
pip install -r requirements.txt
cp .env.example .env
```

## ⚙️ Configuration (.env)

Edit the `.env` file with your credentials:

1.  **Garena Guest Credentials**:
    *   Capture the `MajorLogin` request from the Free Fire app using Frida or a proxy (Burp/Proxyman).
    *   Set `GARENA_GUEST_UID` and `GARENA_GUEST_TOKEN`.
2.  **AES Constants**:
    *   `AES_KEY` (32-byte hex) and `AES_IV` (16-byte hex) are extracted from APK analysis (`libil2cpp.so`).
3.  **OB Version**:
    *   Update `OB_VERSION` (e.g., `OB53`) when a new game update drops.

## 🚦 Usage

### Web Server (FastAPI)
Start the server with automatic port conflict resolution:
```bash
python main.py --port 8080
```
**Endpoints:**
- `GET /player?uid={uid}&region={region}`: Fetch detailed player profile.
- `GET /batch?uids={u1,u2}&region={region}`: Fetch up to 10 players concurrently.
- `GET /health`: Verify system status and JWT validity.
- `GET /regions`: List all 14 supported region codes.

### CLI Tool
Powerful command-line interface for manual lookups and batch processing.
```bash
# Single lookup with colorized output
python cli.py --uid 123456789 --region IND

# Batch lookup from file (outputs JSONL)
python cli.py --batch uids.txt --region SG

# Health check
python cli.py --health
```

## 🧪 Testing
The repository includes a comprehensive 4-module pytest suite with mocks for offline verification.
```bash
python -m pytest
```

## 📜 Legal Notice
This project is an unofficial community effort. It is **not** affiliated with, endorsed by, or associated with Garena. This tool is provided for educational and research purposes only. Use responsibly and in accordance with Garena's Terms of Service.
