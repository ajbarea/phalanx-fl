"""The docs site's figures and settings tables say what the records and the app config say."""

import html
import importlib.util
import itertools
import json
import re
import shutil
import statistics
import subprocess
import sys
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


figures = _load("docs_figures", ROOT / "results" / "docs_figures.py")
condense = _load("condense", ROOT / "results" / "round-trace" / "condense.py")


@pytest.mark.parametrize("page", sorted(DOCS.rglob("*.md")), ids=lambda p: str(p.relative_to(DOCS)))
def test_every_figure_matches_its_record(page: Path) -> None:
    assert figures.rendered(page) == page.read_text(), "run uv run python results/docs_figures.py"


def test_every_figure_has_its_place() -> None:
    placed = {name for names in figures.PLACES.values() for name in names}
    assert placed == set(figures.FIGURES) == set(figures.RECORDS)


@pytest.fixture
def copies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The pages and the run manifests in a scratch folder, where a test may change them."""
    shutil.copytree(DOCS, tmp_path / "docs", ignore=shutil.ignore_patterns("*.pdf", "*.jpg"))
    shutil.copytree(figures.POISONING, tmp_path / "poisoning")
    shutil.copytree(figures.ARMS, tmp_path / "arms")
    shutil.copy(figures.TRACE, tmp_path / "run.json")
    monkeypatch.setattr(figures, "DOCS", tmp_path / "docs")
    monkeypatch.setattr(figures, "POISONING", tmp_path / "poisoning")
    monkeypatch.setattr(figures, "ARMS", tmp_path / "arms")
    monkeypatch.setattr(figures, "TRACE", tmp_path / "run.json")
    monkeypatch.setattr(sys, "argv", ["docs_figures.py", "--check"])
    assert figures.main() == 0
    return tmp_path


@pytest.mark.parametrize(
    ("manifest", "scores", "number"),
    [
        ("poisoning/flip-boosted__fedavg__s1.json", "heldout_metrics", "12"),
        ("poisoning/clean__krum__s0.json", "heldout_metrics", "1"),  # before the attack rounds
        ("arms/dirichlet-2.json", "global_metrics", "2"),
        ("run.json", "global_metrics", "1"),
    ],
)
def test_check_fails_when_a_manifest_changes(
    copies: Path, manifest: str, scores: str, number: str
) -> None:
    """Even by less than a page shows."""
    path = copies / manifest
    run = json.loads(path.read_text())
    run[scores][number]["accuracy"] += 1e-6
    path.write_text(json.dumps(run))
    assert figures.main() == 1


def test_check_fails_when_a_manifest_is_gone(
    copies: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (copies / "poisoning" / "flip__median__s2.json").unlink()
    assert figures.main() == 1
    assert "needs a run for the same seeds" in capsys.readouterr().err


def test_the_split_runs_are_checked_too(copies: Path) -> None:
    """A lost run, one under the other split's name, and no run at all: nothing is drawn."""
    arms = copies / "arms"
    even = (arms / "iid-1.json").read_text()
    (arms / "iid-1.json").write_text((arms / "dirichlet-1.json").read_text())
    with pytest.raises(ValueError, match="partitioner is not iid"):
        figures.split_accuracy("")
    (arms / "iid-1.json").write_text(even)
    (arms / "notes.json").write_text("{}")
    with pytest.raises(ValueError, match=r"notes\.json: not a run"):
        figures.split_accuracy("")
    (arms / "notes.json").unlink()
    (arms / "dirichlet-1.json").unlink()
    with pytest.raises(ValueError, match="both splits need the same runs"):
        figures.split_accuracy("")
    for path in arms.glob("*.json"):
        path.unlink()
    with pytest.raises(ValueError, match="both splits need the same runs"):
        figures.split_accuracy("")


@pytest.mark.parametrize(
    ("page", "name"), [(page, name) for page, names in figures.PLACES.items() for name in names]
)
@pytest.mark.parametrize("keep", ["", "the text stays, both markers go"])
def test_check_fails_when_a_block_is_deleted(
    copies: Path, capsys: pytest.CaptureFixture[str], page: str, name: str, keep: str
) -> None:
    path = copies / "docs" / page
    block = re.compile(rf" *<!-- figure: {name} -->\n(.*?) *<!-- /figure -->\n", re.DOTALL)
    text, cut = block.subn(r"\1" if keep else "", path.read_text())
    assert cut == 1
    path.write_text(text)
    assert figures.main() == 1
    assert "but PLACES lists" in capsys.readouterr().err


def test_check_fails_when_a_page_is_deleted(copies: Path) -> None:
    (copies / "docs" / "results.md").unlink()
    assert figures.main() == 1


