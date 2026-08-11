"""Hand detection with MediaPipe.

MediaPipe finds hands in an image and gives you 21 "landmarks" per hand - one
3D point per knuckle/joint/tip. This file wraps that in a friendlier shape:

    with HandTracker(model_path) as tracker:
        hands = tracker.process(frame)      # -> list[Hand]
        for hand in hands:
            print(hand.label, hand.point(INDEX_TIP))

The landmark numbering (memorise 4, 8 and 12 - they do all the work later):

     0     = wrist
     1-4   = thumb          (4  = thumb tip)
     5-8   = index finger   (8  = index fingertip  -> moves the cursor)
     9-12  = middle finger  (12 = middle fingertip -> right click)
    13-16  = ring finger
    17-20  = pinky

Full map: https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker

--- A note on MediaPipe versions, because tutorials will confuse you ----------
Nearly every tutorial you will find online uses `mp.solutions.hands`, the old
"Solutions" API. Google REMOVED it - in current MediaPipe (0.10.30+ and 1.x)
`mediapipe.solutions` does not exist, and that code dies with
"module 'mediapipe' has no attribute 'solutions'".

This file uses the current "Tasks" API instead. The two practical differences:
  * we load a model file ourselves (see models.py - downloaded on first run)
  * we call detect_for_video() with a timestamp, so MediaPipe knows the frames
    form a video and can follow a hand between frames instead of re-searching
    the whole image every time.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

# MediaPipe prints a wall of log spam on startup. This quiets it, and must
# happen before mediapipe is imported - hence the position of these lines.
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import mediapipe as mp  # noqa: E402  (deliberately after the env vars above)
from mediapipe.tasks import python as mp_tasks  # noqa: E402
from mediapipe.tasks.python import vision as mp_vision  # noqa: E402

# --- Landmark names, so the code reads as English instead of magic numbers ---
WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5  # the knuckle at the base of the index finger
INDEX_TIP = 8
MIDDLE_MCP = 9  # base of the middle finger - our "hand size" reference point
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_MCP = 17
PINKY_TIP = 20

# The pairs of landmarks joined by a bone, used to draw the skeleton.
# The old API had this as a constant; now we spell it out, which is no bad
# thing - you can read the shape of a hand straight off it.
HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),           # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),           # index
    (5, 9), (9, 10), (10, 11), (11, 12),      # middle
    (9, 13), (13, 14), (14, 15), (15, 16),    # ring
    (13, 17), (17, 18), (18, 19), (19, 20),   # pinky
    (0, 17),                                  # palm edge, wrist to pinky base
)


@dataclass
class Hand:
    """One detected hand in one frame.

    Attributes:
        label:      "Left" or "Right" - which of YOUR hands it is (correct as
                    long as the frame was mirrored before being processed).
        score:      how confident MediaPipe is about that Left/Right call.
        landmarks:  numpy array of shape (21, 3) holding x, y, z for each point.
                    x and y are NORMALISED: 0.0 to 1.0 across the frame, so they
                    do not change if you change the camera resolution.
                    z is rough depth (negative = closer to the camera) and we
                    mostly ignore it - a single 2D webcam cannot measure depth
                    reliably.
        frame_size: (width, height) of the frame in pixels, so this object can
                    convert its own normalised coordinates into pixels.
    """

    label: str
    score: float
    landmarks: np.ndarray
    frame_size: tuple[int, int]

    # -- coordinate helpers --------------------------------------------------

    def point(self, index: int) -> tuple[float, float]:
        """Pixel position (x, y) of one landmark, as floats."""
        width, height = self.frame_size
        x, y = self.landmarks[index, 0], self.landmarks[index, 1]
        return float(x * width), float(y * height)

    def point_int(self, index: int) -> tuple[int, int]:
        """Pixel position of one landmark, rounded - OpenCV drawing wants ints."""
        x, y = self.point(index)
        return int(round(x)), int(round(y))

    def points_px(self) -> np.ndarray:
        """All 21 landmarks as an array of pixel coordinates, shape (21, 2).

        Working in pixels (rather than the 0-1 normalised values) matters for
        measuring distances: the frame is wider than it is tall, so 0.1 of the
        width is a bigger real distance than 0.1 of the height. Converting to
        pixels first makes x and y comparable.
        """
        width, height = self.frame_size
        return self.landmarks[:, :2] * np.array([width, height], dtype=np.float32)

    # -- measurements --------------------------------------------------------

    @property
    def scale(self) -> float:
        """A reference "size of this hand in the frame", in pixels.

        We use the distance from the wrist (0) to the base of the middle finger
        (9) - roughly the length of the palm. That distance barely changes when
        you open or close your fingers, but it doubles when you move your hand
        twice as close to the camera.

        Dividing every other distance by this number is what makes the gestures
        work the same whether your hand is near or far from the camera.
        """
        points = self.points_px()
        palm = float(np.linalg.norm(points[MIDDLE_MCP] - points[WRIST]))
        # Guard against a divide-by-zero if the hand is a degenerate blob.
        return max(palm, 1e-6)

    def distance(self, a: int, b: int) -> float:
        """Straight-line distance between two landmarks, in pixels."""
        points = self.points_px()
        return float(np.linalg.norm(points[a] - points[b]))

    def normalised_distance(self, a: int, b: int) -> float:
        """Distance between two landmarks as a fraction of the hand's size.

        This is THE number the gestures are built on. Rough guide for
        thumb-tip to index-tip:
            ~0.2 or less  = fingers touching (a pinch)
            ~1.0 or more  = fingers well apart
        It stays about the same whether your hand is 30cm or 80cm from the lens.
        """
        return self.distance(a, b) / self.scale

    @property
    def pinch_index(self) -> float:
        """Normalised thumb-to-index distance (Phase 3: left click)."""
        return self.normalised_distance(THUMB_TIP, INDEX_TIP)

    @property
    def pinch_middle(self) -> float:
        """Normalised thumb-to-middle distance (Phase 3: right click)."""
        return self.normalised_distance(THUMB_TIP, MIDDLE_TIP)


class HandTracker:
    """Runs MediaPipe's hand model on frames and returns `Hand` objects.

    Use it with `with`, so the underlying model is always closed cleanly:

        with HandTracker(model_path) as tracker:
            hands = tracker.process(frame)
    """

    def __init__(
        self,
        model_path: str | Path,
        max_hands: int = 2,
        min_detection_confidence: float = 0.6,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        options = mp_vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(model_path)),
            # VIDEO mode = "these frames are a sequence". MediaPipe then tracks
            # a hand it has already found instead of scanning the whole image
            # again, which is both much faster and much steadier.
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)

        # VIDEO mode requires a timestamp in milliseconds that ALWAYS increases.
        # We generate our own from a frame counter rather than the clock: two
        # frames can easily land in the same millisecond, and a repeated
        # timestamp makes MediaPipe throw.
        self._frame_index = 0

    def process(self, frame_bgr: np.ndarray) -> list[Hand]:
        """Find the hands in one frame. Returns [] when no hand is visible."""
        height, width = frame_bgr.shape[:2]

        # MediaPipe wants RGB; OpenCV gives us BGR. Swapping the channel order
        # is a one-liner, and forgetting it is the classic beginner bug (the
        # model then performs badly on what it thinks is a blue-skinned person).
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

        # Wrap the numpy array in MediaPipe's own image type.
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)

        self._frame_index += 1
        result = self._landmarker.detect_for_video(mp_image, self._frame_index)

        if not result.hand_landmarks:
            return []

        hands: list[Hand] = []
        for idx, landmark_list in enumerate(result.hand_landmarks):
            # Convert MediaPipe's list of landmark objects into a plain numpy
            # array, so the rest of the codebase never deals with its types.
            coords = np.array(
                [[lm.x, lm.y, lm.z] for lm in landmark_list],
                dtype=np.float32,
            )

            # Handedness comes back as a parallel list, one entry per hand.
            # It is occasionally missing, so fall back rather than crash.
            label, score = "Unknown", 0.0
            if result.handedness and idx < len(result.handedness):
                category = result.handedness[idx][0]
                label = category.category_name or "Unknown"
                score = float(category.score)

            hands.append(
                Hand(
                    label=label,
                    score=score,
                    landmarks=coords,
                    frame_size=(width, height),
                )
            )

        return hands

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()
