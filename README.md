# Clevo iGPU Unlock

`igpu-clock.py` - set the Intel iGPU maximum clock (RP0 State Limit).

Writes bits[7:0] of MCHBAR+0x5994 (RP_STATE_LIMITS), in 50 MHz units:
```
300 MHz  -> 0x06
600 MHz  -> 0x0C
1400 MHz -> 0x1C  (real RP0 capability on this machine)
```

The value is a ceiling, not a fixed clock: the GPU still boosts/idles
according to load, power and thermal limits. The firmware/DCHU mode
handler and resume may rewrite this register, so re-run after a mode
change or suspend. A reboot always restores the firmware default.

Requires root (re-runs itself through sudo).

## Usage

```
./igpu-clock.py            interactive menu
./igpu-clock.py 300        300 MHz max
./igpu-clock.py 600        600 MHz max
./igpu-clock.py 1400       1400 MHz max
./igpu-clock.py 900        custom, multiple of 50
./igpu-clock.py status     show registers and current clock
```# Clevo iGPU Unlock

`igpu-clock.py` - set the Intel iGPU maximum clock (RP0 State Limit).

Writes bits[7:0] of MCHBAR+0x5994 (RP_STATE_LIMITS), in 50 MHz units:
```
300 MHz  -> 0x06
600 MHz  -> 0x0C
1400 MHz -> 0x1C  (real RP0 capability on this machine)
```

The value is a ceiling, not a fixed clock: the GPU still boosts/idles
according to load, power and thermal limits. The firmware/DCHU mode
handler and resume may rewrite this register, so re-run after a mode
change or suspend. A reboot always restores the firmware default.

Requires root (re-runs itself through sudo).

## Usage

```
./igpu-clock.py            interactive menu
./igpu-clock.py 300        300 MHz max
./igpu-clock.py 600        600 MHz max
./igpu-clock.py 1400       1400 MHz max
./igpu-clock.py 900        custom, multiple of 50
./igpu-clock.py status     show registers and current clock
```
