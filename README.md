# NuPhy WH80 2.4 GHz dongle recovery

[Инструкция на русском](README.ru.md)

**One Windows case, WH80 receiver firmware 114.** After a few keystrokes, the last key repeated until the receiver was unplugged. The keyboard went back to slow green blinking. Bluetooth and wired input worked. The wireless failure also occurred on macOS. A settings erase followed by pairing restored wireless typing on this unit.

> **Risk of permanent damage.** This is an unofficial experiment. There is no verified backup or rollback procedure. The public script was tested with mock devices. The original commands were used on one physical receiver. Never erase a working device. Version numbers alone cannot diagnose this fault.

## Try normal pairing first

1. Close NuPhyIO and other HID tools. Use a known data cable and a USB 2.0 port for the receiver if available.
2. Unplug the receiver and disconnect the keyboard cable. Set the keyboard to 2.4 GHz.
3. Hold **Fn + 4** for three seconds until the green LED flashes rapidly. Release both keys and plug the receiver back in.
4. Wait 15 seconds. Test typing in a blank document, then turn the keyboard off and on. **If it works, stop.**

[NuPhy WH80 product FAQ](https://nuphy.com/products/nuphy-wh80-gaming-keyboard) covers pairing. The erase command below is independent of that guidance.

## Read the cached versions

Download and extract the ZIP from GitHub or clone the repo. Open PowerShell in the extracted folder. Tested environment for the original case: Windows 11, Python 3.12, hidapi 0.16.0.

```powershell
python -m pip install -r requirements.txt
python wh80.py
```

During the 15-second delay, switch the keyboard **off**, unplug its cable and leave only one WH80 receiver connected. The default command sends a status request without erasing settings. It prints no serial number. Turn the keyboard back on after the check.

| Observed state | Keyboard / receiver / RF | Response bytes 8–13 |
|---|---|---|
| Failed link | 117 / 114 / 132 | `17 01 14 01 32 01` |
| After erase | FFFF / 114 / FFFF | `ff ff 14 01 ff ff` |
| Working after pairing | 122 / 114 / 134 | `22 01 14 01 34 01` |

The keyboard and RF were already on 122 and 134 when the receiver reported 117 and 132. Stale fields could be a consequence of a failed connection. Blank fields do not prove that pairing keys were erased. The receiver stayed on 114 throughout.

## Experimental last resort

Only consider this if the same symptoms persist after normal pairing and the keyboard and RF versions match the case above. Contact NuPhy first if possible. Stop on any unexpected result. Do not edit the checks.

The script requires one WH80 receiver `19F5:8F01`, revision `0114`, interface 1, usage `0001:0000`, build `Mar 24 2026,15:35:52`, and the exact pre-erase status above. It checks the serial locally for device changes. It cannot verify the keyboard switch position or live keyboard firmware. The undocumented command `0xBF` appears to erase a 256-byte settings page. Other settings may be lost.

```powershell
python wh80.py --experimental-erase
```

1. Read the prompt. Press Enter to cancel. To proceed type `ERASE WH80 114` and press Enter.
2. Within 15 seconds, turn off the keyboard and disconnect its cable. Keep the receiver plugged in. Do not run multiple copies or interrupt power.
3. One erase request is sent per confirmed run. A USB write count of 65 alone proves nothing about the result. Wait for the follow-up query.
4. If the fields read `FFFF / 114 / FFFF`, follow the pairing steps above. On error, **do not repeat the erase**. Wait a minute and use only the default check. Contact support if the receiver stays in updater mode or disappears.

For reports include OS, versions, LED behavior and results. Remove serial numbers and USB paths. Run `python -m unittest` for offline tests without hardware.
