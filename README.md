# AirControl

Control your computer with your hands and a normal webcam. No mouse, no keyboard.

Built in phases so you can test each piece before the next one lands.

| Phase | What it adds | Status |
|-------|--------------|--------|
| **1** | Webcam window, hand skeleton, FPS counter. **Nothing controls the mouse.** | ✅ **you are here** |
| 2 | Index finger moves the cursor, smoothly. F9 on/off switch. | not started |
| 3 | Pinch to click, drag, right click, scroll. | not started |
| 4 | Two-hand "X" gesture sends Ctrl+W. Full config file. | not started |
| 5 | On-screen virtual keyboard. | not started |
| 6 | Offline speech-to-text dictation. | not started |

---

## Install

You need **Python 3.11**. Check with `python --version`.

### Windows (PowerShell)

```powershell
cd path\to\TIKTOK
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell refuses to run the activate script, run this once, then try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### macOS / Linux

```bash
cd path/to/TIKTOK
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run

```
python run.py
```

The **first run downloads a 7.8 MB model file** into `models/`. That needs
internet once; every run after that is fully offline.

A window opens showing your webcam. Hold a hand up.

### Keys (press them while the webcam window is focused)

| Key | Does |
|-----|------|
| `Esc` or `Q` | quit |
| `L` | show/hide the number of each of the 21 landmarks |
| `Z` | show/hide the control-zone rectangle |
| `M` | flip mirroring on/off |

---

## What to check before we move to Phase 2

1. You see yourself, **mirrored** — raise your right hand, it appears on the right.
2. A skeleton is drawn on your hand, and it follows you without lagging badly.
3. **FPS is 15 or higher.** Below that, gestures will feel awful later — see
   *Low FPS* in Troubleshooting.
4. Press `L`. Check that landmark **4** is your thumb tip, **8** your index
   fingertip, **12** your middle fingertip.
5. Watch the `pinch index` number in the corner. Touch your thumb and index
   finger together: it should drop to roughly **0.1–0.25**. Spread them apart:
   it should rise to **1.0 or more**.
6. Now move your hand **much closer to the camera and much further away** while
   holding the pinch. The number should stay about the same. That is the
   distance-independence working — it is what makes the clicks in Phase 3
   reliable. (`hand size px` will change a lot; that is expected and correct.)
7. Check you can comfortably reach all four corners of the cyan **control zone**
   box. From Phase 2 that box maps to your whole screen.

Tell me those all work and I will build Phase 2.

---

## The files

```
TIKTOK/
├── run.py               <- the file you run. Does nothing but start the app.
├── config.yaml          <- ALL your settings. Tune the app here, not in code.
├── requirements.txt     <- the list of libraries to install.
├── models/              <- the downloaded hand model lands here (not in git).
└── aircontrol/          <- the actual program.
    ├── __init__.py      <- marks this folder as a Python package.
    ├── config.py        <- reads config.yaml, fills in defaults for missing keys.
    ├── models.py        <- downloads the MediaPipe model file on first run.
    ├── camera.py        <- opens the webcam, hands out mirrored frames.
    ├── hand_tracker.py  <- MediaPipe. Turns a frame into 21 landmarks per hand,
    │                       and measures pinch distances. The heart of the app.
    ├── fps.py           <- a small averaged frames-per-second counter.
    ├── overlay.py       <- all the drawing on the debug window. No logic.
    └── app.py           <- the main loop that ties the above together.
```

The split matters later: when Phase 2 adds cursor control, it becomes a new
`mouse.py` plus a few lines in `app.py`. Nothing above has to change.

### How a single frame flows through it

```
camera.py          grab a frame from the webcam, flip it left-to-right
    ↓
hand_tracker.py    find hands -> 21 (x, y, z) landmarks each
    ↓
overlay.py         draw the skeleton, the numbers, the FPS on the frame
    ↓
app.py             show the window, check for a keypress, repeat ~30x a second
```

From Phase 2 a step gets inserted between tracking and drawing: *decide what
the hand means, and move the cursor*.

---

## Two things worth understanding

**1. Landmarks are "normalised".** MediaPipe reports positions as `0.0` to `1.0`
across the frame, not in pixels — `0.5, 0.5` is the middle whatever your camera
resolution is. `hand_tracker.py` converts to pixels only when it needs real
distances, because the frame is wider than it is tall, so "0.1 across" is a
bigger real distance than "0.1 down".

**2. Why every distance gets divided by the hand size.** Your thumb and index
fingertip are maybe 40 pixels apart when pinching close to the camera, but only
12 pixels apart when pinching two metres away. A fixed "click if closer than 20
pixels" rule would fire constantly at a distance and never up close.

So we measure the palm (wrist → base of middle finger) and divide by it. A pinch
is then about `0.15` at *any* distance. That one line is the difference between
gestures that work and gestures that feel broken — hence step 6 in the checklist
above.

---

## Troubleshooting

**`module 'mediapipe' has no attribute 'solutions'`**
You are running old tutorial code, not this app. Google **removed** the old
`mp.solutions.hands` API in current MediaPipe. This project uses the current
"Tasks" API instead. If you copy hand-tracking snippets off the internet,
expect almost all of them to hit this.

**Wrong camera / black window**
Change `camera.index` in `config.yaml` to `1`, then `2`. `0` is usually the
built-in one.

**"Could not open camera"**
Close Zoom / Teams / OBS / the Camera app first — only one program can use a
webcam at a time. On Windows also check *Settings → Privacy → Camera*. On macOS,
your Terminal needs camera permission in *System Settings → Privacy & Security*.

**Low FPS (under 15)**
In `config.yaml`, set `camera.width: 640` and `camera.height: 480`. Then make
sure the room is well lit — in dim light webcams silently drop to 15 FPS or
lower to keep the picture bright, and no amount of code can fix that.

**The skeleton jumps around / detects hands that are not there**
Raise `hand_tracking.min_detection_confidence` toward `0.8`. A busy background
(or a poster with hands on it) makes this worse.

**A wall of red `W0000 ...` lines when it starts**
Harmless. That is MediaPipe's C++ logging. The app is running fine.

**Do not `pip install opencv-python`**
It fights with `opencv-contrib-python`, which MediaPipe installs, because both
own the same `cv2` folder — installing then uninstalling one can break the
other. `requirements.txt` explains it. If `import cv2` ever breaks, repair with:

```
pip install --force-reinstall opencv-contrib-python
```
