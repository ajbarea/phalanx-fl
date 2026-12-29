"""The sample count a client reports as its FedAvg aggregation weight.

``len(DataLoader)`` is a batch count; FedAvg's ``weighted_by_key="num-examples"`` needs
a row count. These lock the distinction, which no federated run in CI would surface.
"""

from __future__ import annotations

from typing import Any

import pytest
import torch
from flwr.app import ArrayRecord, ConfigRecord, Context, Message, RecordDict
from flwr.supercore.task_identity import TaskIdentity
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from torch.utils.data import DataLoader, TensorDataset

from phalanx import client_app
from phalanx.client_app import sample_count
from phalanx.telemetry import init_telemetry


def _loader(rows: int, batch_size: int = 32) -> DataLoader[Any]:
    return DataLoader(TensorDataset(torch.zeros(rows)), batch_size=batch_size)


def test_sample_count_reports_rows_not_batches() -> None:
    # The pairs that collide under len(loader): both are 2 batches, and 500/501 both 16.
    assert sample_count(_loader(33)) == 33
    assert sample_count(_loader(64)) == 64
    assert sample_count(_loader(500)) == 500
    assert sample_count(_loader(501)) == 501


def test_sample_count_is_independent_of_batch_size() -> None:
    # The weight must describe the partition, not how it was chopped up.
    assert {sample_count(_loader(501, bs)) for bs in (1, 7, 32, 512, 1024)} == {501}


def test_sample_count_handles_an_empty_partition() -> None:
    assert sample_count(_loader(0)) == 0


def test_client_app_passes_share_one_telemetry_setup_and_tag_phase(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(TaskIdentity, "_task_id", 1)
    monkeypatch.setattr(TaskIdentity, "_run_id", 1)
    monkeypatch.setattr(TaskIdentity, "_node_id", 1)

    span_exporter = InMemorySpanExporter()
    metric_reader = InMemoryMetricReader()
    init_telemetry(
        service_name="phalanx-test",
        span_exporter=span_exporter,
        metric_reader=metric_reader,
    )

    monkeypatch.setattr(
        client_app,
        "load_data",
        lambda *_args, **_kwargs: (_loader(12), _loader(5)),
    )
    monkeypatch.setattr(client_app, "get_model", lambda *_args, **_kwargs: torch.nn.Linear(2, 2))
    monkeypatch.setattr(client_app, "set_adapter_state", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        client_app, "get_adapter_state", lambda *_args, **_kwargs: {"w": torch.zeros(1)}
    )
    monkeypatch.setattr(client_app, "default_device", lambda: torch.device("cpu"))
    monkeypatch.setattr(client_app, "train_fn", lambda *_args, **_kwargs: 0.42)
    monkeypatch.setattr(client_app, "test_fn", lambda *_args, **_kwargs: (0.21, 0.9))

    run_cfg: dict[str, Any] = {
        "otel-service-name": "phalanx-test",
        "seed": 0,
        "malicious-partitions": "",
        "attack-start-round": 1,
        "attack": "none",
        "flip-from": 0,
        "flip-to": 1,
        "boost": 1.0,
        "model-name": "unused",
        "dataset": "unused",
        "text-column": "text",
        "partitioner": "iid",
        "dirichlet-alpha": 0.5,
        "num-labels": 2,
        "lora-target-modules": "",
        "local-epochs": 1,
        "learning-rate": 1e-3,
    }
    ctx = Context(
        run_id=1,
        node_id=1,
        node_config={"partition-id": 0, "num-partitions": 2},
        state=RecordDict(),
        run_config=run_cfg,
    )
    arrays = ArrayRecord({"w": torch.zeros(1)})
    train_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="train",
    )
    eval_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="evaluate",
    )

    client_app.train(train_msg, ctx)
    client_app.evaluate(eval_msg, ctx)

    data = metric_reader.get_metrics_data()
    assert data is not None
    points_by_metric: dict[str, list[Any]] = {
        m.name: list(m.data.data_points)
        for rm in data.resource_metrics
        for sm in rm.scope_metrics
        for m in sm.metrics
    }
    by_metric = {
        name: {
            (dp.attributes["fl.partition_id"], dp.attributes["fl.phase"]): dp.value for dp in pts
        }
        for name, pts in points_by_metric.items()
    }
    assert by_metric["fl.client.examples"] == {(0, "train"): 12, (0, "evaluate"): 5}
    assert by_metric["fl.client.loss"] == {(0, "train"): 0.42, (0, "evaluate"): 0.21}


