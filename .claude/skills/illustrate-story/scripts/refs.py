"""Reference photographs from Wikimedia Commons, to check the look of places and things before painting them.

    python3 -I refs.py find "short query" ...               titles, dates and licences (short queries work best)
    python3 -I refs.py get <slug> name="Title.jpg" ...       save to drafts/<slug>/art/refs/ and note it in SOURCES.md
    uv run --with pillow python refs.py board <slug> <board> name ...   join photos side by side as boards/<board>.png

The photographs are for looking at and for attaching as references. They are never published.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
API = "https://commons.wikimedia.org/w/api.php?"


def fetch(url: str) -> bytes:
    """Commons answers 429 to anything quick, so go slowly and back off."""
    for wait in (4, 20, 40, 60):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "reference-finder/1.0"})
            return urllib.request.urlopen(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
    sys.exit("Commons keeps refusing: wait a few minutes")


def query(**params: object) -> list[dict]:
    url = API + urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "prop": "imageinfo",
            "iiprop": "extmetadata|url",
            "iiurlwidth": 900,
            **params,
        }
    )
    pages = json.loads(fetch(url)).get("query", {}).get("pages", {}).values()
    return sorted(pages, key=lambda p: p.get("index", 0))


def meta(page: dict, key: str) -> str:
    value = page["imageinfo"][0]["extmetadata"].get(key, {}).get("value", "")
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", "", str(value))).strip()[:90]


def find(queries: list[str]) -> None:
    for q in queries:
        print("##", q)
        for p in query(generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=12):
            print(
                " -",
                p["title"][5:],
                "|",
                meta(p, "DateTimeOriginal")[:20],
                "|",
                meta(p, "LicenseShortName"),
                "|",
                meta(p, "ImageDescription"),
            )


def get(slug: str, wanted: list[str]) -> None:
    refs = REPO / f"drafts/{slug}/art/refs"
    refs.mkdir(parents=True, exist_ok=True)
    sources = refs / "SOURCES.md"
    if not sources.exists():
        sources.write_text(
            "# Reference photographs\n\nNot published.\n\n| file | Commons title | author | date | licence |\n|---|---|---|---|---|\n"
        )
    for item in wanted:
        name, title = item.split("=", 1)
        page = query(titles=f"File:{title}")[0]
        if "imageinfo" not in page:
            print("missing", title)
            continue
        info = page["imageinfo"][0]
        (refs / f"{name}.jpg").write_bytes(fetch(info["thumburl"]))
        with sources.open("a") as f:
            f.write(
                f"| {name}.jpg | [{title}]({info['descriptionurl']}) | {meta(page, 'Artist')} | {meta(page, 'DateTimeOriginal')[:20]} | {meta(page, 'LicenseShortName')} |\n"
            )
        print("ok", name)


def board(slug: str, out: str, names: list[str], height: int = 420) -> None:
    from PIL import Image

    art = REPO / f"drafts/{slug}/art"
    images = [Image.open(art / "refs" / f"{n}.jpg").convert("RGB") for n in names]
    images = [i.resize((round(i.width * height / i.height), height)) for i in images]
    sheet = Image.new("RGB", (sum(i.width for i in images) + 10 * (len(images) - 1), height), "white")
    x = 0
    for i in images:
        sheet.paste(i, (x, 0))
        x += i.width + 10
    (art / "boards").mkdir(exist_ok=True)
    sheet.save(art / "boards" / f"{out}.png")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["find", *rest] if rest:
            find(rest)
        case ["get", slug, *rest] if rest:
            get(slug, rest)
        case ["board", slug, out, *rest] if rest:
            board(slug, out, rest)
        case _:
            sys.exit(__doc__)
