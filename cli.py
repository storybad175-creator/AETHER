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
from api.errors import FFError

# ANSI Colors
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_color(text, color=Colors.END, bold=False, file=sys.stdout):
    if not sys.stdout.isatty():
        print(text, file=file)
        return

    style = color
    if bold:
        style = Colors.BOLD + style
    print(f"{style}{text}{Colors.END}", file=file)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs concurrently."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(10)

        async def fetch_with_sem(uid):
            async with semaphore:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_sem(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for result in results:
            if isinstance(result, dict) and "error" in result:
                print(json.dumps(result), file=sys.stderr)
            else:
                print(result.model_dump_json(by_alias=True))

    except Exception as e:
        print_color(f"Batch Error: {e}", Colors.RED, bold=True, file=sys.stderr)
    finally:
        await transport.close()

async def check_health():
    """Performs a real health check including JWT status."""
    print_color("Performing health check...", Colors.CYAN)
    start = time.time()
    health = {
        "status": "ok",
        "timestamp": time.time(),
        "jwt_status": "unknown"
    }

    try:
        token = await jwt_manager.get_token()
        health["jwt_status"] = "valid" if token else "empty"
    except Exception as e:
        health["jwt_status"] = f"error: {str(e)}"
        health["status"] = "degraded"

    duration = round((time.time() - start) * 1000, 2)
    health["check_duration_ms"] = duration

    color = Colors.GREEN if health["status"] == "ok" else Colors.YELLOW
    print_color(json.dumps(health, indent=2), color)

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

    if args.no_color:
        sys.stdout.isatty = lambda: False

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        await check_health()
        await transport.close()
        return

    if args.batch:
        if not args.region:
            print_color("Error: --region is required for batch mode", Colors.RED, file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            if args.format == "pretty":
                print_color(result.model_dump_json(indent=2, by_alias=True), Colors.GREEN)
            else:
                print(result.model_dump_json(by_alias=True))
        except FFError as e:
            print_color(f"API Error [{e.code}]: {e.message}", Colors.RED, bold=True, file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print_color(f"Unexpected Error: {e}", Colors.RED, bold=True, file=sys.stderr)
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    # Set logging to ERROR to keep CLI clean
    logging.getLogger().setLevel(logging.ERROR)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
