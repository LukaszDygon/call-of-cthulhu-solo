Build a tool called "Storybook Illustrator". It paints the pictures of one illustrated book, so that every picture looks
like the same painter made it and every character looks the same each time. Before you build, tell me if a tool can't
do any of this: generate images with Nano Banana 3, attach several reference images to one generation, in a set order,
and choose the aspect ratio.

PROJECT FILE
- A "Load project" button takes a JSON file. Also give me a large text box where I can paste the same JSON.
- Its shape: { title, startingImages: {name: filename}, approved: [id], pictures: [{ id, stage, aspectRatio,
  references: [name], check: [text], prompt }] }
- Keep everything when I close and reopen the tool: the project, the images, the approvals.

IMAGE LIBRARY (left column)
- Named image slots. Make one for every name in startingImages. I can drop several files at once, and the tool puts
  each in its slot by filename, without the extension.
- When I approve a picture, its image fills the slot with the picture's id. Later pictures use it as a reference.

PICTURES (main area)
- A card per picture, grouped under "1 Style", "2 Characters and places", "3 Scenes", in the file's order.
- Each card shows the id, small thumbnails of its references in order, the checks as a tick list, the prompt in an
  editable box that starts folded, and the latest image, large when I click it.
- A stage is locked until every picture in the earlier stages is approved. A picture whose reference slot is empty can't
  be generated: name the missing slot.

GENERATING
- "Generate" makes exactly ONE image with Nano Banana 3 at 1K, in the card's aspect ratio.
- Send the prompt word for word. Never rewrite, shorten, translate or improve it, and add no style words of your own.
- Attach the reference images in exactly the order of `references`. The prompt calls them ATTACHED IMAGE 1, 2, 3...
- "Change this picture" has a text box. It sends the current image as the first reference with only my instruction,
  followed by "Change nothing else."
- Never generate or retry by itself. Show any error as it is. Show how many images I've generated today.
- Keep all versions of a picture on its card, so that I can go back to one.

APPROVING AND SAVING
- "Approve" works only when every check is ticked. "Withdraw" undoes it.
- "Download" saves the image as <id>.png. "Download all approved" saves them one after the other.

Plain, compact interface. No sample content.
