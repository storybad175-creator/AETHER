import argparse
import asyncio
import json
import sys
import logging
import time
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.errors import FFError

# ANSI Colors for CLI
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently and prints results."""
    try:
        with open(file_path, 'r') as f:
            # Use a set to ensure unique UIDs
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not uids:
            print(f"{Colors.WARNING}No UIDs found in {file_path}{Colors.ENDC}")
            return

        print(f"{Colors.OKBLUE}Processing {len(uids)} UIDs for region {region}...{Colors.ENDC}")

        # Process in chunks of 10 to be polite to the API
        for i in range(0, len(uids), 10):
            chunk = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in chunk]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for uid, res in zip(chunk, results):
                if isinstance(res, Exception):
                    error_msg = str(res.message) if isinstance(res, FFError) else str(res)
                    print(json.dumps({"uid": uid, "error": error_msg}))
                else:
                    print(res.model_dump_json())
    except FileNotFoundError:
        print(f"{Colors.FAIL}Error: File {file_path} not found.{Colors.ENDC}", file=sys.stderr)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g., IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform a health check on the API/Auth system")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output JSON format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    # Disable colors if requested or if output is not a TTY
    if args.no_color or not sys.stdout.isatty():
        for attr in dir(Colors):
            if not attr.startswith("__"):
                setattr(Colors, attr, "")

    if args.regions:
        print(f"{Colors.BOLD}Supported Regions:{Colors.ENDC}")
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print(f"{Colors.OKBLUE}Performing health check...{Colors.ENDC}")
        # CLI health check verifies token validity
        from core.auth import jwt_manager
        try:
            token = await jwt_manager.get_token()
            print(json.dumps({
                "status": "ok",
                "auth": "valid",
                "token_preview": f"{token[:10]}...{token[-10:]}",
                "timestamp": time.time()
            }, indent=2))
        except Exception as e:
            print(f"{Colors.FAIL}Health check failed: {e}{Colors.ENDC}")
        finally:
            await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{Colors.FAIL}Error: --region is required for batch mode.{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except FFError as e:
            print(f"{Colors.FAIL}Error [{e.code}]: {e.message}{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"{Colors.FAIL}Unexpected Error: {e}{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Interrupted by user.{Colors.ENDC}")
        sys.exit(0)
