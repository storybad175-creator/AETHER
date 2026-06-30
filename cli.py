import argparse
import asyncio
import json
import sys
import logging
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.schemas import PlayerResponse

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def process_uids(uids: List[str], region: str):
    """Processes multiple UIDs concurrently with a semaphore limit."""
    semaphore = asyncio.Semaphore(10)

    async def limited_fetch(uid: str):
        async with semaphore:
            try:
                return await fetch_player(uid, region)
            except Exception as e:
                # Wrap error in PlayerResponse metadata for consistency if possible
                # Otherwise return a dict with uid and error
                return {"uid": uid, "error": str(e)}

    # Deduplicate UIDs
    unique_uids = list(dict.fromkeys(uids))
    tasks = [limited_fetch(uid) for uid in unique_uids]
    results = await asyncio.gather(*tasks)

    for res in results:
        if isinstance(res, PlayerResponse):
            print(res.model_dump_json(by_alias=True))
        else:
            print(json.dumps(res), file=sys.stderr)

async def run_batch(file_path: str, region: str):
    """Reads UIDs from a file and processes them."""
    try:
        with open(file_path, 'r') as f:
            uids = [line.strip() for line in f if line.strip()]

        if not uids:
            return

        await process_uids(uids, region)
    except FileNotFoundError:
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check local status and token")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")

    args = parser.parse_args()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        from core.auth import jwt_manager
        try:
            token = await jwt_manager.get_token()
            status = "ok" if token else "error"
        except:
            status = "error"

        print(json.dumps({
            "status": status,
            "interface": "CLI",
            "regions_count": len(REGION_MAP),
            "auth_ready": status == "ok"
        }, indent=2))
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
            print(result.model_dump_json(by_alias=True, indent=indent))
        except Exception as e:
            # We want to print JSON error even in CLI for automation
            print(json.dumps({"error": str(e)}), file=sys.stderr)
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
