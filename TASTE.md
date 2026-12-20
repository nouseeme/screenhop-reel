# Screen-Hop Reel Taste Guide

## 1. Sequence Order and Energy Arc

- Group photos by luminance and color temperature so transitions feel natural instead of jarring.
- A strong default progression moves from warm/dark indoor or night moments into golden hour and ends on bright open-sky or high-energy highlights.
- Give the opener a clear beat (`0.80s` / `24` frames at `30 fps`) so the viewer registers the first memory before the first pull-back starts.

## 2. Locked 3:4 Window and Subject-Aware Cropping

- Keep every photo locked to an exact `3:4` (`1080x1440`) window centered inside `1080x1920` pure black (`#000000`). Varying aspect ratios between hops causes pulsing black bars that break visual flow.
- Never blindly center-crop tall `9:16` or `2:3` portraits or wide `4:3` landscapes. Use `crop_bias` (`[bx, by]`) to trim empty ceilings, excess floor, or empty sky while keeping all faces, hands, and gestures comfortably framed.

## 3. Dynamic, Face-Safe Landing Spots

- Place each nested tile (`12%` frame width) in clean background negative space: sky, tree canopy, wall, hanging clothes, or table surface.
- Never let a nested tile overlap any person's head or face.
- Alternate landing zones across consecutive hops (upper-left, upper-right, lower-right, mid-right) so the eye travels dynamically across the frame.

## 4. Analog Feel Over Digital Smoothness

- Hold each pull-back step for `4` frames at `30 fps` (`7.5 fps` stop-motion cadence) across `7` exponential pull-back steps plus an `8-frame` landed breath.
- Keep nesting persistent and frameless: no white borders, no drop shadows, no alpha fade-ins, and no synthetic perspective cutouts.
- Pair subtle `+/-5.5 px` analog micro-shake (settling to `0` on landing) with a light film grade (warm highlights, gentle grain) for an organic tactile finish.

## 5. Typography and Audio

- Keep side-edge overlay text strictly prompt-driven (never hardcoded). When the user specifies a title or left/right phrase in their prompt, render it in clean white sans-serif with slightly tightened letter tracking (`-2.0 px`) and a soft dark shadow so it stays readable over bright sky or snow. When no text is requested, leave the frame clean.
- Output silent MP4 by default so the user can attach trending audio directly in their social editor without constraining video length.
