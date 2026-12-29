"""OTel telemetry layer: round/client spans + FL metrics (in-memory exporters)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, NumberDataPoint
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from phalanx import telemetry
from phalanx.telemetry import (
    client_span,
    context_from_traceparent,
    init_telemetry,
    record_client_metrics,
    record_round_metrics,
    round_span,
    shutdown_telemetry,
    start_round_span,
    traceparent_for,
)


def _setup() -> tuple[InMemorySpanExporter, InMemoryMetricReader]:
    span_exporter = InMemorySpanExporter()
    metric_reader = InMemoryMetricReader()
    init_telemetry(
        service_name="phalanx-test",
        span_exporter=span_exporter,
        metric_reader=metric_reader,
    )
    return span_exporter, metric_reader


def _metric_names(metric_reader: InMemoryMetricReader) -> set[str]:
    data = metric_reader.get_metrics_data()
    assert data is not None
    return {m.name for rm in data.resource_metrics for sm in rm.scope_metrics for m in sm.metrics}


def test_round_span_carries_round_number() -> None:
    span_exporter, _ = _setup()
    with round_span(rnd=1):
        pass
    rounds = [s for s in span_exporter.get_finished_spans() if s.name == "fl.round"]
    assert rounds, "expected an fl.round span"
    assert dict(rounds[0].attributes or {})["fl.round"] == 1


def test_client_span_names_the_phase() -> None:
    span_exporter, _ = _setup()
    with client_span(rnd=2, partition_id=3, phase="train"):
        pass
    names = {s.name for s in span_exporter.get_finished_spans()}
    assert "fl.client.train" in names


def test_a_raising_client_pass_names_its_error_type() -> None:
    span_exporter, _ = _setup()
    with pytest.raises(MemoryError), client_span(rnd=1, partition_id=0, phase="train"):
        raise MemoryError("out of memory")
    span = next(s for s in span_exporter.get_finished_spans() if s.name == "fl.client.train")
    assert span.status.status_code == StatusCode.ERROR
    assert dict(span.attributes or {})["error.type"] == "builtins.MemoryError"


def test_round_metrics_recorded() -> None:
    _, metric_reader = _setup()
    record_round_metrics(rnd=1, loss=0.5, accuracy=0.6, train_clients=2)
    names = _metric_names(metric_reader)
    assert "fl.round.loss" in names
    assert "fl.round.accuracy" in names


def _metric_points(metric_reader: InMemoryMetricReader, name: str) -> list[Any]:
    data = metric_reader.get_metrics_data()
    assert data is not None
    return [
        dp
        for rm in data.resource_metrics
        for sm in rm.scope_metrics
        for m in sm.metrics
        if m.name == name
        for dp in m.data.data_points
    ]


def test_client_metrics_recorded() -> None:
    _, metric_reader = _setup()
    record_client_metrics(partition_id=0, phase="train", num_examples=128, loss=0.4)
    assert "fl.client.examples" in _metric_names(metric_reader)
    assert "fl.client.loss" in _metric_names(metric_reader)


def test_client_metrics_separate_train_and_evaluate_by_phase() -> None:
    _, metric_reader = _setup()
    record_client_metrics(partition_id=0, phase="train", num_examples=128, loss=0.4)
    record_client_metrics(partition_id=0, phase="evaluate", num_examples=32, loss=0.2)

    examples = {
        (dp.attributes["fl.partition_id"], dp.attributes["fl.phase"]): dp.value
        for dp in _metric_points(metric_reader, "fl.client.examples")
    }
    losses = {
        (dp.attributes["fl.partition_id"], dp.attributes["fl.phase"]): dp.value
        for dp in _metric_points(metric_reader, "fl.client.loss")
    }
    assert examples == {(0, "train"): 128, (0, "evaluate"): 32}
    assert losses == {(0, "train"): 0.4, (0, "evaluate"): 0.2}


def _parse_console_metrics(stdout: str, metric_name: str) -> list[dict[str, Any]]:
    """Decode concatenated JSON objects printed by ConsoleMetricExporter."""
    decoder = json.JSONDecoder()
    idx = 0
    points: list[dict[str, Any]] = []
    while idx < len(stdout):
        while idx < len(stdout) and stdout[idx].isspace():
            idx += 1
        if idx >= len(stdout):
            break
        obj, idx = decoder.raw_decode(stdout, idx)
        for rm in obj.get("resource_metrics", []):
            for sm in rm.get("scope_metrics", []):
                for m in sm.get("metrics", []):
                    if m["name"] == metric_name:
                        points.extend(m["data"]["data_points"])
    return points


def test_init_telemetry_sets_up_once_per_process() -> None:
    script = """
