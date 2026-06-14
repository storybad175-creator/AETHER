from __future__ import annotations
import asyncio
import json
import sys
import logging
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from config.settings import settings
from core.transport import transport
from api.errors import FFError
from core.auth import jwt_manager
from core.cache import cache

# ANSI Color Codes
CLR_G = "\033[92m" # Green
CLR_Y = "\033[93m" # Yellow
CLR_R = "\033[91m" # Red
CLR_B = "\033[94m" # Blue
CLR_0 = "\033[0m"  # Reset

def print_color(msg: str, color: str, no_color: bool = False):
    if no_color:
        print(msg)
    else:
        print(f"{color}{msg}{CLR_0}")

async def run_batch(file_path: str, region: str, no_color: bool = False):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not uids:
            print_color("Error: Batch file is empty.", CLR_R, no_color)
            return

        print_color(f"[*] Processing {len(uids)} UIDs from {file_path} for region {region}...", CLR_B, no_color)

        for i in range(0, len(uids), 10):
            chunk = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in chunk]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for uid, res in zip(chunk, results):
                if isinstance(res, Exception):
                    err_msg = res.message if isinstance(res, FFError) else str(res)
                    print(json.dumps({"uid": uid, "error": err_msg}), file=sys.stderr)
                else:
                    print(res.model_dump_json(by_alias=True))
    except FileNotFoundError:
        print_color(f"Error: File {file_path} not found.", CLR_R, no_color)
    except Exception as e:
        print_color(f"Error: {e}", CLR_R, no_color)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all supported regions")
    parser.add_argument("--health", action="store_true", help="Perform health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="JSON output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    else:
        logging.getLogger().setLevel(logging.ERROR)

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print_color(f"[*] Performing Deep Health Check...", CLR_B, args.no_color)
        health = {"status": "ok", "ob_version": settings.OB_VERSION}
        try:
            # Check JWT connectivity
            token = await jwt_manager.get_token()
            health["jwt"] = "valid" if token else "invalid"
            # Check cache
            health["cache_entries"] = len(cache._store)
            print(json.dumps(health, indent=2))
        except Exception as e:
            health["status"] = "error"
            health["error"] = str(e)
            print(json.dumps(health, indent=2))
            sys.exit(1)
        return

    if args.batch:
        if not args.region:
            print_color("Error: --region is required for batch mode.", CLR_R, args.no_color)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent, by_alias=True))
        except FFError as e:
            print_color(f"Error [{e.code}]: {e.message}", CLR_R, args.no_color)
            if e.extra:
                print(json.dumps(e.extra, indent=2))
            sys.exit(1)
        except Exception as e:
            print_color(f"Unexpected Error: {e}", CLR_R, args.no_color)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_color("\n[!] Interrupted by user.", CLR_Y)
        sys.exit(0)
