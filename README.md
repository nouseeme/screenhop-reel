# Screen-Hop Reel

A vertical **9:16 (`1080x1920`) analog stop-motion screen-hop** photo reel generator and AI agent skill, refined from the original `screen-hop` concept in [`kjagsadvisors/keeran.ai`](https://github.com/kjagsadvisors/keeran.ai).

Each photo pulls back into a permanently nested tile inside the next photo—locked inside a motionless `3:4` window on pure black, with zero borders, zero fades, subject-aware cropping, subtle analog film grain, and optional prompt-driven side text.

## What's Included

- **`SKILL.md`** — Reusable agent skill instructions (compatible with Gemini Skills / Claude Code / Agent Skills).
- **`TASTE.md`** — Framing, palette ordering, face-safe landing spots, and analog pacing guide.
- **`render_screenhop.py`** — Standalone Python CLI renderer (H.264 MP4 + landed-frame contact sheet).

## Key Features

- **Locked `3:4` window on pure black `9:16`** (`1080x1440` centered inside `1080x1920`, `240px` motionless bars top & bottom — zero pulsing bars).
- **Analog stop-motion cadence**: `7.5 fps` stepped look (`4` frames held per step at `30 fps`), `7` exponential pull-back steps (`~8.3x` down to `12%` width), `0.80s` opening hold, `0.27s` landed breath per hop, and `+/-5.5 px` micro-shake settling to `0`.
- **Frameless persistent nesting**: Every previous photo stays permanently baked into the next frame with zero borders, shadows, or alpha fades.
- **Subject-aware smart cropping**: Custom `crop_bias` per photo keeps faces, hands, and subjects framed cleanly instead of blind center crops.
- **Prompt-driven side text**: Optional tight-tracked (`-2.0 px`) white side-edge text via `--left-text` / `--right-text` (off by default unless requested).
- **Silent by default**: Exports clean silent H.264 MP4 so you can add your own audio track without forcing the duration (or pass `--audio` to mux a track).

## Quick Start

Install dependencies:

```bash
pip install opencv-python-headless numpy pillow pillow-heif imageio-ffmpeg
```

Create a `manifest.json`:

```json
{
  "opener_hold": 24,
  "ender_hold": 32,
  "photos": [
    {"path": "photos/01.jpg", "landing_spot": [0.50, 0.50], "crop_bias": [0.50, 0.50]},
    {"path": "photos/02.jpg", "landing_spot": [0.78, 0.18], "crop_bias": [0.50, 0.85]},
    {"path": "photos/03.jpg", "landing_spot": [0.22, 0.17], "crop_bias": [0.50, 0.50]}
  ]
}
```

Render the reel and a verification contact sheet:

```bash
python3 render_screenhop.py \
  --manifest manifest.json \
  --output screenhop_9x16.mp4 \
  --contact-sheet landed_sheet.jpg \
  --left-text "my 2026" \
  --right-text "in pictures"
```

Omit `--left-text` and `--right-text` (or pass `--no-text`) for a clean text-free reel. Pass `--audio track.m4a` if you want to mux audio directly.

## Credits

Inspired by and refined from [`kjagsadvisors/keeran.ai`](https://github.com/kjagsadvisors/keeran.ai) (`screen-hop`).
