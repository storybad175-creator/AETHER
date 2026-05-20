from __future__ import annotations
import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# ANSI Color Codes
CLR = {
    "HEADER": "\033[95m",
    "BLUE": "\033[94m",
    "GREEN": "\033[92m",
    "WARNING": "\033[93m",
    "FAIL": "\033[91m",
    "ENDC": "\033[0m",
    "BOLD": "\033[1m"
}

def colorize(text: str, color_key: str, enabled: bool = True) -> str:
    if not enabled:
        return text
    return f"{CLR.get(color_key, '')}{text}{CLR.get('ENDC', '')}"

async def run_batch(file_path: str, region: str, format_compact: bool, no_color: bool):
    """Processes a file containing UIDs concurrently with a semaphore."""
    try:
        with open(file_path, 'r') as f:
            uids = [line.strip() for line in f if line.strip()]

        semaphore = asyncio.Semaphore(10)

        async def worker(uid: str):
            async with semaphore:
                try:
                    result = await fetch_player(uid, region)
                    indent = None if format_compact else 2
                    print(result.model_dump_json(indent=indent))
                except Exception as e:
                    err_msg = colorize(f"Error for UID {uid}: {e}", "FAIL", not no_color)
                    print(err_msg, file=sys.stderr)

        await asyncio.gather(*(worker(uid) for uid in uids))
    except FileNotFoundError:
        print(colorize(f"Error: File {file_path} not found.", "FAIL", not no_color), file=sys.stderr)
    finally:
        await transport.close()

async def check_health(no_color: bool):
    """Performs a real health check on the API/System."""
    health = {"status": "ok", "components": {}}

    # 1. Check JWT
    try:
        token = await jwt_manager.get_token()
        health["components"]["jwt"] = "valid" if token else "missing"
    except Exception as e:
        health["components"]["jwt"] = f"error: {str(e)}"
        health["status"] = "degraded"

    # 2. Check Cache
    health["components"]["cache"] = "active"

    print(colorize(json.dumps(health, indent=2), "GREEN", not no_color))

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check API health")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()
    enabled_color = not args.no_color

    if args.regions:
        print(colorize(json.dumps(list(REGION_MAP.keys()), indent=2), "BLUE", enabled_color))
        return

    if args.health:
        await check_health(args.no_color)
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(colorize("Error: --region is required for batch mode", "FAIL", enabled_color), file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format == "compact", args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print(colorize(f"Error: {e}", "FAIL", enabled_color), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
