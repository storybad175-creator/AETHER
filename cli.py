import argparse
import asyncio
import json
import sys
import logging
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# ANSI Colors
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_color(text: str, color: str, no_color: bool = False):
    if no_color:
        print(text)
    else:
        print(f"{color}{text}{Colors.ENDC}")

async def process_uid(uid: str, region: str, format: str, semaphore: asyncio.Semaphore):
    """Processes a single UID with concurrency control."""
    async with semaphore:
        try:
            result = await fetch_player(uid, region)
            if format == "jsonl":
                print(result.model_dump_json())
            else:
                indent = 2 if format == "pretty" else None
                print(result.model_dump_json(indent=indent))
        except Exception as e:
            error_data = {"uid": uid, "error": str(e)}
            print(json.dumps(error_data), file=sys.stderr)

async def run_batch(file_path: str, region: str, format: str):
    """Processes a file containing UIDs uniquely and concurrently."""
    try:
        with open(file_path, 'r') as f:
            # Use dict.fromkeys to preserve order but ensure uniqueness
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(10)
        tasks = [process_uid(uid, region, format, semaphore) for uid in uids]
        await asyncio.gather(*tasks)
    except FileNotFoundError:
        print(f"Error: File {file_path} not found.", file=sys.stderr)
    finally:
        await transport.close()

async def check_health(no_color: bool):
    """Performs a two-factor health check: Local Cache & Garena JWT."""
    print_color("--- Free Fire API Health Check ---", Colors.HEADER, no_color)

    # 1. JWT Validity
    try:
        token = await jwt_manager.get_token()
        jwt_status = "VALID" if token else "MISSING"
        color = Colors.GREEN if token else Colors.FAIL
        print_color(f"[JWT] Status: {jwt_status}", color, no_color)
    except Exception as e:
        print_color(f"[JWT] Error: {str(e)}", Colors.FAIL, no_color)

    # 2. Local Cache Connectivity
    try:
        cache_count = len(cache._store)
        print_color(f"[CACHE] Active Entries: {cache_count}", Colors.CYAN, no_color)
    except Exception as e:
        print_color(f"[CACHE] Error: {str(e)}", Colors.FAIL, no_color)

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Perform health check")
    parser.add_argument("--format", choices=["pretty", "compact", "jsonl"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health(args.no_color)
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{Colors.FAIL}Error: --region is required for batch mode{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, "jsonl")
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print_color(f"Error: {e}", Colors.FAIL, args.no_color)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    # Disable logging for CLI unless requested
    logging.basicConfig(level=logging.ERROR)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
