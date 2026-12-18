"""The pipeline definition, params and infrastructure files must be consistent and parse correctly."""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return yaml.safe_load((ROOT / p).read_text())


def test_dvc_stages_and_params_exist():
    dvc, params = load("dvc.yaml"), load("params.yaml")
    assert list(dvc["stages"]) == ["prepare", "train", "evaluate"]
    for stage in dvc["stages"].values():
        for p in stage.get("params", []):
            assert p in params
        for dep in stage["deps"]:
            assert (ROOT / dep).exists() or dep.startswith(("data/", "models/")), dep


def test_params_have_everything_the_code_reads():
    p = load("params.yaml")
    assert {"data", "train", "augment", "evaluate", "quality_gate", "continuous_training", "monitoring"} <= set(p)
    assert p["train"]["run_name"] == "candidate"


def test_compose_files_define_the_stack():
    dev = load("docker-compose.yml")["services"]
    assert {"backend", "frontend", "mlflow", "prefect", "orchestrator", "prometheus", "grafana"} <= set(dev)
    assert {"backend", "frontend"} == set(load("docker-compose.deploy.yml")["services"])


def test_environment_configs_exist_with_distinct_ports():
    ports = {}
    for env in ("dev", "staging", "prod"):
        lines = (ROOT / f"configs/{env}.env").read_text().splitlines()
        ports[env] = [ln for ln in lines if ln.startswith("BACKEND_PORT=")][0]
    assert len(set(ports.values())) == 3


def test_workflows_parse_and_cover_ci_cd_ct():
    names = {p.stem for p in (ROOT / ".github/workflows").glob("*.yml")}
    assert {"ci-tests", "docker-build", "cd", "ct", "rollback"} <= names
    for p in (ROOT / ".github/workflows").glob("*.yml"):
        wf = yaml.safe_load(p.read_text())
        assert "jobs" in wf, p
    ct = yaml.safe_load((ROOT / ".github/workflows/ct.yml").read_text())
    triggers = ct.get(True) or ct.get("on")
    assert {"schedule", "workflow_dispatch", "repository_dispatch"} <= set(triggers)


def test_prometheus_alert_rules_and_grafana_dashboard():
    rules = load("monitoring/prometheus/alerts.yml")["groups"][0]["rules"]
    assert {"HighErrorRate", "HighLatency", "LowDetectionConfidence", "DataDriftDetected", "ModelNotLoaded"} <= {
        r["alert"] for r in rules
    }
    dash = json.loads((ROOT / "monitoring/grafana/dashboards/shelfscan.json").read_text())
    assert len(dash["panels"]) >= 6


def test_demo_params_override_via_environment(monkeypatch):
    from src.utils.params import load_params

    monkeypatch.setenv("PARAMS_FILE", str(ROOT / "params.demo.yaml"))
    assert load_params()["train"]["epochs"] == 1
    monkeypatch.delenv("PARAMS_FILE")
    assert load_params(str(ROOT / "params.yaml"))["train"]["epochs"] == 50
