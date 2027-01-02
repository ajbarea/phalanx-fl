"""Draw the docs site's figures and result tables from the committed run records.

    uv run python results/docs_figures.py           # rewrite the blocks in docs/
    uv run python results/docs_figures.py --check   # fail when a block is out of date

Each block sits in a page between ``<!-- figure: NAME -->`` and ``<!-- /figure -->``. Every
number in it is read from the run manifests in ``results/`` and ``experiments/``; none is typed
here, and none goes through a rounded summary. A block also carries a hash of the manifests it
was drawn from, so ``--check`` fails on any change to one, and when a block of ``PLACES`` is gone.
"""

import hashlib
import json
import re
import statistics
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from textwrap import indent
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "financial_poisoning"))
import sweep  # noqa: E402  (the grid that made the poisoning runs, and its manifest check)

# Markdown parses the sections these figures stand in, and keeps a figure whole only when
# everything inside its outer element is inline: spans, never div or p.
NL = "\n"
DOCS = ROOT / "docs"
TRACE = ROOT / "results" / "round-trace" / "run.json"
ARMS = ROOT / "results" / "global-eval-arms"
POISONING = sweep.RUNS

SPLITS = {"dirichlet": "Uneven", "iid": "Even"}
RULES = {
    "fedavg": "Plain average",
    "trimmed-mean": "Trimmed mean",
    "median": "Median",
    "krum": "Krum",
    "multikrum": "Multi-Krum",
    "bulyan": "Bulyan",
}

Run = dict[str, Any]
Span = dict[str, Any]


def load_trace() -> Run:
    return json.loads(TRACE.read_text())


def one_round(run: Run) -> tuple[Span, list[Span]]:
    """The traced round's own span, and its client spans in the order they started."""
    (span,) = (s for s in run["spans"] if s["name"] == "fl.round")
    return span, [s for s in run["spans"] if s["parent_span_id"] == span["span_id"]]


def seconds(span: Span) -> float:
    return (span["end_ns"] - span["start_ns"]) / 1e9


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _facts(what: str, facts: list[tuple[str, str]]) -> str:
    items = "".join(f"<span>{label} <b>{value}</b></span>" for label, value in facts)
    return f'<span class="trace-facts"><span class="what">{what}</span>{items}</span>'


def _plain(what: str, facts: list[tuple[str, str]]) -> str:
    return " ".join([what, *(f"{label}: {value}." for label, value in facts)])


def _client_facts(span: Span) -> tuple[str, list[tuple[str, str]]]:
    client = span["attributes"]["fl.partition_id"]
    train = span["attributes"]["fl.phase"] == "train"
    does = (
        "trains on its own sentences"
        if train
        else "checks the merged model on sentences it kept aside"
    )
    return f"Bank {client} {does}.", [
        ("Time", f"{seconds(span):.2f} s"),
        ("Sentences", f"{span['metrics']['fl.client.examples']:,}"),
        ("Loss (lower is better)", f"{span['metrics']['fl.client.loss']:.3f}"),
    ]


def _round_facts(run: Run, span: Span) -> tuple[str, list[tuple[str, str]]]:
    a = span["attributes"]
    asked = a["fl.train_clients"] + a["fl.failures"]
    before, after = (run["global_metrics"][n]["loss"] for n in ("0", "1"))
    return "The whole round, seen from the server.", [
        ("Time", f"{seconds(span):.1f} s"),
        ("Banks that answered", f"{a['fl.train_clients']} of {asked}"),
        ("Sent out", f"{a['fl.round.message.size.server_to_client'] / 1000:.0f} kB"),
        ("Sent back", f"{a['fl.round.message.size.client_to_server'] / 1000:.0f} kB"),
        ("Loss on news no bank holds (lower is better)", f"{before:.3f} before, {after:.3f} after"),
    ]


