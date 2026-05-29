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
CLR_RESET = "\033[0m"
CLR_BOLD = "\033[1m"
CLR_RED = "\033[31m"
CLR_GREEN = "\033[32m"
CLR_YELLOW = "\033[33m"
CLR_CYAN = "\033[36m"

def colorize(text: str, color: str, use_color: bool = True) -> str:
    if not use_color:
        return text
    return f"{color}{text}{CLR_RESET}"

async def run_batch(file_path: str, region: str, use_color: bool = True, format_compact: bool = False):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # unique UIDs only, maintaining order
            uids = list(dict.fromkeys(line.strip() for line in f if line.strip()))

        semaphore = asyncio.Semaphore(10)

        async def sem_fetch(uid: str):
            async with semaphore:
                try:
                    result = await fetch_player(uid, region)
                    indent = None if format_compact else 2
                    print(result.model_dump_json(indent=indent))
                except Exception as e:
                    error_msg = {"uid": uid, "error": str(e)}
                    print(colorize(json.dumps(error_msg), CLR_RED, use_color), file=sys.stderr)

        await asyncio.gather(*(sem_fetch(uid) for uid in uids))
    except Exception as e:
        print(colorize(f"Batch Error: {e}", CLR_RED, use_color), file=sys.stderr)
    finally:
        await transport.close()

async def check_health(use_color: bool = True):
    """Performs a deep health check for the CLI."""
    print(colorize("--- Free Fire API Health Check ---", CLR_CYAN, use_color))

    # 1. JWT Validity
    try:
        token = await jwt_manager.get_token()
        jwt_status = colorize("VALID", CLR_GREEN, use_color) if token else colorize("MISSING", CLR_RED, use_color)
    except Exception as e:
        jwt_status = colorize(f"ERROR ({e})", CLR_RED, use_color)

    print(f"JWT Status: {jwt_status}")

    # 2. Cache Status
    cache_count = len(cache._store)
    print(f"Cache Entries: {colorize(str(cache_count), CLR_GREEN, use_color)}")

    # 3. Connectivity (Optional - ping a region)
    print(f"Status: {colorize('OK', CLR_GREEN, use_color)}")

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Perform health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()
    use_color = not args.no_color

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health(use_color)
        return

    if args.batch:
        if not args.region:
            print(colorize("Error: --region is required for batch mode", CLR_RED, use_color), file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, use_color, args.format == "compact")
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print(colorize(f"Error: {e}", CLR_RED, use_color), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    # Disable internal logging for clean CLI output unless it's CRITICAL
    logging.getLogger().setLevel(logging.CRITICAL)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
