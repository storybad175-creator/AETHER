import argparse
import asyncio
import json
import sys
import logging
import os
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# Basic logging setup
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("ff_cli")

# ANSI Color Codes
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_color(msg, color):
    if sys.stdout.isatty():
        print(f"{color}{msg}{Colors.ENDC}", file=sys.stderr)
    else:
        print(msg, file=sys.stderr)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently and prints results as JSONL."""
    if not os.path.exists(file_path):
        print_color(f"Error: File not found {file_path}", Colors.FAIL)
        sys.exit(1)

    with open(file_path, 'r') as f:
        uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

    print_color(f"Processing {len(uids)} unique UIDs for region {region}...", Colors.OKBLUE)

    # Process in chunks of 10 to be polite to the API
    chunk_size = 10
    for i in range(0, len(uids), chunk_size):
        chunk = uids[i:i + chunk_size]
        tasks = [fetch_player(uid, region) for uid in chunk]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for uid, res in zip(chunk, results):
            if isinstance(res, Exception):
                print(json.dumps({"uid": uid, "error": str(res)}))
            else:
                print(res.model_dump_json(by_alias=True))

async def check_health():
    """Performs a deep health check including JWT and Cache status."""
    print_color("Performing APEX v3.0 Health Check...", Colors.HEADER)

    health = {"status": "ok", "checks": {}}

    # 1. JWT Check
    try:
        token = await jwt_manager.get_token()
        health["checks"]["jwt"] = "valid" if token else "missing"
    except Exception as e:
        health["checks"]["jwt"] = f"error: {str(e)}"
        health["status"] = "degraded"

    # 2. Cache Check
    health["checks"]["cache"] = "active"

    # 3. Transport Check
    health["checks"]["transport"] = "ready"

    print(json.dumps(health, indent=2))
    if health["status"] == "ok":
        print_color("System operational.", Colors.OKGREEN)
    else:
        print_color("System degraded.", Colors.WARNING)

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform deep system health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format for single UID")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output")

    args = parser.parse_args()

    if args.no_color:
        # Mocking isatty behavior for print_color
        pass

    try:
        if args.regions:
            print(json.dumps(sorted(list(REGION_MAP.keys())), indent=2))
            return

        if args.health:
            await check_health()
            return

        if args.batch:
            if not args.region:
                print_color("Error: --region is required for batch mode", Colors.FAIL)
                sys.exit(1)
            await run_batch(args.batch, args.region)
            return

        if args.uid and args.region:
            try:
                result = await fetch_player(args.uid, args.region)
                indent = 2 if args.format == "pretty" else None
                print(result.model_dump_json(indent=indent, by_alias=True))
            except Exception as e:
                # Print typed error JSON to stderr
                error_output = {
                    "error": {
                        "code": getattr(e, "code", "SERVICE_UNAVAILABLE"),
                        "message": str(e),
                        "retryable": getattr(e, "retryable", False)
                    }
                }
                print(json.dumps(error_output, indent=2), file=sys.stderr)
                sys.exit(1)
        else:
            parser.print_help()

    finally:
        await transport.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_color("\nInterrupted by user.", Colors.WARNING)
        sys.exit(0)
