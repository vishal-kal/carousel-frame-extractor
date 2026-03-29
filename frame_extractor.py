#!/usr/bin/env python3
"""
frame_extractor.py — Standup carousel frame tool
Usage: python3 frame_extractor.py <video_file> [--interval 0.5] [--output ./frames]

What it does:
  1. Extracts one frame every N seconds from your video
  2. Scores each frame for blur (motion blur = low score, sharp = high score)
  3. Keeps only the sharpest frames (filters out blurry ones automatically)
  4. Saves individual frames as high-res PNGs ready to drag into Canva
  5. Generates a contact sheet — a grid image you can scan visually to pick your shots

You can then just drag the frames you like straight into your Canva template.
"""

import subprocess
import sys
import os
import argparse
import json
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
except ImportError:
    print("Missing required packages. Install them with:")
    print("  pip install Pillow numpy")
    sys.exit(1)


def get_video_duration(video_path):
    """Get video duration in seconds using ffprobe."""
    result = subprocess.run([
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", str(video_path)
    ], capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def extract_frames(video_path, output_dir, interval=0.5):
    """Extract frames at regular intervals using ffmpeg."""
    output_dir = Path(output_dir)
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    print(f"  Extracting frames every {interval}s from: {Path(video_path).name}")
    duration = get_video_duration(video_path)
    print(f"  Video duration: {duration:.1f}s — expect ~{int(duration / interval)} frames")

    # ffmpeg: extract frame every N seconds, scale to 1080 wide (keeps aspect ratio)
    pattern = str(raw_dir / "frame_%05d.png")
    cmd = [
        "ffmpeg", "-i", str(video_path),
        "-vf", f"fps=1/{interval},scale=1080:-2",
        pattern,
        "-loglevel", "error",
        "-y"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ERROR: ffmpeg failed:\n{result.stderr}")
        sys.exit(1)

    frames = sorted(raw_dir.glob("frame_*.png"))
    print(f"  Extracted {len(frames)} raw frames")
    return frames, duration, interval


def blur_score(image_path):
    """
    Laplacian variance — standard blur detection.
    Sharp frames have high variance (lots of edges).
    Blurry/motion frames have low variance (soft edges).
    Returns a score: higher = sharper.
    """
    img = Image.open(image_path).convert("L")  # grayscale
    # Resize to 320px wide for speed
    img = img.resize((320, int(320 * img.height / img.width)), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)

    # Laplacian kernel
    kernel = np.array([[0, 1, 0],
                        [1, -4, 1],
                        [0, 1, 0]], dtype=np.float32)
    # Manual 2D convolution (no scipy needed)
    h, w = arr.shape
    pad = np.pad(arr, 1, mode='edge')
    laplacian = np.zeros_like(arr)
    for di in range(3):
        for dj in range(3):
            laplacian += pad[di:di+h, dj:dj+w] * kernel[di, dj]
    return float(np.var(laplacian))


def filter_sharp_frames(frames, threshold_percentile=40):
    """
    Score all frames and keep the top ones.
    Drops the bottom N% by sharpness — those are your blurry/motion frames.
    """
    print(f"  Scoring {len(frames)} frames for sharpness...")
    scored = []
    for i, f in enumerate(frames):
        score = blur_score(f)
        scored.append((score, f))
        if (i + 1) % 10 == 0 or (i + 1) == len(frames):
            print(f"    Scored {i+1}/{len(frames)}...")

    scores = [s for s, _ in scored]
    threshold = np.percentile(scores, threshold_percentile)
    sharp = [(s, f) for s, f in scored if s >= threshold]
    sharp.sort(key=lambda x: -x[0])  # best first

    print(f"  Kept {len(sharp)} sharp frames (dropped bottom {threshold_percentile}% by blur score)")
    return sharp


def save_sharp_frames(sharp_frames, output_dir, interval):
    """Save sharp frames with timestamp in filename."""
    picks_dir = Path(output_dir) / "picks"
    picks_dir.mkdir(exist_ok=True)

    saved = []
    for rank, (score, frame_path) in enumerate(sharp_frames):
        # Recover timestamp from frame number
        frame_num = int(frame_path.stem.split("_")[1])
        timestamp = frame_num * interval
        minutes = int(timestamp // 60)
        seconds = timestamp % 60

        # Filename: rank + timestamp + score (so you know which frames are sharpest)
        out_name = f"pick_{rank+1:03d}_at_{minutes:02d}m{seconds:04.1f}s_sharpness{int(score)}.png"
        out_path = picks_dir / out_name

        # Copy (keep full resolution)
        img = Image.open(frame_path)
        img.save(out_path, "PNG")
        saved.append((rank + 1, timestamp, score, out_path))

    print(f"  Saved {len(saved)} frames to: {picks_dir}")
    return saved, picks_dir


def make_contact_sheet(sharp_frames, output_dir, video_name, interval, cols=5):
    """
    Generate a contact sheet — a grid of thumbnails you can visually scan.
    Each thumbnail shows the frame with its rank and timestamp.
    """
    print("  Building contact sheet...")

    thumb_w = 300
    padding = 8
    label_h = 36

    # Cap at 100 frames for the contact sheet (the best ones)
    display_frames = sharp_frames[:100]

    rows = (len(display_frames) + cols - 1) // cols
    sheet_w = cols * (thumb_w + padding) + padding
    sheet_h = rows * (thumb_w + label_h + padding) + padding + 60  # 60 for header

    sheet = Image.new("RGB", (sheet_w, sheet_h), (30, 30, 30))
    draw = ImageDraw.Draw(sheet)

    # Header
    draw.rectangle([0, 0, sheet_w, 52], fill=(20, 20, 20))
    draw.text((padding, 10), f"{video_name} — top {len(display_frames)} sharpest frames",
              fill=(220, 220, 220))
    draw.text((padding, 30), "Numbers = rank (1 = sharpest). Timestamp shown below each frame.",
              fill=(150, 150, 150))

    for i, (score, frame_path) in enumerate(display_frames):
        col = i % cols
        row = i // cols
        x = padding + col * (thumb_w + padding)
        y = 60 + padding + row * (thumb_w + label_h + padding)

        # Thumbnail
        img = Image.open(frame_path)
        aspect = img.height / img.width
        thumb_h = int(thumb_w * aspect)
        thumb = img.resize((thumb_w, thumb_h), Image.LANCZOS)

        # Paste thumbnail (crop height if taller than thumb_w)
        paste_h = min(thumb_h, thumb_w)
        sheet.paste(thumb.crop((0, 0, thumb_w, paste_h)), (x, y))

        # Rank badge (top-left corner)
        rank = i + 1
        badge_color = (255, 200, 0) if rank <= 10 else (100, 180, 255) if rank <= 30 else (180, 180, 180)
        draw.rectangle([x, y, x + 36, y + 22], fill=(0, 0, 0, 180))
        draw.text((x + 4, y + 4), f"#{rank}", fill=badge_color)

        # Label strip below frame
        label_y = y + paste_h
        draw.rectangle([x, label_y, x + thumb_w, label_y + label_h], fill=(45, 45, 45))

        # Recover timestamp
        frame_num = int(frame_path.stem.split("_")[1])
        ts = frame_num * interval
        minutes = int(ts // 60)
        secs = ts % 60
        draw.text((x + 4, label_y + 4), f"{minutes:02d}:{secs:04.1f}  sharpness: {int(score)}",
                  fill=(200, 200, 200))

    sheet_path = Path(output_dir) / f"contact_sheet_{video_name}.jpg"
    sheet.save(sheet_path, "JPEG", quality=88)
    print(f"  Contact sheet saved: {sheet_path}")
    return sheet_path


def main():
    parser = argparse.ArgumentParser(
        description="Extract sharp frames from standup video for Instagram carousels"
    )
    parser.add_argument("video", help="Path to your video file (mp4, mov, etc.)")
    parser.add_argument("--interval", type=float, default=0.5,
                        help="Extract one frame every N seconds (default: 0.5)")
    parser.add_argument("--output", default="./carousel_frames",
                        help="Output directory (default: ./carousel_frames)")
    parser.add_argument("--keep", type=int, default=40,
                        help="Keep top N%% sharpest frames, drop the rest (default: 40, meaning drop bottom 60%%)")
    parser.add_argument("--cols", type=int, default=5,
                        help="Columns in contact sheet (default: 5)")
    parser.add_argument("--keep-raw", action="store_true",
                        help="Keep the raw extracted frames after picking (deleted by default)")
    args = parser.parse_args()

    video_path = Path(args.video)
    if not video_path.exists():
        print(f"ERROR: File not found: {video_path}")
        sys.exit(1)

    video_name = video_path.stem
    output_dir = Path(args.output) / video_name
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*55}")
    print(f"  Frame Extractor — {video_name}")
    print(f"{'='*55}")

    # Step 1: Extract frames
    print("\n[1/4] Extracting frames...")
    frames, duration, interval = extract_frames(video_path, output_dir, args.interval)

    # Step 2: Score and filter
    print("\n[2/4] Filtering blurry frames...")
    drop_pct = 100 - args.keep
    sharp = filter_sharp_frames(frames, threshold_percentile=drop_pct)

    # Step 3: Save picks
    print("\n[3/4] Saving sharp frames...")
    saved, picks_dir = save_sharp_frames(sharp, output_dir, interval)

    # Step 4: Contact sheet
    print("\n[4/4] Generating contact sheet...")
    sheet_path = make_contact_sheet(sharp, output_dir, video_name, interval, cols=args.cols)

    # Clean up raw frames unless user wants to keep them
    if not args.keep_raw:
        import shutil
        shutil.rmtree(output_dir / "raw")

    # Summary
    print(f"\n{'='*55}")
    print(f"  Done!")
    print(f"{'='*55}")
    print(f"  Individual frames: {picks_dir}")
    print(f"  Contact sheet:     {sheet_path}")
    print(f"\n  Workflow:")
    print(f"  1. Open the contact sheet — scan the grid visually")
    print(f"  2. Note the rank numbers of frames you like (e.g. #3, #12, #27)")
    print(f"  3. Grab those files from the 'picks' folder by rank number")
    print(f"  4. Drag into your Canva template — done")
    print(f"\n  Tip: frames are named pick_001_at_... so rank 1 = sharpest overall.")
    print(f"       Gold badges (#1-10) are your best bets.\n")


if __name__ == "__main__":
    main()
