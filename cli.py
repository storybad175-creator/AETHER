import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Use a set to avoid duplicate lookups
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        async def safe_fetch(uid):
            try:
                return await fetch_player(uid, region)
            except Exception as e:
                return {"uid": uid, "error": str(e)}

        tasks = [safe_fetch(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for res in results:
            if isinstance(res, dict):
                print(json.dumps(res))
            else:
                print(res.model_dump_json())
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
        from core.auth import jwt_manager
        from core.cache import cache

        jwt_valid = False
        try:
            token = await jwt_manager.get_token()
            jwt_valid = bool(token)
        except:
            pass

        health = {
            "status": "ok" if jwt_valid else "degraded",
            "interface": "CLI",
            "jwt_valid": jwt_valid,
            "cache_entries": len(cache._store),
            "regions_supported": len(REGION_MAP)
        }
        print(json.dumps(health, indent=2))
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
