"""Webcam capture.

Wraps OpenCV's VideoCapture so the rest of the app just calls `camera.read()`
and gets back a frame that is already mirrored and ready to use.

Two small things this file handles that trip people up:

1. On Windows, OpenCV's default camera backend (MSMF) can take 5-10 seconds to
   open a webcam. Asking for the DirectShow backend makes it near-instant.
2. Mirroring. The raw webcam image is NOT mirrored - if you raise your right
   hand it appears on the left of the image, like watching a video of yourself.
   Flipping it horizontally gives the "selfie / mirror" view that feels natural
   AND is what MediaPipe expects in order to label hands Left/Right correctly.
"""

from __future__ import annotations

import sys

import cv2
import numpy as np


class Camera:
    """A webcam, opened once and read frame by frame.

    Designed to be used with `with`, which guarantees the camera is released
    even if the program crashes:

        with Camera(index=0) as cam:
            ok, frame = cam.read()
    """

    def __init__(
        self,
        index: int = 0,
        width: int = 1280,
        height: int = 720,
        mirror: bool = True,
    ) -> None:
        self.index = index
        self.requested_width = width
        self.requested_height = height
        self.mirror = mirror
        self.capture: cv2.VideoCapture | None = None

    # -- opening / closing ---------------------------------------------------

    def open(self) -> None:
        """Open the webcam, or exit with a helpful message if we can't."""
        # cv2.CAP_DSHOW = DirectShow, a Windows-only backend that opens fast.
        # On macOS/Linux we pass CAP_ANY, which means "you pick".
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        capture = cv2.VideoCapture(self.index, backend)

        if not capture.isOpened():
            raise SystemExit(
                f"[camera] Could not open camera index {self.index}.\n"
                f"          - Is another app (Zoom, Teams, OBS, Camera) using the webcam?\n"
                f"          - Try a different index in config.yaml: 1, then 2.\n"
                f"          - On Windows check Settings > Privacy > Camera.\n"
                f"          - On macOS allow camera access for your Terminal app."
            )

        # These are *requests*. The camera returns the closest size it supports.
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.requested_width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.requested_height)

        # A buffer of 1 means we always get the newest frame rather than a
        # queued-up old one. Less lag between your hand moving and the screen.
        # Not all cameras/backends support this, hence the try.
        try:
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except cv2.error:
            pass

        self.capture = capture

        actual_w = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"[camera] Opened index {self.index} at {actual_w}x{actual_h}.")

    def release(self) -> None:
        """Hand the webcam back to the operating system."""
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    # -- reading -------------------------------------------------------------

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Grab one frame.

        Returns (True, frame) on success or (False, None) if the camera hiccups.
        A frame is a numpy array shaped (height, width, 3) holding Blue, Green,
        Red values - OpenCV uses BGR order, not RGB. This matters later.
        """
        if self.capture is None:
            raise RuntimeError("Camera.read() called before Camera.open().")

        ok, frame = self.capture.read()
        if not ok or frame is None:
            return False, None

        if self.mirror:
            frame = cv2.flip(frame, 1)  # 1 = flip horizontally (left <-> right)

        return True, frame

    # -- `with` support ------------------------------------------------------

    def __enter__(self) -> "Camera":
        self.open()
        return self

    def __exit__(self, *exc_info) -> None:
        self.release()
