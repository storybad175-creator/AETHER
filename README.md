# Free Fire UID Verification API — APEX v3.0 UNLIMITED

[![OB53](https://img.shields.io/badge/OB-53-orange.svg)](https://ff.garena.com/)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Production-green.svg)](https://fastapi.tiangolo.com/)

The definitive, zero-shortcut implementation for fetching comprehensive Free Fire player data. Reverse-engineered for maximum reliability and depth across all 14 Garena regions.

## 🚀 Features

- **Multi-Region Excellence**: Native support for IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, and NA.
- **Deep Data Pipeline**: Extracts Account Info, BR/CS Ranks, Solo/Duo/Squad Stats, Guild/Social, Pet, Cosmetics, and Ban status.
- **Advanced Architecture**:
  - **Protobuf Strategy B**: Raw binary recursive decoding without .proto dependency.
  - **AES-CBC Secure Wire**: Production-grade encryption/decryption of Garena payloads.
  - **JWT Lifecycle Manager**: Proactive 60s refresh window for guest authentication.
  - **Concurrency Shield**: TTL-LRU Cache with per-key `asyncio.Lock` to prevent thundering herd.
  - **Resilient Transport**: Exponential backoff with 4x retry policy and region-mismatch detection.
- **Hybrid Interface**: Full-featured FastAPI web server + a powerful ANSI-colored CLI utility.

## 🛠 Installation

### Linux / Windows / macOS
```bash
git clone https://github.com/apex-dev/ff-api-v3.git
cd ff-api-v3
pip install -r requirements.txt
cp .env.example .env
# Configure your .env with valid credentials and AES keys
```

### Termux (Android)
```bash
pkg update && pkg upgrade
pkg install python rust binutils
pip install -r requirements.txt
```

## ⚙️ Configuration (.env)

| Key | Description |
|-----|-------------|
| `GARENA_GUEST_UID` | Extracted Guest UID from MajorLogin payload. |
| `GARENA_GUEST_TOKEN` | Extracted Guest Token (JWT/Access Token). |
| `AES_KEY` | 32-byte Hex string extracted from APK binary. |
| `AES_IV` | 16-byte Hex string extracted from APK binary. |
| `OB_VERSION` | Current Garena Release (e.g., `OB53`). |

> **Note**: For AES key extraction, analyze `libil2cpp.so` or hook the encryption methods using Frida.

## 📖 Usage

### Start Web Server
```bash
python main.py --port 8080
```
- `GET /player?uid={uid}&region=IND` — Fetch single player.
- `GET /batch?uids={u1,u2}&region=SG` — Fetch up to 10 players concurrently.

### Command Line Interface
```bash
# Pretty-print player profile
python cli.py --uid 123456789 --region BR

# Concurrent batch from file
python cli.py --batch uids.txt --region ID

# Health & Regions
python cli.py --health
python cli.py --regions
```

## 🧪 Testing
```bash
# Run the complete async test suite
python -m pytest
```

## ⚖️ Disclaimer
This project is for educational and research purposes only. APEX v3.0 UNLIMITED is a community project and is not affiliated with, authorized, or endorsed by Garena. Use at your own risk.
