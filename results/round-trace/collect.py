"""Save the spans and metric points a Phalanx run exports over OTLP as JSON lines.

A stand-in for a collector when the raw telemetry is wanted in a file. It listens on
localhost only and stops on Ctrl-C or SIGTERM:

    uv run --all-extras python results/round-trace/collect.py 4611 telemetry.jsonl
"""

import json
import signal
import sys
import threading
from concurrent import futures
from pathlib import Path
from typing import Any

import grpc
from google.protobuf.json_format import MessageToDict
from opentelemetry.proto.collector.metrics.v1 import metrics_service_pb2 as metrics_pb
from opentelemetry.proto.collector.metrics.v1 import metrics_service_pb2_grpc as metrics_grpc
from opentelemetry.proto.collector.trace.v1 import trace_service_pb2 as trace_pb
from opentelemetry.proto.collector.trace.v1 import trace_service_pb2_grpc as trace_grpc


class Sink:
    """Appends each export request to one file, in the order it arrives."""

    def __init__(self, path: Path) -> None:
        self._file = path.open("a")
        self._lock = threading.Lock()

    def write(self, request: Any) -> None:
        line = json.dumps(MessageToDict(request))
        with self._lock:
            self._file.write(line + "\n")
            self._file.flush()


class Traces(trace_grpc.TraceServiceServicer):
    def __init__(self, sink: Sink) -> None:
        self.sink = sink

    def Export(self, request: Any, context: Any) -> Any:  # noqa: N802 (the gRPC method's name)
        self.sink.write(request)
        return trace_pb.ExportTraceServiceResponse()


class Metrics(metrics_grpc.MetricsServiceServicer):
    def __init__(self, sink: Sink) -> None:
        self.sink = sink

    def Export(self, request: Any, context: Any) -> Any:  # noqa: N802 (the gRPC method's name)
        self.sink.write(request)
        return metrics_pb.ExportMetricsServiceResponse()


def main() -> None:
    port, path = sys.argv[1], Path(sys.argv[2])
    sink = Sink(path)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    trace_grpc.add_TraceServiceServicer_to_server(Traces(sink), server)
    metrics_grpc.add_MetricsServiceServicer_to_server(Metrics(sink), server)
    server.add_insecure_port(f"127.0.0.1:{port}")
    server.start()
    signal.signal(signal.SIGTERM, lambda *_: server.stop(grace=1))
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(grace=1).wait()


if __name__ == "__main__":
    main()
