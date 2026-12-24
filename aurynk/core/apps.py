"""List the apps on a device and open one on its own virtual display."""

import os
import re
import shutil
import subprocess
import threading
from typing import NamedTuple

from aurynk.utils.logger import get_logger

logger = get_logger("Apps")

# " - Name     package"; long names wrap the package onto the next line
_APP_LINE = re.compile(
    r"^ [*-] (?P<name>.+?)(?: {2,}|\s*\n {3,})(?P<package>\w+(?:\.\w+)+) *$", re.M
)


class App(NamedTuple):
    name: str
    package: str
    system: bool


def parse_app_list(text):
    """Parse `scrcpy --list-apps` output, installed apps first."""
    found = [
        App(m["name"].strip(), m["package"], m[0].startswith(" *"))
        for m in _APP_LINE.finditer(text)
    ]
    return sorted(found, key=lambda a: (a.system, a.name.casefold()))


def matches(app, query):
    query = query.strip().casefold()
    return query in app.name.casefold() or query in app.package.casefold()


def scrcpy_path(settings):
    return settings.get("scrcpy", "scrcpy_path", "").strip() or shutil.which("scrcpy") or "scrcpy"


def list_apps(path, serial):
    """Return the launchable apps. Raises RuntimeError if they cannot be listed."""
    result = subprocess.run(
        [path, "--serial", serial, "--list-apps"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    apps = parse_app_list(result.stdout)
    if not apps:
        logger.warning(f"Could not list apps: {result.stderr.strip()[-500:]}")
        raise RuntimeError("no apps listed")
    return apps


def launch_app(path, serial, package, title, settings):
    """Open an app in its own window, leaving the device's screen as it is."""
    cmd = [
        path,
        "--serial",
        serial,
        "--new-display",
        f"--start-app={package}",
        "--window-title",
        title,
        "--video-codec",
        settings.get("scrcpy", "video_codec", "h264"),
        "--video-bit-rate",
        f"{settings.get('scrcpy', 'video_bitrate', 8)}M",
    ]
    if not settings.get("scrcpy", "enable_audio", False):
        cmd.append("--no-audio")

    env = os.environ.copy()
    # A virtual display has no camera, so only the phone frame applies
    env["AURYNK_NOTCH"] = "none"
    env["AURYNK_FRAME"] = "1" if settings.get("scrcpy", "phone_frame", False) else "0"

    logger.info(f"Opening app: {' '.join(cmd)}")
    proc = subprocess.Popen(cmd, env=env)
    threading.Thread(target=proc.wait, daemon=True).start()
    return proc
