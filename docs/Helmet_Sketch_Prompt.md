# Zenaric helm - sketch prompt

The reproducible prompt for the helm sketch, for Gemini or any image model
that takes plain English. Built over three Gemini rounds with Faig on
2026-09-19; the full design brief is "Zenaric Armor: Handoff for an
Image-Generation Session" on his Google Drive.

What each round taught, so the prompt is not re-broken:

| Round | Result | Cause, and what the prompt now says |
| --- | --- | --- |
| 1 | Corinthian / medieval helm, T-shaped open face with saw teeth | "apertures" read as eye holes. Now: face fully closed, no opening of any kind |
| 2 | Closed face, but seams were rows of many tiny teeth | "saw-tooth edges" read as serration. Now: three straight segments, two turns |
| 3 | Right bolt shape, but ran to the chin; egg silhouette, lost aggression | No end point given; no aggressive geometry given. Now: seam ends at the cheekbone, lower third blank; prow crease, brow, jaw |
| 4 | Faig: 60-70 %. Prow, brow and plates good. Too tall; raised module over the ear; seams still continue to the chin as panel lines | "60 percent" did not hold. Now: seam length given as one third of the helmet height, lower face "one unbroken plate, no lines"; ratio 1.15:1; ear area named explicitly |

Reference images from the rounds: `refs/helmet/gemini-round1.png` .. `round3.png`.

## Prompt

```
Industrial design concept sheet of a single sci-fi helmet, four views side by side: front, three-quarter, side profile, back. Neutral light-grey background, soft even studio lighting. Only the helmet: no head, no body, no stand, no ring.

The helmet belongs to an ancient, extremely advanced non-human civilization that builds everything with nanites, so it is one seamless grown object: nothing is bolted on, nothing is a separate module. Elegant and severe like a luxury sports car, but predatory and menacing. Not armour from any human historical period.

SILHOUETTE. Close-fitting, hugging the skull, the overall volume of a modern racing helmet, but angular, not round or egg-shaped. The top of the head is slightly flattened and the sides are squared off. Proportions of a real human head: height to width about 1.15 to 1, compact, not tall, not elongated. The face and the skull are one continuous shell: no separate cheek guards, no dome, no nasal bar, no brim, no visor. The sides of the head over the ears are one flat continuous plate running from the temple to the back of the skull, with nothing raised, attached or bulging over the ear.

AGGRESSION, carried only by geometry:
- The faceplate is not flat: it is two planes meeting in one sharp vertical crease down the middle of the face, like the prow of a ship, so the face points forward.
- A heavy, sharp brow edge runs across the forehead and overhangs forward and down, like a frown, casting a shadow over the upper face.
- Below the cheekbones the face narrows sharply into an angular jaw that ends in a narrow chin, pushed slightly forward.
- The cheek planes sweep backwards at a steep angle, as if the head is lowered to charge.

FACE SEAMS, the key feature. The faceplate has NO eye holes and NO opening of any kind. On each half of the face, where the eye would be, runs one large lightning-bolt seam made of exactly three straight segments joined by two sharp turns. It starts just under the brow edge, runs straight down, turns and cuts diagonally inward toward the central crease, then turns again and runs a short way straight down, and ENDS at the cheekbone. Each seam is short: its whole length is only about one third of the helmet's height. Below the ends of the seams the lower face, from the cheekbones to the chin, is one single unbroken plate with no lines, no seams and no panel breaks at all. Each seam is a narrow crack where two plates have parted, with clean sharp edges and a fine dark mesh visible inside. The two seams are exact mirror images. No small zigzags, no saw teeth, no serrations.

SURFACE. Thin, flat, angular plates overlapping slightly, large smooth planes separated by sharp chamfered edges and narrow bevelled facets. A central ridge runs over the top of the head with a few V-shaped panel lines branching from it. At the back the shell flows down into a short, closed, integrated neck guard.

MATERIAL. Matte silver-steel, microscopically rough; polished chamfer edges catch the light. Very faint recessed channel lines cross the surface like unlit data paths. Monochrome, form carried by light and shadow.

AVOID: eye holes, eye slits, open face, T-shaped or Y-shaped opening, visor, glass, lenses, goggles, glowing parts, lights, seams reaching the chin, rounded egg shape, cheek guards, Corinthian, Spartan, Mandalorian or knight helmet, dome, crest, fins, horns, spikes, ear discs, antennas, respirator, filters, vents, grilles, rivets, bolts, cables, straps, gold trim, hexagon or honeycomb patterns, organic shapes, text, logos, watermark.
```

## Follow-up edits (attach the last image)

- Seam too long: `Keep this exact helmet. Shorten both face seams so they end at the cheekbones; the lower third of the face must be completely smooth.`
- After round 4: `Keep this exact helmet design. Three changes only. 1) Make it shorter and more compact: height to width about 1.15 to 1, like a real head in a motorcycle helmet, not elongated. 2) Remove the raised panel over the ear: the side of the head is one flat continuous plate from temple to back of skull. 3) Each vertical line coming down from the brow must stop at the cheekbone, about one third of the helmet's height; below the cheekbones the face is one single unbroken plate with no lines at all.`
- Too soft: `Keep this exact helmet. Make it more aggressive through geometry only: a sharp vertical crease down the middle of the face, a heavier overhanging brow edge, and a narrower, more angular jaw.`
- For the 3D generator, once the design is chosen: `This exact helmet, single three-quarter front view, centered, whole helmet in frame with margin, plain pure white background, soft even lighting, no shadows on the background.`