def test_client_app_flushes_telemetry_after_each_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(TaskIdentity, "_task_id", 1)
    monkeypatch.setattr(TaskIdentity, "_run_id", 1)
    monkeypatch.setattr(TaskIdentity, "_node_id", 1)

    span_exporter = InMemorySpanExporter()
    metric_reader = InMemoryMetricReader()
    init_telemetry(
        service_name="phalanx-test",
        span_exporter=span_exporter,
        metric_reader=metric_reader,
    )

    flushes = 0
    orig_flush = client_app.flush_telemetry

    def _spy_flush(**kwargs: Any) -> None:
        nonlocal flushes
        flushes += 1
        orig_flush(**kwargs)

    monkeypatch.setattr(client_app, "flush_telemetry", _spy_flush)
    monkeypatch.setattr(
        client_app,
        "load_data",
        lambda *_args, **_kwargs: (_loader(4), _loader(3)),
    )
    monkeypatch.setattr(client_app, "get_model", lambda *_args, **_kwargs: torch.nn.Linear(2, 2))
    monkeypatch.setattr(client_app, "set_adapter_state", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        client_app, "get_adapter_state", lambda *_args, **_kwargs: {"w": torch.zeros(1)}
    )
    monkeypatch.setattr(client_app, "default_device", lambda: torch.device("cpu"))
    monkeypatch.setattr(client_app, "train_fn", lambda *_args, **_kwargs: 0.5)
    monkeypatch.setattr(client_app, "test_fn", lambda *_args, **_kwargs: (0.3, 0.8))

    ctx = Context(
        run_id=1,
        node_id=1,
        node_config={"partition-id": 0, "num-partitions": 2},
        state=RecordDict(),
        run_config={
            "otel-service-name": "phalanx-test",
            "dataset": "d",
            "text-column": "t",
            "partitioner": "iid",
            "dirichlet-alpha": 0.5,
            "seed": 0,
            "malicious-partitions": "",
            "attack-start-round": 99,
            "attack": "none",
            "flip-from": 0,
            "flip-to": 1,
            "boost": 1.0,
            "model-name": "m",
            "num-labels": 2,
            "lora-target-modules": "",
            "local-epochs": 1,
            "learning-rate": 1e-3,
        },
    )
    arrays = ArrayRecord({"w": torch.zeros(1)})
    train_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="train",
    )
    eval_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="evaluate",
    )

    client_app.train(train_msg, ctx)
    client_app.evaluate(eval_msg, ctx)
    assert flushes == 2

    monkeypatch.setattr(
        client_app,
        "train_fn",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("boom")),
    )
    with pytest.raises(RuntimeError, match="boom"):
        client_app.train(train_msg, ctx)
    assert flushes == 3

    monkeypatch.setattr(
        client_app,
        "test_fn",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("boom-eval")),
    )
    with pytest.raises(RuntimeError, match="boom-eval"):
        client_app.evaluate(eval_msg, ctx)
    assert flushes == 4


def test_client_app_initializes_telemetry_with_client_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(TaskIdentity, "_task_id", 1)
    monkeypatch.setattr(TaskIdentity, "_run_id", 1)
    monkeypatch.setattr(TaskIdentity, "_node_id", 1)

    calls: list[dict[str, Any]] = []
    orig_init = client_app.init_telemetry

    def _spy_init(**kwargs: Any) -> None:
        calls.append(kwargs)
        orig_init(
            service_name=kwargs["service_name"],
            span_exporter=InMemorySpanExporter(),
            metric_reader=InMemoryMetricReader(),
        )

    monkeypatch.setattr(client_app, "init_telemetry", _spy_init)
    monkeypatch.setattr(client_app, "load_data", lambda *_args, **_kwargs: (_loader(4), _loader(3)))
    monkeypatch.setattr(client_app, "get_model", lambda *_args, **_kwargs: torch.nn.Linear(2, 2))
    monkeypatch.setattr(client_app, "set_adapter_state", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        client_app, "get_adapter_state", lambda *_args, **_kwargs: {"w": torch.zeros(1)}
    )
    monkeypatch.setattr(client_app, "default_device", lambda: torch.device("cpu"))
    monkeypatch.setattr(client_app, "train_fn", lambda *_args, **_kwargs: 0.5)
    monkeypatch.setattr(client_app, "test_fn", lambda *_args, **_kwargs: (0.3, 0.8))

    ctx = Context(
        run_id=1,
        node_id=1,
        node_config={"partition-id": 0, "num-partitions": 2},
        state=RecordDict(),
        run_config={
            "otel-service-name": "phalanx-test",
            "dataset": "d",
            "text-column": "t",
            "partitioner": "iid",
            "dirichlet-alpha": 0.5,
            "seed": 0,
            "malicious-partitions": "",
            "attack-start-round": 99,
            "attack": "none",
            "flip-from": 0,
            "flip-to": 1,
            "boost": 1.0,
            "model-name": "m",
            "num-labels": 2,
            "lora-target-modules": "",
            "local-epochs": 1,
            "learning-rate": 1e-3,
        },
    )
    arrays = ArrayRecord({"w": torch.zeros(1)})
    train_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="train",
    )
    eval_msg = Message(
        content=RecordDict({"arrays": arrays, "config": ConfigRecord({"server-round": 1})}),
        dst_node_id=1,
        message_type="evaluate",
    )

    client_app.train(train_msg, ctx)
    client_app.evaluate(eval_msg, ctx)
    assert calls == [
        {"service_name": "phalanx-test", "client": True},
        {"service_name": "phalanx-test", "client": True},
    ]
