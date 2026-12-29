"""Validation of sweep result manifests before they are accepted as done."""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "financial_poisoning"


@pytest.fixture(scope="module")
def sweep() -> ModuleType:
    sys.path.insert(0, str(EXPERIMENT))
    try:
        return importlib.import_module("sweep")
    finally:
        sys.path.remove(str(EXPERIMENT))


def _valid_manifest(
    sweep: ModuleType,
    *,
    scenario: str = "clean",
    strategy: str = "fedavg",
    seed: int = 0,
    rounds: int | None = None,
    client_failures: dict[str, Any] | None = None,
    skipped_rounds: list[int] | None = None,
) -> dict[str, Any]:
    total_rounds = sweep.ROUNDS if rounds is None else rounds
    base_cfg = {k: v.strip('"') if isinstance(v, str) else v for k, v in sweep.BASE.items()}
    scenario_cfg = {
        k: v.strip('"') if isinstance(v, str) else v for k, v in sweep.SCENARIOS[scenario].items()
    }
    run_config: dict[str, Any] = {
        **base_cfg,
        "num-server-rounds": total_rounds,
        "strategy": strategy,
        "seed": seed,
        "attack": scenario_cfg.get("attack", "none"),
        "malicious-partitions": scenario_cfg.get("malicious-partitions", ""),
        "boost": scenario_cfg.get("boost", 1.0),
        **sweep.STRATEGIES[strategy],
    }
    return {
        "run_config": run_config,
        "global_metrics": {str(r): {"loss": 0.5, "accuracy": 0.8} for r in range(total_rounds + 1)},
        "client_failures": {} if client_failures is None else client_failures,
        "aggregation_skipped_rounds": [] if skipped_rounds is None else skipped_rounds,
    }


def _patch_sweep_paths(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> tuple[Path, Path]:
    runs_dir = tmp_path / "runs"
    results_runs = tmp_path / "results" / "runs"
    monkeypatch.setattr(sweep, "ROOT", tmp_path)
    monkeypatch.setattr(sweep, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(sweep, "RUNS", results_runs)
    return runs_dir, results_runs


def test_run_one_saves_a_valid_manifest(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    payload = _valid_manifest(sweep, scenario="flip-boosted", strategy="multikrum", seed=2)

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / "run-2026-12-28T00-00-00.json").write_text(json.dumps(payload))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    out = sweep.run_one("flip-boosted", "multikrum", 2)
    assert out == results_runs / "flip-boosted__multikrum__s2.json"
    assert out.exists()


@pytest.mark.parametrize(
    ("reason", "override"),
    [
        ("client failures", {"client_failures": {"3": {"timeout": 1}}}),
        ("skipped", {"skipped_rounds": [4]}),
        ("scenario", {"scenario": "flip"}),
        ("rule", {"strategy": "krum"}),
        ("seed", {"seed": 1}),
    ],
)
def test_run_one_rejects_bad_manifest_and_never_copies_it(
    monkeypatch: pytest.MonkeyPatch,
    sweep: ModuleType,
    tmp_path: Path,
    reason: str,
    override: dict[str, Any],
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    payload = _valid_manifest(sweep, **override)

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / "run-2026-12-28T00-00-01.json").write_text(json.dumps(payload))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError) as exc_info:
        sweep.run_one("clean", "fedavg", 0)

    msg = str(exc_info.value).lower()
    assert "clean__fedavg__s0" in msg
    assert reason in msg
    assert not (results_runs / "clean__fedavg__s0.json").exists()


def test_run_one_rejects_empty_and_cutoff_manifests(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)

    # Empty file.
    def fake_empty(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / "run-empty.json").write_text("")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_empty)
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.run_one("clean", "fedavg", 0)
    assert not (results_runs / "clean__fedavg__s0.json").exists()

    # Cut-off JSON.
    def fake_truncated_json(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        (runs_dir / "run-trunc.json").write_text('{"run_config": ')
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_truncated_json)
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.run_one("clean", "fedavg", 0)
    assert not (results_runs / "clean__fedavg__s0.json").exists()

    # Cut-off run: missing the final round.
    incomplete = _valid_manifest(sweep)
    del incomplete["global_metrics"][str(sweep.ROUNDS)]

    def fake_missing_round(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        (runs_dir / "run-incomplete.json").write_text(json.dumps(incomplete))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_missing_round)
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.run_one("clean", "fedavg", 0)
    assert not (results_runs / "clean__fedavg__s0.json").exists()


