import socket
import unittest
from unittest.mock import MagicMock, patch

from zeroconf import ServiceStateChange

from aurynk.core.adb_manager import ADBController

CONNECT = "_adb-tls-connect._tcp.local."
EMPTY = MagicMock(returncode=0, stdout="List of discovered mdns services\n")


def fake_browser(zc, service_type, handlers):
    handlers[0](
        zeroconf=zc,
        service_type=service_type,
        name=f"adb-x.{service_type}",
        state_change=ServiceStateChange.Added,
    )
    return MagicMock()


@patch("aurynk.core.adb_manager.get_adb_path", return_value="adb")
@patch("aurynk.core.adb_manager.subprocess.run", return_value=EMPTY)
@patch("aurynk.core.adb_manager.ServiceBrowser", side_effect=fake_browser)
@patch("aurynk.core.adb_manager.Zeroconf")
class TestConnectPortFallback(unittest.TestCase):
    def setUp(self):
        with patch("aurynk.core.adb_manager.DeviceStore"):
            self.controller = ADBController()

    def _advertise(self, zeroconf_cls, ip, port):
        info = MagicMock(addresses=[socket.inet_aton(ip)], port=port)
        zeroconf_cls.return_value.get_service_info.return_value = info

    def test_uses_zeroconf_when_adb_lists_nothing(self, zc, browser, run, path):
        self._advertise(zc, "192.168.1.40", 40479)
        ports = self.controller.get_current_ports("192.168.1.40", timeout=1)
        self.assertEqual(ports, {"connect_port": 40479, "pair_port": None})
        self.assertEqual(browser.call_args[0][1], CONNECT)
        zc.return_value.close.assert_called_once()

    def test_ignores_other_devices(self, zc, browser, run, path):
        self._advertise(zc, "192.168.1.99", 1111)
        self.assertIsNone(self.controller.get_current_ports("192.168.1.40", timeout=0.2))
        zc.return_value.close.assert_called_once()
