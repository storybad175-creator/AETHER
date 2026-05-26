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

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

# ANSI Colors
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

async def safe_fetch_cli(uid: str, region: str, semaphore: asyncio.Semaphore):
    """Fetches player data with concurrency control."""
    async with semaphore:
        try:
            return await fetch_player(uid, region)
        except Exception as e:
            return {"uid": uid, "error": str(e)}

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently (limit 10)."""
    try:
        with open(file_path, 'r') as f:
            # Use a dict to preserve order and uniqueness
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(10)
        tasks = [safe_fetch_cli(uid, region, semaphore) for uid in uids]

        for future in asyncio.as_completed(tasks):
            result = await future
            if isinstance(result, dict) and "error" in result:
                print(json.dumps(result), file=sys.stderr)
            else:
                print(result.model_dump_json())
    finally:
        await transport.close()

async def check_health():
    """Performs a real health check on JWT and cache."""
    print(f"{CYAN}Performing Health Check...{RESET}")

    # Check JWT
    try:
        token = await jwt_manager.get_token()
        jwt_status = f"{GREEN}Valid{RESET}" if token else f"{RED}Invalid{RESET}"
    except Exception as e:
        jwt_status = f"{RED}Error: {e}{RESET}"

    # Check Cache
    cache_status = f"{GREEN}Active{RESET} ({len(cache._store)} entries)"

    health = {
        "status": "ok",
        "jwt": jwt_status,
        "cache": cache_status,
        "regions": len(REGION_MAP)
    }
    print(json.dumps(health, indent=2))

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

    if args.no_color:
        global CYAN, GREEN, YELLOW, RED, RESET
        CYAN = GREEN = YELLOW = RED = RESET = ""

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health()
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{RED}Error: --region is required for batch mode{RESET}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print(f"{RED}Error: {e}{RESET}", file=sys.stderr)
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
