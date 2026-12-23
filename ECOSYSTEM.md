# phalanx-fl — Dependency Rationale

Why each dependency exists and when to reconsider it. `pyproject.toml` is the
source of truth for *what* and *which version*; this file is the *why*.

Phalanx's organizing principle: **ride the latest Flower release always.** Adapt
the app to `flwr`, never pin `flwr` back. The dependency choices below follow from
that, plus the OpenTelemetry observability layer that is the project's differentiator.

---

## Core runtime

- **`flwr[simulation]>=1.42`** — Flower, on the current **Message API** app-model
  (`ServerApp`/`@app.main`, `ClientApp`/`@app.train`, `ArrayRecord`/`Message`/`RecordDict`,
  `strategy.start`). The `[simulation]` extra pulls the Ray-backed Simulation Engine
  that `flwr run` drives. Floor is `>=1.42`; bump it forward as Flower releases,
  never back.
- **`flwr-datasets>=0.6`** — federated dataset partitioning (`FederatedDataset`,
  `DirichletPartitioner`, `IidPartitioner`). This is what makes the showcase non-IID.
  Note: `flwr-datasets` 0.6.1 caps `datasets<5.0`; a uv override lifts that cap to reach
  a security fix (see `datasets` below). Bump alongside `flwr`.
- **`opentelemetry-sdk` + `opentelemetry-exporter-otlp` (>=1.30)** — the observability
  layer (`phalanx/telemetry.py`). The SDK provides the tracer/meter providers and the
  in-memory/console exporters; the OTLP exporter ships round/client spans + FL metrics
  to a collector (Jaeger, Tempo, an OTel Collector). This is the part stock Flower does
  not provide, so it is a first-class runtime dep, not optional.
- **`numpy>=2`** — array interchange; transitively required across the stack, pinned
  to the 2.x line for consistency with torch 2.12 / transformers 5.

## Model + data

- **`transformers>=5.10`** — HuggingFace Transformers, on the current 5.x line.
  Caveat baked into the model choice: transformers 5 is **strict about `model_type`**
  in a model's `config.json`. The common `prajjwal1/bert-tiny` re-upload omits it and
  fails to load on 5.x; the showcase therefore uses **`google/bert_uncased_L-2_H-128_A-2`**
  (Google's original tiny BERT, same size, complete config).
- **`peft>=0.10`** — LoRA adapters. Only the adapters (plus the newly-initialised
  classification head, via PEFT `modules_to_save`) are federated; the frozen backbone
  stays on each client. Keeps the payload on the wire small.
- **`datasets>=5.0.1,<6`** — HF datasets. `flwr-datasets` 0.6.1 still caps `datasets<5`,
  but no 4.x release fixes CVE-2026-66007, so `[tool.uv] override-dependencies` in
  `pyproject.toml` lifts the cap. Drop the override when `flwr-datasets` allows datasets 5.

## Torch: CUDA on Linux aarch64, CPU elsewhere

- **`torch>=2.12` + `torchvision>=0.15`** — the training path. `[tool.uv.sources]`
  routes Linux aarch64 (GH200) to the `pytorch-cu130` index and every other platform,
  CI included, to `pytorch-cpu`, so x86 and macOS dev does not pull about 2.5 GB of NVIDIA wheels.
  Any Linux aarch64 machine gets the CUDA build, including Docker on Apple Silicon and
  arm CI runners; it runs on CPU there, at that download cost. The CPU default mirrors
  the velocity-fl convention.

## `experiments` extra

- **`matplotlib>=3.10`** — the figures `experiments/financial_poisoning/summarize.py` draws.

## Dev group

- **`pytest` + `pytest-asyncio` + `pytest-cov` + `hypothesis`** — test stack.
- **`pip-audit`** — supply-chain advisory scan (`make audit`, CI audit job).
- **`ruff` + `ty`** — lint/format + type-check (`make lint`). Floors track the sister repos.
- **`actionlint-py`** — actionlint as a wheel, so `make lint` and CI check workflow syntax and
  expressions; GitHub runs no workflow it cannot parse and reports no failing check.
- **`zizmor`** — security scan of the workflows (`make zizmor`, the zizmor workflow). Locked in
  `uv.lock`, so Dependabot bumps it.
- **`zensical`** — the documentation site generator (`make docs`).
