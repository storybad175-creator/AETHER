import argparse
import asyncio
import json
import sys
import logging
import os
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from config.settings import settings

# ANSI Color codes for CLI
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# Configure logging
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs and prints results as JSONL."""
    if not os.path.exists(file_path):
        print(f"{Colors.FAIL}Error: File {file_path} not found.{Colors.ENDC}", file=sys.stderr)
        return

    try:
        with open(file_path, 'r') as f:
            # Clean and deduplicate UIDs
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        print(f"{Colors.OKCYAN}Processing {len(uids)} UIDs in region {region}...{Colors.ENDC}", file=sys.stderr)

        # Batch processing with a simple semaphore to limit concurrency
        sem = asyncio.Semaphore(5)

        async def fetch_with_sem(uid):
            async with sem:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_sem(uid) for uid in uids]
        for task in asyncio.as_completed(tasks):
            result = await task
            if isinstance(result, dict):
                print(json.dumps(result))
            else:
                # model_dump_json(by_alias=True) ensures "pass" field is used instead of "pass_info"
                print(result.model_dump_json(by_alias=True))

    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI (Apex v3.0 UNLIMITED)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"Example:\n  python cli.py --uid 4899748638 --region IND\n  python cli.py --batch uids.txt --region SG"
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (IND, BR, SG, etc.)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all supported region codes")
    parser.add_argument("--health", action="store_true", help="Check API configuration and health")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output JSON format")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output")

    args = parser.parse_args()

    # Disable colors if requested
    if args.no_color or sys.platform == "win32":
        for attr in dir(Colors):
            if not attr.startswith("__"):
                setattr(Colors, attr, "")

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        health_data = {
            "status": "ok",
            "ob_version": settings.OB_VERSION,
            "regions_count": len(REGION_MAP),
            "cache_ttl": settings.CACHE_TTL_SECONDS,
            "max_cache": settings.CACHE_MAX_ENTRIES
        }
        print(json.dumps(health_data, indent=2))
        return

    if args.batch:
        if not args.region:
            print(f"{Colors.FAIL}Error: --region is required for batch mode{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            # Use by_alias=True for Pydantic to respect the "pass" field name
            output = result.model_dump_json(indent=indent, by_alias=True)

            if args.format == "pretty" and not args.no_color:
                print(f"{Colors.OKGREEN}{output}{Colors.ENDC}")
            else:
                print(output)

        except Exception as e:
            print(f"{Colors.FAIL}Error: {e}{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
