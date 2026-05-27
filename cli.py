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
    """Processes a file containing UIDs and prints results as JSONL using concurrency limit."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()])) # Unique UIDs

        semaphore = asyncio.Semaphore(10)

        async def fetch_with_sem(uid):
            async with semaphore:
                try:
                    result = await fetch_player(uid, region)
                    return result.model_dump()
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_sem(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for res in results:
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

    args = parser.parse_args()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        # Real health check: Check JWT and Cache
        health_status = {"status": "ok", "checks": {}}
        try:
            token = await jwt_manager.get_token()
            health_status["checks"]["jwt"] = "valid" if token else "invalid"
        except Exception as e:
            health_status["status"] = "degraded"
            health_status["checks"]["jwt"] = f"error: {str(e)}"

        health_status["checks"]["cache"] = f"{len(cache._store)} entries"
        print(json.dumps(health_status, indent=2))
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
            # Format error as JSON if possible
            error_data = {"error": str(e)}
            if hasattr(e, "code"):
                error_data["code"] = e.code
            print(json.dumps(error_data, indent=2), file=sys.stderr)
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
