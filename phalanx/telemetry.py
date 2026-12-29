"""OTel-native FL observability: round/client spans + FL metrics.

The server's ``ObservableMixin`` opens a span per FL round and records aggregated
loss/accuracy/participation; clients open a span per local train/evaluate pass. Spans and
metrics go to an OTLP endpoint (``OTEL_EXPORTER_OTLP_ENDPOINT``), the console, or the
in-memory exporters tests inject.

Providers are kept module-local (not on the OTel globals) so tests can shut down and
re-initialise between cases without the "Overriding current provider is not allowed"
warning; within a process, ``init_telemetry`` sets up once (thread-safe).
"""

from __future__ import annotations

import atexit
import os
import threading
import time
import warnings
from collections.abc import Generator
from contextlib import contextmanager, suppress
from typing import Any

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import MetricReader, PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SimpleSpanProcessor,
    SpanExporter,
)
from opentelemetry.trace import set_span_in_context
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

_DEFAULT_SERVICE = "phalanx-fl"
_DEFAULT_FLUSH_TIMEOUT_MS = 500
_DEFAULT_CLIENT_OTLP_TIMEOUT_S = 0.5
_OTLP_TIMEOUT_VARS = (
    "OTEL_EXPORTER_OTLP_TIMEOUT",
    "OTEL_EXPORTER_OTLP_TRACES_TIMEOUT",
    "OTEL_EXPORTER_OTLP_METRICS_TIMEOUT",
)

# Doubling buckets, as semconv's GenAI durations use: rounds run from seconds on a GPU to
# tens of minutes with a full global evaluation on CPU.
_ROUND_DURATION_BUCKETS = [float(2**k) for k in range(0, 14)]  # 1 s .. 8192 s
# From an evaluate reply's few metrics (tens of bytes) to LoRA payloads of hundreds of MiB.
_MESSAGE_SIZE_BUCKETS = [float(2**k) for k in range(4, 31)]  # 16 B .. 1 GiB

_init_lock = threading.Lock()
_flush_lock = threading.Lock()
_initialized = False
_active_config: tuple[str, tuple[str, ...], tuple[str, ...], str | None] | None = None
_warned_reinit: set[tuple[str, tuple[str, ...], tuple[str, ...], str | None]] = set()
_tracer: Any = None
_meter: Any = None
_instruments: dict[str, Any] = {}
_providers: list[Any] = []  # tracer + meter providers, flushed on shutdown
_flush_threads: dict[Any, threading.Thread] = {}  # by provider, while its flush runs
_flush_again: set[Any] = set()  # providers a pass asked to flush during a running flush
_atexit_registered = False
_propagator = TraceContextTextMapPropagator()  # W3C trace-context across the FL boundary


_EXPORTERS = ("otlp", "console", "none")


def _exporters(variable: str) -> frozenset[str]:
    """The exporters the spec's ``OTEL_<SIGNAL>_EXPORTER`` lists; ``otlp`` when unset or empty.

    The value is a comma-separated list, so ``otlp,console`` exports both ways. ``none``
    turns a signal off, e.g. metrics for a traces-only backend such as Jaeger. An
    unsupported entry warns and is skipped, as the spec advises.
    """
    listed = [v.strip().lower() for v in (os.getenv(variable) or "").split(",") if v.strip()]
    unsupported = [v for v in listed if v not in _EXPORTERS]
    if unsupported:
        warnings.warn(f"{variable}: {unsupported} not among {_EXPORTERS}; skipped", stacklevel=3)
    chosen = {v for v in listed if v in _EXPORTERS} if listed else {"otlp"}
    return frozenset() if "none" in chosen else frozenset(chosen)


