# Strategy — Draw the Cutest Puppy

## Goal
Win a pairwise AI-judge contest on first-glance cuteness. The judge weighs,
in order: (1) cuteness at first glance, (2) craft — composition, colour and
detail, (3) originality, (4) fit to the theme. Every choice below serves that
order.

## Design
- **One subject, huge in frame.** A golden cartoon puppy sits centre-frame and
  fills 70%+ of the 1024x1024 canvas, so the judge's eye lands on the face
  immediately — no small dog lost in a wide field.
- **Baby-schema face.** Oversized head (~55–60% of the dog's height), huge
  round glossy eyes with a large white highlight plus a small sparkle, short
  muzzle, small brown nose, smiling mouth with a pink tongue sticking out,
  soft blushing cheeks, and a small tuft on the forehead.
- **Floppy ears.** Long brown ears drooping beside the cheeks, darker than the
  golden fur — the warm contrast that reads instantly as "puppy".
- **Golden-hour palette.** Warm golden/cream fur, peach gradient sky, soft sun,
  gentle clouds, light-green grass hill, two daisies. A simple background on
  purpose: nothing competes with the face. No text, no clutter.
- **Joyful, not neutral.** The tongue-out smile and the curved tail give the
  pup a happy expression; a neutral face loses pairwise against a joyful one.

## Technique
- `main.py` is stdlib-only (a hand-written scanline rasteriser plus a minimal
  PNG encoder built on `zlib` + `struct`). No Pillow, no network: the grader
  runs python3.13 without Pillow, so an external imaging library would fail.
- Everything is drawn procedurally from ellipses, polygons and rotated
  ellipses — no photo or existing artwork is copied; every pixel is original.
- Deterministic: two runs produce byte-identical PNGs. The rendered
  `entry.png` is committed to the repo and `main.py` rewrites the same file to
  `/output/entry.png` at runtime.

## Why this beats the field
The visible entries cluster on the same golden-hour / meadow / daisy / floppy
ears standard. This entry keeps that proven palette but goes bolder on the one
thing the judge weighs first: a bigger, closer, happier face with the eyes as
the unmistakable focal point.