import threading
from phalanx.telemetry import init_telemetry, record_client_metrics

for pid in range(5):
    init_telemetry()
    record_client_metrics(partition_id=pid, phase="train", num_examples=10 + pid, loss=0.5)

reader_threads = [
    t for t in threading.enumerate() if t.name == "OtelPeriodicExportingMetricReader"
]
assert len(reader_threads) == 1, f"expected 1 reader thread, got {len(reader_threads)}"
"""
    env = {
        **os.environ,
        "OTEL_METRICS_EXPORTER": "console",
        "OTEL_TRACES_EXPORTER": "none",
    }
    proc = subprocess.run(
        [sys.executable, "-c", script],
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    exported_partitions = {
        dp["attributes"]["fl.partition_id"]
        for dp in _parse_console_metrics(proc.stdout, "fl.client.examples")
    }
    assert exported_partitions == {0, 1, 2, 3, 4}


def test_init_telemetry_is_thread_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "console")
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "none")

    barrier = threading.Barrier(4)
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            barrier.wait(timeout=5)
            init_telemetry()
        except BaseException as exc:  # pragma: no cover - surfaced by assertion below
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5)
    assert not errors

    reader_threads = [
        t for t in threading.enumerate() if t.name == "OtelPeriodicExportingMetricReader"
    ]
    assert len(reader_threads) == 1
    shutdown_telemetry()


def test_later_init_with_different_service_or_exporter_warns_once(
    monkeypatch: pytest.MonkeyPatch, recwarn: pytest.WarningsRecorder
) -> None:
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "none")
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "console")
    init_telemetry(service_name="svc-a")

    # Identical re-init emits no warning.
    init_telemetry(service_name="svc-a")
    assert not [w for w in recwarn if "svc-a" in str(w.message)]

    # Different service name and exporter emits one warning naming both sides.
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "none")
    init_telemetry(service_name="svc-b")
    init_telemetry(service_name="svc-b")

    matching = [w for w in recwarn if "svc-a" in str(w.message) and "svc-b" in str(w.message)]
    assert len(matching) == 1
    msg = str(matching[0].message)
    assert "console" in msg
    assert "none" in msg

    # Different OTLP endpoint emits one warning naming both endpoints.
    shutdown_telemetry()
    recwarn.clear()
    init_telemetry(service_name="svc-a", otlp_endpoint="http://127.0.0.1:4317")
    init_telemetry(service_name="svc-a", otlp_endpoint="http://127.0.0.1:4318")
    init_telemetry(service_name="svc-a", otlp_endpoint="http://127.0.0.1:4318")

    endpoint_warnings = [
        w
        for w in recwarn
        if "http://127.0.0.1:4317" in str(w.message) and "http://127.0.0.1:4318" in str(w.message)
    ]
    assert len(endpoint_warnings) == 1


def test_telemetry_has_no_fork_reset_hook() -> None:
    assert not hasattr(telemetry, "_reset_after_fork")
    assert not hasattr(telemetry, "mp_util")
    assert "fork" not in (telemetry.__doc__ or "").lower()
    assert "fork" not in (init_telemetry.__doc__ or "").lower()


def test_exit_flush_runs_for_atexit_and_spawned_process(tmp_path: Path) -> None:
    script = tmp_path / "run_spawn.py"
    script.write_text(
        """
import multiprocessing as mp
from phalanx.telemetry import init_telemetry, record_client_metrics

def child():
    init_telemetry()
    record_client_metrics(partition_id=1, phase="evaluate", num_examples=20, loss=0.25)

if __name__ == "__main__":
    init_telemetry()
    record_client_metrics(partition_id=0, phase="train", num_examples=10, loss=0.5)
    p = mp.get_context("spawn").Process(target=child)
    p.start()
    p.join(timeout=15)
    assert p.exitcode == 0, f"child exited {p.exitcode}"
