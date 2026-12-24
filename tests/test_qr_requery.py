import socket
import threading
import unittest
from unittest.mock import MagicMock, patch

from zeroconf import ServiceStateChange

from aurynk.core.adb_manager import ADBController

PAIR = "_adb-tls-pairing._tcp.local."


class TestQRRequery(unittest.TestCase):
    @patch.object(ADBController, "QR_REQUERY_SECONDS", 0.05, create=True)
    @patch("aurynk.core.adb_manager.ServiceBrowser")
    @patch("aurynk.core.adb_manager.Zeroconf")
    def test_finds_phone_that_only_answers_a_later_query(self, zc_cls, browser_cls):
        zc = zc_cls.return_value
        zc.done = False
        zc.get_service_info.return_value = MagicMock(
            addresses=[socket.inet_aton("192.168.1.40")], port=1234
        )
        pair_queries = []

        def browse(zeroconf, service_type, handlers):
            if service_type == PAIR:
                pair_queries.append(service_type)
                if len(pair_queries) < 3:
                    return MagicMock()
            handlers[0](
                zeroconf=zeroconf,
                service_type=service_type,
                name=f"x.{service_type}",
                state_change=ServiceStateChange.Added,
            )
            return MagicMock()

        browser_cls.side_effect = browse
        found = threading.Event()
        with patch("aurynk.core.adb_manager.DeviceStore"):
            controller = ADBController()
        controller.start_mdns_discovery(lambda *args: found.set(), "ADB_WIFI_a", "pw")
        try:
            self.assertTrue(found.wait(2))
        finally:
            zc.done = True


if __name__ == "__main__":
    unittest.main()
