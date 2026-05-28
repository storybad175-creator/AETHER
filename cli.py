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

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def colorize(text: str, color_code: str, use_color: bool = True) -> str:
    if not use_color:
        return text
    return f"{color_code}{text}{Colors.ENDC}"

async def run_batch(file_path: str, region: str, use_color: bool = True, concurrency: int = 10):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            # Unique UIDs only
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        semaphore = asyncio.Semaphore(concurrency)

        async def fetch_with_sem(uid: str):
            async with semaphore:
                try:
                    return await fetch_player(uid, region)
                except Exception as e:
                    return {"uid": uid, "error": str(e)}

        tasks = [fetch_with_sem(uid) for uid in uids]
        results = await asyncio.gather(*tasks)

        for result in results:
            if isinstance(result, dict):
                print(colorize(json.dumps(result), Colors.FAIL, use_color), file=sys.stderr)
            else:
                print(result.model_dump_json())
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
    use_color = not args.no_color

    if args.regions:
        print(colorize(json.dumps(list(REGION_MAP.keys()), indent=2), Colors.OKCYAN, use_color))
        return

    if args.health:
        from config.settings import settings
        health_data = {
            "status": "ok",
            "ob_version": settings.OB_VERSION,
            "interface": "CLI"
        }
        print(colorize(json.dumps(health_data, indent=2), Colors.OKGREEN, use_color))
        return

    if args.batch:
        if not args.region:
            print(colorize("Error: --region is required for batch mode", Colors.FAIL, use_color), file=sys.stderr)
            sys.exit(1)
        await run_batch(args.batch, args.region, use_color)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            output = result.model_dump_json(indent=indent)
            if args.format == "pretty":
                print(colorize(output, Colors.OKGREEN, use_color))
            else:
                print(output)
        except Exception as e:
            print(colorize(f"Error: {e}", Colors.FAIL, use_color), file=sys.stderr)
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
