"""Every art spec in docs/art/ builds its prompts, and the stage gates hold."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).parents[1]
sys.path.insert(0, str(REPO / ".claude/skills/illustrate-story/scripts"))
import paint  # noqa: E402

SPECS = sorted((REPO / "docs/art").glob("*.yaml"))


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.stem)
def test_art_spec(path: Path) -> None:
    spec = yaml.safe_load(path.read_text())
    assert set(spec["approved"]) <= set(spec["pictures"])
    for pid in spec["pictures"]:
        prompt = paint.build(spec, pid)
        assert not any(mark in prompt for mark in ("[photo", "[story", "[assumed"))
        assert len(paint.references(spec, pid)) <= 14  # Flow's limit


def test_nothing_is_packed_before_the_style_is_approved() -> None:
    spec = {"pictures": {"look": {"stage": "style"}, "cast": {"stage": "assets"}}}
    assert paint.unapproved_style(spec) == ["look"]
    spec["approved"] = ["look"]
    assert paint.unapproved_style(spec) == []


def test_a_pack_starts_with_only_the_images_the_tool_cannot_make(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(paint, "REPO", tmp_path)
    thing = {"height": 1, "age": 1, "build": "b", "face": "f", "hair": "h", "wears": "w", "asset": "cast"}
    look = {"style": "S", "avoid": "A", "period": "P", "formats": {"portrait": {"ratio": "3:4", "rule": "R"}}}
    pics = {
        "look": {"stage": "style", "format": "portrait", "draw": "d"},
        "cast": {
            "stage": "assets",
            "format": "portrait",
            "people": ["x"],
            "refs": {"portraits/look.png": "paint"},
            "draw": "d",
        },
        "scene": {"stage": "scenes", "format": "portrait", "people": ["x"], "draw": "d"},
    }
    spec = look | {
        "approved": ["look"],
        "characters": {"x": thing},
        "objects": {},
        "places": {},
        "pictures": pics,
    }
    (tmp_path / "portraits").mkdir()
    (tmp_path / "portraits/look.png").write_bytes(b"png")
    paint.pack("slug", [], spec, tmp_path)
    project = json.loads((tmp_path / "flow/project.json").read_text())
    assert project["startingImages"] == {"look": "look.png"}
    assert [(p["id"], p["stage"], p["references"]) for p in project["pictures"]] == [
        ("cast", 2, ["look"]),
        ("scene", 3, ["cast"]),
    ]
