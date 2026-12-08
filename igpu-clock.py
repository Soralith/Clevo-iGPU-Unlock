#!/usr/bin/env python3
"""
igpu-clock.py - set the Intel iGPU maximum clock (RP0 State Limit).

Writes bits[7:0] of MCHBAR+0x5994 (RP_STATE_LIMITS), in 50 MHz units:
    300 MHz  -> 0x06
    600 MHz  -> 0x0C
    1400 MHz -> 0x1C  (real RP0 capability on this machine)

The value is a ceiling, not a fixed clock: the GPU still boosts/idles
according to load, power and thermal limits. The firmware/DCHU mode
handler and resume may rewrite this register, so re-run after a mode
change or suspend. A reboot always restores the firmware default.

Requires root (re-runs itself through sudo).

Usage:
    ./igpu-clock.py            interactive menu
    ./igpu-clock.py 300        300 MHz max
    ./igpu-clock.py 600        600 MHz max
    ./igpu-clock.py 1400       1400 MHz max
    ./igpu-clock.py 900        custom, multiple of 50
    ./igpu-clock.py status     show registers and current clock
"""

import os
import struct
import subprocess
import sys

LIMITS_OFF = 0x5994  # RP_STATE_LIMITS
CAP_OFF = 0x5998     # RP_STATE_CAP
UNIT_MHZ = 50
PRESETS = {"300": 6, "600": 12, "1400": 28}
SYSFS_CUR = "/sys/class/drm/card1/gt/gt0/rps_cur_freq_mhz"


def help_text():
    print(__doc__.strip())


def become_root(extra_args):
    if os.geteuid() == 0:
        return
    os.execvp(
        "sudo",
        ["sudo", sys.executable, os.path.realpath(__file__)] + extra_args,
    )


def mchbar_base():
    raw = subprocess.check_output(["setpci", "-s", "00:00.0", "48.l"]).decode()
    val = int(raw.strip().replace(".", ""), 16)
    return val & 0xFFFF8000


def rd(fd, addr):
    os.lseek(fd, addr, os.SEEK_SET)
    data = os.read(fd, 4)
    if len(data) != 4:
        raise OSError("short read from /dev/mem")
    return struct.unpack("<I", data)[0]


def wr(fd, addr, val):
    os.lseek(fd, addr, os.SEEK_SET)
    if os.write(fd, struct.pack("<I", val)) != 4:
        raise OSError("short write to /dev/mem")


def mhz(ratio):
    return ratio * UNIT_MHZ


def sysfs_freq():
    try:
        with open(SYSFS_CUR) as f:
            return int(f.read().strip())
    except OSError:
        return None


def show_status(fd, base):
    lim = rd(fd, base + LIMITS_OFF)
    cap = rd(fd, base + CAP_OFF)
    rp0, rp1, rpn = cap & 0xFF, (cap >> 8) & 0xFF, (cap >> 16) & 0xFF
    actual = sysfs_freq()

    print(f"MCHBAR            = 0x{base:08X}")
    print(f"RP_STATE_LIMITS   = 0x{lim:08X}  (MCHBAR+0x{LIMITS_OFF:X})")
    print(f"  current ceiling : {lim & 0xFF:2d} x 50 = {mhz(lim & 0xFF):4d} MHz")
    print(f"RP_STATE_CAP      = 0x{cap:08X}  (MCHBAR+0x{CAP_OFF:X})")
    print(f"  RP0 capability  : {rp0:2d} x 50 = {mhz(rp0):4d} MHz")
    print(f"  RP1             : {rp1:2d} x 50 = {mhz(rp1):4d} MHz")
    print(f"  RPn             : {rpn:2d} x 50 = {mhz(rpn):4d} MHz")
    if actual is not None:
        print(f"  actual now      : {actual:4d} MHz (sysfs)")


def parse_target(token, cap_ratio):
    t = token.strip().lower()
    if t in PRESETS:
        return PRESETS[t], None
    if t.endswith("mhz"):
        t = t[:-3]
    try:
        target = int(t, 0)
    except ValueError:
        raise ValueError(f"not a clock value: {token!r}")
    if target <= 0:
        raise ValueError("clock must be positive")
    if target % UNIT_MHZ:
        raise ValueError(f"{target} MHz is not a multiple of {UNIT_MHZ}")
    ratio = target // UNIT_MHZ
    note = None
    if ratio > cap_ratio:
        note = f"{target} MHz exceeds RP0 capability {mhz(cap_ratio)} MHz; clamped"
        ratio = cap_ratio
    return ratio, note


def apply(fd, base, ratio, cap_ratio):
    addr = base + LIMITS_OFF
    old = rd(fd, addr)
    old_ratio = old & 0xFF
    if ratio > cap_ratio:
        ratio = cap_ratio
    new = (old & 0xFFFFFF00) | ratio
    wr(fd, addr, new)
    now = rd(fd, addr)
    print(f"before   : {old_ratio:2d} x 50 = {mhz(old_ratio):4d} MHz")
    print(f"requested: {ratio:2d} x 50 = {mhz(ratio):4d} MHz")
    print(f"read back: {now & 0xFF:2d} x 50 = {mhz(now & 0xFF):4d} MHz")
    if (now & 0xFF) != ratio:
        print("WARNING: register did not keep the requested value "
              "(firmware may have rewritten it).")
    else:
        print("OK: iGPU ceiling updated.")


def menu():
    while True:
        print()
        print("Intel iGPU max clock")
        print("  1) 300 MHz")
        print("  2) 600 MHz")
        print("  3) 1400 MHz")
        print("  s) status")
        print("  q) quit")
        choice = input("choice: ").strip().lower()
        if choice in ("q", "quit", "exit"):
            return None
        if choice in ("s", "status", "read"):
            return "status"
        if choice in ("1", "300"):
            return "300"
        if choice in ("2", "600"):
            return "600"
        if choice in ("3", "1400"):
            return "1400"
        print("invalid choice")


def main():
    args = list(sys.argv[1:])
    if args and args[0] in ("-h", "--help", "help"):
        help_text()
        return 0

    if not args:
        if not sys.stdin.isatty():
            print("no action given; see --help", file=sys.stderr)
            return 2
        choice = menu()
        if choice is None:
            return 0
        args = [choice]

    become_root(args)

    base = mchbar_base()
    fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
    try:
        cap_ratio = rd(fd, base + CAP_OFF) & 0xFF
        if cap_ratio == 0:
            cap_ratio = PRESETS["1400"]

        action = args[0]
        if action in ("status", "s", "read", "show"):
            show_status(fd, base)
            return 0

        try:
            ratio, note = parse_target(action, cap_ratio)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        if note:
            print(f"note: {note}")
        apply(fd, base, ratio, cap_ratio)
        print("\nCeiling only; re-run after a DCHU mode change or suspend.")
        return 0
    finally:
        os.close(fd)


if __name__ == "__main__":
    sys.exit(main())
