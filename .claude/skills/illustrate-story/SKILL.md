---
name: illustrate-story
description: Adds pictures to an adventure in site/adventures/ - character portraits and the big scene-setting moments, in one lasting style. It researches the look of the places, writes an art spec (style, cast with heights, objects, places), paints a style test with Antigravity through herdr, packs the rest (character portraits, places, scenes) as one project file plus starting images for the user's Google Flow tool, then checks the finished pictures and wires them into the YAML. Use when the user wants illustrations, portraits, a cover or a visual style for a story, or more pictures for one that has them.
---

# Illustrate Story

The image model invents whatever it isn't told, and it invents clichés. One wrong character spoils every picture after
it. So the spec comes first, then three stages. Nothing starts before the user approves the stage before it.

| Stage | What is painted | Where | The user approves |
| :--- | :--- | :--- | :--- |
| 1. `style` | Two pictures: the hero, and the main place | Antigravity, by you | The look: hand-made, and right for the story |
| 2. `assets` | A living portrait of each of the cast, places, props | The Flow tool, by the user | Every countable detail |
| 3. `scenes` | Everything else, copied from the assets | The Flow tool, by the user | The finished pictures |

You write the spec, paint stage 1, and hand over one file and a few images. The user paints in the tool and gives you a
folder. You check it and put it in the story. This is how *The Empty Place* was made: 34 pictures that match.

## Arguments
- `slug`: the adventure (default: the most recently changed file in `site/adventures/`)
- optionally: which pictures, or the style

## Files

| Path | What |
| :--- | :--- |
| `docs/art/<slug>.yaml` | The art spec, and the source of truth. `docs/art/empty-place.yaml` is the worked example |
| `drafts/<slug>/art/` | Git-ignored: `refs/` photographs, `boards/`, `style/`, and masters in `portraits/`, `scenes/`, `assets/` |
| `drafts/<slug>/art/flow/` | The hand-over: `project.json`, and `start/` with the images to upload. Made by `pack` |
| `site/adventures/art/<slug>/` | The published WebP files |
| `scripts/paint.py` | `style`, `pack`, `import`, `publish`, `prompt` |
| `scripts/refs.py` | Finds and saves reference photographs |
| `flow-tool-prompt.md` | The prompt that makes the Flow tool. Needed once, as the tool stays in the user's library |

## Workflow

### 1. Choose the pictures
- Portraits for the main cast. Scenes only for the big theme-setting moments on the trunk. Not every screen.
- Measure the trunk, don't guess it: `gamebook.simulate.simulate(adv).visits` counts how many runs reach each
  section. Prefer sections that many runs reach, plus a few that set the theme.
- Agree the list and the medium with the user: gouache, linocut, ink wash.

### 2. Research before describing
List everything that has a real look: houses, rooms, vehicles, uniforms, costumes, customs, decorations, animals.
- Look for two or three photographs of each with `refs.py find` (short queries), `refs.py get`, and WebSearch.
  **Look at the photographs.** A title doesn't tell you if the picture is useful.
- Check the period. A photograph from today shows later additions (dormers, satellite dishes, street lamps).
- Write down what you see as facts: materials, roof shape, windows, colours. Mark each `[photo: name]`.
- Mark what comes from the story `[story: section 139]`, and what you couldn't find `[assumed]`. Tell the user what
  is assumed. `paint.py` removes these marks from the prompt.
- Make a board (`refs.py board`) for things that are hard to describe, and attach it to the pictures that need it.

### 3. Write the spec: `docs/art/<slug>.yaml`
- **style:** the medium, the tools, how edges and light are made, a palette of about seven named colours, how faces
  are simplified. Physical instructions work ("flat areas that meet edge to edge, no outlines"). Praise words
  ("beautiful, atmospheric, detailed") cause the slop.
- **avoid:** outlines, gradients, glow, sparkles, big eyes, open smiles, people lined up facing the viewer, symmetry,
  detail everywhere, fake aged paper, borders, text. Add the story's own bans.
- **formats:** a ratio and a composition rule each. Scenes: off-centre, half the picture quiet, small figures.
  Portraits: waist up, one prop, one flat ground, busy with something.
- **period:** the year and place, and a list of things that mustn't appear because they're newer. Models slip in modern
  ones: zips, plastic, wristwatches, aerials, street lamps, screens and cables.
- **characters:** height in cm, age, build, face, hair, clothes, prop. Give every person a different silhouette and
  head shape. `paint.py` turns the heights into a comparison line for every group picture.
- **objects** and **places:** the researched facts. Say what a thing *isn't* when the cliché is strong ("family homes,
  NOT barns or shacks"), and say which signs of season or period must be visible.
- **check**, on each of those: the facts that can be counted. "Exactly TWO horns, and no other pointed piece on the cap."
  They go into the prompt, and they're the review list.
- **asset**, on each of those: the id of its picture. Anyone or anything in two or more pictures needs one.
- **pictures:** for each one the stage, format, people, objects, places and `draw`: one moment, where we stand, who does
  what, what stays empty. `refs` lists extra images and what to take from each. `wears` changes someone's clothes for
  one picture. Scenes attach the assets of everything in them by themselves, with the order to copy them exactly.

### 4. Check the spec against the story
Read the section behind every scene, with its extras and the ways in.
- **A picture is fixed, but the text varies by path.** Leave out anyone or anything that only some readers have met, or
  that may be lost, broken or put out. Hide it behind something, or choose another moment.
