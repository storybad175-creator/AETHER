import argparse
import asyncio
import json
import sys
import logging
import os
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

# ANSI Colors
CLR_RESET = "\033[0m"
CLR_BOLD = "\033[1m"
CLR_RED = "\033[91m"
CLR_GREEN = "\033[92m"
CLR_CYAN = "\033[96m"
CLR_YELLOW = "\033[93m"

class FFCLI:
    def __init__(self, no_color: bool = False):
        self.use_color = not no_color and sys.stdout.isatty()

    def color(self, text: str, color_code: str) -> str:
        if self.use_color:
            return f"{color_code}{text}{CLR_RESET}"
        return text

    async def process_uid(self, uid: str, region: str, format_type: str, semaphore: asyncio.Semaphore):
        async with semaphore:
            try:
                result = await fetch_player(uid, region)
                indent = 2 if format_type == "pretty" else None
                output = result.model_dump_json(indent=indent, by_alias=True)
                print(output)
            except Exception as e:
                error_msg = {"uid": uid, "error": str(e)}
                print(self.color(json.dumps(error_msg), CLR_RED), file=sys.stderr)

    async def run_batch(self, file_path: str, region: str, format_type: str):
        """Processes a file containing UIDs and prints results as JSONL."""
        if not os.path.exists(file_path):
            print(self.color(f"Error: File {file_path} not found.", CLR_RED), file=sys.stderr)
            return

        try:
            with open(file_path, 'r') as f:
                uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

            semaphore = asyncio.Semaphore(10) # Max 10 concurrent requests
            tasks = [self.process_uid(uid, region, format_type, semaphore) for uid in uids]
            await asyncio.gather(*tasks)
        finally:
            await transport.close()

    async def run_single(self, uid: str, region: str, format_type: str):
        try:
            result = await fetch_player(uid, region)
            indent = 2 if format_type == "pretty" else None
            print(result.model_dump_json(indent=indent, by_alias=True))
        except Exception as e:
            print(self.color(f"Error: {e}", CLR_RED), file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  python cli.py --uid 1234567890 --region IND\n"
               "  python cli.py --batch uids.txt --region SG --format compact\n"
               "  python cli.py --regions"
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check local API status")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()
    cli = FFCLI(no_color=args.no_color)

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        from config.settings import settings
        health_info = {
            "status": "ok",
            "interface": "CLI",
            "ob_version": settings.OB_VERSION,
            "regions_active": len(REGION_MAP)
        }
        print(json.dumps(health_info, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(cli.color("Error: --region is required for batch mode", CLR_RED), file=sys.stderr)
            sys.exit(1)
        await cli.run_batch(args.batch, args.region, args.format)
        return

    if args.uid and args.region:
        await cli.run_single(args.uid, args.region, args.format)
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"CLI Error: {e}", file=sys.stderr)
        sys.exit(1)
