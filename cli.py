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
from core.cache import cache

# Disable logging for CLI unless requested
logging.basicConfig(level=logging.ERROR)

async def run_batch(file_path: str, region: str):
    """Processes a file containing UIDs and prints results as JSONL."""
    try:
        with open(file_path, 'r') as f:
            uids = list(dict.fromkeys([line.strip() for line in f if line.strip()]))

        # Process in chunks of 10 for concurrency control
        for i in range(0, len(uids), 10):
            chunk = uids[i:i+10]
            tasks = [fetch_player(uid, region) for uid in chunk]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for uid, res in zip(chunk, results):
                if isinstance(res, Exception):
                    print(json.dumps({
                        "uid": uid,
                        "error": {
                            "code": getattr(res, 'code', 'INTERNAL_ERROR'),
                            "message": str(res)
                        }
                    }), file=sys.stderr)
                else:
                    print(res.model_dump_json())
    finally:
        await transport.close()

async def check_health():
    """Performs a two-factor health check: JWT and Cache."""
    health = {"status": "ok", "checks": {}}

    # 1. JWT Check
    try:
        token = await jwt_manager.get_token()
        health["checks"]["garena_auth"] = "connected" if token else "failed"
    except Exception as e:
        health["status"] = "degraded"
        health["checks"]["garena_auth"] = f"error: {str(e)}"

    # 2. Cache Check
    try:
        cache.set("health_check", "CLI", {"status": "alive"})
        val = cache.get("health_check", "CLI")
        health["checks"]["local_cache"] = "functional" if val else "failed"
    except Exception as e:
        health["status"] = "degraded"
        health["checks"]["local_cache"] = f"error: {str(e)}"

    print(json.dumps(health, indent=2))

async def main():
    parser = argparse.ArgumentParser(description="Free Fire UID Verification CLI — APEX v3.0 UNLIMITED")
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
        await check_health()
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
            output = result.model_dump_json(indent=indent)

            # Simple colorization for terminal if not compact and color enabled
            if not args.no_color and args.format == "pretty" and sys.stdout.isatty():
                try:
                    from pygments import highlight, lexers, formatters
                    output = highlight(output, lexers.JsonLexer(), formatters.TerminalFormatter())
                except ImportError:
                    pass

            print(output)
        except Exception as e:
            error_code = getattr(e, 'code', 'INTERNAL_ERROR')
            print(json.dumps({"error": {"code": error_code, "message": str(e)}}, indent=2), file=sys.stderr)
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
