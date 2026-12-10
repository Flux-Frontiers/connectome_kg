"""Module contract: kind, stats, analyze, CLI."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner
from kg_utils.contract import check_constructor, check_methods, check_query
from kg_utils.stats import stats_problems

from connectomekg import ConnectomeKG
from connectomekg.cli import cli, cmd_build
from connectomekg.datasets import dataset_dir
from connectomekg.manifest import FAFB_783_FILES, verify_dir
from connectomekg.readers.synthetic import write_codex_dir


def test_kind_and_stats(kg):
    assert kg.kind() == "connectome"
    s = kg.stats()
    assert stats_problems(s) == [] and s["kind"] == "connectome"
    assert s["nodes"]["total"] > 600 and s["edges"]["total"] > 600
    # The graph in its own terms, under the names the snapshots already use.
    assert s["dataset_id"] == "synthetic"
    assert s["n_neurons"] == s["nodes"]["by_kind"]["neuron"] > 0
    assert s["n_cell_types"] == s["nodes"]["by_kind"]["cell_type"] > 0
    assert s["n_neuropils"] == s["nodes"]["by_kind"]["neuropil"] > 0
    assert s["n_pairs"] == s["edges"]["by_rel"]["SYNAPSES_TO"] > 0
    assert s["n_synapses"] >= s["n_pairs"]
    # The SDK's code-graph fields are always zero on a connectome: not reported.
    code_keys = {
        "meaningful_nodes",
        "module_count",
        "class_count",
        "function_count",
        "method_count",
        "docstring_coverage",
    }
    assert not code_keys & s.keys()


def test_analyze_is_markdown(kg):
    md = kg.analyze()
    assert md.startswith("# ConnectomeKG analysis")
    assert "SYNAPSES_TO" in md and "Coverage" in md and "100.0%" in md


def run(*args: str) -> str:
    """Invoke connkg in-process and return its output, failing on a non-zero exit."""
    res = CliRunner().invoke(cli, list(args))
    assert res.exit_code == 0, f"{res.output}\n{res.exception!r}"
    return res.output


def test_cli_fixture_build_path(tmp_path):
    data = tmp_path / "codex"
    run("fixture", "--out", str(data), "--n", "400", "--seed", "3")
    root = tmp_path / "root"
    root.mkdir()
    built = run(
        "--root",
        str(root),
        "--dataset",
        "synthetic400",
        "build",
        "--data-dir",
        str(data),
        "--source",
        "codex",
        "--no-index",
        "--wipe",
    )
    # A build reports its stages rather than sitting silent.
    assert "synaptic pairs" in built and "extraction done" in built
    out = run(
        "--root",
        str(root),
        "--dataset",
        "synthetic400",
        "path",
        "--from",
        "GRN_sugar",
        "--to",
        "MN9",
    )
    assert "SEZ_IN1" in out and "MN9" in out
    printed = run("--root", str(root), "--dataset", "synthetic400", "stats")
    assert "n_neurons: 400" in printed and "dataset_id: synthetic400" in printed
    assert "module_count" not in printed and "docstring_coverage" not in printed


def test_cli_rejects_out_of_range_options():
    res = CliRunner().invoke(cli, ["query", "anything", "--k", "0"])
    assert res.exit_code == 2 and "--k" in res.output


def test_query_needs_semantic_extra(kg):
    pytest.importorskip("sentence_transformers")
    kg.build_index(wipe=True)
    res = kg.query("looming detector giant fiber escape", k=5, hop=1)
    names = {n["name"] for n in res.nodes}
    assert names & {"LC4", "LPLC2", "DNp01"}


def test_verify_reports_drift_without_calling_it_a_failure(tables, tmp_path, capsys):
    """The Codex portal updates continually, so a changed digest is not corruption."""
    d = write_codex_dir(tables, tmp_path / "codex")
    # The fixture's files cannot match the real v783 digests, so every file
    # with a recorded checksum drifts.
    report = verify_dir(d, checksums=True)
    assert report.drifted, "expected drift against the recorded v783 digests"
    assert report.ok, "drift alone must not block a build"
    assert not report.missing_required
    assert "ready to build" in str(report)

    # A missing required file is the one hard failure.
    (d / "neurons.csv.gz").unlink()
    broken = verify_dir(d, checksums=False)
    assert not broken.ok and broken.missing_required == ["neurons.csv.gz"]
    with pytest.raises(FileNotFoundError):
        verify_dir(d, checksums=False, strict=True)
    assert all(f.display for f in FAFB_783_FILES), "every file needs its portal label"


def test_files_command_maps_portal_labels_to_file_names():
    out = run("files")
    # The label that sent us looking for a file called "neurons".
    assert "Neurotransmitter Type Predictions" in out and "neurons.csv.gz" in out
    assert "Connections (Filtered)" in out
    assert "zenodo.org/records/10676866" in out


def test_package_is_runnable_without_installing(tmp_path):
    """`python -m connectomekg` must work from a clone; the script needs an install."""
    src = str(Path(__file__).resolve().parents[1] / "src")
    env = {**os.environ, "PYTHONPATH": src}
    out = subprocess.run(
        [sys.executable, "-m", "connectomekg", "files"],
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        check=True,
    )
    assert "neurons.csv.gz" in out.stdout


def test_a_built_store_queries_without_its_source_data(tables, tmp_path):
    """Reopening a built store the way kg-rag and ``connkg query`` do -- the
    default ``source="codex"`` and no ``data_dir`` -- must still query it.

    ``KGModule.index`` builds an extractor just to ask which node kinds are
    embedded. The extractor used to load its tables eagerly, so a query against
    a finished graph failed with ``source='codex' needs data_dir`` unless the
    34 GB Codex release was on hand. ``test_query_needs_semantic_extra`` never
    saw it because its module is constructed with in-memory tables.
    """
    pytest.importorskip("sentence_transformers")
    home = dataset_dir(tmp_path, "synthetic")
    ConnectomeKG(home, tables=tables).build(wipe=True)

    reopened = ConnectomeKG(home)
    res = reopened.query("looming detector giant fiber escape", k=5, hop=1)
    assert {n["name"] for n in res.nodes} & {"LC4", "LPLC2", "DNp01"}

    out = CliRunner().invoke(cli, ["--root", str(tmp_path), "query", "giant fiber escape"])
    assert out.exit_code == 0, out.output
    assert "needs data_dir" not in out.output


def test_constructor_and_query_keep_the_kg_utils_contract(tables, tmp_path):
    """kg-rag's generic adapter passes the paths by name (fleet item 82 step 5)."""
    pytest.importorskip("sentence_transformers")
    assert check_constructor(ConnectomeKG) == []
    assert check_methods(ConnectomeKG) == []
    home = dataset_dir(tmp_path, "synthetic")
    store = tmp_path / "elsewhere"
    kg = ConnectomeKG(
        home, db_path=store / "g.sqlite", vectors_path=store / "v.sqlite", tables=tables
    )
    kg.build(wipe=True)
    assert (store / "g.sqlite").exists() and (store / "v.sqlite").exists()
    assert not (home / ".connectomekg" / "graph.sqlite").exists()
    assert check_query(kg, "looming detector giant fiber escape", k=5) == []


