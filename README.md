<div align="center">

<img src="docs/assets/phalanx-hero.jpg" alt="Phalanx" width="600">

# Phalanx

### Federated learning on Flower, with OpenTelemetry-native observability

*A research testbed built on the current Flower (`flwr`) app-model: a federated LoRA fine-tune of a tiny BERT over non-IID data, aggregating only the adapters, with every round and client emitted as OpenTelemetry traces and metrics.*

[![CI Pipeline](https://github.com/ajbarea/phalanx-fl/actions/workflows/ci.yml/badge.svg)](https://github.com/ajbarea/phalanx-fl/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/ajbarea/phalanx-fl/graph/badge.svg?token=NTyqWs5w9l)](https://codecov.io/gh/ajbarea/phalanx-fl)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Flower](https://img.shields.io/badge/Flower-v1.42+-00C896?style=flat-square)](https://flower.ai)
[![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-traces_%2B_metrics-425CC7?style=flat-square&logo=opentelemetry&logoColor=white)](https://opentelemetry.io)
[![uv](https://img.shields.io/badge/uv-package_manager-DE5FE9?style=flat-square)](https://docs.astral.sh/uv/)

</div>

---

## What is this?

Phalanx is a federated-learning research testbed built on Flower 1.42 or later: the `flwr` Message API, `flwr-datasets`, HuggingFace Transformers, and PEFT/LoRA. Its distinguishing feature is **OpenTelemetry-native observability**. The server emits a span and FL metrics for every round; each client emits a span for its local train and evaluate passes. You can watch a federated run in any OTLP backend (Jaeger, Grafana Tempo, an OpenTelemetry Collector), which stock Flower does not provide out of the box.

The default showcase is a federated **LoRA** fine-tune of Google's tiny BERT on IMDB sentiment, partitioned non-IID with a Dirichlet partitioner. Only the LoRA adapters and the classification head are federated; the frozen backbone stays on each client, so the payload on the wire is small.

```text
$ make trace                      # local simulation, traces printed to the console

[ROUND 2/3]
aggregate_train: Received 2 results and 0 failures
aggregate_evaluate: Received 2 results and 0 failures
  -> Aggregated MetricRecord: {'loss': 0.672, 'accuracy': 0.626}   # results/global-eval-arms/dirichlet-1.json
# plus an `fl.round` OTel span per round (client and global loss/accuracy, participation and ESS per phase),
# and an `fl.client.{train,evaluate}` span per participating client.
```

---

## Quick start

```bash
git clone https://github.com/ajbarea/phalanx-fl.git
cd phalanx-fl

make sync        # install deps (torch: CPU, CUDA 13 on Linux aarch64; HF stack; dev tools)
make smoke       # fast 2-round federated simulation
make trace       # run with OTel traces printed to the console (runs standalone)
```

`make run` runs the full simulation, `make test` runs the suite, `make lint` runs ruff, ty and actionlint. Run `make` with no target for the full list.

### Federation setup (flwr 1.42)

Federation settings live outside `pyproject.toml`: the SuperLink connection belongs to the Flower config (`~/.flwr/config.toml`, or `$FLWR_HOME`), and Simulation Runtime settings are SuperLink state. The Makefile names the built-in `local` connection and passes the settings per run, so a clone reproduces the default five-node federation with no bootstrap step. Override for a single run:

```bash
uv run flwr run . local --federation-config 'num-supernodes=10 client-resources-num-cpus=2'
```

### Observability

By default telemetry is recorded but not exported (no connection noise). To see a run's traces, start a local Jaeger and export to it over OTLP:

```bash
make otel-up                      # Jaeger UI at http://localhost:16686
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
export OTEL_METRICS_EXPORTER=none  # Jaeger stores traces only
make run
```

Jaeger shows traces only. For metrics too, `make otel-aspire` starts the Aspire Dashboard (UI at http://localhost:18888); export to it with `OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:18889` and `OTEL_METRICS_EXPORTER` unset. `make otel-down` stops both.

Or print spans to the terminal with `OTEL_TRACES_EXPORTER=console` (this is what `make trace` does).

---

## Architecture

A standard Flower app-model layout:

| Module | Role |
|--------|------|
| `phalanx/task.py` | Model (HF transformer + PEFT/LoRA), data (`flwr-datasets`, IID or Dirichlet non-IID), label-flip poisoning, train/eval, global-test scoring with attack success, adapter-state helpers |
| `phalanx/client_app.py` | `ClientApp`: loads broadcast adapters, trains locally, replies with adapters only; malicious partitions flip labels and may boost their update; wraps each pass in a client span |
| `phalanx/server_app.py` | `ServerApp` + `ObservableMixin`: FedAvg or a Flower robust rule (Krum, Multi-Krum, Trimmed-Mean, Median, Bulyan) over adapters; scores the aggregated adapters on the global test set; emits an `fl.round` span + client and global loss/accuracy, participation and ESS each round |
| `phalanx/telemetry.py` | OpenTelemetry layer: tracer/meter providers, round/client spans, FL metrics; OTLP / console / in-memory exporters |
| `phalanx/provenance.py` | Run manifest: git commit, package versions, run config and per-round metrics as JSON under `runs/` |

**Stack:** [Flower](https://flower.ai) (Message API + Simulation Engine) · [PyTorch](https://pytorch.org) + [HuggingFace Transformers](https://huggingface.co/docs/transformers) + [PEFT/LoRA](https://huggingface.co/docs/peft) · [flwr-datasets](https://flower.ai/docs/datasets/) · [OpenTelemetry](https://opentelemetry.io) · [uv](https://docs.astral.sh/uv/) + [Ruff](https://docs.astral.sh/ruff/) + [ty](https://docs.astral.sh/ty/)

---

## Configuration

Run config lives in `pyproject.toml` under `[tool.flwr.app.config]`, overridable per run with `--run-config`:

| Key | Default | Meaning |
|-----|---------|---------|
| `num-server-rounds` | `3` | number of FL rounds |
| `model-name` | `google/bert_uncased_L-2_H-128_A-2` | HF model (tiny BERT) |
| `dataset` | `stanfordnlp/imdb` | HF dataset |
| `num-labels` | `2` | classification labels |
| `partitioner` | `dirichlet` | `dirichlet` (non-IID) or `iid` |
| `dirichlet-alpha` | `0.5` | lower means more label skew |
| `local-epochs` | `1` | local epochs per round |
| `fraction-train` / `fraction-evaluate` | `0.1` | client sampling fractions |
| `global-eval-size` | `0` | rows of the dataset's `test` split scored server-side each round and at round 0; `0` = all rows (25,000 for IMDB), slow on CPU |
| `otel-service-name` | `phalanx-fl` | OTel `service.name` resource attribute |
| `text-column` | `text` | dataset column holding the text |
| `lora-target-modules` | `""` | comma-separated LoRA layers (`q_lin,v_lin` for DistilBERT); empty = PEFT default |
| `learning-rate` | `5e-5` | local AdamW learning rate |
| `seed` | `0` | offsets partitioning, split, initial adapters and per-client training seeds |
| `strategy` | `fedavg` | `fedavg`, `krum`, `multikrum`, `trimmed-mean`, `median`, `bulyan` |
| `num-malicious` | `0` | f, the attacker count Krum / Multi-Krum / Bulyan are told |
| `num-nodes-to-select` | `1` | updates Multi-Krum averages |
| `trim-beta` | `0.2` | fraction Trimmed-Mean cuts from each end |
| `malicious-partitions` | `""` | comma-separated attacking partition ids |
| `attack` | `none` | `none` or `label-flip` |
| `flip-from` / `flip-to` | `0` / `1` | the label flip, also the pair attack success is scored on |
| `boost` | `1.0` | attackers scale their update by this before replying |
| `attack-start-round` | `1` | first round attackers act |

```bash
uv run flwr run . local --run-config 'num-server-rounds=5 partitioner="iid"'
```

`experiments/financial_poisoning/` runs one such grid end to end: twelve banks on
Financial PhraseBank sentiment, one relabelling negative news as positive, under
each aggregation rule. See its README. `experiments/banking77_pilot/` holds four single-seed
runs of the same setup on a 77-class intent task.

---

## Documentation

Full docs at **[ajbarea.github.io/phalanx-fl](https://ajbarea.github.io/phalanx-fl/)**, built with [Zensical](https://zensical.org). How the code is put together: [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Why "Phalanx"

Greek φάλαγξ: the infantry formation where many soldiers advance as one disciplined line, each shield interlocked with the next. That is the shape of federated learning here. Many clients train in step and their updates aggregate into a single model that moves as one. The observability layer is the vantage point above the formation, where every unit and every round is in view.

---

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand-white.png">
  <img src="docs/assets/brand.png" alt="" height="16" />
</picture>&nbsp;&nbsp;2027 <a href="https://ajbarea.github.io/">AJ Barea</a>

</div>
