#!/usr/bin/env python3
"""Test 1 - does the dog walk at all?

Run this FIRST, before come_to_me.py. It does one thing: stand up, walk
forward a few steps, sit down. If this works, the hardware is fine.

    sudo python3 test_walk.py

Put the dog on the FLOOR before running. Not on a table - it walks off edges.
"""

from time import sleep

from pidog import Pidog

my_dog = Pidog()
sleep(0.5)

try:
    print("standing up...")
    my_dog.do_action("stand", speed=60)
    my_dog.wait_all_done()
    sleep(1)

    print("walking forward...")
    # step_count is how many steps. speed is 0-100.
    my_dog.do_action("forward", step_count=5, speed=98)
    my_dog.wait_all_done()

    print("sitting down...")
    my_dog.do_action("sit", speed=50)
    my_dog.wait_all_done()
    my_dog.do_action("wag_tail", step_count=5, speed=90)
    my_dog.wait_all_done()

    print("done - the dog works.")

except KeyboardInterrupt:
    pass
except Exception as e:
    print(f"\033[31mERROR: {e}\033[m")
finally:
    my_dog.close()