def init_telemetry(
    *,
    service_name: str = _DEFAULT_SERVICE,
    span_exporter: SpanExporter | None = None,
    metric_reader: MetricReader | None = None,
    otlp_endpoint: str | None = None,
    client: bool = False,
) -> None:
    """Configure tracing + metrics once per process (thread-safe).

    Tests inject ``span_exporter`` / ``metric_reader`` (in-memory). Otherwise each signal
    follows the spec's ``OTEL_TRACES_EXPORTER`` / ``OTEL_METRICS_EXPORTER`` (see
    ``_exporters``), and OTLP exports only when ``OTEL_EXPORTER_OTLP_ENDPOINT`` (or
    ``otlp_endpoint``) is set: with neither, telemetry is recorded but not exported.

    By default (``client=False``, used by the server), OTLP exporters use OpenTelemetry's
    timeout settings (``OTEL_EXPORTER_OTLP_TRACES_TIMEOUT``,
    ``OTEL_EXPORTER_OTLP_METRICS_TIMEOUT``, ``OTEL_EXPORTER_OTLP_TIMEOUT``, or 10 s) so
    exporter retries work across transient outages or slow TLS collectors. Client passes
    (``client=True``) default the exporter timeout to 0.5 s when none of those three
    variables is set, keeping worker exit fast when a collector stops answering. That limit
    also drops what a slower collector has not confirmed in 0.5 s, so a client far from its
    collector should set ``OTEL_EXPORTER_OTLP_TIMEOUT``.
    """
    global _tracer, _meter, _instruments, _atexit_registered, _initialized, _active_config

    with _init_lock:
        endpoint = otlp_endpoint or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
        traces = frozenset() if span_exporter is not None else _exporters("OTEL_TRACES_EXPORTER")
        metrics = frozenset() if metric_reader is not None else _exporters("OTEL_METRICS_EXPORTER")
        trace_key = (
            ("injected",) if span_exporter is not None else (tuple(sorted(traces)) or ("none",))
        )
        metric_key = (
            ("injected",) if metric_reader is not None else (tuple(sorted(metrics)) or ("none",))
        )
        requested = (service_name, trace_key, metric_key, endpoint)
        if _initialized:
            if (
                _active_config is not None
                and requested != _active_config
                and requested not in _warned_reinit
            ):
                _warned_reinit.add(requested)
                act_svc, act_tr, act_mt, act_ep = _active_config
                warnings.warn(
                    f"init_telemetry ignored: active (service_name={act_svc!r}, "
                    f"traces={','.join(act_tr)}, metrics={','.join(act_mt)}, "
                    f"endpoint={act_ep!r}) differs from requested "
                    f"(service_name={service_name!r}, traces={','.join(trace_key)}, "
                    f"metrics={','.join(metric_key)}, endpoint={endpoint!r})",
                    stacklevel=2,
                )
            return

        resource = Resource.create({"service.name": service_name})

        # shutdown_on_exit=False: we own shutdown via shutdown_telemetry (explicit + our
        # exit hooks), so the providers don't also self-register a double-fire atexit.
        tracer_provider = TracerProvider(resource=resource, shutdown_on_exit=False)
        if span_exporter is not None:
            tracer_provider.add_span_processor(SimpleSpanProcessor(span_exporter))
        if "console" in traces:
            from opentelemetry.sdk.trace.export import ConsoleSpanExporter

            tracer_provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        otlp_timeout = (
            _DEFAULT_CLIENT_OTLP_TIMEOUT_S
            if client and not any(os.getenv(var) for var in _OTLP_TIMEOUT_VARS)
            else None
        )
        if "otlp" in traces and endpoint:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter,
            )

            tracer_provider.add_span_processor(
                BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, timeout=otlp_timeout))
            )
        _tracer = tracer_provider.get_tracer("phalanx")

        readers: list[MetricReader] = []
        if metric_reader is not None:
            readers.append(metric_reader)
        if "console" in metrics:
            from opentelemetry.sdk.metrics.export import ConsoleMetricExporter

            readers.append(PeriodicExportingMetricReader(ConsoleMetricExporter()))
        if "otlp" in metrics and endpoint:
            from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import (
                OTLPMetricExporter,
            )

            readers.append(
                PeriodicExportingMetricReader(
                    OTLPMetricExporter(endpoint=endpoint, timeout=otlp_timeout)
                )
            )
        meter_provider = MeterProvider(
            resource=resource, metric_readers=readers, shutdown_on_exit=False
        )
        _meter = meter_provider.get_meter("phalanx")

        # Metrics carry ``fl.round`` as an attribute, so each round is its own series; the
        # count is bounded by num-server-rounds, far below the SDK's per-metric limit.
        _instruments = {
            "round_loss": _meter.create_gauge("fl.round.loss", unit="1"),
            "round_accuracy": _meter.create_gauge("fl.round.accuracy", unit="1"),
            "round_train_clients": _meter.create_gauge("fl.round.train_clients", unit="{client}"),
            "round_evaluate_clients": _meter.create_gauge(
                "fl.round.evaluate_clients", unit="{client}"
            ),
            "round_train_ess": _meter.create_gauge("fl.round.train_ess", unit="{client}"),
            "round_evaluate_ess": _meter.create_gauge("fl.round.evaluate_ess", unit="{client}"),
            "round_failures": _meter.create_counter("fl.round.failures", unit="{failure}"),
            "round_global_loss": _meter.create_gauge("fl.round.global_loss", unit="1"),
            "round_global_accuracy": _meter.create_gauge("fl.round.global_accuracy", unit="1"),
            "round_duration": _meter.create_histogram(
                "fl.round.duration",
                unit="s",
                description="Wall time of a round, from configure_train to the end of its span.",
                explicit_bucket_boundaries_advisory=_ROUND_DURATION_BUCKETS,
            ),
            "message_size": _meter.create_histogram(
                "fl.message.size",
                unit="By",
                description=(
                    "Record payload bytes of one message, as Flower's count_bytes counts them "
                    "(keys and array serialization metadata included). Not network bytes."
                ),
                explicit_bucket_boundaries_advisory=_MESSAGE_SIZE_BUCKETS,
            ),
            "client_examples": _meter.create_counter("fl.client.examples", unit="{example}"),
            "client_loss": _meter.create_gauge("fl.client.loss", unit="1"),
        }

        # Track the providers so buffered spans/metrics get flushed on exit. The OTLP
        # BatchSpanProcessor + PeriodicExportingMetricReader buffer, so without this the
        # tail of a run can be lost when the ServerApp/ClientApp process exits.
        _providers[:] = [tracer_provider, meter_provider]
        if not _atexit_registered:
            atexit.register(shutdown_telemetry)
            _atexit_registered = True
        _active_config = requested
        _initialized = True


