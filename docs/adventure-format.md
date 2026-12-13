# Adventure format

An adventure is one YAML file in `site/adventures/`, listed in `site/adventures/index.yaml`, newest first.
The engine (`site/app.js`) reads it in the browser. The toolkit (`gamebook/`) checks it and simulates it.
Keep this document, the engine and `gamebook/simulate.py` in step: they describe the same rules.

## Top level

| Key | Meaning |
| :--- | :--- |
| `id`, `title`, `series`, `subtitle` | Names shown on the cover (`series` is the small kicker line) |
| `blurb` | Cover text; paragraphs separated by blank lines |
| `investigator_intro` | One line above the investigator picker |
| `targets` | Optional shape the story is tested against (see below) |
| `start` | First section number |
| `on_death`, `on_madness` | Ending sections the engine jumps to when HP or Sanity reaches 0 |
| `bouts` | Short lines picked at random for a bout of madness (losing 5+ Sanity at once) |
| `fates` | Optional wording for each companion's fate at an ending, by status (below) |
| `lang`, `translation_of` | Optional: the language of the file, and the story it translates (below) |
| `labels` | Optional wording for the sheet and its messages (below) |
| `theme` | Optional colours for the story (below) |
| `art`, `cover` | Optional pictures, and which one the cover shows (below) |
| `skills` | Base chance for every skill the story rolls (untrained value) |
| `investigators` | The playable characters (below) |
| `companions` | Non-player party members with their own Sanity (below). Optional: leave it out for a solo story |
| `items` | `id: {name, text, bonus: [skills]}`. `bonus` grants a bonus die on those skills while carried |
| `journal` | `WORD: text`. Words the reader notes, shown with their text in the journal |
| `sections` | Numbered sections (below) |

### `targets`

```yaml
targets:
  sections: [150, 175]        # total section count
  path_mean: [20, 30]         # average sections per simulated playthrough
  companion_break: [0.1, 0.5] # share of runs in which a companion breaks
  endings_reached: 15         # distinct endings reached in simulation
  cosmetic_choices: 0.1       # most decisions allowed to change nothing (see `gamebook choices`)
```

`uv run gamebook stats` and `tests/test_adventures.py` fail when a target is missed. `uv run gamebook choices`
checks `cosmetic_choices` on its own. It lists every decision (two or more choices that can be open together) as:
- **fork:** the options can end the story differently
- **detour:** one option walks 3+ sections of its own before rejoining
- **flavour:** the options rejoin quickly but leave different checked state
- **cosmetic:** the options rejoin with the same scenes and the same state

It also lists the sections every playthrough passes through.

### Investigators

```yaml
- id: guide
  occupation: Alaska Guide
  name: Sadie Burke
  age: 41
  bio: One or two sentences. *Italics* and **bold** work.
  characteristics: {STR: 65, CON: 75, SIZ: 55, DEX: 60, APP: 45, INT: 60, POW: 55, EDU: 45}
  hp: 13          # (CON + SIZ) / 10, rounded down
  san: 55         # usually POW
  luck: 55
  skills: {Survival (Arctic): 75, Track: 60}   # trained skills only; others use the base chance
  kit: [rifle]    # item ids they start with
```

`Dodge` defaults to DEX / 2. A skill counts as **trained** at 40 or more.

### Companions

```yaml
- id: mae
  name: Mae Tolliver
  short: Mae          # used in messages and tags
  role: One line shown on the sheet.
  san: 18             # low on purpose: companions should be able to break
  breaks: What the reader sees when this companion's Sanity hits 0.
```

A story with no companions leaves the key out. The sheet then shows no party, and endings list no fates.

A companion's status is `with` (the default), `broken` (still there, but mad), `lost` or `dead`.
At 0 Sanity the engine sets `broken`.

An ending lists each companion's fate: *came through*, *broken in mind*, *lost* or *dead*. Reword any of them for
your story with a top-level `fates:` map, keyed by status:

```yaml
fates:
  lost: lost on the island
```

### Labels

A story whose tone doesn't suit *Hit points* and *Sanity* can rename them. Only the words change, not the rules.
All four keys are optional:

```yaml
labels:
  hp: Warmth                 # sheet, and "You lose 2 Warmth." in place of "You take 2 damage."
  san: Cheer
  investigator: Caroler      # sheet heading, cover and picker ("Meet your caroler" when there is only one)
  farewell: Every other path is still out there in the snow.   # the closing line at an ending
```

### Languages

A story can exist in several languages, one file each. All the files are listed in `index.yaml`; the cover shows one card
with a button per language, and remembers the choice. `?lang=pl` in the address opens the Polish versions.

```yaml
lang: pl                         # the player's own words come from this set in site/strings.js. Default: en
translation_of: empty-place.yaml # leave out for an original
```

Only words may differ from the original: prose, choice text, titles, captions, `labels`, and the names of skills and
journal words (list both in the same order as the original). Sections, links, conditions, effects, rolls, items and
pictures must match, and `gamebook check` reports any that don't. So change both files together.

To add a language, add its set to `site/strings.js` and its code to `LANGUAGES` in `gamebook/checks.py`.

A story can also have a second edition in the same language, such as a plainer one without dialect. It's one more
translation of the original, with a code of its own: `lang: pl-x-easy` uses the Polish words in `site/strings.js` under
another button. A reader who chose it gets the ordinary Polish version of any story that has no plainer one.

### Colours

