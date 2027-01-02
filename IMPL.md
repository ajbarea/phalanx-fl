# Phalanx: active work

The current slice only. `ROADMAP.md` holds the plan and the findings from shipped work.

## Now

Branch `docs/site-611`: the docs site opens with one real traced round and has a results page a
newcomer can read (ajbarea/techne#611). Two reviews are answered.

- `results/docs_figures.py` writes every figure and table from the run manifests. `--check` fails
  when a manifest changes, or when a page loses a block that `PLACES` lists.
- `results/round-trace/` is the traced round, with the scripts that recorded it.
- `ARCHITECTURE.md` moved out of `docs/`: the site is for users, the repository for contributors.
- The footer's 2026 is the year of first publication, as in `LICENSE`. It stays.

Next: CI, then the merge. After it, Zensical 0.1 and `llms.txt` in a pull request of their own.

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
