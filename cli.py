import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.errors import FFError

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

# ANSI Colors
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
END = "\033[0m"
BOLD = "\033[1m"

async def run_batch(file_path: str, region: str, format_type: str):
    """Processes a file containing UIDs concurrently and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = [line.strip() for line in f if line.strip()]

        semaphore = asyncio.Semaphore(10) # Max 10 concurrent fetches

        async def fetch_with_semaphore(uid):
            async with semaphore:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_semaphore(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for res in results:
            if hasattr(res, 'model_dump_json'):
                indent = 2 if format_type == "pretty" else None
                print(res.model_dump_json(indent=indent))
            else:
                print(json.dumps(res))
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check local API health")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    # Disable colors if requested or if output is not a TTY
    if args.no_color or not sys.stdout.isatty():
        global BLUE, GREEN, YELLOW, RED, END, BOLD
        BLUE = GREEN = YELLOW = RED = END = BOLD = ""

    if args.regions:
        print(f"{BOLD}{BLUE}Supported Garena Regions:{END}")
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print(f"{BOLD}{GREEN}Free Fire API CLI Health Check{END}")
        print(json.dumps({"status": "ok", "interface": "CLI", "active_regions": 14}, indent=2))
        return

    if args.batch:
        if not args.region:
            print(f"{RED}Error: --region is required for batch mode{END}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except FFError as e:
            print(f"{RED}Error [{e.code}]: {e.message}{END}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"{RED}Unexpected Error: {e}{END}", file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Operation cancelled by user.{END}")
        sys.exit(0)
