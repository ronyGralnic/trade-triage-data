"""triage: the command line of the trade-triage pipeline. One command per step."""

from __future__ import annotations

import json
import re
import sys
from importlib.metadata import version as package_version
from typing import Annotated

import typer

from trade_triage.config import (
    REPO,
    load_sources,
    paths,
    results_dir,
)

app = typer.Typer(no_args_is_help=True, add_completion=False, help=__doc__)


@app.callback()
def root() -> None:
    """Keep `triage` a group of commands, even while it has only one."""


@app.command("version")
def version_cmd() -> None:
    """Print the installed version."""
    typer.echo(package_version("trade-triage"))


@app.command("synth")
def synth_cmd(
    size: Annotated[str, typer.Option(help="tiny (tests) or full (demo)")] = "full",
    seed: int = 2026,
) -> None:
    """Write synthetic files in the real formats into data/raw (no network)."""
    from trade_triage import synth

    for name, path in synth.generate(paths(), size, seed).items():
        typer.echo(f"{name:>14}  {path}")


@app.command("fetch")
def fetch_cmd(
    only: Annotated[list[str] | None, typer.Option(help="source name, repeatable")] = None,
) -> None:
    """Download the automatic sources and record their checksums."""
    from trade_triage import fetch

    p = paths()
    done = fetch.fetch(p, load_sources(), only)
    fetch.write_sums(p, done)
    for d in done:
        typer.echo(f"{d.source:>20}  {d.sha256[:12]}  {d.path.name}")


@app.command("lock")
def lock_cmd() -> None:
    """Pin every file in data/raw by SHA-256 (after a download you trust)."""
    from trade_triage import fetch

    typer.echo(fetch.lock(paths()))


@app.command("verify")
def verify_cmd() -> None:
    """Fail if any pinned raw file is missing or changed."""
    from trade_triage import fetch

    try:
        for rel in fetch.verify(paths()):
            typer.echo(f"ok  {rel}")
    except fetch.ChecksumError as e:
        typer.echo(f"FAILED: {e}", err=True)
        raise typer.Exit(1) from e


@app.command("check-update")
def check_update_cmd(
    github_output: Annotated[bool, typer.Option(help="also print key=value for Actions")] = False,
) -> None:
    """Is there a newer BACI release than the one sources.toml pins?"""
    from trade_triage import fetch

    pinned, latest = fetch.check_update(load_sources()["baci"])
    newer = latest > pinned
    typer.echo(f"pinned {pinned}, latest {latest}: {'NEW RELEASE' if newer else 'up to date'}")
    if github_output:
        typer.echo(f"latest={latest}\nnewer={json.dumps(newer)}")


@app.command("pin-baci")
def pin_baci_cmd(version: str) -> None:
    """Point config/sources.toml at another BACI release (comments and layout are kept)."""
    import tomlkit

    from trade_triage.config import CONFIG

    if not re.fullmatch(r"V\d{6}[a-z]?", version):
        raise typer.BadParameter(f"not a BACI version: {version!r}")
    path = CONFIG / "sources.toml"
    doc = tomlkit.parse(path.read_text())
    doc["baci"]["version"] = version
    path.write_text(tomlkit.dumps(doc))
    typer.echo(f"baci version -> {version}")


@app.command("ingest")
def ingest_cmd() -> None:
    """Raw files -> typed Parquet lake + meta.sources in the warehouse."""
    from trade_triage import pipeline
    from trade_triage.config import load_params

    for loaded in pipeline.ingest_step(paths(), load_params()):
        typer.echo(f"{loaded.name:>14}  {loaded.version:<14} {loaded.rows:>12,} rows")


@app.command("build")
def build_cmd() -> None:
    """dbt build: seeds, models and data tests, with params.toml as --vars."""
    from trade_triage.config import load_params
    from trade_triage.warehouse import run_dbt

    for line in run_dbt(paths(), load_params()):
        typer.echo(line)


