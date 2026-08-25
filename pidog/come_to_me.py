#!/usr/bin/env python3
"""Make the PiDog walk to you.

The dog looks for your face with its camera. When it finds you it turns until
you are in front of it, then walks toward you. When it gets close it stops,
sits, and wags its tail.

    sudo python3 come_to_me.py

Press Ctrl+C to stop it.

Put the dog on the FLOOR. Stand a few steps in front of it, facing it, with
your face lit from the front - the camera has to actually see your face.
"""

from time import sleep, time

from pidog import Pidog
from pidog.preset_actions import bark
from vilib import Vilib

# --- settings you can change ------------------------------------------------

# How close (in cm) the dog gets before it stops. Its nose sensor is not very
# accurate under about 10 cm, so do not go lower than that.
STOP_DISTANCE = 20

# How far off-centre your face can be (in camera pixels) before the dog turns
# its body instead of just its head. Smaller = the dog fusses and turns more.
TURN_THRESHOLD = 90

# Camera picture is 640 x 480, so the middle of it is here.
FRAME_CENTRE_X = 320
FRAME_CENTRE_Y = 240

# If the dog has not seen a face for this many seconds, it stops walking and
# waits. Stops it marching across the room after you have left.
LOST_FACE_TIMEOUT = 2.0

# ---------------------------------------------------------------------------

my_dog = Pidog()
sleep(0.5)


def look_at_face(yaw, pitch, face_x, face_y):
    """Nudge the head angles toward the face and return the new angles.

    We nudge a little at a time instead of jumping straight to the face,
    because jumping makes the head jerk and the picture blur.
    """
    error_x = face_x - FRAME_CENTRE_X
    error_y = face_y - FRAME_CENTRE_Y

    # Face is to the right of centre -> turn head right (negative yaw).
    if error_x > 15:
        yaw -= 0.5 * int(error_x / 30.0 + 0.5)
    elif error_x < -15:
        yaw += 0.5 * int(-error_x / 30.0 + 0.5)

    # Face is low in the picture -> look down.
    if error_y > 25:
        pitch -= int(error_y / 50 + 0.5)
    elif error_y < -25:
        pitch += int(-error_y / 50 + 0.5)

    # The neck servos cannot go past these, so do not ask them to.
    yaw = max(-80, min(80, yaw))
    pitch = max(-30, min(30, pitch))
    return yaw, pitch


def come_to_me():
    Vilib.camera_start(vflip=False, hflip=False)
    Vilib.display(local=False, web=True)
    Vilib.face_detect_switch(True)
    sleep(0.5)

    yaw = 0
    pitch = 0
    last_seen = 0.0
    arrived = False

    my_dog.do_action("stand", speed=60)
    my_dog.head_move([[yaw, 0, pitch]], pitch_comp=-40, immediately=True, speed=80)
    my_dog.wait_all_done()
    sleep(0.5)

    print("looking for you... (Ctrl+C to stop)")

    while True:
        faces = Vilib.detect_obj_parameter["human_n"]
        face_x = Vilib.detect_obj_parameter["human_x"]
        face_y = Vilib.detect_obj_parameter["human_y"]
        distance = round(my_dog.read_distance(), 2)

        # --- no face in view ------------------------------------------------
        if faces == 0:
            if time() - last_seen > LOST_FACE_TIMEOUT:
                my_dog.rgb_strip.set_mode("breath", "blue", bps=0.5)
                # Sweep the head slowly left and right, hunting for a face.
                yaw += 2 if int(time()) % 8 < 4 else -2
                yaw = max(-80, min(80, yaw))
                my_dog.head_move(
                    [[yaw, 0, 0]], pitch_comp=-40, immediately=True, speed=60
                )
                arrived = False
            sleep(0.05)
            continue

        # --- a face is in view ----------------------------------------------
        last_seen = time()
        yaw, pitch = look_at_face(yaw, pitch, face_x, face_y)
        my_dog.head_move(
            [[yaw, 0, pitch]], pitch_comp=-40, immediately=True, speed=100
        )

        print(
            f"face at x={face_x}  distance={distance} cm  head yaw={round(yaw, 1)}   ",
            end="\r",
            flush=True,
        )

        # --- close enough - stop and say hello -------------------------------
        # read_distance() returns 0 or a negative number when the sensor gets
        # no echo back, so check it is above 0 before trusting it.
        if 0 < distance < STOP_DISTANCE:
            if not arrived:
                arrived = True
                my_dog.body_stop()
                my_dog.rgb_strip.set_mode("bark", "red", bps=2)
                my_dog.do_action("sit", speed=50)
                my_dog.wait_all_done()
                bark(my_dog, [yaw, 0, 0], pitch_comp=-40, volume=80)
                my_dog.do_action("wag_tail", step_count=10, speed=100)
                print("\narrived.")
            sleep(0.05)
            continue

        # You moved away again - get up and follow.
        if arrived:
            arrived = False
            my_dog.do_action("stand", speed=60)
            my_dog.wait_all_done()

        # --- walk toward the face --------------------------------------------
        my_dog.rgb_strip.set_mode("breath", "green", bps=1)
        error_x = face_x - FRAME_CENTRE_X

        # The head is already pointing at you. If the head is turned a long way
        # to one side, the body is facing the wrong way - turn the body first,
        # then walk. This is what makes it follow you around a corner instead
        # of walking past you.
        if yaw > TURN_THRESHOLD / 3:
            my_dog.do_action("turn_left", step_count=1, speed=98)
        elif yaw < -TURN_THRESHOLD / 3:
            my_dog.do_action("turn_right", step_count=1, speed=98)
        else:
            my_dog.do_action("forward", step_count=1, speed=98)

        sleep(0.05)


if __name__ == "__main__":
    try:
        come_to_me()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"\033[31mERROR: {e}\033[m")
    finally:
        Vilib.camera_close()
        my_dog.close()
