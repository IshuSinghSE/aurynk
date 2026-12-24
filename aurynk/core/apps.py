"""List the apps on a device and open one on its own virtual display."""

import base64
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
    icon: bytes = b""  # PNG


def parse_app_list(text):
    """Parse `scrcpy --list-apps` output, installed apps first."""
    found = [
        App(m["name"].strip(), m["package"], m[0].startswith(" *"))
        for m in _APP_LINE.finditer(text)
    ]
    return sorted(found, key=lambda a: (a.system, a.name.casefold()))


def parse_helper_output(text):
    """Parse the output of the on-device helper (device-helper/AppIcons.java)."""
    found = []
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) != 4:
            continue
        package, system, name, icon = fields
        try:
            found.append(
                App(
                    base64.b64decode(name, validate=True).decode(),
                    package,
                    system == "1",
                    base64.b64decode(icon, validate=True),
                )
            )
        except ValueError:
            continue
    return sorted(found, key=lambda a: (a.system, a.name.casefold()))


def helper_path():
    source = os.path.join(os.path.dirname(__file__), "..", "..", "data", "helper")
    # Snap and AppImage put /usr inside their own folder
    roots = [os.environ.get(name) for name in ("SNAP", "APPDIR")]
    folders = [source, *(f"{root}/usr/share/aurynk/helper" for root in roots if root)]
    for folder in (*folders, "/app/share/aurynk/helper", "/usr/share/aurynk/helper"):
        path = os.path.join(folder, "app-icons.jar")
        if os.path.isfile(path):
            return os.path.normpath(path)
    return None


def _cache_file(serial):
    root = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    # A wireless port changes between connections, the device does not
    key = re.sub(r"[^\w.-]", "_", re.sub(r":\d+$", "", serial))
    return os.path.join(root, "aurynk", f"apps-{key}.tsv")


def load_cache(serial):
    try:
        with open(_cache_file(serial), encoding="utf-8") as f:
            return parse_helper_output(f.read())
    except OSError:
        return []


def save_cache(serial, output):
    path = _cache_file(serial)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(output)
    except OSError as e:
        logger.warning(f"Could not cache the app list: {e}")


def list_apps_with_icons(adb_path, serial):
    """Run the helper on the device. Raises if it cannot."""
    jar = helper_path()
    if not jar:
        raise RuntimeError("app icon helper is missing")
    remote = "/data/local/tmp/aurynk-app-icons.jar"
    adb = [adb_path, "-s", serial]
    subprocess.run([*adb, "push", jar, remote], capture_output=True, timeout=20, check=True)
    result = subprocess.run(
        [*adb, "exec-out", f"CLASSPATH={remote} app_process / AppIcons 96 2>/dev/null"],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=True,
    )
    apps = parse_helper_output(result.stdout)
    if not apps:
        raise RuntimeError("the helper listed no apps")
    save_cache(serial, result.stdout)
    return apps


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
