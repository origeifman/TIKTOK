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

## Step 0 - put Raspberry Pi OS on the SD card

Skip this only if the Pi already boots and you can already log into it.

On your PC, install **Raspberry Pi Imager** from https://www.raspberrypi.com/software/
Put the Pi's SD card in your PC. In Imager pick the Pi model, pick
**Raspberry Pi OS (64-bit)**, pick the SD card - then **before you press
Write**, click the gear icon / **Edit Settings** and fill in:

- hostname: `raspberrypi`
- username and password - **write these down**, you need them every time
- **tick Enable SSH**
- your **Wi-Fi name and Wi-Fi password**, and your country

Then Write. Put the card back in the Pi.

Getting the Wi-Fi and SSH boxes wrong here is the number one reason people
cannot connect later. If you skipped them, flash the card again - there is no
way to fix it afterwards without a screen.

---

## Step 1 - get a terminal on the Pi

You need a black terminal window that belongs to the **Pi**, not to your PC.
Two ways, pick one.

### Way A - keyboard and screen (easiest)

Plug an HDMI monitor, a USB keyboard and a mouse into the Pi and power it on.
You get a desktop. Click the black **Terminal** icon in the top bar. Done -
type the commands from Step 2 there.

### Way B - SSH from your PC over Wi-Fi

The Pi and the PC must be on the **same Wi-Fi network**.

Power on the Pi, wait about a minute, then open **PowerShell** on your PC:

```
ssh pi@raspberrypi.local
```

Replace `pi` with the username you chose in Step 0.

- First time it asks `Are you sure you want to continue connecting?` - type
  `yes` and press Enter.
- Then it asks for the password. **Nothing appears on screen while you type
  it** - no stars, no dots. That is normal and not a bug. Type it, press Enter.

When the line starts with `pi@raspberrypi:~ $` you are connected to the Pi.

**If it says `Could not resolve hostname`:** your network cannot look up
`.local` names. Get the Pi's IP address instead - open your router's admin page
(usually http://192.168.1.1 in a browser), find the device list, look for
`raspberrypi`, and use that number:

```
ssh pi@192.168.1.47
```

(If you have a screen on the Pi, `hostname -I` typed on the Pi prints its IP.)

**If it says `Connection refused`:** SSH was not enabled in Step 0.

**If it just hangs and times out:** the Pi is not on the Wi-Fi - wrong Wi-Fi
password in Step 0, or the Pi is not powered on.

Everything in Step 2 onward gets typed **into that Pi window**, not into your
PC.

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