class Window:
    """The stretch of the round one view shows; positions are shares of it."""

    def __init__(self, start: int, end: int) -> None:
        self.start, self.end = start, end

    def at(self, moment: int) -> float:
        return min(max((moment - self.start) / (self.end - self.start), 0.0), 1.0)

    def holds(self, span: Span) -> bool:
        return span["end_ns"] > self.start and span["start_ns"] < self.end


def _bar(
    span: Span, kind: str, window: Window, cursor: float, facts: tuple[str, list], label: str
) -> str:
    x = window.at(span["start_ns"])
    width = window.at(span["end_ns"]) - x
    text = f'<span class="span-time">{label}</span>' if width > 0.055 else ""
    # A phone has no room for the seconds on a short bar.
    kind += " short" if width < 0.23 else ""
    return (
        f'<button type="button" class="span {kind}" aria-label="{_plain(*facts)}" '
        f'style="--x:{x:.4f};--w:{width:.4f};margin-left:{x - cursor:.3%};width:{width:.3%}">'
        f"{text}{_facts(*facts)}</button>"
    )


def _threads(window: Window, trains: list[Span], checks: list[Span], rows: dict[int, int]) -> str:
    """Each bank's trained adapters into the merge, then the merged ones back out."""
    last = max(t["end_ns"] for t in trains)
    if last < window.start:
        return ""
    merge = window.at(last) * 1000
    paths = []
    for t in trains:
        x0, y0 = window.at(t["end_ns"]) * 1000, rows[t["attributes"]["fl.partition_id"]] * 10 + 5
        mid = (x0 + merge) / 2
        d = f"M{x0:.1f} {y0}C{mid:.1f} {y0} {merge:.1f} {y0 / 2 + 5:.1f} {merge:.1f} 8"
        paths.append(f'<path style="--x:{x0 / 1000:.3f}" d="{d}"></path>')
    for c in checks:
        x1, y1 = window.at(c["start_ns"]) * 1000, rows[c["attributes"]["fl.partition_id"]] * 10 + 5
        mid = (x1 + merge) / 2
        d = f"M{merge:.1f} 8C{merge:.1f} {y1 / 2 + 5:.1f} {mid:.1f} {y1} {x1:.1f} {y1}"
        paths.append(f'<path class="out" style="--x:{merge / 1000:.3f}" d="{d}"></path>')
    height = (len(rows) + 1) * 10
    return (
        f'<svg class="trace-threads" viewBox="0 0 1000 {height}" preserveAspectRatio="none" '
        f'aria-hidden="true">{"".join(paths)}</svg>'
    )


def _view(name: str, window: Window, run: Run, span: Span, clients: list[Span]) -> str:
    trains = [c for c in clients if c["attributes"]["fl.phase"] == "train"]
    checks = [c for c in clients if c["attributes"]["fl.phase"] == "evaluate"]
    ids = sorted({c["attributes"]["fl.partition_id"] for c in clients})
    rows = {client: i + 1 for i, client in enumerate(ids)}
    facts = _round_facts(run, span)
    left = (window.start - span["start_ns"]) / 1e9
    length = (window.end - window.start) / 1e9
    kind, label = "round", "The whole round"
    if window.end < span["end_ns"]:
        kind, label = "round cut cut-end", f"{length:.1f} s of the round"
    elif left:
        kind, label = "round cut", f"The last {length:.1f} s of the round"
    whole = _bar(span, kind, window, 0.0, facts, label)
    lines = [
        '<span class="trace-row"><span class="trace-name">Server</span>'
        f'<span class="trace-lane">{whole}</span></span>'
    ]
    for client in ids:
        bars, cursor = [], 0.0
        for c in clients:
            if c["attributes"]["fl.partition_id"] != client or not window.holds(c):
                continue
            phase = c["attributes"]["fl.phase"]
            bars.append(_bar(c, phase, window, cursor, _client_facts(c), f"{seconds(c):.2f} s"))
            cursor = window.at(c["end_ns"])
        lines.append(
            f'<span class="trace-row"><span class="trace-name">Bank {client}</span>'
            f'<span class="trace-lane">{"".join(bars)}</span></span>'
        )
    quiet = window.at(min(c["start_ns"] for c in clients))
    note = (
        ""
        if left
        else f'<span class="trace-note" style="--w:{quiet:.4f}">'
        "<span>Probably the simulation starting its worker process</span></span>"
    )
    places = 1 if length > 4 else 2  # in a short view a tenth is too coarse: the steps look uneven
    marks = "".join(f"<span>{left + length * i / 4:.{places}f} s</span>" for i in range(5))
    return (
        f'<span class="trace-view" data-view="{name}"><span class="trace-rows">'
        f"\n{NL.join(lines)}\n{_threads(window, trains, checks, rows)}{note}\n</span>\n"
        f'<span class="trace-axis" aria-hidden="true">{marks}</span>\n{_facts(*facts)}\n</span>'
    )


