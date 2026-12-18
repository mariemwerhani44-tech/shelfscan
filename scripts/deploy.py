"""Deploy a tagged image set to an environment, with health check and automatic rollback.

python scripts/deploy.py staging --tag sha-abc1234
python scripts/deploy.py prod --tag sha-abc1234 --dry-run
python scripts/deploy.py prod --rollback
"""

import argparse
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

STATE = Path(".deploy")
COMPOSE = "docker-compose.deploy.yml"


def compose_cmd(env: str, tag: str, *args: str) -> list:
    return ["docker", "compose", "-p", f"shelfscan-{env}", "--env-file", f"configs/{env}.env", "-f", COMPOSE, *args]


def run(cmd: list, tag: str, dry_run: bool) -> None:
    print("+", " ".join(cmd))
    if not dry_run:
        import os

        subprocess.run(cmd, check=True, env={**os.environ, "IMAGE_TAG": tag})


def read_port(env: str) -> int:
    for line in Path(f"configs/{env}.env").read_text().splitlines():
        if line.startswith("BACKEND_PORT="):
            return int(line.split("=", 1)[1])
    return 8000


def healthy(port: int, timeout: int = 90) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://localhost:{port}/health", timeout=3) as r:
                if r.status == 200:
                    return True
        except OSError:
            pass
        time.sleep(3)
    return False


def deploy(env: str, tag: str, dry_run: bool = False, check=healthy) -> bool:
    STATE.mkdir(exist_ok=True)
    current_file, previous_file = STATE / f"{env}.current", STATE / f"{env}.previous"
    current = current_file.read_text().strip() if current_file.exists() else None
    run(compose_cmd(env, tag, "pull"), tag, dry_run)
    run(compose_cmd(env, tag, "up", "-d"), tag, dry_run)
    if dry_run or check(read_port(env)):
        if current and current != tag:
            previous_file.write_text(current)
        if not dry_run:
            current_file.write_text(tag)
        return True
    print(f"Health check failed, rolling back to {current}", file=sys.stderr)
    if current:
        run(compose_cmd(env, current, "up", "-d"), current, dry_run)
    return False


def rollback(env: str, dry_run: bool = False, check=healthy) -> bool:
    previous_file = STATE / f"{env}.previous"
    if not previous_file.exists():
        print("No previous version recorded", file=sys.stderr)
        return False
    return deploy(env, previous_file.read_text().strip(), dry_run, check)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("env", choices=["dev", "staging", "prod"])
    ap.add_argument("--tag", default="latest")
    ap.add_argument("--rollback", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ok = rollback(a.env, a.dry_run) if a.rollback else deploy(a.env, a.tag, a.dry_run)
    sys.exit(0 if ok else 1)
