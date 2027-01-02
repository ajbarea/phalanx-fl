---
description: Install Phalanx, run a small federation on your own machine, and look at its trace.
---

# Getting started

A few commands take you from a clone to a trace of every client. It runs on a CPU.

## Install

You need [uv](https://docs.astral.sh/uv/) and Python 3.12, 3.13 or 3.14.

```bash
git clone https://github.com/ajbarea/phalanx-fl.git
cd phalanx-fl
make sync
```

??? note "How big is the download?"

    PyTorch is the CPU build, except on Linux on ARM, which gets the CUDA build and about 2.5 GB of NVIDIA packages beside it. That includes Docker on a Mac with Apple silicon. It still runs on a CPU.

## Run

=== "Small and quick"

    Five simulated banks train a news model for one round, one bank at a time. This is the round on the [home page](index.md). Keep 2 GB of memory free for it.

    ```bash
    uv run flwr run . local --stream \
      --federation-config "num-supernodes=5 init-args-num-cpus=2 client-resources-num-cpus=2 client-resources-num-gpus=0.0" \
      --run-config 'num-server-rounds=1 fraction-train=1.0 fraction-evaluate=1.0 dataset="atrost/financial_phrasebank" text-column="sentence" num-labels=3 learning-rate=0.0005'
    ```

=== "The default"

    Five clients share 25,000 film reviews. Two are picked each round. The reviews are long, so expect several minutes a round on a CPU, and give it more memory: three clients can train at once on six CPUs.

    ```bash
    make run       # three rounds
    make smoke     # two rounds, with a smaller test set
    ```

The first run downloads the model and the data. Later runs use the copy on your disk.

Look for this line after each phase. It counts the clients that took part:

``` { .text .no-copy }
aggregate_train: Received 5 results and 0 failures
```

!!! tip "Read that line, not the exit code"

    `flwr run` ends without an error even when every client failed.

## See the trace

Nothing is sent anywhere until you ask. Pick one:

=== "In the terminal"

    ```bash
    make trace     # the default run, with every span printed
    ```

=== "In Jaeger"

    [Jaeger](https://www.jaegertracing.io/) draws each round as a timeline. This needs Docker.

    ```bash
    make otel-up
    export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
    export OTEL_METRICS_EXPORTER=none  # Jaeger stores traces only
    make run
    ```

    Open [localhost:16686](http://localhost:16686) and pick the service `phalanx-fl`.

=== "With metrics too"

    The [Aspire dashboard](https://aspire.dev/dashboard/standalone/) shows traces and metrics. This needs Docker.

    ```bash
    make otel-aspire
    docker compose logs aspire   # holds the login token
    export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:18889
    make run
    ```

    Open [localhost:18888](http://localhost:18888).

`make otel-down` stops both viewers. Any other OpenTelemetry collector works too: point the endpoint at it. [Telemetry](telemetry.md) lists everything a trace holds.

!!! warning "Set the variables before the first run"

    `flwr run` starts a background server the first time, and that server keeps the settings it started with. If a later run shows no trace, stop `flower-superexec` and `flower-superlink`, then run again.

## Find the record

Every finished run writes `runs/run-<time>.json`. It holds the commit, package versions, all settings, and each round's accuracy and loss. Keep it beside any number you quote.

## Next

- Change the data, the model or the merging rule in [Settings](configuration.md).
- See what two experiments found in [Results](results.md).
