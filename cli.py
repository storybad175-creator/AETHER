import argparse
import asyncio
import json
import sys
import logging
import os
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# ANSI Color codes
class Colors:
    BLUE = "\033[94m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    END = "\033[0m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs and prints results as JSONL."""
    if not os.path.exists(file_path):
        print(f"{Colors.RED}Error: File {file_path} not found.{Colors.END}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(file_path, 'r') as f:
            # Use dict.fromkeys to preserve order and remove duplicates
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        print(f"{Colors.BLUE}Processing {len(uids)} unique UIDs for region {region}...{Colors.END}")

        # Process in batches of 10 to be respectful of resources
        for i in range(0, len(uids), 10):
            batch = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for uid, result in zip(batch, results):
                if isinstance(result, Exception):
                    print(json.dumps({"uid": uid, "error": str(result)}), file=sys.stderr)
                else:
                    print(result.model_dump_json())
    finally:
        await transport.close()

async def check_health():
    """Performs health checks for the CLI."""
    print(f"{Colors.BOLD}--- System Health Check ---{Colors.END}")

    # 1. Check JWT
    try:
        token = await jwt_manager.get_token()
        print(f"{Colors.GREEN}[OK]{Colors.END} Garena JWT is valid.")
    except Exception as e:
        print(f"{Colors.RED}[FAIL]{Colors.END} Garena JWT retrieval failed: {e}")

    # 2. Check Cache
    try:
        cache_size = len(cache._store)
        print(f"{Colors.GREEN}[OK]{Colors.END} Cache initialized (Size: {cache_size}).")
    except Exception as e:
        print(f"{Colors.RED}[FAIL]{Colors.END} Cache check failed: {e}")

    print(f"{Colors.BOLD}---------------------------{Colors.END}")

async def main():
    parser = argparse.ArgumentParser(
        description=f"{Colors.BOLD}Free Fire UID Verification CLI — APEX v3.0{Colors.END}",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported region codes")
    parser.add_argument("--health", action="store_true", help="Check local cache status + JWT validity")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format for single UID")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    # Handle no-color flag
    if args.no_color:
        Colors.BLUE = Colors.GREEN = Colors.YELLOW = Colors.RED = Colors.BOLD = Colors.END = ""

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health()
        return

    if args.batch:
        if not args.region:
            print(f"{Colors.RED}Error: --region is required for batch mode.{Colors.END}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}", file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Interrupted by user.{Colors.END}")
        sys.exit(0)
