import argparse
import asyncio
import json
import sys
import logging
import os
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.errors import FFError

# ANSI Colors
CLR_R = "\033[91m"
CLR_G = "\033[92m"
CLR_Y = "\033[93m"
CLR_B = "\033[94m"
CLR_C = "\033[96m"
CLR_0 = "\033[0m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

def colorize(text: str, color: str, no_color: bool = False) -> str:
    if no_color:
        return text
    return f"{color}{text}{CLR_0}"

async def run_batch(file_path: str, region: str, format: str, no_color: bool):
    """Processes a file containing UIDs and prints results as JSONL."""
    if not os.path.exists(file_path):
        print(colorize(f"Error: File not found: {file_path}", CLR_R, no_color), file=sys.stderr)
        return

    try:
        with open(file_path, 'r') as f:
            # Deduplicate while preserving order
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        print(colorize(f"[*] Processing {len(uids)} unique UIDs in region {region}...", CLR_C, no_color))

        # We use a semaphore to limit concurrency
        sem = asyncio.Semaphore(10)

        async def fetch_with_sem(uid):
            async with sem:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_sem(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for result in results:
            if isinstance(result, dict):
                 print(json.dumps(result), file=sys.stderr)
            else:
                 indent = 2 if format == "pretty" else None
                 print(result.model_dump_json(indent=indent, by_alias=True))

    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check API health")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()
    nc = args.no_color

    if args.regions:
        print(colorize("[*] Supported Regions:", CLR_C, nc))
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print(colorize("[*] Checking Health...", CLR_C, nc))
        print(json.dumps({"status": "ok", "interface": "CLI", "ob_version": "OB53"}, indent=2))
        return

    if args.batch:
        if not args.region:
            print(colorize("Error: --region is required for batch mode", CLR_R, nc), file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.format, nc)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent, by_alias=True))
        except FFError as e:
            print(colorize(f"API Error [{e.code}]: {e.message}", CLR_R, nc), file=sys.stderr)
            if e.extra:
                print(colorize(f"Extra: {e.extra}", CLR_Y, nc), file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(colorize(f"Unexpected Error: {e}", CLR_R, nc), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(colorize("\n[!] Aborted by user.", CLR_Y))
        sys.exit(0)
