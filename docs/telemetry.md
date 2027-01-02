---
description: Every span, attribute and metric a Phalanx run exports, how failures appear, and where the data can go.
---

# Telemetry

Each round of a run is one trace. The server opens a span for the round, and every client that trains or checks adds a span under it. That holds even though the clients run in other processes than the server.

``` { .text .no-copy title="One round" }
fl.round                      the whole round, seen from the server
├── fl.client.train           one per client that trains
└── fl.client.evaluate        one per client that checks the merged model
```

## Spans

=== "fl.round"

    | Attribute | Meaning |
    |---|---|
    | `fl.round` | The round's number, from 1. |
    | `fl.global_accuracy`, `fl.global_loss` | The merged model on test data no client holds. |
    | `fl.accuracy`, `fl.loss` | The merged model on the clients' own held-out data, averaged by data size. |
    | `fl.train_clients`, `fl.evaluate_clients` | Clients that answered, per phase. |
    | `fl.train_ess`, `fl.evaluate_ess` | How many equal clients those count as. See below. |
    | `fl.failures` | Failed or missing replies. |
    | `fl.round.message.size.server_to_client`, `fl.round.message.size.client_to_server` | Payload bytes each way. |
    | `error.type` | Only when the round itself failed. See [Failures](#failures). |

=== "fl.client.train and fl.client.evaluate"

    | Attribute | Meaning |
    |---|---|
    | `fl.round` | The round it belongs to. |
    | `fl.partition_id` | Which client, by its share of the data. |
    | `fl.phase` | `train` or `evaluate`. |
    | `error.type` | Only when the pass failed: the exception's class. |

??? question "Why are there two accuracies?"

    The clients' figure is measured on data each client kept aside. When the data is spread unevenly, those holdouts are uneven too, so the figure changes with who was asked. The global figure uses one test set for everyone, so it can be compared between rounds and between runs.

??? question "What does “counts as” mean?"

    The average gives a client with more data more weight. If one client holds nearly everything, five clients count as little more than one. The number is Kish's effective sample size, `(Σw)² / Σw²`, over the clients' example counts. It equals the number of clients when all shares are equal. It is not given for training under a robust rule, which does not take that average.

## Metrics

Every `fl.round.*` metric carries `fl.round`, the round's number.

| Metric | Unit | Meaning |
|---|---|---|
| `fl.round.duration` | s | Wall time of a round, with `error.type` when the round itself failed. Histogram. |
| `fl.round.global_accuracy`, `fl.round.global_loss` | 1 | As above. Round 0 is the model before any training. |
| `fl.round.accuracy`, `fl.round.loss` | 1 | The clients' own figures. |
| `fl.round.train_clients`, `fl.round.evaluate_clients` | {client} | Clients that answered. |
| `fl.round.train_ess`, `fl.round.evaluate_ess` | {client} | Equal clients they count as. |
| `fl.round.failures` | {failure} | Failed or missing replies, by `error.type` and `fl.message.type` (`train` or `evaluate`). |
| `fl.message.size` | By | One message's payload, by `fl.message.type` and `fl.message.direction` (`server_to_client` or `client_to_server`). Histogram. |
| `fl.client.examples`, `fl.client.loss` | {example}, 1 | Sentences or other examples a pass used, and its loss. By `fl.partition_id` and `fl.phase`. |

Message sizes are what Flower counts in the records. A simulation has no network, so they are not network bytes.

## Failures

A failed or missing reply does not stop a round. It becomes an `fl.client.failure` event on the round's span. The event holds the client's `fl.node.id`, the phase as `fl.message.type`, Flower's own `fl.error.code` if an error reply came, and an `error.type`:

| `error.type` | What happened |
|---|---|
| `client_app_exception` | The client's code raised an error. |
| `client_app_load_error` | The client's code could not be loaded. |
| `client_app_crashed` | The client's process crashed. |
| `oom`, `worker_died` | A simulation worker ran out of memory, or died. |
| `timeout` | No reply came back. |
| `node_unavailable`, `message_unavailable`, `reply_unavailable` | Flower could not reach the client, or lost the message or the reply. |
| `mod_failed_precondition`, `invalid_fab` | Flower refused the message or the app bundle. |
| `_OTHER` | Flower gave no more detail. |

A round that still merged keeps a normal status. It is marked as an error only when the round itself failed. Its `error.type` is then `no_client_updates`, `aggregation_skipped` or `global_evaluation_failed`, and an event named `fl.` plus that word marks the moment.

## Where the data goes

By default nothing is sent anywhere. The standard OpenTelemetry variables decide:

| Variable | Effect |
|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Send to this collector over gRPC. |
| `OTEL_TRACES_EXPORTER` | `otlp` (the default), `console`, `none`, or a list. |
| `OTEL_METRICS_EXPORTER` | The same, for metrics. Use `none` with Jaeger, which stores traces only. |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | Seconds to wait for the collector. |

[Getting started](getting-started.md#see-the-trace) has the commands for two viewers that run on your machine.

!!! warning "A collector that is far away"

    Client processes wait only half a second for the collector, so a run ends quickly when none answers. Over a slow or encrypted link that can lose data. Set `OTEL_EXPORTER_OTLP_TIMEOUT=10` there. The price is a slower exit when the collector is down.

!!! bug "Two spans with one id"

    Training and checking spans of the same client in the same round currently share a span id, which can make a viewer mix them up or drop one. It is [tracked as issue 163](https://github.com/ajbarea/phalanx-fl/issues/163).
