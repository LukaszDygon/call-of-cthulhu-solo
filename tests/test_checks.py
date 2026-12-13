"""The checker accepts a clean adventure and catches each kind of mistake we have actually made."""

import copy
import re
from pathlib import Path

import pytest

from gamebook import adventure as A
from gamebook.checks import THEME as COLOURS
from gamebook.checks import _theme, check, errors, missing_art, translation_drift
from gamebook.simulate import simulate

TINY = Path(__file__).parent / "fixtures" / "tiny.yaml"


@pytest.fixture
def tiny():
    return A.load(TINY)


def messages(adv, level=None):
    return [f"{f.where}: {f.message}" for f in check(adv) if level in (None, f.level)]


def test_clean_adventure_has_no_findings(tiny):
    assert messages(tiny) == []


def test_duplicate_keys_are_refused():
    text = TINY.read_text(encoding="utf-8").replace("  9:\n    title: Mad", "  8:\n    title: Mad")
    with pytest.raises(A.DuplicateKeyError):
        A.loads(text)


def test_missing_link(tiny):
    tiny["sections"][3]["choices"][0]["to"] = 99
    assert any("missing section 99" in m for m in messages(tiny, "error"))


def test_unreachable_section(tiny):
    tiny["sections"][10] = {"title": "Orphan", "text": "Nobody comes here.", "ending": "lost"}
    assert any(m.startswith("section 10: cannot be reached") for m in messages(tiny, "error"))


def test_dead_end_section(tiny):
    del tiny["sections"][5]["choices"]
    assert any("dead end" in m for m in messages(tiny, "error"))


def test_hook_without_payoff_is_a_warning(tiny):
    tiny["journal"]["CLOSE"] = "Mae sits close beside you."
    tiny["sections"][3].setdefault("effects", []).append({"note": "CLOSE"})
    assert "journal: CLOSE is noted but nothing ever checks it: a hook without a payoff" in messages(
        tiny, "warning"
    )


def test_required_state_must_be_obtainable(tiny):
    tiny["sections"][2]["effects"] = [e for e in tiny["sections"][2]["effects"] if e.get("gain") != "key"]
    assert any("requires item 'key', which nobody can ever get" in m for m in messages(tiny, "error"))


def test_condition_set_by_the_same_section_is_flagged(tiny):
    # The section-83 bug: an extra gated on a note that the section's own effects set is always shown.
    tiny["sections"][2]["extra"] = [{"requires": {"note": "SEEN"}, "text": "You knew all along."}]
    assert any("always true" in m for m in messages(tiny, "warning"))


def test_condition_cleared_by_the_same_section_is_flagged(tiny):
    # A Fistful of Cows, section 77: the section unnoted a word that its own extra required, so the extra never showed.
    tiny["sections"][3].setdefault("effects", []).append({"unnote": "SEEN"})
    tiny["sections"][3]["extra"] = [{"requires": {"note": "SEEN"}, "text": "The bicycle lies in the ditch."}]
    found = messages(tiny, "warning")
    assert any("own effects clear, so it is always false" in m for m in found), found


def test_roll_only_one_investigator_can_make_is_an_error(tiny):
    tiny["sections"][3]["choices"].append(
        {"text": "Sneak.", "roll": {"skill": "Stealth", "success": 4, "failure": 4}}
    )
    assert any("trained by only ['b']" in m for m in messages(tiny, "error"))


def test_gated_roll_is_allowed(tiny):
    tiny["sections"][3]["choices"].append(
        {
            "text": "Sneak.",
            "requires": {"skill": "Stealth", "min": 50},
            "roll": {"skill": "Stealth", "success": 4, "failure": 4},
        }
    )
    assert errors(tiny) == []


def test_investigator_needs_three_tested_skills(tiny):
    for sec in tiny["sections"].values():
        for choice in sec.get("choices") or []:
            if choice.get("roll", {}).get("skill") == "Climb":
                choice["roll"]["skill"] = "STR"
    assert any("investigator a: only gets to roll" in m for m in messages(tiny, "error"))


def test_hit_points_follow_the_rules(tiny):
    broken = copy.deepcopy(tiny)
    broken["investigators"][0]["hp"] = 14
    assert any("hp 14 should be" in m for m in messages(broken, "warning"))


def test_fates_must_name_companion_statuses(tiny):
    tiny["fates"] = {"lost": "taken by the mist", "eaten": "eaten"}
    found = messages(tiny, "error")
    assert "top level: `fates` has unknown companion status 'eaten'" in found
    assert not any("fates.lost" in m for m in found)


