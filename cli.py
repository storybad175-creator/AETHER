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

async def run_batch(file_path: str, region: str, use_color: bool = True):
    """Processes a file containing UIDs concurrently and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not uids:
            return

        # Process in chunks of 10 to be respectful
        for i in range(0, len(uids), 10):
            chunk = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in chunk]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for j, res in enumerate(results):
                uid = chunk[j]
                if isinstance(res, Exception):
                    error_msg = str(res)
                    if use_color:
                        error_msg = f"\033[91m{error_msg}\033[0m"
                    print(json.dumps({"uid": uid, "error": error_msg}), file=sys.stderr)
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
    use_color = not args.no_color and sys.stdout.isatty()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        from core.cache import cache
        from core.auth import jwt_manager
        health = {
            "status": "ok",
            "cache_entries": len(cache._store),
            "jwt_active": jwt_manager._token is not None,
            "ob_version": transport.session.headers.get("X-Garena-OB", "Unknown")
        }
        print(json.dumps(health, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            msg = "Error: --region is required for batch mode"
            if use_color:
                msg = f"\033[91m{msg}\033[0m"
            print(msg, file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, use_color=use_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent, by_alias=True))
        except Exception as e:
            msg = f"Error: {e}"
            if use_color:
                msg = f"\033[91m{msg}\033[0m"
            print(msg, file=sys.stderr)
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
