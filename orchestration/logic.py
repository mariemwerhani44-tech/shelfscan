"""Pure decision logic for the pipelines (no Prefect, no MLflow), so it can be unit tested."""

import shutil
import time
from pathlib import Path
from typing import Optional, Tuple

SERVING_FILES = ("best.onnx", "metadata.json")


def passes_gate(
    candidate: float, production: Optional[float], min_abs: float = 0.0, min_improvement: float = 0.0
) -> Tuple[bool, str]:
    """Quality gate: may the candidate replace the production model?"""
    if candidate < min_abs:
        return False, f"candidate {candidate:.3f} is below the absolute minimum {min_abs:.3f}"
    if production is None:
        return True, "no production model yet, candidate meets the minimum"
    if candidate >= production + min_improvement:
        return True, f"candidate {candidate:.3f} >= production {production:.3f} + {min_improvement:.3f}"
    return False, f"candidate {candidate:.3f} does not beat production {production:.3f} + {min_improvement:.3f}"


def should_retrain(pending_images: int, min_new_images: int, drift_detected: bool, low_confidence: bool) -> dict:
    """Continuous Training trigger. Drift alone is not enough: retraining needs new LABELED data."""
    if pending_images >= min_new_images:
        why = "drift detected" if drift_detected else "low confidence" if low_confidence else "new labeled data"
        return {
            "retrain": True,
            "alert": drift_detected or low_confidence,
            "reason": f"{pending_images} new labeled images ({why})",
        }
    if drift_detected or low_confidence:
        return {
            "retrain": False,
            "alert": True,
            "reason": f"degradation detected but only {pending_images}/{min_new_images} labeled images pending: label recent production images",
        }
    return {"retrain": False, "alert": False, "reason": "no trigger"}


def backup_model(models_dir: str, keep: int = 5) -> Optional[Path]:
    """Copy the serving files to models/archive/<timestamp>/ so a bad deployment can be rolled back."""
    models = Path(models_dir)
    if not (models / "best.onnx").exists():
        return None
    dest = models / "archive" / time.strftime("%Y%m%d-%H%M%S")
    dest.mkdir(parents=True, exist_ok=True)
    for name in SERVING_FILES:
        if (models / name).exists():
            shutil.copy(models / name, dest / name)
    old = sorted(p for p in (models / "archive").iterdir() if p.is_dir())
    for p in old[:-keep]:
        shutil.rmtree(p)
    return dest


def install_candidate(candidate_dir: str, models_dir: str) -> None:
    for name in SERVING_FILES:
        src = Path(candidate_dir) / name
        if src.exists():
            shutil.copy(src, Path(models_dir) / name)


def restore_latest_backup(models_dir: str) -> bool:
    archive = Path(models_dir) / "archive"
    backups = sorted(p for p in archive.iterdir() if p.is_dir()) if archive.exists() else []
    if not backups:
        return False
    for name in SERVING_FILES:
        if (backups[-1] / name).exists():
            shutil.copy(backups[-1] / name, Path(models_dir) / name)
    return True
