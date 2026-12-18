"""MLflow Model Registry helpers: find versions, promote (staging -> production), read stored metrics."""

import argparse

METRIC_TAG = "test_mAP50_95"
STAGES = {"staging": "Staging", "production": "Production"}


def _client():
    from mlflow.tracking import MlflowClient

    return MlflowClient()


def latest_version(name: str) -> int:
    versions = _client().search_model_versions(f"name='{name}'")
    if not versions:
        raise RuntimeError(f"No registered version for model '{name}'")
    return max(int(v.version) for v in versions)


def alias_metric(name: str, alias: str, tag: str = METRIC_TAG):
    """Metric stored on the version that currently holds `alias` (None if there is no such version)."""
    try:
        mv = _client().get_model_version_by_alias(name, alias)
    except Exception:  # noqa: BLE001
        return None
    value = mv.tags.get(tag)
    return float(value) if value is not None else None


def promote(name: str, version, alias: str, metric=None) -> None:
    client = _client()
    client.set_registered_model_alias(name, alias, str(version))
    if metric is not None:
        client.set_model_version_tag(name, str(version), METRIC_TAG, str(metric))
    try:  # classic stages are deprecated in recent MLflow but still shown in the UI
        client.transition_model_version_stage(
            name, str(version), STAGES[alias], archive_existing_versions=(alias == "production")
        )
    except Exception:  # noqa: BLE001
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("promote")
    p.add_argument("--name", default="shelfscan-detector")
    p.add_argument("--version", required=True)
    p.add_argument("--alias", choices=list(STAGES), required=True)
    p.add_argument("--metric", type=float)
    a = ap.parse_args()
    promote(a.name, a.version, a.alias, a.metric)
    print(f"{a.name} v{a.version} -> {a.alias}")
