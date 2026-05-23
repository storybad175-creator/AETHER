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

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # unique UIDs only
            uids = list(dict.fromkeys(line.strip() for line in f if line.strip()))

        # Semaphore to limit concurrency for CLI stability
        sem = asyncio.Semaphore(10)

        async def limited_fetch(uid):
            async with sem:
                try:
                    result = await fetch_player(uid, region)
                    print(result.model_dump_json())
                except Exception as e:
                    print(json.dumps({"uid": uid, "error": str(e)}), file=sys.stderr)

        await asyncio.gather(*(limited_fetch(uid) for uid in uids))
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
        # Two-factor health check
        jwt_valid = False
        try:
            token = await jwt_manager.get_token()
            jwt_valid = bool(token)
        except:
            pass

        health_status = {
            "status": "ok" if jwt_valid else "degraded",
            "interface": "CLI",
            "cache_entries": len(cache._store),
            "jwt_valid": jwt_valid
        }
        print(json.dumps(health_status, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print("Error: --region is required for batch mode", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent))
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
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
