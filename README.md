# Clevo-iGPU-Unlock
Raise the iGPU Clock limit to 600Mhz in Clevo NP50RNA laptop.

After cloning the repo:

```
make -C /lib/modules/$(uname -r)/build M=PATH modules 2>&1
sudo insmod PATH/dchu_power.ko mode=1
```
