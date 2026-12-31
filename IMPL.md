# Phalanx: active work

The current slice only. `ROADMAP.md` holds the plan and the findings from shipped work.

## Now

Branch `ci/skips-declared`: in CI, a test that skips fails the run unless `tests/ci-skips.toml` names it
(ajbarea/techne#763). `tests/ci_skips.py` is techne's copy, edit it there. Verify: `CI=true uv run
--all-extras python -m pytest tests/test_ci_skips.py`. Next: review, CI, then the orchestrator merges.

No feature slice is open. The v2 observability line shipped on 2026-10-04 (#119, #120, #121).

The last changes were dependency and CI upkeep:

- `ray` and `datasets` are overridden past upstream pins to reach security fixes (#147, #148).
  `[tool.uv]` in `pyproject.toml` gives the reason for each and when to drop it.
- ty is held to one minor (`>=1.5,<1.6`), since a ty minor may add errors (#146).
- CI installs uv 0.14.0 by hash, because setup-uv v10.4.2 has no hash for it (#149).

## Next

- Run-level replay: a seeded client sampler ordered by `partition-id`, and a test that two runs
  match round for round. It is the one open v1 item in `ROADMAP.md`.
- When pillow ships its fix, drop the audit ignore (#151).
- When flwr allows `ray>=2.57`, drop the ray override. When flwr-datasets allows datasets 5,
  drop the datasets one.

## Verify

`make lint`, `make zizmor`, `make test` and `make audit`. The unit tests never start Ray, so a
change to flwr, ray or the app config also needs `make smoke`. Read its result from
`Received N results and 0 failures`, as `AGENTS.md` explains.

A run installs its own environment from `pyproject.toml`, so its package versions can differ
from `uv.lock`. The run manifest under `runs/` records the versions it used for flwr,
flwr-datasets, torch, transformers and peft; ray and datasets are not among them.