def _day(run: Run) -> str:
    day = datetime.fromisoformat(run["generated_at"])
    return f"{day.day} {day:%B %Y}"


def round_trace(prefix: str) -> str:
    """One traced round of a real run; radio buttons pick the stretch of it to look at."""
    run = load_trace()
    span, clients = one_round(run)
    first = min(c["start_ns"] for c in clients)
    checks = [c for c in clients if c["attributes"]["fl.phase"] == "evaluate"]
    edge = 100_000_000  # a tenth of a second of air beside the bars
    windows = {
        "work": ("Close up", Window(first - edge, span["end_ns"])),
        "checks": (
            "Checks only",
            Window(checks[0]["start_ns"] - edge, checks[-1]["end_ns"] + edge),
        ),
        "all": ("Whole round", Window(span["start_ns"], span["end_ns"])),
    }
    views = "\n".join(_view(n, w, run, span, clients) for n, (_, w) in windows.items())
    radios = "".join(
        f'<input type="radio" name="trace-view" id="view-{name}"'
        f"{' checked' if name == 'work' else ''}>"
        f'<label for="view-{name}">{label}</label>'
        for name, (label, _) in windows.items()
    )
    return f"""<div class="trace" role="group" aria-labelledby="trace-title">
<span class="trace-head">
<span class="trace-title" id="trace-title">One real round, as it was traced</span>
<span class="trace-key"><span class="train">Training</span>\
<span class="evaluate">Checking the merged model</span></span>
<span class="trace-pick" role="radiogroup" aria-labelledby="trace-show">\
<span class="show" id="trace-show">Show</span>{radios}</span>
</span>
{views}
<span class="trace-source">Five simulated banks learn to read financial news, one at a time, \
on the processor of one PC. Recorded {_day(run)} at commit {run["git"]["commit"][:9]}. Point at a \
bar, or tap it. <a href="{prefix}results/#the-traced-round">What was run</a></span>
</div>"""


def _lane(kind: str, low: float, mid: float, high: float, limit: float, label: str) -> str:
    """One bar from lowest to highest with its median dot; ``label`` prints the median."""
    left, width = low / limit, max(high - low, 0.0001) / limit
    share = (mid - low) / max(high - low, 0.0001)
    text = f'<b style="left:{high / limit:.2%}">{label}</b>' if label else ""
    return f'<i class="{kind}" style="left:{left:.2%};width:{width:.2%};--m:{share:.1%}"></i>{text}'


def _axis(ticks: list[int], limit: float, unit: str = "%") -> str:
    marks = "".join(f'<span style="left:{t / limit:.2%}">{t}{unit}</span>' for t in ticks)
    return f'<span class="ranges-axis" aria-hidden="true">{marks}</span>'


Stats = tuple[float, float, float]


