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

# ANSI Colors
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
END = "\033[0m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str, format: str):
    """Processes a file containing UIDs and prints results as JSONL with concurrency control."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(10)

        async def safe_fetch(uid):
            async with semaphore:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [safe_fetch(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for res in results:
            if hasattr(res, "model_dump_json"):
                indent = 2 if format == "pretty" else None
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
    parser.add_argument("--health", action="store_true", help="Check API health")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    def cprint(text, color=""):
        if args.no_color:
            print(text)
        else:
            print(f"{color}{text}{END}")

    if args.regions:
        cprint(json.dumps(list(REGION_MAP.keys()), indent=2), BLUE)
        return

    if args.health:
        cprint("Checking health...", YELLOW)
        try:
            # Check JWT validity
            token = await jwt_manager.get_token()
            health = {
                "status": "ok",
                "interface": "CLI",
                "jwt_valid": bool(token),
                "cache_size": len(cache._store)
            }
            cprint(json.dumps(health, indent=2), GREEN)
        except Exception as e:
            cprint(json.dumps({"status": "error", "message": str(e)}, indent=2), RED)
        return

    if args.batch:
        if not args.region:
            cprint("Error: --region is required for batch mode", RED)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            output = result.model_dump_json(indent=indent)
            cprint(output, GREEN)
        except Exception as e:
            cprint(f"Error: {e}", RED)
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