"""
    )
    env = {
        **os.environ,
        "OTEL_METRICS_EXPORTER": "console",
        "OTEL_TRACES_EXPORTER": "none",
    }
    proc = subprocess.run(
        [sys.executable, str(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    points = [
        (dp["attributes"]["fl.partition_id"], dp["attributes"]["fl.phase"], dp["value"])
        for dp in _parse_console_metrics(proc.stdout, "fl.client.examples")
    ]
    assert sorted(points) == [(0, "train", 10), (1, "evaluate", 20)]


def test_trace_context_bridges_round_span_to_client_span() -> None:
    span_exporter, _ = _setup()
    # Server: start the round span, carry its context as a W3C traceparent string.
    round_sp = start_round_span(rnd=1)
    traceparent = traceparent_for(round_sp)
    assert traceparent  # non-empty W3C header
    # Client: rebuild the parent context and open a client span under it.
    parent = context_from_traceparent(traceparent)
    with client_span(rnd=1, partition_id=0, phase="train", parent=parent):
        pass
    round_sp.end()

    spans = {s.name: s for s in span_exporter.get_finished_spans()}
    # One distributed trace: the client span is a child of the round span.
    client, server_round = spans["fl.client.train"], spans["fl.round"]
    assert client.context.trace_id == server_round.context.trace_id
    assert client.parent is not None
    assert client.parent.span_id == server_round.context.span_id


def test_client_span_without_parent_is_its_own_trace() -> None:
    span_exporter, _ = _setup()
    with client_span(rnd=1, partition_id=0, phase="train"):
        pass
    span = next(s for s in span_exporter.get_finished_spans() if s.name == "fl.client.train")
    assert span.parent is None  # no bridge -> root span, as before


def test_shutdown_flushes_and_is_idempotent() -> None:
    span_exporter, _ = _setup()
    with round_span(rnd=1):
        pass
    # Flush + shut down so buffered OTLP spans/metrics aren't lost on process exit.
    shutdown_telemetry()
    shutdown_telemetry()  # idempotent: a second call must not raise
    assert any(s.name == "fl.round" for s in span_exporter.get_finished_spans())


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, {"otlp"}),
        ("", {"otlp"}),  # the spec treats empty as unset
        ("none", set()),
        (" NONE ", set()),
        ("console", {"console"}),
        ("otlp,console", {"otlp", "console"}),  # a comma-separated list
        ("otlp, none", set()),
    ],
)
def test_exporters_follow_the_spec_variable(monkeypatch, value, expected) -> None:
    if value is None:
        monkeypatch.delenv("OTEL_METRICS_EXPORTER", raising=False)
    else:
        monkeypatch.setenv("OTEL_METRICS_EXPORTER", value)
    assert telemetry._exporters("OTEL_METRICS_EXPORTER") == expected


def test_an_unsupported_exporter_warns_and_is_skipped(monkeypatch) -> None:
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "prometheus,console")
    with pytest.warns(UserWarning, match="prometheus"):
        assert telemetry._exporters("OTEL_METRICS_EXPORTER") == {"console"}


def test_an_injected_exporter_ignores_the_variables(monkeypatch, recwarn) -> None:
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "prometheus")
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "prometheus")
    _setup()
    assert not [w for w in recwarn if "prometheus" in str(w.message)]


@pytest.mark.parametrize(("choice", "built"), [("none", 0), ("otlp", 1)])
def test_metrics_exporter_none_keeps_metrics_off_a_traces_only_endpoint(
    monkeypatch, choice, built
) -> None:
    # Jaeger accepts traces only; OTLP metrics sent to it fail on every export.
    from opentelemetry.exporter.otlp.proto.grpc import metric_exporter

    made: list[object] = []

    class _Recorder(metric_exporter.OTLPMetricExporter):
        def __init__(self, *args, **kwargs) -> None:
            made.append(kwargs)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(metric_exporter, "OTLPMetricExporter", _Recorder)
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", choice)
    init_telemetry(service_name="phalanx-test", otlp_endpoint="http://localhost:1")
    shutdown_telemetry()
    assert len(made) == built


def test_flush_telemetry_bounds_slow_exporter() -> None:
    started = threading.Event()
    release = threading.Event()

    class _SlowMetricReader(InMemoryMetricReader):
        def force_flush(self, timeout_millis: float = 10_000) -> bool:
            started.set()
            release.wait(timeout=3.0)
            return True

        def _receive_metrics(
            self, metrics_data: Any, timeout_millis: float = 10_000, **kwargs: Any
        ) -> None:
            pass

        def shutdown(self, timeout_millis: float = 30_000, **kwargs: Any) -> None:
            release.set()
            super().shutdown(timeout_millis=timeout_millis, **kwargs)

    init_telemetry(
        service_name="phalanx-test",
        span_exporter=InMemorySpanExporter(),
        metric_reader=_SlowMetricReader(),
    )
    record_client_metrics(partition_id=0, phase="train", num_examples=10, loss=0.5)

    try:
        t0 = time.monotonic()
        telemetry.flush_telemetry(timeout_millis=150)
        elapsed = time.monotonic() - t0
        assert started.is_set()
        assert elapsed < 0.6
    finally:
        release.set()


def test_flush_telemetry_exports_traces_and_metrics_before_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from concurrent import futures

    import grpc
    from opentelemetry.proto.collector.metrics.v1 import (
        metrics_service_pb2,
        metrics_service_pb2_grpc,
    )
    from opentelemetry.proto.collector.trace.v1 import (
        trace_service_pb2,
        trace_service_pb2_grpc,
    )

    received_spans: list[str] = []
    received_metrics: list[str] = []

    class _TraceServicer(trace_service_pb2_grpc.TraceServiceServicer):
        def Export(self, request: Any, context: Any) -> Any:  # noqa: N802
            del context
            for rs in request.resource_spans:
                for ss in rs.scope_spans:
                    for span in ss.spans:
                        received_spans.append(span.name)
            return trace_service_pb2.ExportTraceServiceResponse()

    class _MetricsServicer(metrics_service_pb2_grpc.MetricsServiceServicer):
        def Export(self, request: Any, context: Any) -> Any:  # noqa: N802
            del context
            for rm in request.resource_metrics:
                for sm in rm.scope_metrics:
                    for metric in sm.metrics:
                        received_metrics.append(metric.name)
            return metrics_service_pb2.ExportMetricsServiceResponse()

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    trace_service_pb2_grpc.add_TraceServiceServicer_to_server(_TraceServicer(), server)
    metrics_service_pb2_grpc.add_MetricsServiceServicer_to_server(_MetricsServicer(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        monkeypatch.setenv("OTEL_TRACES_EXPORTER", "otlp")
        monkeypatch.setenv("OTEL_METRICS_EXPORTER", "otlp")
        init_telemetry(
            service_name="phalanx-test",
            otlp_endpoint=f"http://127.0.0.1:{port}",
            client=True,
        )
        with client_span(rnd=1, partition_id=0, phase="train"):
            record_client_metrics(partition_id=0, phase="train", num_examples=12, loss=0.4)

        assert not received_spans
        assert not received_metrics

        telemetry.flush_telemetry(timeout_millis=2000)
        assert "fl.client.train" in received_spans
        assert {"fl.client.examples", "fl.client.loss"} <= set(received_metrics)
    finally:
        shutdown_telemetry()
        server.stop(grace=0)


def test_flush_telemetry_sends_a_pass_recorded_during_a_running_flush() -> None:
    collected = threading.Event()
    release = threading.Event()
    sent: list[float] = []

    class _SlowExportReader(InMemoryMetricReader):
        """Collects at once, then takes until ``release`` to send, as a slow collector does."""

        def force_flush(self, timeout_millis: float = 10_000) -> bool:
            data = self.get_metrics_data()
            collected.set()
            release.wait(timeout=5.0)
            assert data is not None
            sent.extend(
                point.value
                for rm in data.resource_metrics
                for sm in rm.scope_metrics
                for metric in sm.metrics
                if metric.name == "fl.client.examples"
                for point in metric.data.data_points
                if isinstance(point, NumberDataPoint)
            )
            return True

    init_telemetry(
        service_name="phalanx-test",
        span_exporter=InMemorySpanExporter(),
        metric_reader=_SlowExportReader(),
    )
    try:
        record_client_metrics(partition_id=0, phase="train", num_examples=10, loss=0.5)
        telemetry.flush_telemetry(timeout_millis=40)
        assert collected.wait(timeout=2.0)
        # The running flush has already collected, so it cannot carry this pass.
        record_client_metrics(partition_id=0, phase="train", num_examples=5, loss=0.4)
        telemetry.flush_telemetry(timeout_millis=40)
        assert sent == []
    finally:
        release.set()
    # No later pass and no exit flush: the second pass still arrives.
    deadline = time.monotonic() + 2.0
    while len(sent) < 2 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert sent == [10, 15]


def test_flush_telemetry_flushes_again_after_a_flush_that_raised() -> None:
    calls = 0

    class _RaisingReader(InMemoryMetricReader):
        def force_flush(self, timeout_millis: float = 10_000) -> bool:
            nonlocal calls
            calls += 1
            raise RuntimeError("collector refused")

    init_telemetry(
        service_name="phalanx-test",
        span_exporter=InMemorySpanExporter(),
        metric_reader=_RaisingReader(),
    )
    for _ in range(3):
        telemetry.flush_telemetry(timeout_millis=2000)
    assert calls == 3


def test_flush_telemetry_fails_fast_when_collector_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "otlp")
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "otlp")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    init_telemetry(
        service_name="phalanx-test", otlp_endpoint=f"http://127.0.0.1:{port}", client=True
    )
    with client_span(rnd=1, partition_id=0, phase="train"):
        record_client_metrics(partition_id=0, phase="train", num_examples=10, loss=0.5)

    t0 = time.monotonic()
    telemetry.flush_telemetry(timeout_millis=500)
    elapsed = time.monotonic() - t0
    assert elapsed < 0.8

    # Providers stay active for subsequent passes after flush_telemetry.
    with client_span(rnd=2, partition_id=0, phase="evaluate"):
        record_client_metrics(partition_id=0, phase="evaluate", num_examples=5, loss=0.4)
    telemetry.flush_telemetry(timeout_millis=500)


@pytest.mark.parametrize(
    ("client", "env_vars", "expected_span", "expected_metric"),
    [
        (False, {}, 10, 10),
        (False, {"OTEL_EXPORTER_OTLP_TIMEOUT": "3"}, 3.0, 3.0),
        (False, {"OTEL_EXPORTER_OTLP_TRACES_TIMEOUT": "4"}, 4.0, 10),
        (False, {"OTEL_EXPORTER_OTLP_METRICS_TIMEOUT": "6"}, 10, 6.0),
        (True, {}, 0.5, 0.5),
        (True, {"OTEL_EXPORTER_OTLP_TIMEOUT": "3"}, 3.0, 3.0),
        (True, {"OTEL_EXPORTER_OTLP_TRACES_TIMEOUT": "4"}, 4.0, 10),
        (True, {"OTEL_EXPORTER_OTLP_METRICS_TIMEOUT": "6"}, 10, 6.0),
    ],
)
def test_otlp_exporter_timeout_follows_role_and_spec_vars(
    monkeypatch: pytest.MonkeyPatch,
    client: bool,
    env_vars: dict[str, str],
    expected_span: float,
    expected_metric: float,
) -> None:
    from opentelemetry.exporter.otlp.proto.grpc import metric_exporter, trace_exporter

    span_timeouts: list[float] = []
    metric_timeouts: list[float] = []

    class _SpanRecorder(trace_exporter.OTLPSpanExporter):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            span_timeouts.append(self._timeout)

    class _MetricRecorder(metric_exporter.OTLPMetricExporter):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            metric_timeouts.append(self._timeout)

    monkeypatch.setattr(trace_exporter, "OTLPSpanExporter", _SpanRecorder)
    monkeypatch.setattr(metric_exporter, "OTLPMetricExporter", _MetricRecorder)
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "otlp")
    monkeypatch.setenv("OTEL_METRICS_EXPORTER", "otlp")
    for var in (
        "OTEL_EXPORTER_OTLP_TIMEOUT",
        "OTEL_EXPORTER_OTLP_TRACES_TIMEOUT",
        "OTEL_EXPORTER_OTLP_METRICS_TIMEOUT",
    ):
        monkeypatch.delenv(var, raising=False)
    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)

    init_telemetry(
        service_name="phalanx-test",
        otlp_endpoint="http://127.0.0.1:1",
        client=client,
    )
    assert span_timeouts == [expected_span]
    assert metric_timeouts == [expected_metric]


def test_flush_telemetry_keeps_one_flush_in_flight_per_provider() -> None:
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    calls = 0

    class _BlockingMetricReader(InMemoryMetricReader):
        def force_flush(self, timeout_millis: float = 10_000) -> bool:
            nonlocal calls
            calls += 1
            started.set()
            release.wait(timeout=5.0)
            finished.set()
            return True

        def _receive_metrics(
            self, metrics_data: Any, timeout_millis: float = 10_000, **kwargs: Any
        ) -> None:
            pass

        def shutdown(self, timeout_millis: float = 30_000, **kwargs: Any) -> None:
            release.set()
            super().shutdown(timeout_millis=timeout_millis, **kwargs)

    reader = _BlockingMetricReader()
    init_telemetry(
        service_name="phalanx-test",
        span_exporter=InMemorySpanExporter(),
        metric_reader=reader,
    )

    baseline_threads = threading.active_count()
    peak_extra_threads = 0
    waits: list[float] = []
    try:
        for _ in range(10):
            t0 = time.monotonic()
            telemetry.flush_telemetry(timeout_millis=40)
            waits.append(time.monotonic() - t0)
            assert started.wait(timeout=1.0)
            peak_extra_threads = max(
                peak_extra_threads, threading.active_count() - baseline_threads
            )
        assert calls == 1
        assert peak_extra_threads <= 2
        assert all(w >= 0.03 for w in waits[1:])
    finally:
        release.set()

    assert finished.wait(timeout=2.0)
    # Wait briefly until the flush thread's finally cleanup finishes so a new pass starts one.
    deadline = time.monotonic() + 2.0
    while calls == 1 and time.monotonic() < deadline:
        telemetry.flush_telemetry(timeout_millis=200)
        time.sleep(0.01)
    assert calls >= 2
