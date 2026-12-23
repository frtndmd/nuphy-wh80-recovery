import unittest
from unittest.mock import Mock
import wh80 as w


def reply(values, space=False):
    return (bytes.fromhex("aa 03 00 00") + bytes([38 + space]) + bytes(3) +
            values + b" " * space + w.BUILD).ljust(64, b"\0")


class TestReceiver(unittest.TestCase):
    def setUp(self):
        self.hid = Mock()
        self.d = dict(product_id=w.PID, product_string="NuPhy WH80 Dongle",
                      serial_number="mock", path=b"mock", release_number=0x114,
                      interface_number=1, usage_page=1, usage=0)
        self.hid.enumerate.return_value = [self.d]
        self.h = self.hid.device.return_value
        self.h.write.return_value = 65
        self.h.read.return_value = reply(w.OLD)

    def simulate(self, erase=True, confirm="ERASE WH80 114"):
        w.run(self.hid, erase, lambda _: confirm, lambda _: None)

    def test_check(self):
        self.simulate(False)
        self.h.write.assert_called_once_with(bytes([0, 95, 3]) + bytes(62))

    def test_cancel(self):
        self.assertRaises(ValueError, self.simulate, True, "")
        self.h.write.assert_not_called()

    def test_bad_devices(self):
        for devices in [[], [self.d]*2, [dict(self.d, release_number=0x115)],
                        [self.d, dict(product_id=0xFE12)], [self.d, dict(product_id=0xA011)]]:
            self.assertRaises(ValueError, w.identify, devices)

    def test_mismatch(self):
        for packet in [b"", reply(w.EMPTY), reply(bytes.fromhex("220114013401")),
                       reply(w.OLD).replace(b"Mar", b"Apr")]:
            self.h.read.return_value = packet
            self.assertRaises(ValueError, self.simulate)
        self.assertTrue(all(c.args[0][2] == 3 for c in self.h.write.call_args_list))

    def test_one_attempt(self):
        self.h.read.side_effect = [reply(w.OLD, True), reply(w.EMPTY)]
        self.simulate()
        self.assertEqual([c.args[0][2] for c in self.h.write.call_args_list], [3, 191, 3])
        self.assertEqual(self.h.write.call_args_list[1].args[0],
                         bytes.fromhex("00 5f bf 00 00 00 00 00 00 55 aa") + bytes(54))

    def test_changed_device(self):
        self.hid.enumerate.side_effect = [[self.d], [dict(self.d, serial_number="other")]]
        self.assertRaises(ValueError, self.simulate)
        self.assertEqual(self.h.write.call_count, 1)
