import mlflow

from src.models import registry


def test_register_promote_and_read_metric(tmp_path):
    """Same registration call as train.py: a weights file logged as an artifact, then registered."""
    mlflow.set_tracking_uri(f"file:{tmp_path}/mlruns")
    mlflow.set_experiment("t")
    (tmp_path / "best.pt").write_bytes(b"weights")
    with mlflow.start_run() as run:
        mlflow.log_artifact(str(tmp_path / "best.pt"), artifact_path="weights")
    mv = mlflow.register_model(f"runs:/{run.info.run_id}/weights", "m")
    assert registry.latest_version("m") == int(mv.version)
    assert registry.alias_metric("m", "production") is None
    registry.promote("m", mv.version, "production", metric=0.42)
    assert registry.alias_metric("m", "production") == 0.42