@app.command("calibrate")
def calibrate_cmd() -> None:
    """Fit the distance threshold on MGI's US distant share; rebuild if it moved."""
    from trade_triage import pipeline

    _, cal = pipeline.build_and_calibrate(paths())
    typer.echo(
        f"threshold {cal.threshold} -> USA distant {cal.achieved_pct}% (target {cal.target_pct}%)"
    )


@app.command("report")
def report_cmd(
    provider: Annotated[str, typer.Option(help="recorded | template | ollama")] = "recorded",
    model: str = "qwen3:4b",
) -> None:
    """Write results/results.json."""
    from trade_triage import pipeline

    typer.echo(pipeline.report(paths(), provider, model))


@app.command("explain")
def explain_cmd(
    model: str = "qwen3:4b",
    record: Annotated[bool, typer.Option(help="save to results/explanations.json")] = False,
) -> None:
    """Explain the current top-20 with a local Ollama model and evaluate every answer."""
    from trade_triage import evals, explain, top20
    from trade_triage.config import load_params
    from trade_triage.warehouse import read

    out = results_dir()
    params = load_params(out)
    with read(paths()) as con:
        items = top20.top_products(
            con, params["top20"]["country"], params["analysis"]["year"], params["top20"]["n"]
        )
    facts = [top20.facts(i) for i in items]
    llm = explain.OllamaExplainer(model)
    explained, checks = [], []
    for f in facts:
        try:
            exp = llm.explain(f).model_dump()
            ok = evals.check(f, exp)
        except ValueError:  # the reply did not match the schema
            exp, ok = None, dict.fromkeys(("numbers", "economies", "supplier", "length"), False)
        checks.append({**ok, "schema": exp is not None})
        if exp:
            explained.append(({"facts": f, "explanation": exp, "by": llm.name}, all(ok.values())))
    baseline = [evals.check(f, explain.TemplateExplainer().explain(f).model_dump()) for f in facts]
    summary = {"model": model, "llm": evals.score(checks), "template": evals.score(baseline)}
    (out / "explain_eval.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    typer.echo(json.dumps(summary, indent=1))
    if record:  # only answers that pass every check are kept
        keep = [e for e, passed in explained if passed]
        typer.echo(explain.save_recording(keep, model, out / "explanations.json"))


@app.command("site")
def site_cmd(out: str = "_site", catalog: bool = True) -> None:
    """Build the static dashboard (+ the dbt catalog) into OUT."""
    from trade_triage import site
    from trade_triage.config import load_params
    from trade_triage.warehouse import run_dbt

    if catalog:
        run_dbt(paths(), load_params(), command="docs")
    typer.echo(site.build(results_dir() / "results.json", out, with_catalog=catalog))


@app.command("readme")
def readme_cmd(
    check: Annotated[bool, typer.Option(help="fail if README is stale")] = False,
) -> None:
    """Rewrite the README number table from results/results.json (or check it is current)."""
    from trade_triage import readme

    changed = readme.update(REPO / "README.md", results_dir() / "results.json", write=not check)
    if check and changed:
        typer.echo("README numbers are stale: run `triage readme`", err=True)
        raise typer.Exit(1)
    typer.echo("README numbers " + ("updated" if changed else "up to date"))


@app.command("all")
def all_cmd(
    synthetic: Annotated[bool, typer.Option(help="generate synthetic data first")] = False,
    size: str = "full",
) -> None:
    """Everything, in order: [synth] -> verify -> ingest -> build -> calibrate -> report -> site."""
    from trade_triage import fetch, pipeline, site, synth
    from trade_triage.config import load_params
    from trade_triage.warehouse import run_dbt

    p = paths()
    if synthetic:
        synth.generate(p, size)
        fetch.lock(p)
    fetch.verify(p)
    pipeline.ingest_step(p, load_params())
    pipeline.build_and_calibrate(p)
    pipeline.report(p)
    if not synthetic:  # the README shows real numbers only
        readme_cmd(check=False)
    run_dbt(p, load_params(), command="docs")
    typer.echo(site.build(results_dir() / "results.json", "_site", with_catalog=True))


def main() -> None:  # pragma: no cover
    sys.exit(app())
