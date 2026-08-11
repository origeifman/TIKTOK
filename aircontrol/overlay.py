"""Everything drawn on the debug window.

Pure drawing code: it takes a frame plus some information and paints on top of
it. It never decides anything, which keeps the interesting logic in app.py.

A reminder about OpenCV colours: they are (Blue, Green, Red), NOT (R, G, B).
So (0, 0, 255) is red and (255, 0, 0) is blue.
"""

from __future__ import annotations

import cv2
import numpy as np

from .hand_tracker import (
    HAND_CONNECTIONS,
    INDEX_TIP,
    MIDDLE_TIP,
    THUMB_TIP,
    WRIST,
    Hand,
)

# --- Colours (B, G, R) -------------------------------------------------------
WHITE = (255, 255, 255)
GREY = (170, 170, 170)
BLACK = (0, 0, 0)
GREEN = (80, 220, 120)
CYAN = (230, 200, 60)
YELLOW = (60, 220, 250)
MAGENTA = (200, 80, 240)
ORANGE = (60, 160, 250)

FONT = cv2.FONT_HERSHEY_SIMPLEX

# The three landmarks the gestures will use, and the colour each gets so you
# can spot them instantly in the debug window.
KEY_LANDMARKS = {
    THUMB_TIP: (YELLOW, "4 thumb"),
    INDEX_TIP: (GREEN, "8 index"),
    MIDDLE_TIP: (MAGENTA, "12 middle"),
}


def _translucent_panel(
    frame: np.ndarray,
    x: int,
    y: int,
    width: int,
    height: int,
    alpha: float = 0.55,
    colour: tuple[int, int, int] = BLACK,
) -> None:
    """Darken a rectangle of the frame in place, so text on top stays readable.

    Works by blending a solid-colour block with that region of the image:
    result = tint*alpha + original*(1-alpha).
    """
    frame_h, frame_w = frame.shape[:2]
    x1, y1 = max(x, 0), max(y, 0)
    x2, y2 = min(x + width, frame_w), min(y + height, frame_h)
    if x2 <= x1 or y2 <= y1:
        return  # entirely off-screen, nothing to do

    region = frame[y1:y2, x1:x2]
    tint = np.full(region.shape, colour, dtype=np.uint8)
    cv2.addWeighted(tint, alpha, region, 1.0 - alpha, 0.0, dst=region)


def _text(
    frame: np.ndarray,
    text: str,
    position: tuple[int, int],
    colour: tuple[int, int, int] = WHITE,
    scale: float = 0.55,
    thickness: int = 1,
) -> None:
    """Draw text with a dark outline behind it so it stays legible on any background."""
    # Draw the same text thicker and black first: a cheap drop-shadow/outline.
    cv2.putText(frame, text, position, FONT, scale, BLACK, thickness + 2, cv2.LINE_AA)
    cv2.putText(frame, text, position, FONT, scale, colour, thickness, cv2.LINE_AA)


def _ui_scale(frame: np.ndarray) -> float:
    """How big to draw everything, relative to a 720p frame.

    All the sizes below (font sizes, dot radii, panel padding) were chosen to
    look right at 1280x720. If we used those exact pixel values on a 320x240
    webcam the status panel would cover half the picture, and on a 4K feed the
    text would be unreadably small. Scaling by frame height fixes both.
    """
    height = frame.shape[0]
    return float(np.clip(height / 720.0, 0.5, 1.6))


def _text_width(text: str, scale: float, thickness: int = 1) -> int:
    """How many pixels wide this text will be once drawn.

    Used to size panels and shrink text to fit. Without this, a 640x480 webcam
    ends up with the help line overlapping itself, because the layout was only
    ever eyeballed at 1280x720.
    """
    (width, _height), _baseline = cv2.getTextSize(text, FONT, scale, thickness)
    return width


def draw_hand(frame: np.ndarray, hand: Hand, draw_ids: bool = False) -> None:
    """Draw one hand's skeleton: bones, joints, and the three key fingertips."""
    points = hand.points_px().astype(int)
    ui = _ui_scale(frame)
    joint_radius = max(2, int(round(3 * ui)))
    tip_radius = max(4, int(round(9 * ui)))
    bone_thickness = max(1, int(round(2 * ui)))

    # 1. Bones - the lines between connected landmarks.
    for start_idx, end_idx in HAND_CONNECTIONS:
        cv2.line(
            frame,
            tuple(points[start_idx]),
            tuple(points[end_idx]),
            GREY,
            bone_thickness,
            cv2.LINE_AA,
        )

    # 2. Joints - a small dot on every one of the 21 landmarks.
    for idx, (x, y) in enumerate(points):
        cv2.circle(frame, (x, y), joint_radius, CYAN, -1, cv2.LINE_AA)
        if draw_ids:
            _text(frame, str(idx), (x + int(6 * ui), y - int(6 * ui)), WHITE, scale=0.38 * ui)

    # 3. The fingertips that will drive the gestures, drawn bigger and coloured.
    for idx, (colour, _name) in KEY_LANDMARKS.items():
        x, y = points[idx]
        cv2.circle(frame, (x, y), tip_radius, colour, -1, cv2.LINE_AA)
        cv2.circle(frame, (x, y), tip_radius, BLACK, 1, cv2.LINE_AA)

    # 4. A line between thumb and index, which IS the pinch distance you will
    #    be tuning in Phase 3. Seeing it makes the number meaningful.
    thumb = tuple(points[THUMB_TIP])
    index = tuple(points[INDEX_TIP])
    cv2.line(frame, thumb, index, GREEN, 1, cv2.LINE_AA)

    # 5. Which hand it is, written near the wrist.
    wrist_x, wrist_y = points[WRIST]
    _text(
        frame,
        f"{hand.label} ({hand.score:.0%})",
        (wrist_x - int(30 * ui), wrist_y + int(26 * ui)),
        ORANGE,
        0.5 * ui,
    )