def test_build_without_the_semantic_extra_stops_before_any_work(tmp_path, monkeypatch):
    monkeypatch.setattr(cmd_build, "missing_semantic", lambda: ["sentence_transformers"])
    res = CliRunner().invoke(cli, ["--root", str(tmp_path), "build", "--source", "synthetic"])
    assert res.exit_code == 2
    assert "needs the semantic extra (missing sentence_transformers)" in res.output
    assert "--no-index" in res.output
    assert not (tmp_path / "connectomes").exists()


def test_build_no_index_warns_about_an_index_it_kept(tmp_path):
    args = ["--root", str(tmp_path), "build", "--source", "synthetic", "--n", "400", "--no-index"]
    first = CliRunner().invoke(cli, args)
    assert first.exit_code == 0, first.output
    assert "kept the vector index" not in first.stderr

    vectors = tmp_path / "connectomes" / "synthetic" / ".connectomekg" / "vectors.sqlite"
    vectors.touch()
    second = CliRunner().invoke(cli, args)
    assert second.exit_code == 0, second.output
    assert "warning: kept the vector index from an earlier build" in second.stderr
    assert vectors.exists()


def test_a_wiped_graph_only_build_drops_the_stale_index(tmp_path):
    """kgmodule-utils 0.24.0: a wiped graph drops the index it invalidates."""
    args = ["--root", str(tmp_path), "build", "--source", "synthetic", "--n", "400", "--no-index"]
    assert CliRunner().invoke(cli, args).exit_code == 0
    vectors = tmp_path / "connectomes" / "synthetic" / ".connectomekg" / "vectors.sqlite"
    vectors.touch()
    result = CliRunner().invoke(cli, [*args, "--wipe"])
    assert result.exit_code == 0, result.output
    assert not vectors.exists()
    assert "kept the vector index" not in result.stderr


#: Commands that read a built graph. None of them extracts, so none of them
#: takes the options that say what to extract.
_READ_COMMANDS = ["stats", "analyze", "query", "path", "cone", "influence", "link", "viz"]
_BUILD_ONLY = ("--source", "--seed", "--n ", "--connections-file", "--embed-neurons")


@pytest.mark.parametrize("command", _READ_COMMANDS)
def test_read_commands_do_not_offer_build_options(command):
    """A read command's dataset comes from --root and --dataset alone."""
    text = CliRunner().invoke(cli, [command, "--help"]).output
    leaked = [flag for flag in _BUILD_ONLY if flag in text]
    assert not leaked, f"{command} --help lists build options {leaked}"


@pytest.mark.parametrize("command", ["stats", "analyze", "query", "influence", "link", "viz"])
def test_commands_that_never_draw_take_no_skeleton_dir_or_threshold(command):
    text = CliRunner().invoke(cli, [command, "--help"]).output
    assert "--data-dir" not in text and "--min-syn" not in text


def test_build_keeps_its_source_options():
    text = CliRunner().invoke(cli, ["build", "--help"]).output
    assert all(flag in text for flag in _BUILD_ONLY)


def test_cone_keeps_min_syn_and_the_rendering_answers_take_a_skeleton_dir():
    cone = CliRunner().invoke(cli, ["cone", "--help"]).output
    assert "--min-syn" in cone and "--data-dir" in cone
    path = CliRunner().invoke(cli, ["path", "--help"]).output
    assert "--data-dir" in path and "--min-syn" not in path
