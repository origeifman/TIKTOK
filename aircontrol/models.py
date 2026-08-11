"""Downloads the MediaPipe hand model file on first run.

Modern MediaPipe does not ship the hand-tracking model inside the pip package.
It expects you to hand it a `.task` file - a bundle containing the trained
neural networks that find a hand and locate its 21 landmarks.

It is about 7.8 MB, downloaded once from Google's official model store and then
cached in the `models/` folder. After that first download the app works fully
offline.
"""

from __future__ import annotations

import shutil
import urllib.error
import urllib.request
from pathlib import Path

from .config import PROJECT_ROOT

# The official model bundle, from Google's MediaPipe model card page:
# https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker
HAND_LANDMARKER_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)

# A sanity floor: anything smaller than this is a truncated download or an
# error page saved with a .task extension, not a real model.
MIN_PLAUSIBLE_BYTES = 1_000_000


def resolve_model_path(configured_path: str) -> Path:
    """Turn the config.yaml path into an absolute path.

    A relative path is treated as relative to the project folder, so the app
    works no matter which directory you run it from.
    """
    path = Path(configured_path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def ensure_hand_landmarker_model(configured_path: str, auto_download: bool = True) -> Path:
    """Return the path to the model file, downloading it if it is missing.

    Raises SystemExit with instructions if it cannot be obtained, because
    without this file there is nothing the app can do.
    """
    path = resolve_model_path(configured_path)

    if path.exists() and path.stat().st_size >= MIN_PLAUSIBLE_BYTES:
        return path

    if path.exists():
        # Present but too small - a previous download was interrupted.
        print(f"[models] {path.name} looks incomplete ({path.stat().st_size} bytes). Re-downloading.")
        path.unlink()

    if not auto_download:
        raise SystemExit(
            f"[models] Model file not found: {path}\n"
            f"          auto_download_model is false in config.yaml, so download it yourself:\n"
            f"          {HAND_LANDMARKER_URL}\n"
            f"          and save it to that path."
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[models] Downloading the hand model (~7.8 MB, one time only)")
    print(f"[models]   from {HAND_LANDMARKER_URL}")
    print(f"[models]   to   {path}")

    # Download to a temporary name first, then rename. That way an interrupted
    # download can never leave a half-written file that looks valid.
    temp_path = path.with_suffix(path.suffix + ".part")
    try:
        with urllib.request.urlopen(HAND_LANDMARKER_URL, timeout=60) as response:
            with open(temp_path, "wb") as out_file:
                shutil.copyfileobj(response, out_file)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        temp_path.unlink(missing_ok=True)
        raise SystemExit(
            f"[models] Download failed: {exc}\n"
            f"          Check your internet connection, or download the file manually:\n"
            f"          {HAND_LANDMARKER_URL}\n"
            f"          and save it as: {path}"
        ) from exc

    size = temp_path.stat().st_size
    if size < MIN_PLAUSIBLE_BYTES:
        temp_path.unlink(missing_ok=True)
        raise SystemExit(
            f"[models] The download only produced {size} bytes, which is too small to be\n"
            f"          the model. You may be behind a proxy or captive portal that returned\n"
            f"          an error page. Try downloading it in a browser instead:\n"
            f"          {HAND_LANDMARKER_URL}"
        )

    temp_path.replace(path)
    print(f"[models] Done ({size / 1_000_000:.1f} MB). This will not happen again.")
    return path