def test_poisoning_table_rounds_each_number_once() -> None:
    """Every cell, worked out here from the manifests alone."""
    wanted = []
    columns = [
        ("clean", "attack_success_rate"),
        ("flip", "attack_success_rate"),
        ("flip-boosted", "attack_success_rate"),
        ("flip-boosted", "accuracy"),
    ]
    for rule in figures.RULES:
        for scenario, key in columns:
            means = []
            for seed in range(3):
                run = json.loads(
                    (figures.POISONING / f"{scenario}__{rule}__s{seed}.json").read_text()
                )
                scores = run["heldout_metrics"]
                means.append(statistics.mean(scores[str(n)][key] for n in range(6, 21)) * 100)
            low, mid, high = sorted(means)
            wanted.append((f"{mid:.1f}", f"{low:.1f}", f"{high:.1f}"))
    table = figures.poisoning_table("")
    assert re.findall(r"\*\*([\d.]+)\*\*<br>([\d.]+) to ([\d.]+)", table) == wanted


def test_robust_rules_stay_within_about_four_points() -> None:
    """The home page and the results page both say so."""
    runs = figures.poisoning_runs()
    gaps = {
        rule: figures.attack_rounds(runs["flip-boosted", rule], "attack_success_rate")[1]
        - figures.attack_rounds(runs["clean", rule], "attack_success_rate")[1]
        for rule in figures.RULES
    }
    assert gaps.pop("fedavg") > 40
    assert round(max(gaps.values())) == 4


def test_krum_is_as_accurate_as_the_page_says() -> None:
    """Results names these two figures in a sentence of its own."""
    cells = figures.poisoning_runs()
    honest = {
        rule: figures.attack_rounds(cells["clean", rule], "accuracy")[1]
        for rule in figures.RULES
        if rule != "fedavg"
    }
    krum = honest.pop("krum")
    assert {round(value) for value in honest.values()} == {81}
    assert f"{krum:.1f}%, against about 81% for the others" in (DOCS / "results.md").read_text()


def test_each_view_says_which_part_of_the_round_it_shows() -> None:
    views = figures.round_trace("").split('data-view="')[1:]
    shown = [re.search(r'class="span-time">([^<]+)<', view)[1] for view in views]  # ty: ignore[not-subscriptable]
    assert shown == ["The last 9.6 s of the round", "1.1 s of the round", "The whole round"]
    for view in views:
        ticks = re.search(r'class="trace-axis"[^>]*>(.*?)</span></span>', view)[1]  # ty: ignore[not-subscriptable]
        marks = [float(mark) for mark in re.findall(r"([\d.]+) s", ticks)]
        steps = [after - before for before, after in itertools.pairwise(marks)]
        # Rounding alone may part two steps, by one in the last place shown.
        assert max(steps) - min(steps) < 0.05 * (marks[-1] - marks[0])


def _shown(page: str) -> str:
    """A built page's text, without what it shows as code."""
    page = re.sub(r"<(script|style|pre|code)\b.*?</\1>", "", page, flags=re.DOTALL)
    return html.unescape(re.sub(r"<[^>]+>", "", page))


TABLE_MARKUP = re.compile(r"^\s*\|.*\|\s*$", re.MULTILINE)