def test_validate_manifest_rejects_missing_file(sweep: ModuleType, tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.json"
    with pytest.raises(RuntimeError) as exc_info:
        sweep.validate_manifest(
            missing, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )
    assert "clean__fedavg__s0" in str(exc_info.value)


def test_main_refuses_to_skip_a_broken_existing_result(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    _, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    bad = _valid_manifest(sweep, client_failures={"1": {"timeout": 2}})
    (results_runs / "clean__fedavg__s0.json").write_text(json.dumps(bad))

    monkeypatch.setattr(
        sys, "argv", ["sweep.py", "--seeds", "0", "--scenarios", "clean", "--strategies", "fedavg"]
    )
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.main()


def test_main_retries_failed_cell_and_skips_valid_cell(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    calls = 0

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        nonlocal calls
        calls += 1
        runs_dir.mkdir(parents=True, exist_ok=True)
        payload = (
            _valid_manifest(sweep, client_failures={"2": {"oom": 1}})
            if calls == 1
            else _valid_manifest(sweep)
        )
        (runs_dir / f"run-{calls}.json").write_text(json.dumps(payload))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys, "argv", ["sweep.py", "--seeds", "0", "--scenarios", "clean", "--strategies", "fedavg"]
    )

    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.main()
    assert not (results_runs / "clean__fedavg__s0.json").exists()

    # Second run retries (not skipped) and succeeds; third run skips without running subprocess.
    assert sweep.main() == 0
    assert calls == 2
    assert (results_runs / "clean__fedavg__s0.json").exists()
    assert sweep.main() == 0
    assert calls == 2


def test_validate_manifest_rejects_bool_seed_and_empty_metrics(
    sweep: ModuleType, tmp_path: Path
) -> None:
    bool_seed = _valid_manifest(sweep, seed=1)
    bool_seed["run_config"]["seed"] = True
    p1 = tmp_path / "bool_seed.json"
    p1.write_text(json.dumps(bool_seed))
    with pytest.raises(RuntimeError, match="seed"):
        sweep.validate_manifest(
            p1, cell="clean__fedavg__s1", scenario="clean", strategy="fedavg", seed=1
        )

    empty_metrics = _valid_manifest(sweep)
    empty_metrics["global_metrics"] = {}
    p2 = tmp_path / "empty_metrics.json"
    p2.write_text(json.dumps(empty_metrics))
    with pytest.raises(RuntimeError, match="missing round metrics"):
        sweep.validate_manifest(
            p2, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )


def test_all_committed_result_files_pass(sweep: ModuleType) -> None:
    fp_dir = REPO / "experiments" / "financial_poisoning" / "results" / "runs"
    fp_files = sorted(fp_dir.glob("*.json"))
    pilot_files = sorted(
        p for p in (REPO / "experiments").glob("*/results/runs/*.json") if p.parent != fp_dir
    )
    eval_files = sorted((REPO / "results").glob("**/*.json"))
    seeds = {p.stem.split("__")[2] for p in fp_files}
    assert seeds
    expected_fp = len(sweep.SCENARIOS) * len(sweep.STRATEGIES) * len(seeds)
    assert len(fp_files) == expected_fp
    assert pilot_files
    assert eval_files

    for path in fp_files:
        scenario, strategy, seed_str = path.stem.split("__")
        sweep.validate_manifest(
            path,
            cell=path.stem,
            scenario=scenario,
            strategy=strategy,
            seed=int(seed_str.removeprefix("s")),
            allow_legacy=True,
        )

    for path in pilot_files:
        _, strategy, seed_str = path.stem.split("__")
        sweep.validate_manifest(
            path,
            cell=path.stem,
            strategy=strategy,
            seed=int(seed_str.removeprefix("s")),
            allow_legacy=True,
        )

    for path in eval_files:
        sweep.validate_manifest(path, cell=path.stem, allow_legacy=True)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("client_failures", "__MISSING__"),
        ("client_failures", None),
        ("aggregation_skipped_rounds", "__MISSING__"),
        ("aggregation_skipped_rounds", None),
    ],
)
def test_run_one_rejects_missing_or_null_failure_fields(
    monkeypatch: pytest.MonkeyPatch,
    sweep: ModuleType,
    tmp_path: Path,
    field: str,
    value: Any,
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    payload = _valid_manifest(sweep)
    if value == "__MISSING__":
        del payload[field]
    else:
        payload[field] = value

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / "run-missing.json").write_text(json.dumps(payload))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.run_one("clean", "fedavg", 0)
    assert not (results_runs / "clean__fedavg__s0.json").exists()


