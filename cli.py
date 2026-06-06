import argparse
import asyncio
import json
import sys
import logging
from typing import List
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from config.settings import settings

# ANSI Colors
C_GREEN = "\033[92m"
C_BLUE = "\033[94m"
C_YELLOW = "\033[93m"
C_RED = "\033[91m"
C_END = "\033[0m"
C_BOLD = "\033[1m"

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str, no_color: bool = False):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # deduplicate and filter empty lines
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        if not no_color:
            print(f"{C_BLUE}{C_BOLD}Batch processing {len(uids)} UIDs for region {region}...{C_END}")

        for uid in uids:
            try:
                result = await fetch_player(uid, region)
                print(result.model_dump_json())
            except Exception as e:
                err_msg = json.dumps({"uid": uid, "error": str(e)})
                if not no_color:
                    print(f"{C_RED}FAILED {uid}: {e}{C_END}", file=sys.stderr)
                else:
                    print(err_msg, file=sys.stderr)
    except FileNotFoundError:
        print(f"Error: File not found {file_path}", file=sys.stderr)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  python cli.py --uid 12345678 --region IND\n  python cli.py --batch uids.txt --region SG\n  python cli.py --regions"
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform health check (JWT & connectivity)")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format (default: pretty)")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    if args.regions:
        if args.no_color:
            print(json.dumps(list(REGION_MAP.keys())))
        else:
            print(f"{C_GREEN}{C_BOLD}Supported Regions (14):{C_END}")
            for r in sorted(REGION_MAP.keys()):
                print(f"  - {r}")
        return

    if args.health:
        if not args.no_color:
            print(f"{C_BLUE}Performing health check...{C_END}")

        from core.auth import jwt_manager
        try:
            token = await jwt_manager.get_token()
            status = {
                "status": "healthy",
                "ob_version": settings.OB_VERSION,
                "jwt_valid": bool(token),
                "transport": "ready"
            }
            if not args.no_color:
                print(f"{C_GREEN}HEALTHY{C_END} - OB Version: {settings.OB_VERSION}")
            else:
                print(json.dumps(status))
        except Exception as e:
            if not args.no_color:
                print(f"{C_RED}UNHEALTHY{C_END} - {e}")
            else:
                print(json.dumps({"status": "unhealthy", "error": str(e)}))
        return

    if args.batch:
        if not args.region:
            print(f"{C_RED}Error: --region is required for batch mode{C_END}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid:
        if not args.region:
            print(f"{C_RED}Error: --region is required when specifying a UID{C_END}", file=sys.stderr)
            sys.exit(1)

        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            output = result.model_dump_json(indent=indent)

            if not args.no_color and args.format == "pretty":
                # Very basic syntax highlighting for the console
                output = output.replace('"', f'{C_BLUE}"{C_END}').replace(':', f':{C_GREEN}').replace(',', f',{C_END}')

            print(output)
        except Exception as e:
            if not args.no_color:
                print(f"{C_RED}ERROR: {e}{C_END}", file=sys.stderr)
            else:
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
