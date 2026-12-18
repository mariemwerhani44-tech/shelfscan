from scripts import deploy


def test_compose_command_uses_environment_files():
    cmd = deploy.compose_cmd("staging", "t1", "up", "-d")
    assert cmd[:4] == ["docker", "compose", "-p", "shelfscan-staging"]
    assert "configs/staging.env" in cmd and cmd[-2:] == ["up", "-d"]


def test_dry_run_deploy_runs_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(deploy, "STATE", tmp_path / ".deploy")
    assert deploy.deploy("staging", "sha-1", dry_run=True)
    assert "pull" in capsys.readouterr().out


def test_failed_health_check_rolls_back(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(deploy, "STATE", tmp_path / ".deploy")
    calls = []
    monkeypatch.setattr(deploy, "run", lambda cmd, tag, dry: calls.append((cmd[-2:], tag)))
    deploy.STATE.mkdir()
    (deploy.STATE / "prod.current").write_text("sha-old")
    assert deploy.deploy("prod", "sha-new", check=lambda port: False) is False
    assert calls[-1] == (["up", "-d"], "sha-old")  # previous version restarted
    assert (deploy.STATE / "prod.current").read_text() == "sha-old"


def test_successful_deploy_records_previous_for_rollback(tmp_path, monkeypatch):
    monkeypatch.setattr(deploy, "STATE", tmp_path / ".deploy")
    monkeypatch.setattr(deploy, "run", lambda *a: None)
    deploy.STATE.mkdir()
    (deploy.STATE / "prod.current").write_text("sha-old")
    assert deploy.deploy("prod", "sha-new", check=lambda port: True)
    assert (deploy.STATE / "prod.previous").read_text() == "sha-old"
    assert (deploy.STATE / "prod.current").read_text() == "sha-new"
    assert deploy.rollback("prod", check=lambda port: True)
    assert (deploy.STATE / "prod.current").read_text() == "sha-old"
