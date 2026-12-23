"""Unofficial NuPhy WH80 receiver diagnostic. No erase on the default path."""
import argparse
import time

VID, PID = 0x19F5, 0x8F01
BUILD = b",Mar 24 2026,15:35:522.4G Dongle"
OLD = bytes.fromhex("17 01 14 01 32 01")
EMPTY = bytes.fromhex("ff ff 14 01 ff ff")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identify(devices):
    require(not any(d["product_id"] in (0xA011, 0xFE12) for d in devices),
            "WH80 cable or updater detected. Disconnect keyboard cable. Stop if in updater mode.")
    receivers = [d for d in devices if d["product_id"] == PID]
    serials = {d.get("serial_number") for d in receivers}
    require(len(serials) == 1 and all(serials), "Expected one receiver with a serial number.")
    matches = [d for d in receivers if
               (d.get("release_number"), d.get("interface_number"),
                d.get("usage_page"), d.get("usage")) == (0x114, 1, 1, 0)]
    require(len(matches) == 1 and (matches[0].get("product_string") or "").lower()
            == "nuphy wh80 dongle", "Expected one WH80 v114 interface.")
    return matches[0]["path"], matches[0]["serial_number"]


def parse(raw):
    require(len(raw) == 64 and raw[:4] == bytes.fromhex("aa 03 00 00")
            and raw[5:8] == bytes(3) and raw[10:12] == bytes.fromhex("14 01")
            and (raw[4], raw[14:]) in [(38, BUILD.ljust(50, b"\0")),
                                      (39, (b" " + BUILD).ljust(50, b"\0"))],
            "Unexpected response or build. Stop here.")
    return raw[8:14]


def read_versions(handle):
    require(handle.write(bytes([0, 0x5F, 3]) + bytes(62)) == 65, "Query failed.")
    versions = parse(bytes(handle.read(65, 2000)))
    print("Keyboard / Dongle / RF:", " / ".join(
        f"{int.from_bytes(versions[i:i+2], 'little'):03X}" for i in (0, 2, 4)))
    return versions


def run(hid, recover, prompt=input, wait=time.sleep):
    def current():
        return identify(hid.enumerate(VID, 0))

    if recover:
        print("EXPERIMENTAL: irreversible settings erase. Receiver may stop working.")
        print("Only for the documented stuck-key failure AFTER normal pairing failed.")
        require(prompt("Type ERASE WH80 114 to proceed: ") == "ERASE WH80 114", "Cancelled.")
    print("15 seconds: turn the keyboard OFF, unplug its cable, leave receiver connected.", flush=True)
    wait(15)
    target = current()
    h = hid.device()
    h.open_path(target[0])
    try:
        values = read_versions(h)
        if not recover:
            return
        require(values == OLD, "Different from the reported case. Erase blocked.")
        require(current() == target, "Device changed.")
        packet = bytearray(65)
        packet[1:3] = b"\x5f\xbf"
        packet[9:11] = b"\x55\xaa"
        print("One attempt. Do not unplug or retry. Waiting for restart.", flush=True)
        try:
            print("TX:", h.write(bytes(packet)))
        except OSError:
            print("USB interrupted. Checking once without retrying erase.")
    finally:
        h.close()
    wait(15)
    path, serial = current()
    require(serial == target[1], "Different receiver.")
    h = hid.device()
    h.open_path(path)
    try:
        require(read_versions(h) == EMPTY, "Clear not confirmed. Do not retry.")
        print("Version fields are blank. Follow pairing instructions in README.")
    finally:
        h.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--experimental-erase", action="store_true",
                        help="Risk of permanent damage. Read README first.")
    args = parser.parse_args()
    try:
        import hid
        run(hid, args.experimental_erase)
    except ImportError:
        raise SystemExit("Install hidapi using requirements.txt")
    except (ValueError, OSError, EOFError) as error:
        raise SystemExit(f"STOP: {error}")
