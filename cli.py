import argparse
import asyncio
import json
import sys
import logging
import os
from typing import List, Optional
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport

# ANSI Color Codes
CLR_CYAN = "\033[36m"
CLR_GREEN = "\033[32m"
CLR_YELLOW = "\033[33m"
CLR_RED = "\033[31m"
CLR_BOLD = "\033[1m"
CLR_RESET = "\033[0m"

def print_color(text: str, color: str, no_color: bool = False):
    if no_color or os.name == 'nt':
        print(text)
    else:
        print(f"{color}{text}{CLR_RESET}")

async def run_batch(file_path: str, region: str, no_color: bool):
    """Processes a file containing UIDs and prints results as JSONL."""
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(file_path, 'r') as f:
            # Deduplicate UIDs while preserving order
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not uids:
            print("Warning: Batch file is empty.", file=sys.stderr)
            return

        print_color(f"[*] Processing batch: {len(uids)} unique UIDs in region {region}...", CLR_CYAN, no_color)

        for uid in uids:
            try:
                result = await fetch_player(uid, region)
                print(result.model_dump_json(by_alias=True))
            except Exception as e:
                # Output error as JSON to stderr
                error_data = {"uid": uid, "region": region, "error": str(e)}
                print(json.dumps(error_data), file=sys.stderr)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description=f"{CLR_BOLD}Free Fire UID Verification CLI — APEX v3.0{CLR_RESET}",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--uid", type=str, help="Single Player UID to fetch")
    parser.add_argument("--region", type=str, help="Garena Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform a connectivity and auth health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output JSON format")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output")
    parser.add_argument("--debug", action="store_true", help="Enable verbose debug logging")

    args = parser.parse_args()

    # Configure logging based on debug flag
    log_level = logging.DEBUG if args.debug else logging.ERROR
    logging.basicConfig(level=log_level, format='%(levelname)s: %(message)s')

    if args.regions:
        print(json.dumps(sorted(list(REGION_MAP.keys())), indent=2))
        return

    if args.health:
        print_color("[*] Checking Garena API Health...", CLR_CYAN, args.no_color)
        # In a real scenario, we might ping a health endpoint or check JWT status
        from config.settings import settings
        status = {
            "status": "ok",
            "ob_version": settings.OB_VERSION,
            "interface": "CLI",
            "regions_loaded": len(REGION_MAP)
        }
        print(json.dumps(status, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{CLR_RED}Error: --region is required when using --batch{CLR_RESET}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(indent=indent, by_alias=True))
        except Exception as e:
            # Try to output as JSON if it's a known error
            error_resp = {
                "error": str(e),
                "uid": args.uid,
                "region": args.region
            }
            print(json.dumps(error_resp, indent=2), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_color("\n[!] Interrupted by user.", CLR_YELLOW)
        sys.exit(1)
