"""The docs site's figures and settings tables say what the records and the app config say."""

import importlib.util
import json
import re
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
    page = tmp_path / "index.md"
    empty = "<!-- figure: one -->\n<!-- /figure -->\nkeep me\n"
    nested = "    <!-- figure: two -->\n    <!-- /figure -->\n"
    page.write_text(empty + nested)
    filled = figures.rendered(page)
    assert filled == (
        "<!-- figure: one -->\n1\n<!-- /figure -->\nkeep me\n"
        "    <!-- figure: two -->\n    2\n    <!-- /figure -->\n"
    )
    page.write_text(filled)
    assert figures.rendered(page) == filled


def test_a_marker_without_its_partner_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(figures, "DOCS", tmp_path)
    monkeypatch.setattr(figures, "FIGURES", {"one": lambda _: "1"})
    page = tmp_path / "index.md"
    page.write_text("<!-- figure: one -->\nkeep me\n<!-- figure: one -->\n<!-- /figure -->\n")
    with pytest.raises(ValueError, match="no partner"):
        figures.rendered(page)
