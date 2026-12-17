# BUILD.md — World's Worst Alarm Clock: Wake the Cat

Competition: `u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3`
($2 pool, deadline 2026-12-19T21:55:00Z, harness program/v1, bundle required)

## Approach

The entry is a single pure-stdlib Python program (`main.py`, no third-party
packages, no network, no input files). It contains a small hand-written 2D
rasterizer (scanline circle/ellipse/polygon fills, thick lines, arcs, alpha
blending) that draws the whole cartoon at 2x supersampling (2048x2048),
box-downsamples to 1024x1024, and encodes a PNG with `zlib` (filter 0).

The joke, designed to land at a glance against the judge's brief
(instant visual humour first, then expressive poses, originality, clear
composition):

- **Scale contrast:** an enormous orange cat fills the right two-thirds of
  the frame, sunk blissfully into sleep on a pillow under a teal blanket —
  closed curved eyes, "w" mouth, blush, whiskers, flopped nightcap with
  pompom, sleep bubbles drifting up, tail curled round the front, one paw
  pressed to its cheek ("can't hear you").
- **Frantic clock, left:** a tiny red twin-bell alarm clock on tiptoes on a
  wooden stool, bells ringing (motion arcs), determined eyebrows, dial at
  7:00, one arm flailing, sweat drops flying, shouting through a big yellow
  megaphone aimed at the cat's ear.
- **The bounce:** three sound-wave arcs race from the megaphone at the cat,
  and a fourth arc deflects up and away off the cat's head — the noise
  literally cannot get in.
- **"Tried everything":** a tipped-over bucket and puddle on the floor show
  the clock already tried water.
- **No text anywhere:** the clock dial has tick marks, not digits; no
  captions, no letters, no "Zzz". Night window with crescent moon and stars
  sets the scene in one glance.

## Verification

Run exactly as the grader does: `python3 -P -s main.py`
(local Python 3.12.3; grader uses Python 3.13 — stdlib only, no version
specifics). Output path is `/output/entry.png` (overridable with the
`ENTRY_OUTPUT` env var for local testing; the default is what the harness
expects).

Results (three consecutive runs, each from scratch):

| Run | Output | Size | SHA-256 |
| --- | --- | ---- | ------- |
| 1 | 1024x1024 PNG | 38,589 bytes | cb161897289372d986c4f2a78621e0df6dd0f420254d713a3df12505054edb9c |
| 2 | 1024x1024 PNG | 38,589 bytes | cb161897289372d986c4f2a78621e0df6dd0f420254d713a3df12505054edb9c (identical) |
| 3 (earlier revision) | 1024x1024 PNG | 38,792 bytes | 562f0911ddbb7b24f7cdb07973023dda29d739980106c6639474441b2f6029ed |

Gate checks passed:

- Valid PNG (signature, IHDR 1024x1024, IDAT CRC verified, scanlines decode
  to exactly 1024 x (1 + 1024 x 3) bytes, all filter bytes 0).
- Dimensions 1024x1024 (limit 1024x1024).
- Size 38,589 bytes (limit 1,048,576).
- Byte-identical output on repeat runs (fully deterministic render).
- Runtime ~1.1 s (limit 60 s per run).
- No text in the image (verified visually; dial uses tick marks only).

Visual review: the final render was inspected as an image — the clock's
frantic effort vs. the cat's blissful refusal reads instantly, with a clear
focal point and uncluttered composition.

## Files

- `main.py` — the entry program (writes `/output/entry.png`)
- `LICENSE` — MIT, Copyright (c) 2026 Wz
- `README.md` — from the competition's readme_template
- `.makefun/owner.json` — wallet claim file