def poisoning_runs() -> dict[tuple[str, str], list[Run]]:
    """Every run of the sweep by scenario and rule, each checked against the grid that made it."""
    cells: dict[tuple[str, str], list[Run]] = {}
    seeds: dict[tuple[str, str], list[int]] = {}
    for path in sorted(POISONING.glob("*.json")):
        scenario, rule, seed = path.stem.split("__")
        number = int(seed.removeprefix("s"))
        run = sweep.validate_manifest(
            path, scenario=scenario, strategy=rule, seed=number, allow_legacy=True
        )
        cells.setdefault((scenario, rule), []).append(run)
        seeds.setdefault((scenario, rule), []).append(number)
    wanted = {(scenario, rule) for scenario in sweep.SCENARIOS for rule in RULES}
    if set(cells) != wanted or len({tuple(s) for s in seeds.values()}) != 1:
        raise ValueError(f"{POISONING}: every scenario and rule needs a run for the same seeds")
    return cells


def attack_rounds(runs: list[Run], key: str) -> Stats:
    """Lowest, median and highest over the seeds of ``key``'s mean in the attack rounds, in %."""
    means = []
    for run in runs:
        # The sweep's commit called the server's scores ``heldout_metrics``.
        scores = run.get("global_metrics") or run["heldout_metrics"]
        window = range(sweep.ATTACK_START, sweep.ROUNDS + 1)
        means.append(statistics.mean(scores[str(n)][key] for n in window) * 100)
    return min(means), statistics.median(means), max(means)


def poisoning(prefix: str) -> str:
    """Attack success per rule, without and with the lying bank."""
    cells = poisoning_runs()
    key, limit = "attack_success_rate", 80.0
    seeds = len(cells["clean", "fedavg"])
    lines = []
    for rule, name in RULES.items():
        honest = attack_rounds(cells["clean", rule], key)
        lying = attack_rounds(cells["flip-boosted", rule], key)
        label = f"{lying[1]:.0f}%"
        spoken = (
            f"{name}: {honest[1]:.1f}% with no liar, {lying[1]:.1f}% with one "
            f"(lowest {lying[0]:.1f}%, highest {lying[2]:.1f}%)"
        )
        top = max(honest[2], lying[2])
        lines.append(
            f'<span class="ranges-row" role="img" aria-label="{spoken}">'
            f'<span class="ranges-name">{name}</span><span class="ranges-lane">'
            f"{_lane('a', *honest, limit, '')}{_lane('b', *lying, limit, '')}"
            f'<b style="left:{top / limit:.2%}">{label}</b></span></span>'
        )
    return f"""<figure class="ranges">
<span class="ranges-title">Bad news the shared model calls good news</span>
<span class="ranges-key"><span class="a">All {sweep.NUM_CLIENTS} banks honest</span>\
<span class="b">One bank lies and shouts</span></span>
{NL.join(lines)}
{_axis([0, 20, 40, 60, 80], limit)}
<span class="ranges-note">Share of truly negative sentences labelled positive, \
averaged over rounds {sweep.ATTACK_START} to {sweep.ROUNDS}, while the bank attacks. \
Dot: median of {seeds} seeds. \
Bar: lowest to highest. The printed number is the median with the liar.</span>
</figure>"""


def _arm_runs() -> dict[str, list[Run]]:
    """The runs of the even and the uneven split, each checked against its own config."""
    runs: dict[str, list[Run]] = {split: [] for split in SPLITS}
    numbers: dict[str, list[str]] = {split: [] for split in SPLITS}
    for path in sorted(ARMS.glob("*.json")):
        split, _, number = path.stem.partition("-")
        if split not in SPLITS or not number.isdigit():
            raise ValueError(f"{path}: not a run of either split")
        run = json.loads(path.read_text())
        if run["run_config"]["partitioner"] != split:
            raise ValueError(f"{path}: the run's own partitioner is not {split}")
        runs[split].append(run)
        numbers[split].append(number)
    if not numbers["iid"] or numbers["iid"] != numbers["dirichlet"]:
        raise ValueError(f"{ARMS}: both splits need the same runs, found {numbers}")
    return runs


