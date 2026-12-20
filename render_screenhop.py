#!/usr/bin/env python3
"""
Locked 3:4-in-9:16 Analog Stop-Motion Screen-Hop Renderer.

Usage:
  python3 render_screenhop.py --manifest manifest.json --output out.mp4 \
    [--left-text "left title"] [--right-text "right title"] [--tracking -2.0] \
    [--contact-sheet sheet.jpg] [--audio track.m4a]
"""

import argparse
import json
import os
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
import pillow_heif
import imageio_ffmpeg

pillow_heif.register_heif_opener()

OUT_W, OUT_H = 1080, 1920
WIN_W, WIN_H = 1080, 1440
PAD_Y = (OUT_H - WIN_H) // 2  # 240px motionless black bar top & bottom

FPS = 30
STEP_FRAMES = 4      # 7.5 fps analog stop-motion cadence (4 frames @ 30fps)
PULL_STEPS = 7       # 7 exponential pull-back steps per hop
LAND_HOLD = 8        # 0.27s brief breath on each landed photo
TARGET_FRAC = 0.12   # Nested tile width fraction (~8.33x pull-back)


def apply_light_grade(bgr, rng):
    """Subtle analog film grade: warm highlights, lifted blacks, gentle grain."""
    img = bgr.astype(np.float32) / 255.0
    img = np.clip(img * 0.96 + 0.025, 0.0, 1.0)
    img[:, :, 0] = np.clip(img[:, :, 0] * 0.98, 0.0, 1.0)
    img[:, :, 2] = np.clip(img[:, :, 2] * 1.02, 0.0, 1.0)
    h, w = img.shape[:2]
    gh, gw = max(1, h // 2), max(1, w // 2)
    grain = rng.normal(0.0, 0.014, (gh, gw, 1)).astype(np.float32)
    grain = cv2.resize(grain, (w, h), interpolation=cv2.INTER_LINEAR)[:, :, None]
    img = np.clip(img + grain, 0.0, 1.0)
    return (img * 255.0).astype(np.uint8)


def smart_crop_3x4(path, bias, rng, grade=True):
    """Crops photo cleanly to exact 3:4 (2160x2880 master) using subject-aware bias."""
    im = Image.open(path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    ow, oh = im.size
    target_ar = WIN_W / WIN_H
    cur_ar = ow / oh

    bx, by = bias
    if cur_ar > target_ar:
        nw = int(round(oh * target_ar))
        x0 = max(0, min(ow - nw, int(round((ow - nw) * bx))))
        im = im.crop((x0, 0, x0 + nw, oh))
    elif cur_ar < target_ar:
        nh = int(round(ow / target_ar))
        y0 = max(0, min(oh - nh, int(round((oh - nh) * by))))
        im = im.crop((0, y0, ow, y0 + nh))

    im = im.resize((WIN_W * 2, WIN_H * 2), Image.Resampling.LANCZOS)
    bgr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    return apply_light_grade(bgr, rng) if grade else bgr


def composite_fg_onto_bg(bg_photo, fg_photo, cx, cy):
    """Permanently embeds fg_photo (exact 3:4) onto bg_photo with zero borders or shadows."""
    out = bg_photo.copy()
    bh, bw = out.shape[:2]
    rw = max(2, int(round(TARGET_FRAC * bw)))
    rh = max(2, int(round(TARGET_FRAC * bh)))
    margin = 28
    x0 = max(margin, min(bw - rw - margin, int(round(cx * bw - rw * 0.5))))
    y0 = max(margin, min(bh - rh - margin, int(round(cy * bh - rh * 0.5))))
    fg_res = cv2.resize(fg_photo, (rw, rh), interpolation=cv2.INTER_AREA)
    out[y0:y0 + rh, x0:x0 + rw] = fg_res
    return out, (x0, y0, rw, rh)


def render_window_step(bg_master, fg_master, box_in_bg, step_frac, rng):
    """Renders one analog stop-motion pull-back step inside the locked 1080x1440 window."""
    MH, MW = bg_master.shape[:2]
    fx, fy, fw, fh = box_in_bg
    fg_cx_m = fx + fw * 0.5
    fg_cy_m = fy + fh * 0.5

    scale_base = WIN_W / MW
    fg_final_cx = fg_cx_m * scale_base
    fg_final_cy = fg_cy_m * scale_base

    full_zoom = MW / fw
    zoom = full_zoom ** (1.0 - step_frac)
    scale = scale_base * zoom

    u_pos = step_frac * step_frac * (3.0 - 2.0 * step_frac)
    shake_amp = 1.0 - step_frac
    jx = float(rng.uniform(-5.5, 5.5) * shake_amp)
    jy = float(rng.uniform(-5.5, 5.5) * shake_amp)

    target_cx = WIN_W * 0.5 + (fg_final_cx - WIN_W * 0.5) * u_pos + jx
    target_cy = WIN_H * 0.5 + (fg_final_cy - WIN_H * 0.5) * u_pos + jy

    tx = target_cx - fg_cx_m * scale
    ty = target_cy - fg_cy_m * scale
    M = np.float32([[scale, 0.0, tx], [0.0, scale, ty]])

    win = cv2.warpAffine(
        bg_master, M, (WIN_W, WIN_H),
        flags=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT_101,
    )

    out_w = max(2, int(round(fw * scale)))
    out_h = max(2, int(round(fh * scale)))
    x0 = int(round(target_cx - out_w * 0.5))
    y0 = int(round(target_cy - out_h * 0.5))

    fg_h0, fg_w0 = fg_master.shape[:2]
    interp = cv2.INTER_AREA if out_w < fg_w0 else cv2.INTER_LINEAR
    fg_res = cv2.resize(fg_master, (out_w, out_h), interpolation=interp)

    ox0, oy0 = max(0, x0), max(0, y0)
    ox1, oy1 = min(WIN_W, x0 + out_w), min(WIN_H, y0 + out_h)
    if ox1 > ox0 and oy1 > oy0:
        fx0, fy0 = ox0 - x0, oy0 - y0
        win[oy0:oy1, ox0:ox1] = fg_res[fy0:fy0 + (oy1 - oy0), fx0:fx0 + (ox1 - ox0)]

    return win


def _measure_tracked(text, font, tracking):
    total = 0.0
    for i, ch in enumerate(text):
        total += font.getlength(ch)
        if i < len(text) - 1:
            total += tracking
    return total


def _draw_tracked(draw, x, y, text, font, fill, tracking):
    cur_x = float(x)
    for ch in text:
        draw.text((cur_x, y), ch, font=font, fill=fill)
        cur_x += font.getlength(ch) + tracking


def build_text_overlay(left_text="", right_text="", tracking=-2.0, font_size=38, margin_x=46):
    """Builds optional minimal white side-edge text overlay with tight letter tracking."""
    if not left_text and not right_text:
        return None, None

    font_candidates = [
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ]
    font_path = next((p for p in font_candidates if os.path.exists(p)), None)
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()

    shadow = Image.new("RGBA", (WIN_W, WIN_H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    fg = Image.new("RGBA", (WIN_W, WIN_H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    cy = WIN_H // 2

    if left_text:
        l_box = sd.textbbox((0, 0), left_text, font=font)
        ly = cy - (l_box[3] - l_box[1]) // 2 - l_box[1]
        _draw_tracked(sd, margin_x, ly + 2, left_text, font, (0, 0, 0, 140), tracking)
        _draw_tracked(fd, margin_x, ly, left_text, font, (255, 255, 255, 245), tracking)

    if right_text:
        r_box = sd.textbbox((0, 0), right_text, font=font)
        ry = cy - (r_box[3] - r_box[1]) // 2 - r_box[1]
        rw = _measure_tracked(right_text, font, tracking)
        rx = WIN_W - margin_x - rw
        _draw_tracked(sd, rx, ry + 2, right_text, font, (0, 0, 0, 140), tracking)
        _draw_tracked(fd, rx, ry, right_text, font, (255, 255, 255, 245), tracking)

    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    combined = Image.alpha_composite(shadow, fg)
    arr = np.array(combined)
    bgr = cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR).astype(np.float32)
    alpha = arr[:, :, 3:4].astype(np.float32) / 255.0
    return bgr, alpha


def letterbox_9x16(win_img, text_bgr=None, text_alpha=None):
    if text_bgr is not None and text_alpha is not None:
        win_img = (win_img.astype(np.float32) * (1.0 - text_alpha) + text_bgr * text_alpha).astype(np.uint8)
    frame = np.zeros((OUT_H, OUT_W, 3), dtype=np.uint8)
    frame[PAD_Y:PAD_Y + WIN_H, 0:WIN_W] = win_img
    return frame


def save_contact_sheet(nested_photos, out_path, text_bgr, text_alpha, cols=5):
    thumbs = []
    for np_img in nested_photos:
        w_img = cv2.resize(np_img, (WIN_W, WIN_H), interpolation=cv2.INTER_AREA)
        full = letterbox_9x16(w_img, text_bgr, text_alpha)
        thumbs.append(cv2.resize(full, (270, 480), interpolation=cv2.INTER_AREA))
    rows_n = (len(thumbs) + cols - 1) // cols
    blank = np.zeros((480, 270, 3), dtype=np.uint8)
    while len(thumbs) < rows_n * cols:
        thumbs.append(blank)
    grid = np.vstack([np.hstack(thumbs[r * cols:(r + 1) * cols]) for r in range(rows_n)])
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cv2.imwrite(out_path, grid)


def main():
    ap = argparse.ArgumentParser(description="Render locked 3:4-in-9:16 analog screen-hop reel.")
    ap.add_argument("--manifest", required=True, help="JSON manifest describing photos and options")
    ap.add_argument("--output", required=True, help="Output MP4 path")
    ap.add_argument("--contact-sheet", default=None, help="Optional path for landed-frame verification grid")
    ap.add_argument("--audio", default=None, help="Optional audio file to mux (loops/trims to video duration)")
    ap.add_argument("--left-text", default=None, help="Optional left-side overlay text (overrides manifest)")
    ap.add_argument("--right-text", default=None, help="Optional right-side overlay text (overrides manifest)")
    ap.add_argument("--tracking", type=float, default=None, help="Letter tracking in px (default: -2.0)")
    ap.add_argument("--no-text", action="store_true", help="Disable all side overlay text")
    ap.add_argument("--seed", type=int, default=77, help="RNG seed for grain and micro-shake")
    args = ap.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    photos_cfg = cfg["photos"]
    if len(photos_cfg) < 2:
        raise ValueError("Manifest must contain at least 2 photos.")

    opener_hold = int(cfg.get("opener_hold", 24))
    ender_hold = int(cfg.get("ender_hold", 32))
    grade = bool(cfg.get("grade", True))

    if args.no_text:
        left_text, right_text = "", ""
    else:
        left_text = args.left_text if args.left_text is not None else cfg.get("left_text", "")
        right_text = args.right_text if args.right_text is not None else cfg.get("right_text", "")
    tracking = args.tracking if args.tracking is not None else float(cfg.get("tracking", -2.0))

    text_bgr, text_alpha = build_text_overlay(
        left_text=left_text,
        right_text=right_text,
        tracking=tracking,
    )

    rng = np.random.default_rng(args.seed)
    raw_photos = [
        smart_crop_3x4(item["path"], tuple(item.get("crop_bias", [0.5, 0.5])), rng, grade=grade)
        for item in photos_cfg
    ]

    nested_photos = [raw_photos[0]]
    nested_boxes = [None]
    for k in range(1, len(raw_photos)):
        cx, cy = photos_cfg[k].get("landing_spot", [0.5, 0.5])
        comp, box = composite_fg_onto_bg(raw_photos[k], nested_photos[k - 1], cx, cy)
        nested_photos.append(comp)
        nested_boxes.append(box)

    if args.contact_sheet:
        save_contact_sheet(nested_photos, args.contact_sheet, text_bgr, text_alpha)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    video_target = args.output if not args.audio else args.output + ".silent.tmp.mp4"

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{OUT_W}x{OUT_H}", "-pix_fmt", "bgr24", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        video_target,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    total_frames = 0

    def emit(win_img, repeat):
        nonlocal total_frames
        raw = letterbox_9x16(win_img, text_bgr, text_alpha).tobytes()
        for _ in range(repeat):
            proc.stdin.write(raw)
            total_frames += 1

    emit(cv2.resize(nested_photos[0], (WIN_W, WIN_H), interpolation=cv2.INTER_AREA), opener_hold)

    step_fracs = np.linspace(0.16, 0.90, PULL_STEPS)
    for k in range(len(nested_photos) - 1):
        fg_nested = nested_photos[k]
        bg_nested = nested_photos[k + 1]
        box_in_bg = nested_boxes[k + 1]

        for sf in step_fracs:
            w_img = render_window_step(bg_nested, fg_nested, box_in_bg, float(sf), rng)
            emit(w_img, STEP_FRAMES)

        landed = cv2.resize(bg_nested, (WIN_W, WIN_H), interpolation=cv2.INTER_AREA)
        emit(landed, ender_hold if k == len(nested_photos) - 2 else LAND_HOLD)

    proc.stdin.close()
    proc.wait()
    dur = total_frames / FPS

    if args.audio:
        fade_start = max(0.0, dur - 0.5)
        mux_cmd = [
            ffmpeg, "-y",
            "-i", video_target,
            "-stream_loop", "-1", "-i", args.audio,
            "-t", f"{dur:.3f}",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-af", f"afade=t=out:st={fade_start:.2f}:d=0.5",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            args.output,
        ]
        subprocess.run(mux_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.remove(video_target)

    print(f"Rendered {len(photos_cfg)} photos ({total_frames} frames, {dur:.2f}s) -> {args.output}")


if __name__ == "__main__":
    main()