def test_main_reports_legacy_saved_file_as_failures_unknown(
    monkeypatch: pytest.MonkeyPatch,
    sweep: ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    legacy = _valid_manifest(sweep)
    del legacy["client_failures"]
    del legacy["aggregation_skipped_rounds"]
    (results_runs / "clean__fedavg__s0.json").write_text(json.dumps(legacy))

    monkeypatch.setattr(
        sys, "argv", ["sweep.py", "--seeds", "0", "--scenarios", "clean", "--strategies", "fedavg"]
    )
    assert sweep.main() == 0
    out = capsys.readouterr().out.lower()
    assert "failures unknown" in out

    # Explicit null in a saved file is still rejected, never treated as unknown.
    legacy["client_failures"] = None
    (results_runs / "clean__fedavg__s0.json").write_text(json.dumps(legacy))
    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.main()


@pytest.mark.parametrize(
    ("key", "value", "rounds"),
    [
        ("num-server-rounds", 3, 3),
        ("dataset", "stanfordnlp/imdb", None),
        ("learning-rate", 1.0, None),
        ("attack-start-round", 1, None),
        ("global-eval-size", 10, None),
    ],
)
def test_validate_manifest_rejects_mismatched_sweep_base_config(
    sweep: ModuleType, tmp_path: Path, key: str, value: Any, rounds: int | None
) -> None:
    payload = _valid_manifest(sweep, rounds=rounds)
    for k, v in sweep.BASE.items():
        payload["run_config"].setdefault(k, v.strip('"') if isinstance(v, str) else v)
    payload["run_config"][key] = value
    path = tmp_path / "wrong_base.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.validate_manifest(
            path, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )


def test_validate_manifest_allows_missing_global_eval_size_only_for_legacy(
    sweep: ModuleType, tmp_path: Path
) -> None:
    payload = _valid_manifest(sweep)
    for k, v in sweep.BASE.items():
        payload["run_config"].setdefault(k, v.strip('"') if isinstance(v, str) else v)
    del payload["run_config"]["global-eval-size"]
    path = tmp_path / "missing_eval_size.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match="global-eval-size"):
        sweep.validate_manifest(
            path, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )
    loaded = sweep.validate_manifest(
        path,
        cell="clean__fedavg__s0",
        scenario="clean",
        strategy="fedavg",
        seed=0,
        allow_legacy=True,
    )
    assert "global-eval-size" not in loaded["run_config"]


def test_main_checks_all_saved_files_before_running_and_tells_what_to_do(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    bad_path = results_runs / "clean__krum__s0.json"
    bad = _valid_manifest(sweep, strategy="krum", client_failures={"1": {"oom": 1}})
    bad_path.write_text(json.dumps(bad))

    calls = 0

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        nonlocal calls
        calls += 1
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / f"run-{calls}.json").write_text(json.dumps(_valid_manifest(sweep)))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        ["sweep.py", "--seeds", "0", "--scenarios", "clean", "--strategies", "fedavg", "krum"],
    )

    with pytest.raises(RuntimeError) as exc_info:
        sweep.main()

    msg = str(exc_info.value)
    assert calls == 0
    assert str(bad_path) in msg
    assert "move or delete" in msg.lower()
    assert bad_path.exists()


@pytest.mark.parametrize(
    "bad_round",
    [
        None,
        {},
        {"loss": 0.5},
        {"accuracy": 0.8},
        {"loss": float("nan"), "accuracy": 0.8},
        {"loss": 0.5, "accuracy": None},
        {"loss": 0.5, "accuracy": True},
        {"loss": False, "accuracy": 0.8},
    ],
)
def test_validate_manifest_rejects_null_empty_or_nan_round_score(
    sweep: ModuleType, tmp_path: Path, bad_round: Any
) -> None:
    payload = _valid_manifest(sweep)
    payload["global_metrics"]["7"] = bad_round
    path = tmp_path / "bad_score.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match="clean__fedavg__s0"):
        sweep.validate_manifest(
            path, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )


