import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from core.auth import jwt_manager

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently and prints results."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        # Process in chunks of 10 to be respectful
        for i in range(0, len(uids), 10):
            chunk = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in chunk]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for res in results:
                if isinstance(res, Exception):
                    print(json.dumps({"error": str(res)}), file=sys.stderr)
                else:
                    print(res.model_dump_json(by_alias=True))
    except FileNotFoundError:
        print(f"Error: File not found: {file_path}", file=sys.stderr)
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
        try:
            # Check JWT validity as a health indicator
            await jwt_manager.get_token()
            print(json.dumps({"status": "ok", "interface": "CLI", "auth": "connected"}, indent=2))
        except Exception as e:
            print(json.dumps({"status": "error", "message": str(e)}, indent=2))
        finally:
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
            # Use by_alias=True to ensure "pass" instead of "pass_info"
            print(result.model_dump_json(indent=indent, by_alias=True))
        except Exception as e:
            print(json.dumps({"error": str(e)}, indent=2), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