Optional. The fonts and the layout are the same in every story. `theme:` changes the colours of its cover card, and of
the whole page while it's being played. Without it a story gets the house colours from `site/style.css`.

```yaml
theme: {page: "#a9b6bb", paper: "#f1ebdc", panel: "#dedccf", ink: "#1f2828", main: "#2b4a56", accent: "#8a3325",
  calm: "#4c6f5c", gold: "#c4954a", night: "#1b303a"}
```

| Colour | Where it goes |
| :--- | :--- |
| `page` | Around everything |
| `paper`, `panel` | The page of text and the sheet; choices, buttons and boxes |
| `ink` | Text, borders and shadows |
| `main` | Headers, the section number and titles |
| `accent` | The main button, drop caps, headings on the sheet and the hit points bar |
| `calm` | The Sanity bar and the keyboard focus line |
| `gold` | The Luck bar, tags and the dice |
| `night` | The panel where dice are rolled |

Give all nine, in quotes. If the story has pictures, take the colours from them: the shade that covers most of each
picture makes a good `page` or `main`, and its one warm spot makes a good `accent`. `gamebook check` reports a missing
colour, and any text that would be hard to read (contrast under 4.5).

### Pictures

Optional. Files live beside the adventures, in `site/adventures/art/<id>/`, as WebP.

```yaml
art:
  set-out: {file: art/empty-place/set-out.webp, alt: Five carolers climbing a snowy lane at night}
  tekla: {file: art/empty-place/tekla.webp, name: Tekla, alt: A broad woman in a straw bear costume}
cover: set-out            # shown on the cover screen
```

- `alt` is required: it's what a reader who can't see the picture gets. `name` is an optional caption.
- An investigator can have `portrait: <id>`. It shows on their card at the start, and on the sheet in play.
- A section can have `image: <id>` (16:9, across the page, under the title) and `portraits: [<id>, ...]` (3:4, beside
  the text). Give a place its picture, and a character their portrait, the first time the reader meets them.

`gamebook check` reports missing files, missing `alt` text, unknown ids and pictures that are never shown.

## Sections

```yaml
sections:
  41:
    title: Lances in the Fog
    effects: [...]      # applied on entering; their results show BELOW the text
    text: |
      Paragraphs separated by blank lines. *italic*, **bold**.
    extra:              # optional paragraphs, shown when `requires` holds
      - requires: {note: JONAH}
        text: Jonah steps out from behind you.
      - requires: {no_note: MAE}
        before: true    # shown BEFORE the main text
        text: ...
      - text: An extra with no requires always shows, so text can continue after conditional lines.
    choices: [...]      # none for an ending
    ending: escape      # marks an ending; any word (triumph, escape, bittersweet, lost, madness, death...)
```

Order of display: outcome of the roll that led here → `before` extras → text → other extras (in list order) →
effect results → choices.

Effects apply **before** extras and choices are evaluated. A condition on state that the same section sets is
always true (or always false). `gamebook check` warns about it.

### Choices

```yaml
- text: "Go up on deck and listen."
  to: 2
- text: "Climb the headland."
  requires: {no_note: ALLY}
  effects: [{gain: rope}]          # applied when the choice is taken, before any roll
  roll: {skill: Climb, difficulty: hard, success: 26, failure: 27, fumble: 28, bonus: 1}
```

- `skill` may be a list. The investigator rolls their best.
- `difficulty` is `regular` (skill), `hard` (half) or `extreme` (a fifth).
- `bonus` adds bonus dice; negative values add penalty dice.
- A fumble is 100, or 96+ when the skill is under 50. It goes to `fumble` if given, else `failure`.
- The reader may spend Luck to turn a failed non-fumble roll into a pass, point for point (not on Luck rolls).
- Tags shown on a choice come from its positive `requires` (an item name, `Journal: WORD`, a skill, a companion).

### Effects

| Effect | Meaning |
| :--- | :--- |
| `san: "1/1D4"` | Sanity roll: lose 1 on a pass, 1D4 on a fail. Losing 5+ at once triggers a bout of madness (penalty die on the next roll) |
| `san: "-2"`, `san: "+1D3"` | Straight change |
| `hp: "-1D6"`, `luck: -5` | Straight changes |
| `gain: id`, `lose: id` | Items |
| `note: WORD`, `unnote: WORD` | Journal words |
| `companion: mae` (or `all`) + `san: ...` | Companion Sanity (a roll if it has `/`). `all` means every companion still `with` you |
| `companion: wren` + `status: lost` | Set a companion's status |

### Conditions (`requires`)

A single condition, or a list (all must hold), or `{any: [...]}`. A map with several keys means all of them.

| Condition | Holds when |
| :--- | :--- |
| `item: id` / `no_item: id` | carrying / not carrying |
| `note: WORD` / `no_note: WORD` | noted / not noted |
| `with: mae` | companion is present and sane |
| `broken: mae` | companion is present but broken |
| `gone: wren` | companion is lost or dead |
| `skill: Medicine` + `min: 50` | investigator's skill is at least `min` (default 50) |
| `investigator: [doctor, guide]` | playing one of these |

## Drafting with names

Write drafts in `drafts/<slug>/` using names instead of numbers (`the-reef:` and `to: the-reef`).
Split the parts by act (`1-header.yaml`, `2-act-one.yaml`, ...). Then run
`uv run gamebook assemble drafts/<slug>/ -o site/adventures/<slug>.yaml`.
Sections are numbered in file order. The numbered file becomes the source of truth and `drafts/` is git-ignored.