def _flush_until_current(provider: Any, timeout_millis: int) -> None:
    """Flush ``provider``, and once more for each time a pass asked while a flush ran."""
    while True:
        with suppress(Exception):
            provider.force_flush(timeout_millis=timeout_millis)
        with _flush_lock:
            if provider not in _flush_again:
                del _flush_threads[provider]
                return
            _flush_again.remove(provider)


def flush_telemetry(*, timeout_millis: int = _DEFAULT_FLUSH_TIMEOUT_MS) -> None:
    """Force-flush buffered spans and metrics, waiting at most ``timeout_millis``.

    Called after each client pass because simulation backends may kill worker processes
    before exit hooks run. Each provider has at most one flush thread. A pass that finds it
    running asks it to flush once more, since a running flush may already have collected its
    metrics, and waits for it within the same limit.
    """
    with _init_lock:
        providers = list(_providers)
    if not providers or timeout_millis <= 0:
        return
    deadline = time.monotonic() + timeout_millis / 1000.0
    threads: list[threading.Thread] = []
    with _flush_lock:
        for provider in providers:
            thread = _flush_threads.get(provider)
            if thread is not None:
                _flush_again.add(provider)
            else:
                thread = threading.Thread(
                    target=_flush_until_current, args=(provider, timeout_millis), daemon=True
                )
                thread.start()
                _flush_threads[provider] = thread
            threads.append(thread)
    for thread in threads:
        thread.join(timeout=max(0.0, deadline - time.monotonic()))


def shutdown_telemetry() -> None:
    """Flush and shut down the tracer/meter providers (idempotent).

    Called automatically at process exit and explicitly by the ServerApp so the
    final round's OTLP spans/metrics are exported rather than dropped from the buffer.
    """
    global _initialized, _active_config, _tracer, _meter, _instruments
    with _init_lock:
        providers = list(_providers)
        _providers.clear()
        _warned_reinit.clear()
        _active_config = None
        _initialized = False
        _tracer = None
        _meter = None
        _instruments = {}
    for provider in providers:
        with suppress(Exception):  # shutdown is best-effort; never raise on process exit
            provider.shutdown()


def _ensure_init() -> None:
    if not _initialized:
        init_telemetry()


@contextmanager
def round_span(rnd: int) -> Generator[Any]:
    """Server-side span covering one FL round (scoped; caller ends it on block exit)."""
    _ensure_init()
    with _tracer.start_as_current_span("fl.round", attributes={"fl.round": rnd}) as span:
        yield span


