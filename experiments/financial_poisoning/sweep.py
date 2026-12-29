"""Run the financial-sentiment poisoning grid: scenario x aggregation rule x seed.

Twelve simulated banks fine-tune DistilBERT (LoRA) on Financial PhraseBank sentiment.
One bank relabels negative news as positive from ``ATTACK_START`` on. Each run's
provenance manifest is copied to ``results/runs/<scenario>__<strategy>__s<seed>.json``;
existing results are skipped, so an interrupted sweep resumes where it stopped.

    uv run --no-sync python experiments/financial_poisoning/sweep.py [--seeds 0 1 2]
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULTS = Path(__file__).resolve().parent / "results"
RUNS = RESULTS / "runs"

NUM_CLIENTS = 12
ROUNDS = 20
ATTACK_START = 6

BASE = {
    "num-server-rounds": ROUNDS,
    "model-name": '"distilbert-base-uncased"',
    "lora-target-modules": '"q_lin,v_lin"',
    "learning-rate": 0.0005,
    "local-epochs": 1,
    "dataset": '"atrost/financial_phrasebank"',
    "text-column": '"sentence"',
    "num-labels": 3,
    "partitioner": '"iid"',
    "fraction-train": 1.0,
    # The server scores the whole test split; client-side evaluation would only add time.
    "fraction-evaluate": 0.0,
    "flip-from": 0,  # negative
    "flip-to": 2,  # positive
    "global-eval-size": 0,
    "attack-start-round": ATTACK_START,
}

# One bank in twelve. "boosted" also scales its update by the
# number of banks, the classic model-replacement move (Bagdasaryan et al., 2020).
SCENARIOS: dict[str, dict[str, object]] = {
    "clean": {},
    "flip": {"malicious-partitions": '"0"', "attack": '"label-flip"'},
    "flip-boosted": {
        "malicious-partitions": '"0"',
        "attack": '"label-flip"',
        "boost": float(NUM_CLIENTS),
    },
}

# f = 1 for the rules that take the attacker count; Multi-Krum keeps n - f updates.
STRATEGIES: dict[str, dict[str, object]] = {
    "fedavg": {},
    "multikrum": {"num-malicious": 1, "num-nodes-to-select": NUM_CLIENTS - 1},
    "krum": {"num-malicious": 1},
    "trimmed-mean": {"trim-beta": 1 / NUM_CLIENTS},
    "median": {},
    "bulyan": {"num-malicious": 1},
}

# A third of an 8 GB GPU per client: three DistilBERT clients plus the server's
# scoring model fit; a fifth oversubscribes VRAM and WSL spills it to system RAM.
FEDERATION = (
    f"num-supernodes={NUM_CLIENTS} client-resources-num-cpus=1 client-resources-num-gpus=0.34"
)


_SCENARIO_DEFAULTS: dict[str, object] = {
    "attack": "none",
    "malicious-partitions": "",
    "boost": 1.0,
}


def _unquote(value: object) -> object:
    return value.strip('"') if isinstance(value, str) else value


def _expected_sweep_config(scenario: str) -> dict[str, object]:
    base = {k: _unquote(v) for k, v in BASE.items()}
    overrides = {k: _unquote(v) for k, v in SCENARIOS[scenario].items()}
    return {**base, **_SCENARIO_DEFAULTS, **overrides}


def _matches_value(actual: Any, expected: object) -> bool:
    if isinstance(expected, float):
        return (
            isinstance(actual, int | float)
            and not isinstance(actual, bool)
            and math.isclose(float(actual), expected)
        )
    if isinstance(expected, int) and not isinstance(expected, bool):
        return isinstance(actual, int) and not isinstance(actual, bool) and actual == expected
    return actual == expected


def failures_known(manifest: dict[str, Any]) -> bool:
    """Whether the manifest explicitly records both failure-tracking fields."""
    return "client_failures" in manifest and "aggregation_skipped_rounds" in manifest


def _check_failure_field(
    manifest: dict[str, Any],
    key: str,
    expected_type: type[dict[str, Any]] | type[list[Any]],
    *,
    label: str,
    path: Path,
    allow_legacy: bool,
) -> None:
    if key not in manifest:
        if not allow_legacy:
            raise RuntimeError(f"{label}: missing {key} in {path}")
        return
    value = manifest[key]
    if not isinstance(value, expected_type):
        raise RuntimeError(f"{label}: invalid {key} in {path}")
    if value:
        desc = key.replace("_", " ")
        raise RuntimeError(f"{label}: {desc} recorded ({value})")


def validate_manifest(
    path: Path,
    *,
    cell: str | None = None,
    scenario: str | None = None,
    strategy: str | None = None,
    seed: int | None = None,
    allow_legacy: bool = False,
) -> dict[str, Any]:
    """Read and validate a run manifest before accepting it as a completed cell."""
    label = cell or path.name
    if not path.exists():
        raise RuntimeError(f"{label}: missing result file {path}")
    try:
        raw = path.read_text()
    except (OSError, UnicodeDecodeError) as exc:
        raise RuntimeError(f"{label}: unreadable result file {path}: {exc}") from exc
    if not raw.strip():
        raise RuntimeError(f"{label}: empty result file {path}")
    try:
        manifest = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{label}: cut-off or invalid JSON in {path}: {exc}") from exc
    if not isinstance(manifest, dict):
        raise RuntimeError(f"{label}: expected JSON object in {path}")

    _check_failure_field(
        manifest,
        "client_failures",
        dict,
        label=label,
        path=path,
        allow_legacy=allow_legacy,
    )
    _check_failure_field(
        manifest,
        "aggregation_skipped_rounds",
        list,
        label=label,
        path=path,
        allow_legacy=allow_legacy,
    )

    run_config = manifest.get("run_config")
    if not isinstance(run_config, dict):
        raise RuntimeError(f"{label}: missing run_config in {path}")

    if scenario is not None:
        for key, expected in _expected_sweep_config(scenario).items():
            if key == "global-eval-size" and key not in run_config:
                if not allow_legacy:
                    raise RuntimeError(f"{label}: missing {key} in {path}")
                continue
            actual = run_config.get(key)
            if not _matches_value(actual, expected):
                raise RuntimeError(
                    f"{label}: expected scenario {scenario!r} ({key}={expected!r}), got {actual!r}"
                )

    if strategy is not None:
        if run_config.get("strategy") != strategy:
            raise RuntimeError(
                f"{label}: expected rule {strategy!r}, got {run_config.get('strategy')!r}"
            )
        for key, expected in STRATEGIES[strategy].items():
            actual = run_config.get(key)
            if not _matches_value(actual, expected):
                raise RuntimeError(
                    f"{label}: expected rule {strategy!r} ({key}={expected!r}), got {actual!r}"
                )

    if seed is not None and not _matches_value(run_config.get("seed"), seed):
        raise RuntimeError(f"{label}: expected seed {seed}, got {run_config.get('seed')!r}")

    rounds = run_config.get("num-server-rounds")
    if not isinstance(rounds, int) or isinstance(rounds, bool) or rounds < 0:
        raise RuntimeError(f"{label}: invalid num-server-rounds {rounds!r}")
    scores = manifest.get("global_metrics") or manifest.get("heldout_metrics")
    if not isinstance(scores, dict):
        raise RuntimeError(f"{label}: missing round metrics in {path}")
    if len(scores) < rounds + 1 and rounds - len(scores) > 100:
        raise RuntimeError(
            f"{label}: cut-off result, expected {rounds + 1} rounds, got {len(scores)}"
        )
    missing_rounds = [r for r in range(rounds + 1) if str(r) not in scores]
    if missing_rounds:
        raise RuntimeError(f"{label}: cut-off result, missing round(s) {missing_rounds}")
    for r in range(rounds + 1):
        entry = scores[str(r)]
        if not isinstance(entry, dict) or not entry:
            raise RuntimeError(f"{label}: empty or invalid metrics for round {r} in {path}")
        for required in ("accuracy", "loss"):
            if required not in entry:
                raise RuntimeError(f"{label}: missing {required!r} for round {r} in {path}")
        for metric_name, metric_value in entry.items():
            if (
                not isinstance(metric_value, int | float)
                or isinstance(metric_value, bool)
                or not math.isfinite(metric_value)
            ):
                raise RuntimeError(
                    f"{label}: invalid {metric_name}={metric_value!r} for round {r} in {path}"
                )
    return manifest


def _run_config(scenario: str, strategy: str, seed: int) -> str:
    cfg = {**BASE, **SCENARIOS[scenario], **STRATEGIES[strategy], "strategy": f'"{strategy}"'}
    cfg["seed"] = seed
    return " ".join(f"{k}={v}" for k, v in cfg.items())


def run_one(scenario: str, strategy: str, seed: int) -> Path:
    """Run one cell; return the copied manifest path."""
    out = RUNS / f"{scenario}__{strategy}__s{seed}.json"
    runs = ROOT / "runs"
    before = set(runs.glob("run-*.json")) if runs.exists() else set()
    cmd = [
        "flwr",
        "run",
        ".",
        "local",
        "--stream",
        "--federation-config",
        FEDERATION,
        "--run-config",
        _run_config(scenario, strategy, seed),
    ]
    log = RESULTS / "logs" / f"{out.stem}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, check=False)
    new = sorted(set(runs.glob("run-*.json")) - before)
    if rc.returncode != 0 or len(new) != 1:
        raise RuntimeError(f"{out.stem}: rc={rc.returncode}, {len(new)} new manifest(s); see {log}")
    validate_manifest(new[0], cell=out.stem, scenario=scenario, strategy=strategy, seed=seed)
    shutil.copy(new[0], out)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--scenarios", nargs="+", default=list(SCENARIOS))
    parser.add_argument("--strategies", nargs="+", default=list(STRATEGIES))
    args = parser.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    cells = [(sc, st, sd) for sd in args.seeds for sc in args.scenarios for st in args.strategies]
    saved: dict[Path, dict[str, Any]] = {}
    bad_saved: list[str] = []
    checked: set[Path] = set()
    for scenario, strategy, seed in cells:
        out = RUNS / f"{scenario}__{strategy}__s{seed}.json"
        if out in checked or not out.exists():
            continue
        checked.add(out)
        try:
            saved[out] = validate_manifest(
                out,
                cell=out.stem,
                scenario=scenario,
                strategy=strategy,
                seed=seed,
                allow_legacy=True,
            )
        except RuntimeError as exc:
            bad_saved.append(f"{out}: {exc}")
    if bad_saved:
        raise RuntimeError(
            "Invalid saved result file(s); move or delete before rerunning:\n  "
            + "\n  ".join(bad_saved)
        )

    unknown_failures: list[str] = []
    for i, (scenario, strategy, seed) in enumerate(cells, 1):
        out = RUNS / f"{scenario}__{strategy}__s{seed}.json"
        if out.exists():
            manifest = saved.get(out)
            if manifest is None:
                manifest = validate_manifest(
                    out,
                    cell=out.stem,
                    scenario=scenario,
                    strategy=strategy,
                    seed=seed,
                    allow_legacy=True,
                )
                saved[out] = manifest
            if failures_known(manifest):
                print(f"[{i}/{len(cells)}] skip {out.name}", flush=True)
            else:
                unknown_failures.append(out.name)
                print(f"[{i}/{len(cells)}] skip {out.name} (failures unknown)", flush=True)
            continue
        start = time.monotonic()
        run_one(scenario, strategy, seed)
        print(f"[{i}/{len(cells)}] {out.name} {time.monotonic() - start:.0f}s", flush=True)
    if unknown_failures:
        print(
            f"Summary: {len(unknown_failures)} skipped file(s) have failures unknown "
            "(missing client_failures or aggregation_skipped_rounds).",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
