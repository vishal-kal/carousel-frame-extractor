# carousel-frame-extractor

Turn any video into Instagram carousel frames automatically. It pulls out the sharpest, clearest moments so you can drag them straight into Canva.

---

## What you'll need (one-time setup)

You only do this once. I promise it's not as scary as it looks.

### Step 1 — Install Python

Go to [python.org/downloads](https://www.python.org/downloads/) and click the big yellow Download button. Run the installer. Done.

To check it worked, open **Terminal** (press `Cmd + Space`, type "Terminal", hit Enter) and type:

```
python3 --version
```

You should see something like `Python 3.11.4`. If you do, you're good.

### Step 2 — Install ffmpeg

ffmpeg is what actually reads your video file. Install it with this one command in Terminal:

```
brew install ffmpeg
```

> Don't have Homebrew? First run this (copy the whole line):
> ```
> /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
> ```
> Then run `brew install ffmpeg` again.

### Step 3 — Install the Python libraries

In Terminal, run:

```
pip install Pillow numpy
```

### Step 4 — Download this tool

Click the green **Code** button at the top of this page → **Download ZIP**. Unzip it somewhere easy to find, like your Desktop.

---

## How to use it

### Step 1 — Open Terminal and go to the folder

```
cd ~/Desktop/carousel-frame-extractor
```

(If you unzipped it somewhere else, replace `~/Desktop/carousel-frame-extractor` with wherever it is.)

### Step 2 — Run it on your video

Drag your video file into the Terminal window after typing this — it'll fill in the path for you:

```
python3 frame_extractor.py
```

So it ends up looking like:

```
python3 frame_extractor.py /Users/yourname/Desktop/myvideo.mp4
```

Hit Enter. It'll chug for a moment depending on how long your video is.

### Step 3 — Get your frames

When it's done, open the `carousel_frames` folder that appeared. Inside you'll find:

- **`picks/`** — your best frames as individual PNGs, ready to drag into Canva
- **`contact_sheet.jpg`** — a grid of all the frames so you can scan them visually and pick your favorites

The frames are numbered by sharpness — `pick_001` is the clearest shot overall.

---

## Options (totally optional)

You don't need any of these to get started. But if you want to tweak things:

| Option | What it does | Example |
|--------|-------------|---------|
| `--interval 1.0` | Grab a frame every 1 second instead of every 0.5s. Use this for longer videos. | `python3 frame_extractor.py myvideo.mp4 --interval 1.0` |
| `--keep 60` | Keep the top 60% sharpest frames instead of top 40%. More frames, some slightly blurrier. | `python3 frame_extractor.py myvideo.mp4 --keep 60` |
| `--output ~/Desktop/myframes` | Save the frames to a specific folder. | `python3 frame_extractor.py myvideo.mp4 --output ~/Desktop/myframes` |
| `--keep-raw` | Don't delete the raw extracted frames after processing. | `python3 frame_extractor.py myvideo.mp4 --keep-raw` |

---

## Something went wrong?

**"command not found: python3"** — Go back to Step 1 and install Python.

**"command not found: ffmpeg"** — Go back to Step 2 and install ffmpeg.

**"No module named PIL"** — Run `pip install Pillow numpy` and try again.

**The frames look blurry** — Try `--interval 0.25` to sample more often, or `--keep 20` to keep only the very sharpest frames.

**It ran but I got zero frames** — Your video might be very short. Try `--interval 0.1`.
