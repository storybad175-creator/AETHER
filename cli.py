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

# Basic color support
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_color(text, color, no_color=False):
    if no_color:
        print(text)
    else:
        print(f"{color}{text}{Colors.ENDC}")

async def run_batch(file_path: str, region: str, format="compact", no_color=False):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(10)

        async def fetch_and_print(uid):
            async with semaphore:
                try:
                    result = await fetch_player(uid, region)
                    indent = 2 if format == "pretty" else None
                    print(result.model_dump_json(indent=indent))
                except Exception as e:
                    print(json.dumps({"uid": uid, "error": str(e)}), file=sys.stderr)

        await asyncio.gather(*(fetch_and_print(uid) for uid in uids))
    finally:
        await transport.close()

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
        health = {
            "status": "ok",
            "cache_entries": len(cache._store),
            "jwt_valid": False
        }
        try:
            token = await jwt_manager.get_token()
            health["jwt_valid"] = bool(token)
        except:
            pass
        print(json.dumps(health, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print_color("Error: --region is required for batch mode", Colors.FAIL, args.no_color)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format, args.no_color)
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
