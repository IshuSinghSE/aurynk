import os
import socket
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")

import signal
import sys

from gi.repository import AyatanaAppIndicator3 as AppIndicator
from gi.repository import GLib, Gtk

try:
    from aurynk.utils.logger import get_logger

    logger = get_logger("TrayHelper")
except ImportError:
    import logging

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("TrayHelper")

APP_ID = "aurynk-indicator"
TRAY_SOCKET = "/tmp/aurynk_tray.sock"
APP_SOCKET = "/tmp/aurynk_app.sock"


class TrayHelper:
    def __init__(self):
        # Use absolute path to icon for development, falls back to theme name when installed
        icon_path = self._get_icon_path()

        self.indicator = AppIndicator.Indicator.new(
            APP_ID, icon_path, AppIndicator.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.menu = self.build_menu()
        self.indicator.set_menu(self.menu)
        self.listen_thread = threading.Thread(target=self.listen_socket, daemon=True)
        self.listen_thread.start()

    def _get_icon_path(self):
        """Get the icon path, trying absolute path first for development."""
        # Try to find the icon in the source tree
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)

        # Read icon style from settings
        icon_style = self._get_icon_style_from_settings()

        # Map style to filename (using SVG for better quality)
        style_file_map = {
            "default": "io.github.IshuSinghSE.aurynk.tray.svg",
            "black": "io.github.IshuSinghSE.aurynk.tray-black.svg",
            "white": "io.github.IshuSinghSE.aurynk.tray-white.svg",
            "filled": "io.github.IshuSinghSE.aurynk.tray-filled.svg",
        }

        icon_filename = style_file_map.get(icon_style, "io.github.IshuSinghSE.aurynk.tray.svg")

        # The desktop draws the icon and cannot read paths inside the Flatpak
        # sandbox. Give it a name; Flatpak exports the icon to the host's theme.
        if os.path.exists("/.flatpak-info"):
            return os.path.splitext(icon_filename)[0]

        # Try locations in order:
        # 1. Development: data/icons/
        # 2. Installed: /usr/share/aurynk/icons/ (or Flatpak equivalent)
        # 3. Fallback to old hicolor paths
        icon_search_paths = [
            os.path.join(project_root, f"data/icons/{icon_filename}"),
            f"/usr/share/aurynk/icons/{icon_filename}",
            f"/app/share/aurynk/icons/{icon_filename}",  # Flatpak path
        ]

        for icon_path in icon_search_paths:
            if os.path.exists(icon_path):
                logger.info(f"Using tray icon ({icon_style}): {icon_path}")
                return icon_path

        # Fallback to default SVG icon
        icon_paths = [
            os.path.join(project_root, "data/icons/io.github.IshuSinghSE.aurynk.tray.svg"),
            os.path.join(
                project_root, "data/icons/hicolor/48x48/apps/io.github.IshuSinghSE.aurynk.png"
            ),
        ]

        for icon_path in icon_paths:
            if os.path.exists(icon_path):
                logger.info(f"Using tray icon: {icon_path}")
                return icon_path

        # Fall back to theme name (for installed version)
        logger.warning("Could not find icon file, falling back to theme name")
        return "io.github.IshuSinghSE.aurynk"

    def _get_icon_style_from_settings(self):
        """Read the tray icon style from settings file."""
        try:
            import json
            from pathlib import Path

            # Same folder the app saves to; Flatpak moves it with XDG_CONFIG_HOME
            config_base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
            config_dir = Path(config_base) / "aurynk"
            settings_file = config_dir / "settings.json"

            if settings_file.exists():
                with open(settings_file, "r") as f:
                    settings = json.load(f)
                    return settings.get("app", {}).get("tray_icon_style", "color")
        except Exception as e:
            logger.debug(f"Could not read icon style from settings: {e}")

        return "default"  # Default

    def build_menu(self):
        menu = Gtk.Menu()
        # Static items
        menu.append(Gtk.SeparatorMenuItem())
        pair_item = Gtk.MenuItem(label="Pair New Device")
        pair_item.connect("activate", self.on_pair_new)
        menu.append(pair_item)

        show_item = Gtk.MenuItem(label="Show Window")
        show_item.connect("activate", self.on_show)
        menu.append(show_item)

        menu.append(Gtk.SeparatorMenuItem())

        about_item = Gtk.MenuItem(label="About")
        about_item.connect("activate", self.on_about)
        menu.append(about_item)

        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", self.on_quit)
        menu.append(quit_item)

        menu.show_all()
        return menu

    # --- Menu action handlers ---
    def on_pair_new(self, _):
        self.send_command_to_app("pair_new")

    def on_show(self, _):
        self.send_command_to_app("show")

    def on_about(self, _):
        self.send_command_to_app("about")

    def on_quit(self, _):
        # Best-effort: notify the app via socket, then quit our own loop.
        self.send_command_to_app("quit")
        # If IPC fails for any reason, try to signal the parent app process
        # (pid passed via environment variable) as a fallback.
        try:
            pid_str = os.environ.get("AURYNK_APP_PID")
            if pid_str:
                pid = int(pid_str)
                try:
                    # Send SIGTERM to the app process as a fallback to request shutdown
                    os.kill(pid, signal.SIGTERM)
                except Exception:
                    pass
        except Exception:
            pass
        Gtk.main_quit()

    def send_command_to_app(self, command):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.connect(APP_SOCKET)
                s.sendall(command.encode())
        except Exception as e:
            logger.error(f"Could not send command '{command}': {e}")

    def listen_socket(self):
        # Listen for state updates from the main app (for dynamic menu)
        import json

        try:
            if os.path.exists(TRAY_SOCKET):
                os.unlink(TRAY_SOCKET)
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(TRAY_SOCKET)
            server.listen(1)
            while True:
                conn, _ = server.accept()
                data = conn.recv(4096)
                if data:
                    msg = data.decode()
                    if msg.strip() == "quit":
                        logger.info("Received 'quit'. Quitting tray helper.")
                        # Schedule quit on the GTK main loop thread
                        GLib.idle_add(Gtk.main_quit)
                        break
                    try:
                        status = json.loads(msg)
                        if "devices" in status:
                            # Schedule menu update on GTK main loop
                            GLib.idle_add(self.update_device_menu, status["devices"])
                        else:
                            GLib.idle_add(self.update_device_menu, [])
                    except Exception:
                        # Ignore legacy single-device logic
                        pass
                conn.close()
        except Exception as e:
            logger.error(f"Socket listen error: {e}")

    def update_device_menu(self, devices):
        # Create a new menu to avoid issues with destroyed/invalid menu
        new_menu = Gtk.Menu()
        # Insert device submenus for each device
        if devices:
            for device in devices:
                device_menu = Gtk.Menu()
                is_usb = device.get("is_usb", False)

                # Only show connect/disconnect for wireless devices
                if not is_usb:
                    connect_item = Gtk.MenuItem(label="Connect")
                    connect_item.set_sensitive(not device.get("connected", False))
                    connect_item.connect("activate", self.on_connect_device, device)
                    connect_item.show()
                    device_menu.append(connect_item)

                    disconnect_item = Gtk.MenuItem(label="Disconnect")
                    disconnect_item.set_sensitive(device.get("connected", False))
                    disconnect_item.connect("activate", self.on_disconnect_device, device)
                    disconnect_item.show()
                    device_menu.append(disconnect_item)

                is_mirroring = device.get("mirroring", False)
                mirror_label = "Stop Mirroring" if is_mirroring else "Start Mirroring"
                mirror_item = Gtk.MenuItem(label=mirror_label)
                # USB devices are always ready to mirror, wireless need connection
                is_usb = device.get("is_usb", False)
                mirror_item.set_sensitive(is_usb or device.get("connected", False))
                mirror_item.connect("activate", self.on_mirror_device, device)
                mirror_item.show()
                device_menu.append(mirror_item)

                separator = Gtk.SeparatorMenuItem()
                separator.show()
                device_menu.append(separator)

                unpair_item = Gtk.MenuItem(label="Unpair")
                unpair_item.connect("activate", self.on_unpair_device, device)
                unpair_item.show()
                device_menu.append(unpair_item)

                device_label = Gtk.MenuItem(label=device.get("name", "Unknown Device"))
                device_label.set_submenu(device_menu)
                device_label.show()
                new_menu.append(device_label)
        else:
            # Show placeholder if no devices
            placeholder = Gtk.MenuItem(label="No devices found")
            placeholder.set_sensitive(False)
            placeholder.show()
            new_menu.append(placeholder)

        # Add static items once after device submenus
        separator = Gtk.SeparatorMenuItem()
        separator.show()
        new_menu.append(separator)

        pair_item = Gtk.MenuItem(label="Pair New Device")
        pair_item.connect("activate", self.on_pair_new)
        pair_item.show()
        new_menu.append(pair_item)

        show_item = Gtk.MenuItem(label="Show Window")
        show_item.connect("activate", self.on_show)
        show_item.show()
        new_menu.append(show_item)

        separator2 = Gtk.SeparatorMenuItem()
        separator2.show()
        new_menu.append(separator2)

        about_item = Gtk.MenuItem(label="About")
        about_item.connect("activate", self.on_about)
        about_item.show()
        new_menu.append(about_item)

        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", self.on_quit)
        quit_item.show()
        new_menu.append(quit_item)

        # Properly destroy old menu before replacing to avoid GTK warnings
        old_menu = self.menu
        if old_menu is not None:
            # Detach from indicator first
            self.indicator.set_menu(None)
            # Let old menu cleanup happen in next idle cycle
            GLib.idle_add(lambda: old_menu.destroy() if old_menu else None)

        # Replace the menu and set it on the indicator
        self.menu = new_menu
        self.indicator.set_menu(self.menu)
        # Show menu itself
        new_menu.show()

    def on_connect_device(self, _, device):
        self.send_command_to_app(f"connect:{device.get('address')}")

    def on_disconnect_device(self, _, device):
        self.send_command_to_app(f"disconnect:{device.get('address')}")

    def on_mirror_device(self, _, device):
        self.send_command_to_app(f"mirror:{device.get('address')}")

    def on_unpair_device(self, _, device):
        self.send_command_to_app(f"unpair:{device.get('address')}")


if __name__ == "__main__":
    helper = TrayHelper()

    def _cleanup_and_quit(signum, frame):
        try:
            if os.path.exists(TRAY_SOCKET):
                os.unlink(TRAY_SOCKET)
        except Exception:
            pass
        try:
            # ensure Gtk main loop quits
            Gtk.main_quit()
        except Exception:
            pass
        # also exit the process
        sys.exit(0)

    # handle SIGINT/SIGTERM gracefully
    signal.signal(signal.SIGINT, _cleanup_and_quit)
    signal.signal(signal.SIGTERM, _cleanup_and_quit)

    try:
        Gtk.main()
    finally:
        # final cleanup
        try:
            if os.path.exists(TRAY_SOCKET):
                os.unlink(TRAY_SOCKET)
        except Exception:
            pass
