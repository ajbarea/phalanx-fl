# Phalanx: active work

The current slice only. `ROADMAP.md` holds the plan and the findings from shipped work.

## Now

Branch `docs/zensical-llms`: Zensical 0.0.63 to 0.1.8, and `llms.txt` with a Markdown copy of each
page for readers that are programs (ajbarea/techne#611). Next: CI, then the merge.

`results/docs_figures.py` writes every figure and table of the site from the run manifests;
`--check` fails when a manifest changes, or when a page loses a block that `PLACES` lists.

## Later

- Run-level replay: a seeded client sampler ordered by `partition-id`, and a test that two runs
  match round for round. It is the one open v1 item in `ROADMAP.md`.
- When pillow ships its fix, drop the audit ignore (#151).
- When flwr allows `ray>=2.57`, drop the ray override. When flwr-datasets allows datasets 5,
  drop the datasets one.

## Verify

`make lint`, `make test`, `uv run python results/docs_figures.py --check` and
`uv run zensical build --clean --strict`. Nothing here starts a run.

A change to flwr, ray or the app config also needs `make smoke`, since the unit tests never start
Ray. Read its result from `Received N results and 0 failures`, as `AGENTS.md` explains.
