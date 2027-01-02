"""Join one run's raw telemetry (collect.py) to its manifest: the record the site draws from.

    uv run python results/round-trace/condense.py telemetry.jsonl runs/run-<stamp>.json run.json

A span keeps its name, ids, times, status and attributes, unrounded. Its kind and links are
dropped, and of an event only the name is kept. Each client span also gets ``metrics``: the
``fl.client.examples`` and ``fl.client.loss`` its own process recorded while it was open.
"""

import base64
import json
import sys
from pathlib import Path
from typing import Any


def _value(value: dict[str, Any]) -> Any:
    kind, raw = next(iter(value.items()))
    return int(raw) if kind == "intValue" else raw


def _hex(encoded: str | None) -> str | None:
    """An id as trace viewers show it; protobuf's JSON writes the bytes as base64."""
    return base64.b64decode(encoded).hex() if encoded else None


def _attributes(item: dict[str, Any]) -> dict[str, Any]:
    return {a["key"]: _value(a["value"]) for a in item.get("attributes", [])}


def read(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Every span, and every client metric point with the process that recorded it."""
    spans: list[dict[str, Any]] = []
    points: list[dict[str, Any]] = []
    for line in path.read_text().splitlines():
        request = json.loads(line)
        for resource in request.get("resourceSpans", []):
            process = _attributes(resource["resource"])["service.instance.id"]
            for scope in resource["scopeSpans"]:
                spans += [
                    {
                        "name": s["name"],
                        "trace_id": _hex(s["traceId"]),
                        "span_id": _hex(s["spanId"]),
                        "parent_span_id": _hex(s.get("parentSpanId")),
                        "start_ns": int(s["startTimeUnixNano"]),
                        "end_ns": int(s["endTimeUnixNano"]),
                        "process": process,
                        "status": s.get("status", {}),
                        "events": [e["name"] for e in s.get("events", [])],
                        "attributes": _attributes(s),
                    }
                    for s in scope["spans"]
                ]
        for resource in request.get("resourceMetrics", []):
            process = _attributes(resource["resource"])["service.instance.id"]
            for scope in resource["scopeMetrics"]:
                for metric in scope["metrics"]:
                    if not metric["name"].startswith("fl.client."):
                        continue
                    data = metric.get("gauge") or metric["sum"]
                    points += [
                        {
                            "name": metric["name"],
                            "process": process,
                            "time_ns": int(p["timeUnixNano"]),
                            "value": p["asDouble"] if "asDouble" in p else int(p["asInt"]),
                            **_attributes(p),
                        }
                        for p in data["dataPoints"]
                    ]
    return sorted(spans, key=lambda s: s["start_ns"]), sorted(points, key=lambda p: p["time_ns"])


def client_metrics(span: dict[str, Any], points: list[dict[str, Any]]) -> dict[str, Any]:
    """What the span's process reported for this partition and phase, first after it ended.

    The examples counter is cumulative over a process, so one pass is the rise since the
    last value the same process reported before the span opened.
    """
    mine = [
        p
        for p in points
        if p["process"] == span["process"]
        and p["fl.partition_id"] == span["attributes"]["fl.partition_id"]
        and p["fl.phase"] == span["attributes"]["fl.phase"]
    ]

    def first_after(name: str) -> Any:
        return next(p["value"] for p in mine if p["name"] == name and p["time_ns"] > span["end_ns"])

    before = [
        p["value"]
        for p in mine
        if p["name"] == "fl.client.examples" and p["time_ns"] < span["start_ns"]
    ]
    return {
        "fl.client.examples": first_after("fl.client.examples") - (before[-1] if before else 0),
        "fl.client.loss": first_after("fl.client.loss"),
    }


def main() -> None:
    telemetry, manifest, out = map(Path, sys.argv[1:4])
    run = json.loads(manifest.read_text())
    spans, points = read(telemetry)
    for span in spans:
        if span["name"].startswith("fl.client."):
            span["metrics"] = client_metrics(span, points)
    out.write_text(json.dumps({**run, "spans": spans}, indent=1) + "\n")


if __name__ == "__main__":
    main()