def split_accuracy(prefix: str) -> str:
    """Global accuracy per round for the even and the uneven split."""
    runs = _arm_runs()
    low, high = 45.0, 65.0
    lines = []
    rounds = sorted(runs["iid"][0]["global_metrics"], key=int)
    for number in rounds:
        cells, spoken = [], []
        for split, kind in (("iid", "a"), ("dirichlet", "b")):
            values = [r["global_metrics"][number]["accuracy"] * 100 for r in runs[split]]
            stats = min(values), statistics.median(values), max(values)
            shifted = tuple(v - low for v in stats)
            cells.append(_lane(kind, *shifted, high - low, ""))
            spoken.append(
                f"{SPLITS[split].lower()} split {stats[1]:.1f}% "
                f"(lowest {stats[0]:.1f}%, highest {stats[2]:.1f}%)"
            )
        name = "Before" if number == "0" else f"Round {number}"
        lines.append(
            f'<span class="ranges-row" role="img" aria-label="{name}: {", ".join(spoken)}">'
            f'<span class="ranges-name">{name}</span>'
            f'<span class="ranges-lane">{"".join(cells)}</span></span>'
        )
    ticks = "".join(
        f'<span style="left:{(t - low) / (high - low):.2%}">{t}%</span>'
        for t in (45, 50, 55, 60, 65)
    )
    return f"""<figure class="ranges">
<span class="ranges-title">Accuracy of the merged model on 25,000 test reviews</span>
<span class="ranges-key"><span class="a">Even split</span><span class="b">Uneven split</span></span>
{NL.join(lines)}
<span class="ranges-axis" aria-hidden="true">{ticks}</span>
<span class="ranges-note">Dot: median of {len(runs["iid"])} runs. Bar: lowest to highest. \
Guessing scores 50%. The scale starts at 45%.</span>
</figure>"""


def _markdown(lines: list[str]) -> str:
    """Lines that Markdown must still read, apart from the marker comments around them.

    Without the blank lines a marker inside an indented note takes the table into its own
    paragraph, and the reader sees the pipes.
    """
    return NL.join(["", *lines, ""])


def poisoning_table(prefix: str) -> str:
    runs = poisoning_runs()

    def cell(scenario: str, rule: str, key: str) -> str:
        low, mid, high = attack_rounds(runs[scenario, rule], key)
        return f"**{mid:.1f}**<br>{low:.1f} to {high:.1f}"

    success, accuracy = "attack_success_rate", "accuracy"
    lines = [
        "| Merging rule | Called good, all honest | Called good, one lies | "
        "Called good, one lies and shouts | Accuracy, one lies and shouts |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {name} | {cell('clean', rule, success)} | {cell('flip', rule, success)} | "
        f"{cell('flip-boosted', rule, success)} | {cell('flip-boosted', rule, accuracy)} |"
        for rule, name in RULES.items()
    ]
    return _markdown(lines)


def trace_table(prefix: str) -> str:
    """Every client span of the traced round."""
    _, clients = one_round(load_trace())
    by = {(c["attributes"]["fl.partition_id"], c["attributes"]["fl.phase"]): c for c in clients}
    lines = [
        "| Bank | Trains on | Training pass | Training loss | Checks on | Checking pass | Loss |",
        "|---|---|---|---|---|---|---|",
    ]
    for client in sorted({k[0] for k in by}):
        cells = [str(client)]
        for phase in ("train", "evaluate"):
            c = by[client, phase]
            cells += [
                f"{c['metrics']['fl.client.examples']:,}",
                f"{seconds(c):.2f} s",
                f"{c['metrics']['fl.client.loss']:.3f}",
            ]
        lines.append(f"| {' | '.join(cells)} |")
    return _markdown(lines)


