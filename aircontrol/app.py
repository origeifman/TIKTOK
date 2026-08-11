"""The main loop - this is the file that ties everything together.

Phase 1 does exactly four things, once per frame, forever:

    1. grab a frame from the webcam        (camera.py)
    2. find the hands in it                (hand_tracker.py)
    3. draw the skeleton + stats on it     (overlay.py)
    4. show it in a window and read a key

Nothing here touches your mouse or keyboard yet. That starts in Phase 2.
"""

from __future__ import annotations

import cv2

from . import overlay
from .camera import Camera
from .config import load_config
from .fps import FpsCounter
from .hand_tracker import HandTracker
from .models import ensure_hand_landmarker_model

# cv2.waitKey returns the ASCII code of the key that was pressed.
KEY_ESC = 27
KEY_Q = ord("q")
KEY_L = ord("l")
KEY_Z = ord("z")
KEY_M = ord("m")


def main() -> None:
    cfg = load_config()

    cam_cfg = cfg["camera"]
    track_cfg = cfg["hand_tracking"]
    window_cfg = cfg["debug_window"]
    zone_cfg = cfg["control_zone"]

    # Settings the keyboard shortcuts can flip while the app is running.
    # They start from config.yaml but are not written back to it - restart and
    # you are back to your configured values.
    draw_ids = bool(window_cfg["draw_landmark_ids"])
    show_zone = bool(window_cfg["show_active_zone"])

    fps_counter = FpsCounter()
    window_name = window_cfg["window_name"]

    print("[app] AirControl Phase 1 - viewer only, your mouse is NOT controlled.")

    # Make sure the trained model file exists before we try to open anything.
    # On the very first run this downloads it (~7.8 MB); afterwards it is instant.
    model_path = ensure_hand_landmarker_model(
        track_cfg["model_path"],
        auto_download=track_cfg["auto_download_model"],
    )

    print("[app] Loading the MediaPipe hand model (first run can take a few seconds)...")

    # `with` on both objects guarantees the webcam is released and the model is
    # closed even if something below raises an exception.
    with Camera(
        index=cam_cfg["index"],
        width=cam_cfg["width"],
        height=cam_cfg["height"],
        mirror=cam_cfg["mirror"],
    ) as camera, HandTracker(
        model_path=model_path,
        max_hands=track_cfg["max_hands"],
        min_detection_confidence=track_cfg["min_detection_confidence"],
        min_presence_confidence=track_cfg["min_presence_confidence"],
        min_tracking_confidence=track_cfg["min_tracking_confidence"],
    ) as tracker:

        print("[app] Running. Press Esc or Q in the window to quit.")
        consecutive_failures = 0

        while True:
            # --- 1. grab a frame ------------------------------------------
            ok, frame = camera.read()
            if not ok or frame is None:
                # An occasional dropped frame is normal; many in a row is not.
                consecutive_failures += 1
                if consecutive_failures > 30:
                    print("[app] Lost the camera (30 failed reads in a row). Exiting.")
                    break
                continue
            consecutive_failures = 0

            # --- 2. find the hands ----------------------------------------
            hands = tracker.process(frame)

            # --- 3. draw on the frame -------------------------------------
            fps_counter.tick()

            if show_zone:
                overlay.draw_control_zone(frame, zone_cfg["x_margin"], zone_cfg["y_margin"])

            for hand in hands:
                overlay.draw_hand(frame, hand, draw_ids=draw_ids)

            if not hands:
                overlay.draw_no_hand_hint(frame)

            overlay.draw_hud(frame, fps_counter.fps, hands, phase_note="- (phase 3)")
            overlay.draw_help(frame)

            # --- 4. show it and handle keys -------------------------------
            if window_cfg["show"]:
                cv2.imshow(window_name, frame)

            # waitKey(1) waits 1ms for a keypress AND lets OpenCV redraw the
            # window. Without it the window would freeze, so it is required
            # even when we do not care about the key.
            # The & 0xFF keeps only the low 8 bits, which some platforms need.
            key = cv2.waitKey(1) & 0xFF

            if key in (KEY_ESC, KEY_Q):
                print("[app] Quit key pressed.")
                break
            elif key == KEY_L:
                draw_ids = not draw_ids
            elif key == KEY_Z:
                show_zone = not show_zone
            elif key == KEY_M:
                camera.mirror = not camera.mirror
                print(f"[app] Mirror {'on' if camera.mirror else 'off'}.")

            # If the user closes the window with the X button, keep the process
            # from carrying on invisibly in the background. Some OpenCV builds
            # raise instead of returning -1 for a window that no longer exists,
            # so treat an error the same as "it's gone".
            if window_cfg["show"]:
                try:
                    still_open = cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) >= 1
                except cv2.error:
                    still_open = False
                if not still_open:
                    print("[app] Window closed.")
                    break

    cv2.destroyAllWindows()
    print("[app] Stopped cleanly.")


if __name__ == "__main__":
    main()
