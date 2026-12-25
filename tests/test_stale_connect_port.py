import socket
import unittest
from unittest.mock import MagicMock, patch

from zeroconf import ServiceStateChange

from aurynk.core.adb_manager import ADBController

PAIR = "_adb-tls-pairing._tcp.local."
CONNECT = "_adb-tls-connect._tcp.local."
STALE, CURRENT = 32815, 40983


class TestStaleConnectPort(unittest.TestCase):
    @patch("aurynk.core.adb_manager.get_adb_path", return_value="adb")
    @patch("aurynk.core.adb_manager.SettingsManager")
    @patch("aurynk.core.adb_manager.ServiceBrowser")
    @patch("aurynk.core.adb_manager.Zeroconf")
    def test_connects_when_an_old_port_is_announced_last(self, zc_cls, browser_cls, settings, _adb):
        settings.return_value.get.side_effect = lambda _s, _k, default=None: 1
        zc = zc_cls.return_value
        zc.done = True
        ports = {"ADB_WIFI_a": 1234, "current": CURRENT, "old": STALE}
        zc.get_service_info.side_effect = lambda _type, name: MagicMock(
            addresses=[socket.inet_aton("192.168.1.40")], port=ports[name.split(".")[0]]
        )

        pairing = []

        def announce(handler, service_type, name):
            handler(
                zeroconf=zc,
                service_type=service_type,
                name=f"{name}.{service_type}",
                state_change=ServiceStateChange.Added,
            )

        def browse(zeroconf, service_type, handlers):
            # as seen on a real phone: both connect ports first, then pairing
            if service_type == PAIR:
                pairing.append(handlers[0])
            else:
                announce(handlers[0], CONNECT, "current")
                announce(handlers[0], CONNECT, "old")
                announce(pairing[0], PAIR, "ADB_WIFI_a")
            return MagicMock()

        browser_cls.side_effect = browse
        found = []
        with patch("aurynk.core.adb_manager.DeviceStore"):
            controller = ADBController()
        controller.start_mdns_discovery(lambda *args: found.append(args), "ADB_WIFI_a", "pw")

        def run(cmd, **_kwargs):
            ok = cmd[1] == "pair" or cmd[2].endswith(str(CURRENT))
            return MagicMock(returncode=0, stdout="connected" if ok else "unable", stderr="")

        saved = {}
        with (
            patch("subprocess.run", side_effect=run),
            patch("time.sleep"),
            patch.object(controller, "_fetch_device_info", return_value={}),
            patch.object(controller, "save_paired_device", side_effect=saved.update),
        ):
            self.assertTrue(controller.pair_device(*found[-1]))
        self.assertEqual(saved["connect_port"], CURRENT)


if __name__ == "__main__":
    unittest.main()
