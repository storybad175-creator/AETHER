# Free Fire UID Verification API — APEX v3.0 UNLIMITED

The definitive, production-ready asynchronous Python toolkit for fetching comprehensive Free Fire player data across all 14 Garena regions. Optimized for OB53 (April 2026).

## 🚀 Features

- **Global Reach**: Full support for all 14 regions: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA.
- **Deep Data Intelligence**:
    - **Account**: UID, Nickname, Level, EXP, Region, Season, Language, Signature, Honor Score, Likes.
    - **Rank**: Battle Royale and Clash Squad ranks with points and visibility status.
    - **Stats**: Comprehensive Solo/Duo/Squad breakdown (Matches, Wins, Kills, K/D, Headshots, Avg Damage).
    - **Social**: Detailed Guild information and Leader status.
    - **Pet**: Active pet details, level, skills, and skin.
    - **Cosmetics**: Equipped avatar, banner, pin, character, and outfit/weapon IDs.
    - **Security**: Ban status and period detection.
- **Advanced Architecture**:
    - AES-CBC payload encryption/decryption (community-extracted constants).
    - Recursive Strategy B Protobuf decoding (no schema required).
    - JWT lifecycle management with proactive 60s refresh window.
    - TTLCache with LRU-ish eviction and cache-stampede prevention (per-key locks).
    - Exponential backoff and `Retry-After` header respect.
- **Dual Interface**: Full-featured FastAPI web server and a colorized CLI with JSONL batch support.

## 📦 Installation

### Standard Setup
```bash
git clone https://github.com/apex-api/ff-api.git
cd ff-api
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Garena guest credentials and AES constants
```

### Termux (Android)
```bash
pkg update && pkg upgrade
pkg install python rust binutils lsof
pip install -r requirements.txt
```

## ⚙️ Configuration (.env)

| Variable | Description |
|----------|-------------|
| `GARENA_GUEST_UID` | Your guest account UID for authentication. |
| `GARENA_GUEST_TOKEN` | Your guest account token for authentication. |
| `AES_KEY` | 32-byte hex key for payload encryption. |
| `AES_IV` | 16-byte hex IV for payload encryption. |
| `OB_VERSION` | Current game version (e.g., OB53). |
| `CACHE_TTL_SECONDS`| How long to cache player data (default: 300s). |

> **Note**: Guest credentials and AES constants can be extracted via Frida hooking or by analyzing the APK's native libraries (`libil2cpp.so`).

## 🛠 Usage

### Web Server (FastAPI)
```bash
python main.py --port 8080
```
- **Endpoints**:
    - `GET /player?uid={uid}&region={region}`: Fetch single player.
    - `GET /batch?uids={u1,u2...}&region={region}`: Concurrent fetch (max 10).
    - `GET /health`: API status and version.
    - `GET /regions`: List supported region codes.

### CLI (ff-verify)
```bash
# Single lookup with pretty-print
python cli.py --uid 4899748638 --region IND

# Batch lookup from file to JSONL
python cli.py --batch uids.txt --region SG > results.jsonl

# Compact output for automation
python cli.py --uid 4899748638 --region IND --format compact --no-color
```

## 🧪 Testing
```bash
python -m pytest
```

## ⚠️ Disclaimer
This project is for educational and research purposes only. APEX is not affiliated with Garena. Use of this API must comply with Garena's Terms of Service.