def draw_control_zone(frame: np.ndarray, x_margin: float, y_margin: float) -> None:
    """Draw the rectangle that will map to your screen from Phase 2 onward.

    In Phase 1 this is purely a preview: it shows you how much of the camera
    view will actually be 'live', so you can position your webcam and check
    your hand can comfortably reach all four corners.
    """
    height, width = frame.shape[:2]
    ui = _ui_scale(frame)
    x1, y1 = int(width * x_margin), int(height * y_margin)
    x2, y2 = int(width * (1 - x_margin)), int(height * (1 - y_margin))

    cv2.rectangle(frame, (x1, y1), (x2, y2), CYAN, 1, cv2.LINE_AA)

    # Thicker corner marks make the box read as a "frame" rather than a border.
    corner = max(8, int(round(22 * ui)))
    thickness = max(1, int(round(3 * ui)))
    for cx, cy, dx, dy in (
        (x1, y1, 1, 1),
        (x2, y1, -1, 1),
        (x1, y2, 1, -1),
        (x2, y2, -1, -1),
    ):
        cv2.line(frame, (cx, cy), (cx + dx * corner, cy), CYAN, thickness, cv2.LINE_AA)
        cv2.line(frame, (cx, cy), (cx, cy + dy * corner), CYAN, thickness, cv2.LINE_AA)

    _text(frame, "control zone (preview)", (x1 + int(6 * ui), y1 - int(8 * ui)), CYAN, 0.45 * ui)


def draw_hud(frame: np.ndarray, fps: float, hands: list[Hand], phase_note: str) -> None:
    """Draw the status panel in the top-left corner."""
    lines: list[tuple[str, tuple[int, int, int]]] = [
        (f"FPS      {fps:5.1f}", GREEN if fps >= 20 else ORANGE),
        (f"hands    {len(hands)}", WHITE if hands else GREY),
        (f"gesture  {phase_note}", GREY),
    ]

    # One block of readings per detected hand. These numbers do nothing yet -
    # they are here so you can watch them while you pinch and learn what
    # threshold to put in config.yaml in Phase 3.
    for hand in hands:
        lines.append((f"[{hand.label}]", ORANGE))
        lines.append((f"  pinch index   {hand.pinch_index:.2f}", GREEN))
        lines.append((f"  pinch middle  {hand.pinch_middle:.2f}", MAGENTA))
        lines.append((f"  hand size px  {hand.scale:.0f}", GREY))

    ui = _ui_scale(frame)
    scale = 0.5 * ui
    line_height = max(10, int(round(22 * ui)))
    margin = max(4, int(round(10 * ui)))
    panel_height = int(14 * ui) + line_height * len(lines)

    # Size the panel to its widest line rather than a hard-coded guess, so the
    # readings never spill out over the video.
    text_width = max(_text_width(text, scale) for text, _colour in lines)
    panel_width = min(text_width + int(24 * ui), frame.shape[1] - 2 * margin)
    _translucent_panel(frame, margin, margin, panel_width, panel_height)

    y = margin + line_height
    for text, colour in lines:
        _text(frame, text, (margin + int(12 * ui), y), colour, scale=scale)
        y += line_height


def draw_help(frame: np.ndarray) -> None:
    """Draw the keyboard shortcuts along the bottom of the window.

    Picks the longest version of the text that actually fits, then shrinks the
    font if needed, so this stays readable on a 320x240 camera as well as 1080p.
    """
    height, width = frame.shape[:2]
    ui = _ui_scale(frame)
    available = width - int(28 * ui)

    long_text = "Esc / Q  quit     L  landmark numbers     Z  control zone     M  mirror"
    short_text = "Esc quit   L ids   Z zone   M mirror"

    scale = 0.5 * ui
    text = long_text if _text_width(long_text, scale) <= available else short_text

    # If even the short version is too wide, shrink the font until it fits
    # (never below 0.3, at which point it would be unreadable anyway).
    text_width = _text_width(text, scale)
    if text_width > available:
        scale = max(0.3, scale * available / text_width)

    bar_height = max(18, int(round(34 * ui)))
    _translucent_panel(frame, 0, height - bar_height, width, bar_height, alpha=0.5)
    _text(frame, text, (int(14 * ui), height - bar_height // 3), WHITE, scale=scale)


def draw_no_hand_hint(frame: np.ndarray) -> None:
    """Tell the user what to do when nothing is detected."""
    height, width = frame.shape[:2]
    ui = _ui_scale(frame)
    scale = 0.7 * ui
    text = "Show a hand to the camera"
    # Centre it properly by measuring it, rather than guessing an offset.
    x = max(4, (width - _text_width(text, scale, thickness=2)) // 2)
    _text(frame, text, (x, height // 2), WHITE, scale=scale, thickness=2)
