"""The financial-poisoning summary reads its caption from the run manifests."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

pytest.importorskip("matplotlib")
EXPERIMENT = Path(__file__).resolve().parents[1] / "experiments" / "financial_poisoning"


@pytest.fixture(scope="module")
def summarize() -> ModuleType:
    sys.path.insert(0, str(EXPERIMENT))
    try:
        return importlib.import_module("summarize")
    finally:
        sys.path.remove(str(EXPERIMENT))


@pytest.fixture(scope="module")
def sweep() -> ModuleType:
    sys.path.insert(0, str(EXPERIMENT))
    try:
        return importlib.import_module("sweep")
    finally:
        sys.path.remove(str(EXPERIMENT))


def _manifest(model: str = "m", dataset: str = "d", size: int | None = 970) -> dict[str, Any]:
    scores: dict[str, Any] = {"loss": 1.0, "accuracy": 0.5}
    if size is not None:
        scores["num-examples"] = size
    return {
        "run_config": {"model-name": model, "dataset": dataset},
        "global_metrics": {"0": scores},
    }


def test_setting_reads_model_dataset_and_size(summarize: ModuleType) -> None:
    cells = {("clean", "fedavg"): [_manifest(), _manifest()]}
    assert summarize.setting(cells) == "m + LoRA, d test split (n=970)"


def test_setting_leaves_out_a_size_some_manifest_lacks(summarize: ModuleType) -> None:
    # The committed manifests predate num-examples and name their scores heldout_metrics.
    old = {"run_config": {"model-name": "m", "dataset": "d"}, "heldout_metrics": {"0": {}}}
    cells = {("clean", "fedavg"): [_manifest(), old]}
    assert summarize.setting(cells) == "m + LoRA, d test split"


@pytest.mark.parametrize(
    "other", [_manifest(model="x"), _manifest(dataset="x"), _manifest(size=500)]
)
def test_setting_refuses_manifests_that_disagree(summarize: ModuleType, other: Any) -> None:
    with pytest.raises(SystemExit):
        summarize.setting({("clean", "fedavg"): [_manifest(), other]})


def test_attacker_counts_come_from_the_scenarios(summarize: ModuleType) -> None:
    assert summarize._attackers("clean") == 0
    assert summarize._attackers("flip") == 1


def test_summarize_reports_legacy_manifests_as_failures_unknown(
    monkeypatch: pytest.MonkeyPatch, summarize: ModuleType, tmp_path: Path
) -> None:
    monkeypatch.setattr(summarize, "RESULTS", tmp_path)
    rounds = 20
    metrics = {
        str(r): {"loss": 0.5, "accuracy": 0.8, "attack_success_rate": 0.1}
        for r in range(rounds + 1)
    }
    legacy = {
        "_seed": 0,
        "run_config": {"model-name": "m", "dataset": "d"},
        "global_metrics": metrics,
        "attacker_outlier_rank": {},
    }
    clean = {
        **legacy,
        "client_failures": {},
        "aggregation_skipped_rounds": [],
    }

    rows = summarize.summarize({("clean", "fedavg"): [legacy], ("flip", "fedavg"): [clean]})
    summarize.write_tables(rows)

    md = (tmp_path / "summary.md").read_text().lower()
    csv_text = (tmp_path / "summary.csv").read_text().lower()
    tex = (tmp_path / "summary.tex").read_text().lower()
    assert "failures unknown" in md
    assert "failures unknown" in csv_text
    assert "failures unknown" in tex


def test_load_rejects_manifest_with_client_failures(
    monkeypatch: pytest.MonkeyPatch, summarize: ModuleType, sweep: ModuleType, tmp_path: Path
) -> None:
    import json

    monkeypatch.setattr(summarize, "RUNS", tmp_path)
    base_cfg = {k: v.strip('"') if isinstance(v, str) else v for k, v in sweep.BASE.items()}
    bad = {
        "run_config": {
            **base_cfg,
            "strategy": "bulyan",
            "seed": 0,
            "attack": "none",
            "malicious-partitions": "",
            "boost": 1.0,
            **sweep.STRATEGIES["bulyan"],
        },
        "global_metrics": {
            str(r): {"loss": 0.5, "accuracy": 0.8, "attack_success_rate": 0.1}
            for r in range(sweep.ROUNDS + 1)
        },
        "client_failures": {"9": {"oom": 12}},
        "aggregation_skipped_rounds": [],
    }

    (tmp_path / "clean__bulyan__s0.json").write_text(json.dumps(bad))
    with pytest.raises(RuntimeError, match="client failures"):
        summarize.load()


def test_load_accepts_all_committed_sweep_runs(summarize: ModuleType) -> None:
    cells = summarize.load()
    seeds = {m["_seed"] for runs in cells.values() for m in runs}
    assert seeds
    assert sum(len(runs) for runs in cells.values()) == (
        len(summarize.SCENARIOS) * len(summarize.STRATEGIES) * len(seeds)
    )
    rows = summarize.summarize(cells)
    assert all(r["failures"] == "failures unknown" for r in rows)


def test_load_rejects_round_without_accuracy_before_summarize(
    monkeypatch: pytest.MonkeyPatch, summarize: ModuleType, sweep: ModuleType, tmp_path: Path
) -> None:
    import json

    monkeypatch.setattr(summarize, "RUNS", tmp_path)
    base_cfg = {k: v.strip('"') if isinstance(v, str) else v for k, v in sweep.BASE.items()}
    bad = {
        "run_config": {
            **base_cfg,
            "strategy": "fedavg",
            "seed": 0,
            "attack": "none",
            "malicious-partitions": "",
            "boost": 1.0,
        },
        "global_metrics": {
            str(r): ({"loss": 0.5} if r == 3 else {"loss": 0.5, "accuracy": 0.8})
            for r in range(sweep.ROUNDS + 1)
        },
        "client_failures": {},
        "aggregation_skipped_rounds": [],
    }
    (tmp_path / "clean__fedavg__s0.json").write_text(json.dumps(bad))
    with pytest.raises(RuntimeError, match="accuracy"):
        summarize.load()
