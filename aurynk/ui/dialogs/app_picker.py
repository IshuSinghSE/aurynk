"""Grid of the device's apps. Clicking one opens it on a virtual display."""

import threading

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from aurynk.core import apps
from aurynk.i18n import _
from aurynk.utils.adb_utils import get_adb_path
from aurynk.utils.logger import get_logger
from aurynk.utils.settings import SettingsManager

logger = get_logger("AppPicker")


class AppPickerDialog(Adw.Window):
    def __init__(self, parent, serial, device_name):
        super().__init__(transient_for=parent, modal=True)
        self.set_title(_("Open an App"))
        self.set_default_size(560, 560)
        self.serial = serial
        self.settings = SettingsManager()
        self.path = apps.scrcpy_path(self.settings)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title=_("Open an App"), subtitle=device_name or ""))
        box.append(header)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(_("Search by app or package name"))
        for side in ("start", "end", "top", "bottom"):
            getattr(self.search, f"set_margin_{side}")(12)
        self.search.connect("search-changed", lambda *_a: self.grid.invalidate_filter())
        self.search.connect("activate", self._open_first_match)
        box.append(self.search)

        self.grid = Gtk.FlowBox()
        self.grid.set_selection_mode(Gtk.SelectionMode.NONE)
        self.grid.set_homogeneous(True)
        self.grid.set_min_children_per_line(3)
        self.grid.set_max_children_per_line(8)
        self.grid.set_valign(Gtk.Align.START)
        self.grid.set_filter_func(
            lambda child: apps.matches(child.get_child().app, self.search.get_text())
        )

        scroller = Gtk.ScrolledWindow(vexpand=True)
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_child(self.grid)

        spinner = Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        spinner.set_size_request(48, 48)
        spinner.update_property([Gtk.AccessibleProperty.LABEL], [_("Loading apps…")])

        self.status = Adw.StatusPage(vexpand=True)
        self.stack = Gtk.Stack(vexpand=True)
        self.stack.add_named(spinner, "loading")
        self.stack.add_named(self.status, "status")
        self.stack.add_named(scroller, "apps")
        box.append(self.stack)
        self.set_content(box)

        self.search.set_key_capture_widget(self)
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self):
        # Show what was seen last time right away, then refresh from the device
        cached = apps.load_cache(self.serial)
        if cached:
            GLib.idle_add(self._show, cached)
        try:
            found = apps.list_apps_with_icons(get_adb_path(), self.serial)
        except Exception as e:
            logger.warning(f"Could not read app icons: {e}")
            found = []
            if not cached:
                try:
                    found = apps.list_apps(self.path, self.serial)  # names only
                except Exception as error:
                    logger.error(f"Listing apps failed: {error}")
        if found != cached or not found:
            GLib.idle_add(self._show, found)

    def _show(self, found):
        if not found:
            self.status.set_title(_("Could not load the apps"))
            self.status.set_description(_("Check that the device is unlocked and connected."))
            self.stack.set_visible_child_name("status")
            return False
        while child := self.grid.get_first_child():
            self.grid.remove(child)
        for app in found:
            self.grid.append(self._tile(app))
        self.stack.set_visible_child_name("apps")
        self.search.grab_focus()
        return False

    def _tile(self, app):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        content.append(self._icon(app))
        label = Gtk.Label(label=app.name)
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.set_max_width_chars(12)
        content.append(label)

        button = Gtk.Button(child=content)
        button.add_css_class("flat")
        button.set_tooltip_text(app.package)
        button.app = app
        button.connect("clicked", lambda *_a: self._open(app))
        return button

    def _icon(self, app):
        if app.icon:
            try:
                texture = Gdk.Texture.new_from_bytes(GLib.Bytes.new(app.icon))
                image = Gtk.Image.new_from_paintable(texture)
                image.set_pixel_size(48)
                return image
            except GLib.Error:
                pass
        return Adw.Avatar(size=48, text=app.name, show_initials=True)

    def _open_first_match(self, *_a):
        child = self.grid.get_first_child()
        while child:
            if apps.matches(child.get_child().app, self.search.get_text()):
                self._open(child.get_child().app)
                return
            child = child.get_next_sibling()

    def _open(self, app):
        try:
            apps.launch_app(self.path, self.serial, app.package, app.name, self.settings)
        except Exception as e:
            logger.error(f"Could not open {app.package}: {e}")
        self.close()
