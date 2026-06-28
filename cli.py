import argparse
import asyncio
import json
import sys
import logging
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

# ANSI Color Codes
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

async def run_batch(file_path: str, region: str, no_color: bool = False):
    """Processes a file containing UIDs concurrently and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = [line.strip() for line in f if line.strip()]

        # Deduplicate UIDs
        uids = list(dict.fromkeys(uids))

        # Limit concurrency to 10 to avoid server strain
        semaphore = asyncio.Semaphore(10)

        async def fetch_with_sem(uid):
            async with semaphore:
                try:
                    res = await fetch_player(uid, region)
                    # Use by_alias=True to ensure "pass" instead of "pass_info"
                    print(res.model_dump_json(by_alias=True))
                except Exception as e:
                    err_msg = f"Error fetching {uid}: {str(e)}"
                    if not no_color:
                        print(f"{RED}{err_msg}{RESET}", file=sys.stderr)
                    else:
                        print(err_msg, file=sys.stderr)

        await asyncio.gather(*(fetch_with_sem(uid) for uid in uids))
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0")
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
        print(json.dumps({"status": "ok", "interface": "CLI", "regions_active": len(REGION_MAP)}, indent=2))
        return

    if args.batch:
        if not args.region:
            msg = "Error: --region is required for batch mode"
            print(f"{RED}{msg}{RESET}" if not args.no_color else msg, file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            # Use by_alias=True to ensure "pass" instead of "pass_info"
            output = result.model_dump_json(indent=indent, by_alias=True)
            if not args.no_color and sys.stdout.isatty():
                # Simple colorization for the output JSON
                print(f"{GREEN}{output}{RESET}")
            else:
                print(output)
        except Exception as e:
            msg = f"Error: {e}"
            print(f"{RED}{msg}{RESET}" if not args.no_color else msg, file=sys.stderr)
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
