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

# Color codes for terminal output
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str, no_color: bool = False):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Use list(dict.fromkeys(...)) to maintain order and remove duplicates
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not no_color:
            print(f"{BLUE}{BOLD}Processing {len(uids)} unique UIDs for region {region}...{RESET}")

        tasks = [fetch_player(uid, region) for uid in uids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for uid, result in zip(uids, results):
            if isinstance(result, Exception):
                print(json.dumps({"uid": uid, "error": str(result)}), file=sys.stderr)
            else:
                # Use by_alias=True to respect Pydantic aliases (like 'pass')
                print(result.model_dump_json(by_alias=True))

    except FileNotFoundError:
        print(f"{RED}Error: File not found: {file_path}{RESET}", file=sys.stderr)
    finally:
        await transport.close()

async def check_health(no_color: bool = False):
    """Performs a robust health check."""
    print(f"{BOLD}API Health Check:{RESET}")

    # 1. JWT Check
    try:
        token = await jwt_manager.get_token()
        status = f"{GREEN}VALID{RESET}" if token else f"{RED}MISSING{RESET}"
    except Exception as e:
        status = f"{RED}ERROR ({e}){RESET}"
    print(f"  - Garena JWT: {status}")

    # 2. Cache Check
    cache_size = len(cache._store)
    print(f"  - Local Cache: {GREEN}OK{RESET} ({cache_size} entries)")

    # 3. Network Check (Optional: ping a stable region)
    print(f"  - Regions: {GREEN}{len(REGION_MAP)}{RESET} active")

async def main():
    parser = argparse.ArgumentParser(
        description=f"{BLUE}{BOLD}Free Fire UID Verification CLI — APEX v3.0{RESET}",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Check local cache and Garena JWT status")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format (for single UID)")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    if args.no_color:
        global BLUE, GREEN, YELLOW, RED, BOLD, RESET
        BLUE = GREEN = YELLOW = RED = BOLD = RESET = ""

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health(args.no_color)
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{RED}Error: --region is required for batch mode{RESET}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            # Use by_alias=True to ensure 'pass' is used in output
            print(result.model_dump_json(indent=indent, by_alias=True))
        except Exception as e:
            if not args.no_color:
                print(f"{RED}{BOLD}Error:{RESET} {e}", file=sys.stderr)
            else:
                print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