THEME = {
    **{"page": "#a9b6bb", "paper": "#f1ebdc", "panel": "#dedccf", "ink": "#1f2828", "main": "#2b4a56"},
    **{"accent": "#8a3325", "calm": "#4c6f5c", "gold": "#c4954a", "night": "#1b303a"},
}


def test_a_readable_theme_passes(tiny):
    tiny["theme"] = dict(THEME)
    assert not any(m.startswith("theme") for m in messages(tiny, "error"))


def test_a_theme_must_be_whole_and_readable(tiny):
    tiny["theme"] = {**THEME, "main": "#8fa0a8"}
    assert any("theme: `main` is hard to read on `page`" in m for m in messages(tiny, "error"))
    tiny["theme"] = {**THEME, "gold": "gold", "sky": "#ffffff"}
    del tiny["theme"]["calm"]
    found = messages(tiny, "error")
    assert "theme: missing `calm`" in found
    assert "theme: unknown colour 'sky'" in found
    assert "theme: `gold` must be a colour like '#2b4a56'" in found


def test_the_player_and_the_checker_know_the_same_colours():
    site = Path(__file__).parents[1] / "site"
    names = re.search(r"const COLOURS = \[(.*?)\]", (site / "app.js").read_text(encoding="utf-8"))[1]
    house = dict(re.findall(r"--gb-(\w+): (#\w{6});", (site / "style.css").read_text(encoding="utf-8")))
    assert set(re.findall(r"\w+", names)) == COLOURS == house.keys()
    assert not _theme({"theme": house})


def test_labels_must_be_known_and_worded(tiny):
    tiny["labels"] = {"hp": "Warmth", "san": " ", "mood": "Cheer"}
    found = messages(tiny, "error")
    assert "top level: `labels` has unknown key 'mood'" in found
    assert "top level: `labels.san` must be some text" in found
    assert not any("labels.hp" in m for m in found)


def test_pictures_need_files_alt_text_and_a_place(tiny, tmp_path):
    (tmp_path / "hall.webp").write_bytes(b"")
    tiny["art"] = {
        "hall": {"file": "hall.webp", "alt": "A dark hall"},
        "ghost": {"file": "ghost.webp", "alt": "A ghost"},
        "mute": {"file": "hall.webp"},
    }
    sec = next(iter(tiny["sections"].values()))
    sec["image"], sec["portraits"] = "hall", ["ghost", "nobody"]
    found = messages(tiny, "error")
    assert "art: mute: needs `alt`" in found
    assert any("no picture 'nobody'" in m for m in found)
    assert "art: mute is never shown" in messages(tiny, "warning")
    assert [f.message for f in missing_art(tiny, tmp_path)] == ["ghost: no file ghost.webp"]


def test_a_translation_may_change_words_but_not_the_game(tiny):
    polish = copy.deepcopy(tiny)
    polish |= {"title": "Maleńka", "lang": "pl", "translation_of": "tiny.yaml"}
    for sec in polish["sections"].values():
        sec["text"] = "Po polsku."
        for choice in sec.get("choices") or []:
            choice["text"] = "Dalej."
    assert translation_drift(polish, tiny) == []

    sid, sec = next((s, x) for s, x in polish["sections"].items() if x.get("choices"))
    sec["choices"].pop()
    assert [str(f) for f in translation_drift(polish, tiny)] == [
        f"ERROR   section {sid}: `choices` differs from the original"
    ]


def test_renamed_skills_and_journal_words_are_followed():
    english = {
        "skills": {"Listen": 20},
        "journal": {"BELL": "It rang."},
        "sections": {1: {"effects": [{"note": "BELL"}], "choices": [{"roll": {"skill": "Listen"}}]}},
    }
    polish = {
        "skills": {"Słuch": 20},
        "journal": {"DZWON": "Dzwonił."},
        "sections": {1: {"effects": [{"note": "DZWON"}], "choices": [{"roll": {"skill": "Słuch"}}]}},
    }
    assert translation_drift(polish, english) == []
    polish["sections"][1]["effects"][0]["note"] = "BELL2"
    assert len(translation_drift(polish, english)) == 1


def test_a_language_needs_its_words(tiny):
    tiny["lang"] = "xx"
    assert "top level: `lang` 'xx' has no words in site/strings.js" in messages(tiny, "error")


def test_a_solo_story_needs_no_companions(tiny):
    del tiny["companions"]
    for sec in tiny["sections"].values():
        sec["effects"] = [e for e in sec.get("effects") or [] if "companion" not in e]
    assert messages(tiny, "error") == []
    stats = simulate(tiny, runs_per_investigator=50)
    assert not stats.dead_ends
    assert stats.companion_break == 0
