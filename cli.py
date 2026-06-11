import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from config.settings import settings

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

# ANSI Color Codes
CLR_CYAN = "\033[96m"
CLR_GREEN = "\033[92m"
CLR_YELLOW = "\033[93m"
CLR_RED = "\033[91m"
CLR_END = "\033[0m"

def print_color(text: str, color: str, no_color: bool = False):
    if no_color:
        print(text)
    else:
        print(f"{color}{text}{CLR_END}")

async def run_batch(file_path: str, region: str, no_color: bool):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Unique UIDs only
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        for uid in uids:
            try:
                result = await fetch_player(uid, region)
                print(result.model_dump_json())
            except Exception as e:
                err_json = json.dumps({"uid": uid, "error": str(e), "region": region})
                print(f"{CLR_RED}{err_json}{CLR_END}" if not no_color else err_json, file=sys.stderr)
    except FileNotFoundError:
        print_color(f"Error: File not found: {file_path}", CL_RED, no_color)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported region codes")
    parser.add_argument("--health", action="store_true", help="Check local status and JWT validity")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format for single UID")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print_color("--- FF API Health Check ---", CLR_CYAN, args.no_color)
        print(f"OB Version: {settings.OB_VERSION}")
        try:
            # Check JWT
            token = await jwt_manager.get_token()
            print_color(f"JWT Status: VALID", CLR_GREEN, args.no_color)
        except Exception as e:
            print_color(f"JWT Status: FAILED ({e})", CLR_RED, args.no_color)
        return

    if args.batch:
        if not args.region:
            print_color("Error: --region is required for batch mode", CLR_RED, args.no_color)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            err_msg = f"Error: {e}"
            print_color(err_msg, CLR_RED, args.no_color)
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
