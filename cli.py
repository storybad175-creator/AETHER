import argparse
import asyncio
import json
import sys
import logging
from core.fetcher import fetch_player
from config.regions import REGION_MAP
from core.transport import transport

# CLI Logging Configuration
logging.basicConfig(level=logging.ERROR, format='%(message)s')
logger = logging.getLogger("ff-cli")

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs and prints results as JSONL to stdout."""
    try:
        with open(file_path, 'r') as f:
            uids = [line.strip() for line in f if line.strip()]

        # Deduplicate while preserving order
        uids = list(dict.fromkeys(uids))

        # Process in batches of 10 to be respectful
        for i in range(0, len(uids), 10):
            batch = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for res in results:
                if isinstance(res, Exception):
                    print(json.dumps({"error": str(res)}))
                else:
                    print(res.model_dump_json(by_alias=True))
    except FileNotFoundError:
        logger.error(f"Error: File not found: {file_path}")
    except Exception as e:
        logger.error(f"Batch processing error: {e}")
    finally:
        await transport.close()

async def main_cli():
    parser = argparse.ArgumentParser(
        description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  python cli.py --uid 12345678 --region IND\n  python cli.py --batch uids.txt --region SG"
    )
    parser.add_argument("--uid", type=str, help="Single Player UID to fetch")
    parser.add_argument("--region", type=str, help="Region code (e.g. IND, SG, BR)")
    parser.add_argument("--batch", type=str, help="Path to text file containing UIDs (one per line)")
    parser.add_argument("--regions", action="store_true", help="List all 14 supported regions")
    parser.add_argument("--health", action="store_true", help="Perform a system health check")
    parser.add_argument("--format", choices=["pretty", "compact"], default="pretty", help="Output JSON format")
    parser.add_argument("--no-color", action="store_true", help="Disable colorized output (if implemented)")

    args = parser.parse_args()

    if args.regions:
        print(json.dumps(list(REGION_MAP.keys()), indent=2))
        return

    if args.health:
        print(json.dumps({
            "status": "ok",
            "interface": "CLI",
            "regions_loaded": len(REGION_MAP),
            "version": "v3.0.0"
        }, indent=2))
        await transport.close()
        return

    if args.batch:
        if not args.region:
            logger.error("Error: --region is required when using --batch")
            sys.exit(1)
        await run_batch(args.batch, args.region)
        return

    if args.uid and args.region:
        try:
            result = await fetch_player(args.uid, args.region)
            indent = 2 if args.format == "pretty" else None
            print(result.model_dump_json(by_alias=True, indent=indent))
        except Exception as e:
            logger.error(f"Error: {e}")
            sys.exit(1)
        finally:
            await transport.close()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        asyncio.run(main_cli())
    except KeyboardInterrupt:
        sys.exit(0)
