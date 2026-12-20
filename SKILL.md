---
name: screen-hop-reel
description: Create vertical 9:16 analog stop-motion screen-hop recap reels from a set of photos, with a locked 3:4 window on pure black, persistent frameless recursive nesting, subject-aware cropping, subtle film grain, and optional prompt-driven tight-tracked side text. Use when the user asks to make a screen-hop reel, a "my year in pictures" recap video, a nested zoom-out photo montage, or an analog stop-motion photo reel.
---

# Screen-Hop Reel

Build a vertical 9:16 (`1080x1920`) analog stop-motion screen-hop video where each photo pulls back into a nested tile inside the next photo, staying permanently embedded without fades, borders, or pulsing black bars.

## When to Use

- The user uploads a batch of photos and asks for a screen-hop video, a "year in pictures" reel, or a recursive zoom-out montage.
- The user wants an analog stop-motion cadence (`7.5 fps` stepped look inside a `30 fps` MP4) rather than smooth digital motion.
- The user wants a silent vertical reel ready for their own music track, or wants to mux a custom audio file.

## Workflow

1. **Install dependencies** if missing: `opencv-python-headless`, `numpy`, `pillow`, `pillow-heif`, `imageio-ffmpeg`.

2. **Inspect and order photos**:
   - Check each photo's aspect ratio, lighting (luminance and warmth), and main subjects.
   - Order the sequence along a smooth luminance and mood arc (for example, dark/warm indoor or night shots progressing into golden hour and bright daylight/sky scenes).
   - Pick a strong, clear opener (and respect any user ordering constraints).

3. **Choose subject-aware 3:4 crop biases and landing spots**:
   - Every photo is cropped to an exact `3:4` master (`2160x2880`) so the locked `1080x1440` window on `1080x1920` pure black never pulses or shifts aspect ratios.
   - Set `crop_bias` (`[bx, by]`, `0.0` = top/left, `0.5` = center, `1.0` = bottom/right) intentionally for non-3:4 photos so heads, hands, and key subjects stay framed.
   - Set `landing_spot` (`[cx, cy]` in `0.0..1.0`) for each photo after the opener so the nested previous photo lands in clean negative space (sky, wall, ceiling, foliage, table) and never overlaps a face. Alternate left, right, upper, and lower spots for dynamic visual energy.

4. **Set prompt-driven side text (never hardcode)**:
   - Never hardcode a fixed title or year into the video.
   - Read `left_text` and `right_text` directly from the user's prompt (for example, if the user asks for `"summer in bali"` split across left/right as `"summer"` and `"in bali"`, or use the exact strings they provide).
   - If the user does not ask for text overlay, leave both `left_text` and `right_text` empty (`""`) for a clean text-free reel.

5. **Write a JSON manifest** describing the sequence and run `scripts/render_screenhop.py`:

```json
{
  "left_text": "",
  "right_text": "",
  "tracking": -2.0,
  "opener_hold": 24,
  "ender_hold": 32,
  "photos": [
    {"path": "photo_01.jpg", "landing_spot": [0.50, 0.50], "crop_bias": [0.50, 0.50]},
    {"path": "photo_02.jpg", "landing_spot": [0.78, 0.18], "crop_bias": [0.50, 0.85]}
  ]
}
```

Run the renderer (pass `--left-text` / `--right-text` to set or override side text directly from the CLI, or omit them for no text):

```bash
python3 scripts/render_screenhop.py \
  --manifest manifest.json \
  --output output/screenhop_9x16.mp4 \
  --contact-sheet debug/landed_sheet.jpg \
  --left-text "<left text from user prompt>" \
  --right-text "<right text from user prompt>"
```

Pass `--audio track.m4a` only if the user explicitly wants audio muxed; default to silent MP4 so the user can add music directly in their social app without forcing the duration.

6. **Visually inspect the contact sheet before delivering**:
   - Open `debug/landed_sheet.jpg` and check every single landed frame.
   - Verify no nested cutout covers a face, no subject is awkwardly cropped, and the side text (if enabled) matches the user's prompt cleanly.
   - Adjust any `landing_spot`, `crop_bias`, or text options and re-render if needed.

## Key Motion and Visual Defaults

- **Canvas**: `1080x1920` pure black (`#000000`) with a locked `1080x1440` (`3:4`) window centered vertically (`240px` motionless top/bottom bars).
- **Analog cadence**: `30 fps` container holding `4` frames per step (`7.5 fps` stop-motion feel), `7` exponential pull-back steps (`~8.3x` down to `12%` width), `8-frame` (`0.27s`) landed breath (`1.20s` per hop), `24-frame` (`0.80s`) opening hold, and `32-frame` (`1.07s`) closing hold.
- **Persistent frameless nesting**: Each prior photo stays permanently baked into the next photo with zero borders, drop shadows, perspective warps, or alpha fades.
- **Screen-space linear anchor**: Anchor the nested tile linearly from window center to its final resting coordinate with subtle `+/-5.5 px` analog micro-shake that settles to `0` at landing so tiles never whip off-screen mid-zoom.
- **Film grade**: Subtle `light` grade (gentle highlight warmth, lifted blacks, fine analog grain).
- **Side text**: Optional prompt-driven pure white sans-serif (`38px`, `-2.0 px` letter tracking, soft `4px` shadow) centered vertically at left/right margins (`46px`). Empty by default unless requested in the prompt.

## Gotchas

- Do not hardcode year or title text; always take overlay text from the user's prompt or omit it when unrequested.
- Do not mix aspect ratios per hop inside 9:16; changing window heights creates distracting pulsing black bars. Always lock the `3:4` window with intentional `crop_bias`.
- Do not use smooth `24 fps` or `30 fps` frame-by-frame interpolation or alpha fade-ins; that destroys the tactile analog stop-motion feel.
- Do not start immediately on the first pull-back without an opening hold (`24` frames / `0.80s`), or viewers cannot read the opening photo.
- Always check the generated contact sheet before presenting the final video. See `references/TASTE.md` for framing and curation principles.
