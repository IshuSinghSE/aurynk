import ast
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aurynk.core import scrcpy_runner
from aurynk.core.device_manager import DeviceStore
from aurynk.utils import adb_utils
from aurynk.utils.files import keep_unreadable_copy, write_json_atomic

ROOT = Path(__file__).resolve().parent.parent


class TestAutoRemove(unittest.TestCase):
    def test_delayed_removal_keeps_its_own_address(self):
        # It runs later, so it must not read the loop variable
        tree = ast.parse((ROOT / "aurynk/services/device_monitor.py").read_text(encoding="utf-8"))
        func = next(
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name == "do_unpair_on_main"
        )
        self.assertEqual([a.arg for a in func.args.args], ["address", "require_confirm"])
        self.assertEqual(len(func.args.defaults), 2)


class TestSafeSaving(unittest.TestCase):
    def test_failed_write_keeps_the_old_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "devices.json")
            write_json_atomic(path, [{"address": "1"}])
            with self.assertRaises(TypeError):
                write_json_atomic(path, [object()])
            with open(path) as f:
                self.assertEqual(json.load(f), [{"address": "1"}])
            self.assertEqual(os.listdir(d), ["devices.json"])

    def test_symlinked_file_stays_a_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            target, link = os.path.join(d, "real.json"), os.path.join(d, "link.json")
            write_json_atomic(target, {})
            os.symlink(target, link)
            write_json_atomic(link, {"a": 1})
            self.assertTrue(os.path.islink(link))
            with open(target) as f:
                self.assertEqual(json.load(f), {"a": 1})

    def test_unreadable_devices_file_is_kept_aside(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "devices.json")
            Path(path).write_text('[{"address": ', encoding="utf-8")
            DeviceStore(path)
            self.assertEqual(Path(path + ".corrupt").read_text(), '[{"address": ')

    def test_keeping_a_copy_of_a_missing_file_does_not_raise(self):
        keep_unreadable_copy("/nonexistent/file.json")


class TestShowTouches(unittest.TestCase):
    def test_every_connected_device_is_addressed_by_serial(self):
        listing = "List of devices attached\nUSB1\tdevice\n1.2.3.4:5\tdevice\nX\toffline\n"
        with mock.patch("subprocess.run") as run:
            run.return_value.stdout = listing
            adb_utils.set_show_touches("adb", True)
        calls = [c.args[0] for c in run.call_args_list][1:]
        self.assertEqual(
            calls,
            [
                ["adb", "-s", s, "shell", "settings", "put", "system", "show_touches", "1"]
                for s in ("USB1", "1.2.3.4:5")
            ],
        )


class TestCutoutCleanup(unittest.TestCase):
    def test_cutout_is_removed_when_scrcpy_cannot_start(self):
        settings = mock.Mock()
        settings.get.side_effect = lambda _c, key, default=None: (
            "tall" if key == "device_cutout" else default
        )
        with (
            mock.patch.object(scrcpy_runner, "_set_device_cutout", return_value=True) as cutout,
            mock.patch.object(scrcpy_runner.subprocess, "Popen", side_effect=OSError),
        ):
            with self.assertRaises(OSError):
                scrcpy_runner._launch_scrcpy(["scrcpy"], {}, settings, "S")
        self.assertEqual([c.args[3] for c in cutout.call_args_list], [True, False])


if __name__ == "__main__":
    unittest.main()
