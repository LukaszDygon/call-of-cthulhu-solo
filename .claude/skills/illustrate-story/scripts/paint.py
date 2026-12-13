"""Turn docs/art/<slug>.yaml into pictures. Run with `uv run python .claude/skills/illustrate-story/scripts/paint.py`.

    paint.py <slug> style <id>...      Stage 1. Paint style pictures with Antigravity, the `illustrator` agent in a herdr
                                       pane. One generation each, never a retry. Stops at the first refusal.
    paint.py <slug> pack [<id>...]     Stages 2 and 3. Write flow/project.json and flow/start/ for the Flow tool
                                       (flow-tool-prompt.md). With ids: only those, for a redo.
    paint.py <slug> import <folder>    File the tool's downloads (<id>.png) as masters, and list what's missing.
    paint.py <slug> publish            Make the WebP files for every picture in the adventure's `art:` map (needs cwebp).
    paint.py <slug> prompt <id>        Print one prompt.

`pack` refuses until every style picture is listed under `approved:` in the spec. The Flow tool keeps the later gates.
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]
AGENT = "illustrator"
STAGES = ("style", "assets", "scenes")


def tidy(text: object) -> str:
    """One line, without the [photo: ...], [story: ...] and [assumed] source notes."""
    return re.sub(r"\s*\[(photo|story|assumed)[^\]]*\]", "", " ".join(str(text).split()))


def target(spec: dict, pid: str) -> str:
    """Where a picture's master goes, under drafts/<slug>/art/."""
    name = spec["pictures"][pid]["format"]
    return f"{spec['formats'][name].get('folder', name + 's')}/{pid}.png"


def unapproved_style(spec: dict) -> list[str]:
    """Style pictures the user hasn't said yes to. Nothing else may be painted before that."""
    approved = spec.get("approved") or []
    return [p for p, pic in spec["pictures"].items() if pic["stage"] == "style" and p not in approved]


def references(spec: dict, pid: str) -> dict[str, str]:
    """Image path -> what to take from it. Scenes get the approved asset of everyone and everything in them."""
    pic = spec["pictures"][pid]
    refs: dict[str, str] = {}
    if pic["stage"] == "scenes":
        for kind, key in (("characters", "people"), ("objects", "objects"), ("places", "places")):
            for name in pic.get(key, []):
                if asset := spec[kind][name].get("asset"):
                    what = "shape, parts, materials and colours"
                    if kind == "characters":
                        changed = name in pic.get("wears", {})
                        what = (
                            "face, hair and proportions, but NOT the clothes"
                            if changed
                            else "face, hair, clothes, colours and proportions"
                        )
                    refs[target(spec, asset)] = (
                        f"{name.upper()}, approved. Copy it EXACTLY: {what}. Change only the pose, the viewpoint and the light"
                    )
    return refs | {path: tidy(why) for path, why in pic.get("refs", {}).items()}


def build(spec: dict, pid: str) -> str:
    """The whole prompt for one picture."""
    pic = spec["pictures"][pid]
    fmt = spec["formats"][pic["format"]]
    cast = {n: spec["characters"][n] for n in pic.get("people", [])}
    cast = {n: c | ({"wears": pic["wears"][n]} if n in pic.get("wears", {}) else {}) for n, c in cast.items()}
    out = [
        tidy(spec["style"]),
        f"FORMAT: {fmt['ratio']}. {tidy(fmt['rule'])}",
        "PICTURE: " + tidy(pic["draw"]),
    ]
    if pic.get("ground"):
        out.append(f"GROUND: flat scrubbed {pic['ground']}.")
    for name, c in cast.items():
        line = f"{name.upper()} (age {c['age']}): build {c['build']}; face {c['face']}; hair {c['hair']}; wears {c['wears']}."
        out.append(tidy(line + (f" Carries {c['prop']}." if c.get("prop") and not fmt.get("heads") else "")))
    if len(cast) > 1 and not fmt.get("heads"):  # a close-up of faces has no use for props or heights
        order = sorted(cast, key=lambda n: -cast[n]["height"])
        top = cast[order[0]]["height"]
        shares = ", ".join(f"{n} {round(100 * cast[n]['height'] / top)}%" for n in order)
        out.append(
            f"RELATIVE HEIGHTS, tallest first, as a share of the tallest: {shares}. Keep these, allowing for distance."
        )
    out += ["OBJECT: " + tidy(spec["objects"][o]["look"]) for o in pic.get("objects", [])]
    out += ["PLACE: " + tidy(spec["places"][p]["look"]) for p in pic.get("places", [])]
    if pic.get("places"):
        out.append("PERIOD: " + tidy(spec["period"]))
    if checks := must_show(spec, pid):
        out.append("MUST BE EXACTLY RIGHT: " + "; ".join(checks) + ".")
    out += [f"ATTACHED IMAGE {i}: {why}." for i, why in enumerate(references(spec, pid).values(), 1)]
    return "\n\n".join([*out, tidy(spec["avoid"])]) + "\n"