def test_validate_manifest_rejects_wrong_rule_parameters(sweep: ModuleType, tmp_path: Path) -> None:
    payload = _valid_manifest(sweep, strategy="multikrum")
    payload["run_config"]["num-malicious"] = 2
    path = tmp_path / "wrong_rule_param.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match="multikrum"):
        sweep.validate_manifest(
            path, cell="clean__multikrum__s0", scenario="clean", strategy="multikrum", seed=0
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("client_failures", []),
        ("aggregation_skipped_rounds", {}),
    ],
)
def test_validate_manifest_rejects_wrong_falsy_failure_field_types(
    sweep: ModuleType, tmp_path: Path, field: str, value: Any
) -> None:
    payload = _valid_manifest(sweep)
    payload[field] = value
    path = tmp_path / "bad_type.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match=field):
        sweep.validate_manifest(
            path, cell="clean__fedavg__s0", scenario="clean", strategy="fedavg", seed=0
        )


@pytest.mark.parametrize("bad_rounds", [-1, True, "20", 20.0])
def test_validate_manifest_rejects_invalid_rounds_type_or_negative(
    sweep: ModuleType, tmp_path: Path, bad_rounds: Any
) -> None:
    payload = _valid_manifest(sweep)
    payload["run_config"]["num-server-rounds"] = bad_rounds
    path = tmp_path / "bad_rounds.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(RuntimeError, match="num-server-rounds"):
        sweep.validate_manifest(path, cell="eval-arm")


def test_main_skips_duplicate_seeds_and_cells_saved_during_sweep(
    monkeypatch: pytest.MonkeyPatch, sweep: ModuleType, tmp_path: Path
) -> None:
    runs_dir, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)

    calls: list[str] = []

    def fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        runs_dir.mkdir(parents=True, exist_ok=True)
        cfg = dict(item.split("=", 1) for item in cmd[-1].split())
        strategy = cfg["strategy"].strip('"')
        calls.append(strategy)
        payload = {
            **_valid_manifest(sweep, strategy=strategy, seed=0),
            "marker": f"run-{len(calls)}",
        }
        (runs_dir / f"run-{len(calls)}.json").write_text(json.dumps(payload))
        if strategy == "krum" and len(calls) == 1:
            # Another process saves median while krum is running.
            ext = {**_valid_manifest(sweep, strategy="median", seed=0), "marker": "external"}
            (results_runs / "clean__median__s0.json").write_text(json.dumps(ext))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sweep.subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sweep.py",
            "--seeds",
            "0",
            "0",
            "--scenarios",
            "clean",
            "--strategies",
            "krum",
            "median",
        ],
    )

    assert sweep.main() == 0
    assert calls == ["krum"]
    assert json.loads((results_runs / "clean__krum__s0.json").read_text())["marker"] == "run-1"
    assert json.loads((results_runs / "clean__median__s0.json").read_text())["marker"] == "external"


def test_validate_manifest_rejects_huge_rounds_without_enumerating(
    sweep: ModuleType, tmp_path: Path
) -> None:
    import time

    payload = _valid_manifest(sweep, rounds=0)
    payload["run_config"]["num-server-rounds"] = 20_000_000
    path = tmp_path / "huge_rounds.json"
    path.write_text(json.dumps(payload))

    t0 = time.monotonic()
    with pytest.raises(RuntimeError, match="cut-off result"):
        sweep.validate_manifest(path, cell="huge-rounds")
    assert time.monotonic() - t0 < 0.5


@pytest.mark.parametrize("present_field", ["client_failures", "aggregation_skipped_rounds"])
def test_failures_known_requires_both_failure_fields(
    monkeypatch: pytest.MonkeyPatch,
    sweep: ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    present_field: str,
) -> None:
    partial = _valid_manifest(sweep)
    missing = (
        "aggregation_skipped_rounds" if present_field == "client_failures" else "client_failures"
    )
    del partial[missing]
    assert not sweep.failures_known(partial)

    _, results_runs = _patch_sweep_paths(monkeypatch, sweep, tmp_path)
    results_runs.mkdir(parents=True)
    (results_runs / "clean__fedavg__s0.json").write_text(json.dumps(partial))
    monkeypatch.setattr(
        sys, "argv", ["sweep.py", "--seeds", "0", "--scenarios", "clean", "--strategies", "fedavg"]
    )
    assert sweep.main() == 0
    assert "failures unknown" in capsys.readouterr().out.lower()
