import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport
from api.errors import FFError

# ANSI Colors
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

async def process_batch(file_path: str, region: str, format_type: str, semaphore: asyncio.Semaphore):
    """Processes multiple UIDs concurrently using a semaphore."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        async def limited_fetch(uid):
            async with semaphore:
                try:
                    res = await fetch_player(uid, region)
                    indent = 2 if format_type == "pretty" else None
                    print(res.model_dump_json(indent=indent))
                except Exception as e:
                    err = {"uid": uid, "error": str(e)}
                    print(f"{Colors.FAIL}{json.dumps(err)}{Colors.ENDC}", file=sys.stderr)

        await asyncio.gather(*(limited_fetch(uid) for uid in uids))
    finally:
        await transport.close()

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI")
    parser.add_argument("--uid", type=str, help="Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG)")
    parser.add_argument("--batch", type=str, help="Path to file containing UIDs")
    parser.add_argument("--regions", action="store_true", help="List supported regions")
    parser.add_argument("--health", action="store_true", help="Check local status")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output")

    args = parser.parse_args()

    if args.no_color:
        for attr in dir(Colors):
            if not attr.startswith("__"):
                setattr(Colors, attr, "")

    if args.regions:
        print(f"{Colors.OKBLUE}{json.dumps(list(REGION_MAP.keys()), indent=2)}{Colors.ENDC}")
        return

    if args.health:
        from core.auth import jwt_manager
        print(f"{Colors.BOLD}--- CLI Health Status ---{Colors.ENDC}")
        print(f"Regions: {len(REGION_MAP)}")
        print(f"OB Version: OB53")
        try:
            token = await jwt_manager.get_token()
            print(f"Garena Auth: {Colors.OKGREEN}VALID{Colors.ENDC}" if token else f"Garena Auth: {Colors.FAIL}MISSING{Colors.ENDC}")
        except:
            print(f"Garena Auth: {Colors.FAIL}FAILED{Colors.ENDC}")
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print(f"{Colors.FAIL}Error: --region is required for batch mode{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        sem = asyncio.Semaphore(10)
        await process_batch(args.batch, args.region, args.format, sem)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(f"{Colors.OKGREEN}{result.model_dump_json(indent=indent)}{Colors.ENDC}")
        except FFError as e:
            print(f"{Colors.FAIL}Error [{e.code}]: {e.message}{Colors.ENDC}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"{Colors.FAIL}Unexpected Error: {e}{Colors.ENDC}", file=sys.stderr)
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