- Materials, light, weather, the hour, clothes indoors and out must match the text.
- A picture mustn't give away what its section, or a later one, reveals.

### 5. Stage 1: the style, in Antigravity
Needs herdr (`herdr --skill` explains it) and `agy`, signed in. Never use a pane that the user opened, and close yours
at the end.
```bash
P=.claude/skills/illustrate-story/scripts/paint.py
herdr agent get illustrator                                   # already there? use it
herdr pane split --current --direction right                  # otherwise: prints the new pane id
herdr agent start illustrator --kind agy --pane <pane-id>
uv run python $P <slug> prompt <id>                           # read the whole prompt first
uv run python $P <slug> style <hero> <place>
```
- Two pictures, with the full spec behind them. Don't show a sheet of styles made from short prompts: they come out
  generic, whatever the medium.
- Ask one question: does this look like a person made it, for this story? If not, change `style` and `avoid`.
- When the user says yes, add the ids to `approved:` in the spec. Only the user's yes does that.
- **The approved wording is frozen.** We once tidied ours, lost "coats are bells, heads are eggs", and the next pictures
  were stiff and didn't match. If pictures drift, compare prompts with an approved picture's first.
- Antigravity's image quota is small, separate from its text quota, and not shown by `agy usage`. We got 14 images in a
  five-hour window on AI Pro; others report
  [6 to 12](https://github.com/google-antigravity/antigravity-cli/issues/2455). That's why only stage 1 happens here.

### 6. Stages 2 and 3: hand over to the Flow tool
```bash
uv run python $P <slug> pack              # everything after stage 1
uv run python $P <slug> pack <id> <id>    # only these, for a redo
```
Open the `flow/` folder for the user and tell them to:
1. Open the "Storybook Illustrator" tool in Flow. The first time, paste `flow-tool-prompt.md` into Tools > Create Tool.
2. Load `project.json`, and drop all the files from `start/` in at once.
3. Work down the stages, ticking the checks and approving. Download everything into `drafts/<slug>/art/flow-output/`.

Flow gives AI Pro [150 images a day at 1K](https://support.google.com/flow/answer/16729550), and 1K is enough: the site
shows scenes at 1200 pixels wide.

How to write stage 2 and 3 pictures:
- A character's asset is a portrait in the middle of a small private action, with their prop. **Never a figure standing
  on a plain ground:** Hania pulling on a mitten was a person, and the same girl "standing plainly" was a shop dummy.
  The story uses the same portraits.
- Attach the approved hero to every other portrait for "the paint and the way of doing a face only", and list what not
  to take. A scene with tiny figures isn't enough to go by: it gave us an anime face.
- A place or prop gets a plate: the whole thing, with nothing hidden.
- **The paint leaks too.** One slick, outlined picture among the references turns the whole result plasticky, and so does a
  prompt twice as long as the one that made the approved portrait. Attach only pictures that have the right paint, and cut
  the scene down. A dark `closeup` of two or three faces beats a wide room full of people.
- **References leak.** An attached person passes on face, hair and scarf. That's why assets work, and why a style
  reference must say what to leave out.
- List everyone who is visible under `people`, even from behind. Hania grew a second plait in the one scene that didn't
  list her. State the number of people in a group, or one goes missing.

### 7. Take the pictures in and check them
```bash
uv run python $P <slug> import drafts/<slug>/art/flow-output     # files the masters, lists what's missing
```
The user has approved these, but look at every one yourself. A goat cap with three horns once got past a quick look.
1. Open each at full size, then crop and enlarge the heads, the hands and the props.
2. **Count, don't confirm.** Write down how many horns, plaits, fingers, people and points you see, then compare with
   `check`.
3. Look for merged objects, stray limbs, lettering, and anything newer than the `period`.
4. Read the section it belongs to again. Does the picture contradict a sentence?
5. Report the faults by picture, worst first, and say which matter. For small ones, write the user a one-line
   instruction for the tool's "Change this picture". For the rest, fix the spec and `pack` those ids.

### 8. Put them in the story
In the adventure (see "Pictures" in `docs/adventure-format.md`): the `art:` map with `file`, `alt` and, for portraits,
`name`; `cover:`; `theme:` with colours from the finished pictures; `portrait:` on the
investigator; `image:` on scenes; `portraits:` where readers first meet someone.
- Find that section with the simulator: play a few thousand runs and count which section names each person first.
- Alt text says what is seen, in one plain sentence. A caption mustn't give away a name the reader hasn't heard.
- Edit the numbered file. Don't re-assemble from drafts, which would drop the pictures.
```bash
uv run python $P <slug> publish           # WebP files for the pictures in `art:`, and only those
```
Then run `uv run gamebook check`, `uv run pytest -q` and the smoke test, and look at screenshots of the cover, a scene
and a screen with several portraits, at desktop and phone width.

### 9. Tidy up and report
Delete `flow/`, `flow-output/`, rejected pictures and review sheets. Keep the spec, `refs/`, `boards/`, `style/` and the
masters, which any later picture needs. Report what's in the story, the faults that are left, and what in the spec is
still `[assumed]`.

## Rules
- Pictures of invented people only. Never a real person's likeness, and never a living artist's style by name.
- Reference photographs are for looking at. Don't publish them, and don't let a picture copy one.
- The story's own limits apply to its pictures (story-craft §8, and whatever the author ruled out).
