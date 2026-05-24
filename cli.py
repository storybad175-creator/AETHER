import argparse
import asyncio
import json
import sys
import logging
import time
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# ANSI Colors
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"
BOLD = "\033[1m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str, concurrency: int = 10):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Use dict.fromkeys to maintain order and ensure uniqueness
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(concurrency)

        async def fetch_with_semaphore(uid):
            async with semaphore:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_semaphore(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for res in results:
            if hasattr(res, "model_dump_json"):
                print(res.model_dump_json())
            else:
                print(json.dumps(res))
    finally:
        await transport.close()

async def check_health(no_color: bool = False):
    """Performs a comprehensive health check."""
    status = "OK"
    checks = {}

    # Check JWT
    try:
        token = await jwt_manager.get_token()
        checks["jwt"] = {"status": "VALID" if token else "MISSING"}
    except Exception as e:
        status = "ERROR"
        checks["jwt"] = {"status": "ERROR", "message": str(e)}

    # Check Cache
    checks["cache"] = {"entries": len(cache._store)}

    output = {
        "status": status,
        "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        "checks": checks
    }

    if no_color:
        print(json.dumps(output, indent=2))
    else:
        color = GREEN if status == "OK" else RED
        print(f"{BOLD}API Health Status: {color}{status}{RESET}")
        print(json.dumps(output, indent=2))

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

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health(args.no_color)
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

            json_out = result.model_dump_json(indent=indent)
            if not args.no_color and args.format == "pretty":
                # Very basic colorization for the final JSON
                print(f"{GREEN}{json_out}{RESET}")
            else:
                print(json_out)

        except Exception as e:
            msg = str(e)
            if not args.no_color:
                print(f"{RED}Error: {msg}{RESET}", file=sys.stderr)
            else:
                print(f"Error: {msg}", file=sys.stderr)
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
