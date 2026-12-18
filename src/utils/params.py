import os
from pathlib import Path

import yaml


def load_params(path: str = None) -> dict:
    """Read params.yaml, or the file named by $PARAMS_FILE (used for the fast demo configuration)."""
    p = Path(path or os.getenv("PARAMS_FILE", "params.yaml"))
    return yaml.safe_load(p.read_text()) if p.exists() else {}