def must_show(spec: dict, pid: str) -> list[str]:
    """The countable facts (`check:`) of everything in the picture. They go in the prompt and in the review."""
    pic = spec["pictures"][pid]
    used = [
        spec[k][n]
        for k, key in (("characters", "people"), ("objects", "objects"), ("places", "places"))
        for n in pic.get(key, [])
    ]
    return [tidy(c) for thing in [*used, pic] for c in thing.get("check", [])]


def herdr(*args: str) -> str:
    return subprocess.run(["herdr", "agent", *args], capture_output=True, text=True, cwd=REPO).stdout


def wait_for(dst: Path, token: str) -> str:
    """The file is the signal: herdr shows agy as idle while its image subagent still runs."""
    size = 0
    for _ in range(110):
        time.sleep(3)
        if dst.exists() and (now := dst.stat().st_size):
            if now == size:
                return "ok"
            size = now
            continue
        if json.loads(herdr("get", AGENT))["result"]["agent"]["agent_status"] == "blocked":
            return "blocked: the pane is waiting for an answer"
        screen = herdr("read", AGENT, "--source", "recent-unwrapped", "--lines", "60")
        if m := re.search(rf"^\W*FAILED {token}", screen, re.M):
            rest = " ".join(screen[m.end() :].split())
            reset = re.search(r"reset after ([0-9hms]+)", rest)
            return f"refused, resets in {reset[1]}" if reset else f"failed: {rest[:140]}"
    return "timed out"


def paint_style(slug: str, pid: str, spec: dict, art: Path) -> str:
    pic = spec["pictures"][pid]
    if pic["stage"] != "style":
        return "not sent: Antigravity paints only the style pictures, the rest goes to the Flow tool (pack)"
    dst = art / target(spec, pid)
    if dst.exists():
        return f"not sent: {dst.relative_to(REPO)} exists, move it to old/ first"
    prompt = art / "prompts" / f"{pid}.txt"
    prompt.parent.mkdir(parents=True, exist_ok=True)
    prompt.write_text(build(spec, pid))
    dst.parent.mkdir(exist_ok=True)
    start = datetime.datetime.now()
    token = start.strftime("%H%M%S")
    attach = ", ".join(str((art / r).relative_to(REPO)) for r in references(spec, pid)) or "nothing"
    herdr(
        "prompt",
        AGENT,
        f"Job {token}. Make exactly ONE image-generation call. The prompt is the full text of {prompt.relative_to(REPO)}, "
        f"word for word: don't rewrite, shorten or add to it. Aspect ratio {spec['formats'][pic['format']]['ratio']}. "
        f"Attach, in this order: {attach}. Don't judge the result and don't retry. Copy the image, as PNG, to "
        f"{dst.relative_to(REPO)} and write nothing else. If the call fails, reply with 'FAILED {token}' and the raw error.",
    )
    return wait_for(dst, token)


