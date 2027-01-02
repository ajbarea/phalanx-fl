# One traced round (2027-01-02)

`run.json` is one real round on the default model, kept small on purpose: five simulated banks,
each training once on its own share of Financial PhraseBank. The docs site draws its home page
figure from it (`results/docs_figures.py`).

It is the run's manifest (`phalanx/provenance.py`) plus `spans`: all eleven spans, with their
times and attributes unrounded. Each client span also holds `metrics`, the `fl.client.examples` and
`fl.client.loss` its own process reported.

- Commit `9bd4db11d`, clean tree, versions locked by `uv.lock` (listed in the file).
- CPU only, one client at a time, two torch threads. It ran
  under a 2 GB memory limit and used 1.6 GB of it. Under a 1.5 GB limit it does not finish.
- No bank starts in the first 9.7 s of the round, probably while the simulation starts its
  worker process. The trace shows the gap, not its cause.
- Train and evaluate spans of one bank share a span id: #163.

Run it again, with no SuperLink already running:

```bash
uv run --all-extras python results/round-trace/collect.py 4611 telemetry.jsonl &

FLWR_DISABLE_RUNTIME_DEPENDENCY_INSTALLATION=1 OMP_NUM_THREADS=2 \
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4611 \
uv run --all-extras flwr run . local --stream \
  --federation-config "num-supernodes=5 init-args-num-cpus=2 client-resources-num-cpus=2 client-resources-num-gpus=0.0" \
  --run-config 'num-server-rounds=1 partitioner="dirichlet" fraction-train=1.0 fraction-evaluate=1.0 dataset="atrost/financial_phrasebank" text-column="sentence" num-labels=3 learning-rate=0.0005'

uv run python results/round-trace/condense.py telemetry.jsonl runs/run-<stamp>.json run.json
```

The data split, the starting adapters and each client's training are seeded, and every client
takes part, so the scores should repeat. The times will not.