def test_built_site_shows_no_raw_table(tmp_path: Path) -> None:
    for name in ("docs", "overrides"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / "zensical.toml", tmp_path)
    build = [sys.executable, "-m", "zensical", "build", "--clean", "--strict"]
    done = subprocess.run(build, cwd=tmp_path, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout + done.stderr
    pages = {p: p.read_text() for p in (tmp_path / "site").rglob("*.html")}
    raw = {str(p.relative_to(tmp_path)): TABLE_MARKUP.findall(_shown(t)) for p, t in pages.items()}
    assert {page: lines for page, lines in raw.items() if lines} == {}
    # Each table of the sources is a table on the site, those in notes and tabs too.
    for source in (tmp_path / "docs").rglob("*.md"):
        place = source.relative_to(tmp_path / "docs").with_suffix("")
        folder = place.parent if place.name == "index" else place
        rules = re.findall(r"^ *\|(?:-+\|)+$", source.read_text(), re.MULTILINE)
        built = pages[tmp_path / "site" / folder / "index.html"]
        assert built.count("<table") == len(rules), place


def test_raw_table_markup_is_recognised() -> None:
    lost = "<p>&lt;!-- x --&gt;\n| Bank | Trains on |\n|---|---|</p><pre>| a | b |</pre>"
    assert len(TABLE_MARKUP.findall(_shown(lost))) == 2


def test_llms_txt_lists_every_page_with_its_own_description() -> None:
    config = tomllib.loads((ROOT / "zensical.toml").read_text())["project"]
    sections = config["plugins"]["llmstxt"]["sections"].values()
    listed = {page: text for pages in sections for entry in pages for page, text in entry.items()}
    wanted = {}
    for path in DOCS.rglob("*.md"):
        found = re.search(r"^description: (.+)$", path.read_text(), re.MULTILINE)
        wanted[path.relative_to(DOCS).as_posix()] = found[1] if found else None
    del wanted["index.md"]  # its text opens llms.txt already
    assert listed == wanted


def test_telemetry_page_names_every_span_attribute_event_and_metric() -> None:
    page = (DOCS / "telemetry.md").read_text()
    source = "".join(
        (ROOT / "phalanx" / f"{n}.py").read_text() for n in ("telemetry", "server_app")
    )
    names = set(re.findall(r"""["'](fl\.[a-z_.]+[a-z]|error\.type)["']""", source))
    assert {"fl.round", "fl.node.id", "fl.round.duration", "error.type"} <= names
    # The page gives these three events as ``fl.`` plus their error.type.
    ends = {"fl.no_client_updates", "fl.aggregation_skipped", "fl.global_evaluation_failed"}
    assert ends <= names
    shown = {name.removeprefix("fl.") if name in ends else name for name in names}
    assert {name for name in shown if f"`{name}`" not in page} == set()


def test_the_traced_round_is_whole() -> None:
    """Every bank trained and checked inside the round, on the recorded code."""
    run = figures.load_trace()
    assert run["git"]["dirty"] is False
    span, clients = figures.one_round(run)
    assert span["attributes"]["fl.failures"] == 0
    assert span["attributes"]["fl.train_clients"] == 5
    assert len(clients) == len(run["spans"]) - 1 == 10
    for client in clients:
        assert span["start_ns"] < client["start_ns"] < client["end_ns"] < span["end_ns"]
    recorded = run["global_metrics"]["1"]["accuracy"]
    assert span["attributes"]["fl.global_accuracy"] == recorded


def test_a_pass_counts_only_its_own_examples() -> None:
    """The counter is cumulative over a process, so a second pass is a difference."""

    def point(name: str, time: int, value: float) -> dict[str, object]:
        attrs = {"fl.partition_id": 1, "fl.phase": "train"}
        return {"name": name, "process": "p", "time_ns": time, "value": value, **attrs}

    points = [
        point("fl.client.examples", 20, 100),
        point("fl.client.loss", 20, 0.9),
        point("fl.client.examples", 40, 200),
        point("fl.client.loss", 40, 0.7),
    ]
    span = {
        "process": "p",
        "start_ns": 30,
        "end_ns": 39,
        "attributes": {"fl.partition_id": 1, "fl.phase": "train"},
    }
    assert condense.client_metrics(span, points) == {
        "fl.client.examples": 100,
        "fl.client.loss": 0.7,
    }


def test_settings_page_lists_every_setting_with_its_default() -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["flwr"]["app"]["config"]
    page = (DOCS / "configuration.md").read_text()
    listed = dict(re.findall(r"^\| `([\w-]+)` \| `([^`]*)` \|", page, re.MULTILINE))
    listed["otel-service-name"] = re.search(r"`otel-service-name` \(default `([^`]+)`\)", page)[1]  # ty: ignore[not-subscriptable]
    for key, value in config.items():
        shown = listed[key]
        if isinstance(value, str):
            assert shown == (value or '""'), key
        else:
            assert json.loads(shown) == value, key


@pytest.mark.parametrize("name", ["round-trace", "poisoning", "split-accuracy"])
def test_blocks_survive_markdown(name: str) -> None:
    """Only inline tags inside the outer element, and no tag closes itself."""
    html = figures.FIGURES[name]("")
    tags = set(re.findall(r"<([a-z]+)", html.split(">", 1)[1]))
    assert tags <= {"span", "b", "i", "a", "button", "input", "label", "svg", "path"}
    assert "/>" not in html


def test_an_empty_or_indented_block_is_filled_in_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(figures, "DOCS", tmp_path)
    monkeypatch.setattr(figures, "FIGURES", {"one": lambda _: "1", "two": lambda _: "2"})
    monkeypatch.setattr(figures, "PLACES", {"index.md": ["one", "two"]})
    monkeypatch.setattr(figures, "_stamp", lambda name: f"from {name}")
    page = tmp_path / "index.md"
    empty = "<!-- figure: one -->\n<!-- /figure -->\nkeep me\n"
    nested = "    <!-- figure: two -->\n    <!-- /figure -->\n"
    page.write_text(empty + nested)
    filled = figures.rendered(page)
    assert filled == (
        "<!-- figure: one -->\nfrom one\n1\n<!-- /figure -->\nkeep me\n"
        "    <!-- figure: two -->\n    from two\n    2\n    <!-- /figure -->\n"
    )
    page.write_text(filled)
    assert figures.rendered(page) == filled


def test_a_marker_without_its_partner_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(figures, "DOCS", tmp_path)
    monkeypatch.setattr(figures, "FIGURES", {"one": lambda _: "1"})
    monkeypatch.setattr(figures, "PLACES", {"index.md": ["one", "one"]})
    monkeypatch.setattr(figures, "_stamp", lambda name: f"from {name}")
    page = tmp_path / "index.md"
    page.write_text("<!-- figure: one -->\nkeep me\n<!-- figure: one -->\n<!-- /figure -->\n")
    with pytest.raises(ValueError, match="no partner"):
        figures.rendered(page)