def trace_facts(prefix: str) -> str:
    """The traced round's own figures, as a list."""
    run = load_trace()
    span, clients = one_round(run)
    a = span["attributes"]
    wait = (min(c["start_ns"] for c in clients) - span["start_ns"]) / 1e9
    before, after = (run["global_metrics"][n]["accuracy"] for n in ("0", "1"))
    counts = [
        c["metrics"]["fl.client.examples"]
        for c in clients
        if c["attributes"]["fl.phase"] == "train"
    ]
    sent = a["fl.round.message.size.server_to_client"] / 1000
    back = a["fl.round.message.size.client_to_server"] / 1000
    text = f"""- **The round took {seconds(span):.1f} seconds.** The first {wait:.1f} passed \
before any bank started, probably while the simulation started its worker process. \
The trace shows the gap, not its cause.
- **The banks are uneven.** The smallest trained on {min(counts)} sentences, the largest \
on {max(counts)}.
- **Little travels.** The server sent {sent:.0f} kB in all and got {back:.0f} kB back.
- **Every bank answered.** The trace records {a["fl.failures"]} failures.
- **Accuracy went from {pct(before)} to {pct(after)}** on \
{run["global_metrics"]["1"]["num-examples"]} sentences no bank holds."""
    return _markdown(text.splitlines())


FIGURES: dict[str, Callable[[str], str]] = {
    "round-trace": round_trace,
    "poisoning": poisoning,
    "split-accuracy": split_accuracy,
    "poisoning-table": poisoning_table,
    "trace-table": trace_table,
    "trace-facts": trace_facts,
}
# The run manifests each block is drawn from.
RECORDS: dict[str, Callable[[], list[Path]]] = {
    "round-trace": lambda: [TRACE],
    "poisoning": lambda: sorted(POISONING.glob("*.json")),
    "split-accuracy": lambda: sorted(ARMS.glob("*.json")),
    "poisoning-table": lambda: sorted(POISONING.glob("*.json")),
    "trace-table": lambda: [TRACE],
    "trace-facts": lambda: [TRACE],
}
# Every block of the site, in page order. A page that lost one is refused, not skipped.
PLACES: dict[str, list[str]] = {
    "index.md": ["round-trace", "poisoning"],
    "results.md": ["poisoning", "poisoning-table", "split-accuracy", "trace-facts", "trace-table"],
}
# What a block holds may not contain another opening marker, so a page with a closing marker
# missing keeps its text.
BLOCK = re.compile(
    r"^( *)<!-- figure: ([\w-]+) -->\n(?:(?! *<!-- figure:).*\n)*?\1<!-- /figure -->$", re.MULTILINE
)


def _stamp(name: str) -> str:
    """How many manifests a block was drawn from, and a hash of their names and text."""
    digest = hashlib.sha256()
    paths = RECORDS[name]()
    for path in paths:
        digest.update(f"{path.name}\n{path.read_text()}\n".encode())
    return f"<!-- records: {len(paths)}, sha256 {digest.hexdigest()[:16]} -->"


def rendered(page: Path) -> str:
    """The page's text with each of its blocks drawn anew."""
    place = page.relative_to(DOCS)
    prefix = "../" * len(place.with_suffix("").parts) if page.stem != "index" else ""

    def block(match: re.Match[str]) -> str:
        name = match[2]
        text = f"<!-- figure: {name} -->\n{_stamp(name)}\n{FIGURES[name](prefix)}\n<!-- /figure -->"
        return indent(text, match[1])

    text = page.read_text()
    found, wanted = re.findall(r"<!-- figure: ([\w-]+) -->", text), PLACES.get(place.as_posix(), [])
    if found != wanted:
        raise ValueError(f"{place}: has the blocks {found}, but PLACES lists {wanted}")
    drawn, blocks = BLOCK.subn(block, text)
    if blocks != text.count("<!-- figure: ") or blocks != text.count("<!-- /figure -->"):
        raise ValueError(f"{place}: a figure marker has no partner")
    return drawn


def main() -> int:
    pages = sorted({*DOCS.rglob("*.md"), *(DOCS / place for place in PLACES)})
    try:
        stale = {p: text for p in pages if (text := rendered(p)) != p.read_text()}
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    if "--check" in sys.argv:
        for page in stale:
            print(f"{page.relative_to(DOCS)}: run uv run python results/docs_figures.py")
        return 1 if stale else 0
    for page, text in stale.items():
        page.write_text(text)
        print(f"wrote {page.relative_to(DOCS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
