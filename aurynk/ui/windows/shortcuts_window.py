"""Keyboard shortcuts window for scrcpy."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

UI_PATH = "/io/github/IshuSinghSE/aurynk/ui"


def show_shortcuts_window(parent=None):
    """Show the keyboard shortcuts."""
    if hasattr(Adw, "ShortcutsDialog"):  # libadwaita 1.8+, adapts to narrow screens
        builder = Gtk.Builder.new_from_resource(f"{UI_PATH}/shortcuts_dialog.ui")
        dialog = builder.get_object("shortcuts_dialog")
        dialog.present(parent)
        return dialog

    builder = Gtk.Builder.new_from_resource(f"{UI_PATH}/shortcuts_window.ui")
    window = builder.get_object("shortcuts_window")

    if parent:
        window.set_transient_for(parent)

    window.present()
    return window