def pack(slug: str, only: list[str], spec: dict, art: Path) -> None:
    """One file with every finished prompt, its references in order and its checks, plus the images to start from."""
    if waiting := unapproved_style(spec):
        sys.exit(f"the style isn't approved yet: {', '.join(waiting)}")
    made = {target(spec, pid): pid for pid in spec["pictures"]}
    wanted = [p for p, pic in spec["pictures"].items() if (p in only if only else pic["stage"] != "style")]
    flow = art / "flow"
    if flow.exists():
        shutil.rmtree(flow)
    (flow / "start").mkdir(parents=True)
    pictures, images = [], {}
    for pid in wanted:
        pic = spec["pictures"][pid]
        names = []
        for path in references(spec, pid):
            name = made.get(path, Path(path).stem)
            names.append(name)
            if name in wanted:
                continue  # the tool fills this slot when the picture is approved there
            if not (art / path).is_file():
                sys.exit(f"{pid} needs {path}, which doesn't exist: pack {name} as well")
            images[name] = f"{name}{Path(path).suffix}"
            shutil.copy(art / path, flow / "start" / images[name])
        picture = {"id": pid, "stage": STAGES.index(pic["stage"]) + 1}
        picture |= {"aspectRatio": spec["formats"][pic["format"]]["ratio"], "references": names}
        pictures.append(picture | {"check": must_show(spec, pid), "prompt": build(spec, pid)})
    project = {"title": slug, "startingImages": images, "approved": [], "pictures": pictures}
    (flow / "project.json").write_text(json.dumps(project, ensure_ascii=False, indent=1))
    print(
        f"{len(pictures)} pictures in {(flow / 'project.json').relative_to(REPO)}, {len(images)} images in start/"
    )


def take_in(folder: Path, spec: dict, art: Path) -> None:
    for src in sorted(folder.glob("*.png")):
        if src.stem not in spec["pictures"]:
            print(f"{src.name}: no such picture, left alone")
            continue
        dst = art / target(spec, src.stem)
        dst.parent.mkdir(exist_ok=True)
        if dst.exists():
            if dst.read_bytes() == src.read_bytes():
                continue
            (art / "old").mkdir(exist_ok=True)
            dst.replace(art / "old" / f"{src.stem}-{int(dst.stat().st_mtime)}.png")
        shutil.copy2(src, dst)
        print(f"{src.stem}: new")
    missing = [p for p in spec["pictures"] if not (art / target(spec, p)).exists()]
    print(f"missing: {', '.join(missing) or 'nothing'}")


def publish(slug: str, spec: dict, art: Path) -> None:
    site = REPO / "site/adventures"
    used = yaml.safe_load((site / f"{slug}.yaml").read_text()).get("art") or {}
    out = site / "art" / slug
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.webp"):
        if old.stem not in used:
            old.unlink()
    for pid in used:
        width = "520" if spec["pictures"][pid]["format"] == "portrait" else "1200"
        dst = out / f"{pid}.webp"
        subprocess.run(
            ["cwebp", "-quiet", "-q", "82", "-resize", width, "0", art / target(spec, pid), "-o", dst],
            check=True,
        )
    print(f"{len(used)} pictures, {sum(f.stat().st_size for f in out.glob('*.webp')) // 1024} KB")


def main() -> None:
    match sys.argv[1:]:
        case [slug, "style" | "pack" | "import" | "publish" | "prompt" as command, *rest] if (
            rest or command in ("pack", "publish")
        ):
            spec = yaml.safe_load((REPO / f"docs/art/{slug}.yaml").read_text())
            art = REPO / f"drafts/{slug}/art"
        case _:
            sys.exit(__doc__)
    if command == "pack":
        pack(slug, rest, spec, art)
    elif command == "publish":
        publish(slug, spec, art)
    elif command == "import":
        take_in(Path(rest[0]), spec, art)
    elif command == "prompt":
        print(build(spec, rest[0]))
    else:
        for pid in rest:
            result = paint_style(slug, pid, spec, art)
            print(f"{pid}: {result}", flush=True)
            if result != "ok":
                sys.exit(1)


if __name__ == "__main__":
    main()