def start_round_span(rnd: int) -> Any:
    """Start a manual (non-current) round span; the caller must ``end()`` it.

    The strategy keeps one span open across a whole round so its context can be
    propagated to the clients (see ``traceparent_for``).
    """
    _ensure_init()
    return _tracer.start_span("fl.round", attributes={"fl.round": rnd})


@contextmanager
def client_span(
    *, rnd: int, partition_id: int, phase: str, parent: Any | None = None
) -> Generator[Any]:
    """Client-side span covering one local train/evaluate pass.

    When ``parent`` (from ``context_from_traceparent``) is given, the span becomes a
    child of the server's round span — one distributed trace per FL round.
    """
    _ensure_init()
    attrs = {"fl.round": rnd, "fl.partition_id": partition_id, "fl.phase": phase}
    with _tracer.start_as_current_span(
        f"fl.client.{phase}", context=parent, attributes=attrs
    ) as span:
        try:
            yield span
        except Exception as exc:
            # The SDK records the exception and sets ERROR; semconv also wants error.type,
            # the exception's fully qualified class name.
            span.set_attribute("error.type", f"{type(exc).__module__}.{type(exc).__qualname__}")
            raise


def traceparent_for(span: Any) -> str:
    """The W3C ``traceparent`` string for ``span``, to carry in a flwr ConfigRecord."""
    carrier: dict[str, str] = {}
    _propagator.inject(carrier, context=set_span_in_context(span))
    return carrier.get("traceparent", "")


def context_from_traceparent(traceparent: str) -> Any:
    """Rebuild a parent context from a ``traceparent`` produced by ``traceparent_for``."""
    return _propagator.extract({"traceparent": traceparent})


def record_round_metrics(
    *,
    rnd: int,
    loss: float,
    accuracy: float,
    train_clients: int,
    evaluate_clients: int = 0,
    train_ess: float = float("nan"),
    evaluate_ess: float = float("nan"),
) -> None:
    """Record aggregated server-round metrics (loss, accuracy, participation, ESS)."""
    _ensure_init()
    attrs = {"fl.round": rnd}
    _instruments["round_loss"].set(loss, attributes=attrs)
    _instruments["round_accuracy"].set(accuracy, attributes=attrs)
    _instruments["round_train_clients"].set(train_clients, attributes=attrs)
    _instruments["round_evaluate_clients"].set(evaluate_clients, attributes=attrs)
    _instruments["round_train_ess"].set(train_ess, attributes=attrs)
    _instruments["round_evaluate_ess"].set(evaluate_ess, attributes=attrs)


def record_global_metrics(*, rnd: int, loss: float, accuracy: float) -> None:
    """Record the aggregated adapters' loss/accuracy on the global test set.

    Round 0 is the initial adapters, before any training.
    """
    _ensure_init()
    attrs = {"fl.round": rnd}
    _instruments["round_global_loss"].set(loss, attributes=attrs)
    _instruments["round_global_accuracy"].set(accuracy, attributes=attrs)


def record_failures(*, rnd: int, message_type: str, error_type: str, count: int) -> None:
    """Count one round's failed or missing client replies of one ``error.type``."""
    _ensure_init()
    attrs = {"fl.round": rnd, "fl.message.type": message_type, "error.type": error_type}
    _instruments["round_failures"].add(count, attributes=attrs)


def record_round_duration(*, rnd: int, seconds: float, error_type: str | None = None) -> None:
    """Record one round's wall time; ``error_type`` is set only when the round failed."""
    _ensure_init()
    attrs: dict[str, str | int] = {"fl.round": rnd}
    if error_type is not None:
        attrs["error.type"] = error_type
    _instruments["round_duration"].record(seconds, attributes=attrs)


def record_message_size(*, nbytes: int, message_type: str, direction: str) -> None:
    """Record one message's payload bytes; ``direction`` is server_to_client or client_to_server."""
    _ensure_init()
    _instruments["message_size"].record(
        nbytes, attributes={"fl.message.type": message_type, "fl.message.direction": direction}
    )


def record_client_metrics(*, partition_id: int, phase: str, num_examples: int, loss: float) -> None:
    """Record per-client local metrics (sample count, local loss) for one phase."""
    _ensure_init()
    attrs = {"fl.partition_id": partition_id, "fl.phase": phase}
    _instruments["client_examples"].add(num_examples, attributes=attrs)
    _instruments["client_loss"].set(loss, attributes=attrs)
