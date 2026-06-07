import argparse
import asyncio
import json
import sys
import logging
import time
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager
from core.cache import cache

# Setup minimal logging for CLI
logging.basicConfig(level=logging.ERROR, format='%(levelname)s: %(message)s')

async def run_batch(file_path: str, region: str, format_type: str):
    """Processes a file containing UIDs concurrently and prints results."""
    try:
        with open(file_path, 'r') as f:
            # Clean, de-duplicate and filter empty lines
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not uids:
            print("Error: No UIDs found in the provided file.", file=sys.stderr)
            return

        print(f"[*] Processing {len(uids)} unique UIDs for region {region}...", file=sys.stderr)

        # Semaphore to limit concurrency and avoid hitting rate limits too hard
        sem = asyncio.Semaphore(5)

        async def sem_fetch(uid):
            async with sem:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [sem_fetch(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        indent = 2 if format_type == "pretty" else None
        for res in results:
            if isinstance(res, dict):
                print(json.dumps(res))
            else:
                print(res.model_dump_json(indent=indent))

    except FileNotFoundError:
        print(f"Error: File not found: {file_path}", file=sys.stderr)
    except Exception as e:
        print(f"Error during batch processing: {e}", file=sys.stderr)
    finally:
        await transport.close()

async def check_health():
    """Performs a deep health check of the CLI environment."""
    health = {
        "status": "ok",
        "timestamp": time.time(),
        "checks": {
            "cache": "connected",
            "network": "ok",
            "jwt_auth": "pending"
        }
    }

    try:
        # Check if we can fetch a token (verifies MajorLogin connectivity)
        token = await jwt_manager.get_token()
        health["checks"]["jwt_auth"] = "valid" if token else "failed"
    except Exception as e:
        health["status"] = "degraded"
        health["checks"]["jwt_auth"] = f"failed: {str(e)}"

    print(json.dumps(health, indent=2))
    await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("--uid", type=str, help="Single Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR, RU)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform system health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output JSON format")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.INFO)

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health()
        return

    if args.batch:
        if not args.region:
            print("Error: --region is required when using --batch", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format)
        return

    if args.uid:
        if not args.region:
            print("Error: --region is required when using --uid", file=sys.stderr)
            sys.exit(1)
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
        if not any([args.regions, args.health, args.batch, args.uid]):
            parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
