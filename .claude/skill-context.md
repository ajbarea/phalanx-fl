# skill-context — phalanx-fl

Repo facts the techne skills read. Update on toolchain, path or tooling changes.

## repo

- name: phalanx-fl
- package_root: `phalanx/`
- language: Python (flwr 1.42 app-model)
- cli_entrypoint: none — a plain `Makefile` dispatches tools directly (no dev-runner CLI)
- app components: `phalanx.server_app:app` (ServerApp), `phalanx.client_app:app` (ClientApp)
- has: flwr Message API, HuggingFace + PEFT/LoRA, OpenTelemetry, flwr-datasets

## audit

The Makefile calls tools directly (ruff/ty/pytest/flwr), so there is **no
dev-runner log archive** (`logs/dev-*.log`) — read terminal output directly.

Targets, in dependency order:

1. `make sync` — `uv sync --all-extras` (torch: CPU, CUDA 13 on Linux aarch64; HF stack; experiments; dev group).
2. `make lint` — `ruff format --check` + `ruff check` + `ty check` + `actionlint`.
3. `make test` — `uv run --all-extras python -m pytest`; in CI, a skip that `tests/ci-skips.toml` does not name fails it
   (`tests/ci_skips.py`, a copy of techne's).
4. `make audit` — `pip-audit` over the locked deps.
5. `make zizmor` — security scan of `.github/workflows/`; set `GH_TOKEN` for the online audits.

"Am I ready to push" probe = `make lint` then `make test`.

Do-not-run targets (long-running / external state): `make run`, `make smoke`,
`make trace` (each spins a local SuperLink + Ray simulation and downloads IMDB),
`make docs` (zensical serve), `make otel-up` / `make otel-aspire` (Docker).

Tests download `google/bert_uncased_L-2_H-128_A-2` (~18 MB) from the HF Hub; set
`HF_HUB_DISABLE_TELEMETRY=1`. The full federated run additionally downloads IMDB.

## ci_audit

Referenced configs a CI failure can trace to:
- `pyproject.toml`
- `Makefile`
- `.github/workflows/ci.yml` (lint / test / audit / build-app-bundle jobs)
- `.github/workflows/zizmor.yml`, `pin-check.yml`, `docs.yml`
- `phalanx/*.py`

Tool error markers (extend the default grep set):
- `ruff` (lint), `ty` (type-check), `pytest` (test failures / collection errors),
  `pip-audit` (advisory findings).

Expected external PR checks: Codecov (see `codecov.yml`), GitGuardian.

## slop_ground_truth

A figure about accuracy, loss, attack success, round time or payload size traces to a
committed run record, or to a run or test assertion in the same change:
- `results/global-eval-arms/*.json`: IID and Dirichlet draws on IMDB.
- `experiments/financial_poisoning/results/`: the 54-run poisoning sweep; `summary.md` and
  `summary.csv` are rebuilt from `runs/*.json` by `summarize.py`.
- `experiments/banking77_pilot/results/runs/`: four single-seed runs.
- `results/round-trace/run.json`: one traced round, with its span times and payload sizes. It
  is an example of a trace, never a benchmark.

The docs site's figures and tables are written straight from the run manifests by
`results/docs_figures.py`. Each block holds a hash of them, so any change to a manifest
makes `--check` fail until the blocks are drawn again. The test suite runs the same check. Edit
the generator, not the marked blocks.

## fragile_docs

README claims that trace to code (no automated gate yet — verify by hand on edit):
- Python badge `3.12+` ← `requires-python` in `pyproject.toml`.
- Flower badge `v1.42+` ← `flwr` floor in `pyproject.toml`.
- The `[tool.flwr.app.config]` table in the README ← the keys in `pyproject.toml`.

## scan_scope

Skip paths (vendored / generated / out-of-scope):
- `.venv/`, `dist/`, `build/`, `site/`
- `__pycache__/`, `.ruff_cache/`, `.pytest_cache/`, `.hypothesis/`
- `uv.lock`, `~/.flwr/` (per-user flwr state, not in-repo)

Subagent scan-area split:
- Core package: `phalanx/**/*.py`
- Tests: `tests/**/*.py`
- Config/build: `pyproject.toml`, `Makefile`, `.github/workflows/**`, `zensical.toml`
- Docs (opt-in): `docs/**/*.md`

## docs_site

- config: `zensical.toml`
- workflow: `.github/workflows/docs.yml`
- css_files: `docs/stylesheets/extra.css`, `landing.css`, `figures.css`; `shared.css` is techne's copy
- js_files: `docs/javascripts/reveal.js`, `shared.js`, both techne's copies
- build_command: `uv run zensical build --clean`
- site_url: `https://ajbarea.github.io/phalanx-fl/`
- action_pins (expected): pinned to commit SHAs; audit against the workflow for drift.

## theoros

Interactive surface = the Flower simulation. Drive it observably with:
`OTEL_TRACES_EXPORTER=console uv run flwr run . local --stream`
(prints round + client OTel spans to the terminal as the run progresses).
Spectator attaches read-only to the same tmux session. The run downloads IMDB on
first use and trains on CPU, so a 2-round `--run-config "num-server-rounds=2"` is
the quick play-through.
