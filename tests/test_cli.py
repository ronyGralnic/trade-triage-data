from typer.testing import CliRunner

from trade_triage.cli import app

runner = CliRunner()


def test_help_lists_the_commands():
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "version" in result.output


def test_version():
    result = CliRunner().invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.output.strip().count(".") == 2  # SemVer: MAJOR.MINOR.PATCH


def test_lock_and_verify(monkeypatch, tmp_path):
    monkeypatch.setenv("TRIAGE_DATA", str(tmp_path))
    assert runner.invoke(app, ["verify"]).exit_code == 1  # nothing pinned yet
    f = tmp_path / "raw" / "baci" / "a.zip"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"zip")
    assert runner.invoke(app, ["lock"]).exit_code == 0
    r = runner.invoke(app, ["verify"])
    assert r.exit_code == 0 and "ok  baci/a.zip" in r.output


def test_fetch_writes_checksums(monkeypatch, tmp_path):
    from trade_triage import fetch

    monkeypatch.setenv("TRIAGE_DATA", str(tmp_path))
    f = tmp_path / "raw" / "x" / "a.csv"
    f.parent.mkdir(parents=True)
    f.write_text("a\n")
    monkeypatch.setattr(fetch, "fetch", lambda *_: [fetch.Download("x", f, fetch.sha256_file(f))])
    r = runner.invoke(app, ["fetch", "--only", "x"])
    assert r.exit_code == 0 and "a.csv" in r.output
    assert "x/a.csv" in (tmp_path / "SHA256SUMS").read_text()


def test_check_update_for_github_actions(monkeypatch):
    from trade_triage import fetch

    monkeypatch.setattr(fetch, "check_update", lambda spec: ("V202501", "V202601"))
    r = runner.invoke(app, ["check-update", "--github-output"])
    assert r.exit_code == 0
    assert "NEW RELEASE" in r.output and "newer=true" in r.output and "latest=V202601" in r.output


def test_pin_baci_keeps_comments(monkeypatch, tmp_path):
    from trade_triage import config

    (tmp_path / "sources.toml").write_text('[baci]\nversion = "V202501" # pinned\n')
    monkeypatch.setattr(config, "CONFIG", tmp_path)
    assert runner.invoke(app, ["pin-baci", "V202601"]).exit_code == 0
    assert (tmp_path / "sources.toml").read_text() == '[baci]\nversion = "V202601" # pinned\n'
    assert runner.invoke(app, ["pin-baci", "latest"]).exit_code != 0
