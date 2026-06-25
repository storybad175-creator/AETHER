import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.schemas import PlayerResponse

# Standard color codes
GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
RESET = "\033[0m"

async def run_batch(file_path: str, region: str, no_color: bool):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Deduplicate and strip
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        for uid in uids:
            try:
                result = await fetch_player(uid, region)
                # Output as single-line JSON (JSONL format)
                print(result.model_dump_json(by_alias=True))
            except Exception as e:
                error_msg = f"Error fetching {uid}: {str(e)}"
                if not no_color:
                    error_msg = f"{RED}{error_msg}{RESET}"
                print(error_msg, file=sys.stderr)
    except FileNotFoundError:
        print(f"Error: File {file_path} not found.", file=sys.stderr)
        sys.exit(1)
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"{BLUE}Example: python cli.py --uid 123456789 --region IND{RESET}"
    )
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform a health check and exit")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="JSON output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    # Logging setup
    log_level = logging.INFO if args.verbose else logging.ERROR
    logging.basicConfig(level=log_level, format='%(levelname)s: %(message)s')

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        health_data = {
            "status": "ok",
            "interface": "CLI",
            "active_regions": len(REGION_MAP)
        }
        print(json.dumps(health_data, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{RED}Error: --region is required in batch mode.{RESET}", file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, args.no_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            output = result.model_dump_json(indent=indent, by_alias=True)

            if not args.no_color:
                print(f"{GREEN}{output}{RESET}")
            else:
                print(output)

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            if not args.no_color:
                error_msg = f"{RED}{error_msg}{RESET}"
            print(error_msg, file=sys.stderr)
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
