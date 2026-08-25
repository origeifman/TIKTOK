# PiDog - make the dog walk to you

Two programs:

| File | What it does |
|------|--------------|
| `test_walk.py` | Stand, walk 5 steps, sit. **Run this first** to check the hardware. |
| `come_to_me.py` | Finds your face with the camera and walks to you. Stops and wags its tail when it arrives. |

---

## Important: the Pi is a computer

Do **not** plug the Raspberry Pi into your PC to program it. That USB cable is
power only. The Pi runs on its own, on your Wi-Fi, and you type commands into
it - either with a keyboard and screen plugged into the Pi, or from your PC
over Wi-Fi with SSH.

---

## Step 1 - get a terminal on the Pi

Easiest way if you don't have a screen for the Pi: on your PC, open PowerShell
and type this (change `pi` if your username is different):

```
ssh pi@raspberrypi.local
```

It asks for the Pi's password. Nothing appears while you type the password -
that is normal, just type it and press Enter.

Everything below gets typed **into that window**, not into your PC.

---

## Step 2 - install the PiDog library (once only)

You only ever do this one time. Copy and paste one block at a time:

```bash
sudo apt update
sudo apt install -y git python3-pip python3-setuptools python3-smbus

cd ~
git clone -b 2.5.x https://github.com/sunfounder/robot-hat.git --depth 1
cd robot-hat
sudo python3 install.py

cd ~
git clone https://github.com/sunfounder/vilib.git --depth 1
cd vilib
sudo python3 install.py

cd ~
git clone https://github.com/sunfounder/pidog.git --depth 1
cd pidog
sudo pip3 install . --break-system-packages

cd ~/pidog
sudo bash i2samp.sh
```

Then **restart the Pi**:

```bash
sudo reboot
```

Wait a minute, then SSH back in.

---

## Step 3 - get my code onto the Pi (once only)

```bash
cd ~
git clone -b claude/pi-dog-raspberry-setup-ow871b https://github.com/origeifman/tiktok.git
```

---

## Step 4 - run it

Put the dog **on the floor**, not on a table - it will walk off the edge.

```bash
cd ~/tiktok/pidog
sudo python3 test_walk.py
```

The dog should stand, walk forward, sit, wag its tail.

If that worked, now the real one. Stand a few steps in front of the dog,
facing it, in a well-lit room:

```bash
cd ~/tiktok/pidog
sudo python3 come_to_me.py
```

Press `Ctrl+C` to stop it.

---

## Getting my later changes

When I change the code, run this on the Pi to get the new version:

```bash
cd ~/tiktok
git pull
```

---

## If something goes wrong

**The legs are in crazy positions / it falls over**
The servos need calibrating once, per dog. Run SunFounder's calibration:
```bash
sudo python3 ~/pidog/examples/0_calibration.py
```

**`ModuleNotFoundError: No module named 'pidog'`**
Step 2 did not finish. Do it again and watch for red error text.

**It never sees your face**
The room is too dark, or you are too far away, or the camera is not plugged in
properly. `come_to_me.py` also puts the camera picture on a web page - open
`http://raspberrypi.local:9000/mjpg` in your PC browser while it is running to
see exactly what the dog sees.

**It walks past you instead of to you**
Lower `TURN_THRESHOLD` at the top of `come_to_me.py` - it will turn its body
more eagerly.

**It stops too far away / bumps into you**
Change `STOP_DISTANCE` at the top of `come_to_me.py`. It is in centimetres.

**No sound when it barks**
The `sudo bash i2samp.sh` step in Step 2 was skipped. Run it, then reboot.
