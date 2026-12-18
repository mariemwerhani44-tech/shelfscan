"""Ask the Prefect server to start a retraining run (Continuous Training trigger used by GitHub Actions).

Needs PREFECT_API_URL (and PREFECT_API_KEY for Prefect Cloud).
"""

import argparse
import asyncio
import os
import sys


async def main(reason: str) -> int:
    if not os.getenv("PREFECT_API_URL"):
        print("PREFECT_API_URL is not set: nothing triggered.")
        return 0
    from prefect.deployments import run_deployment

    run = await run_deployment("retrain-model/on-demand", parameters={"reason": reason}, timeout=0)
    print("retraining started:", run.name)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reason", default="manual")
    sys.exit(asyncio.run(main(ap.parse_args().reason)))
