"""The player's own words (site/strings.js): every language has the same keys, and the checker knows the languages."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from gamebook.checks import LANGUAGES

STRINGS = Path(__file__).resolve().parents[1] / "site" / "strings.js"
SHAPE = """
const window = {};
%s
// A key may be missing only where the player falls back: `stats` names and `ending` kinds.
const shape = (v) => typeof v === 'function' ? 'function'
  : Array.isArray(v) ? v.length
  : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).filter(([k]) => k !== 'stats' && k !== 'ending').map(([k, x]) => [k, shape(x)]))
  : typeof v;
console.log(JSON.stringify(Object.fromEntries(Object.entries(window.GB_STRINGS).map(([k, v]) => [k, shape(v)]))));
console.log(JSON.stringify([1, 2, 5, 12, 22, 165].map((n) => window.GB_STRINGS.pl.sections(n))));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_languages_have_the_same_words():
    script = SHAPE % STRINGS.read_text(encoding="utf-8")
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    shapes, plurals = (json.loads(line) for line in out.splitlines())
    assert set(shapes) == LANGUAGES
    for lang, shape in shapes.items():
        assert shape == shapes["en"], lang
    assert plurals == ["paragraf", "paragrafy", "paragrafów", "paragrafów", "paragrafy", "paragrafów"]
