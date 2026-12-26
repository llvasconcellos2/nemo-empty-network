"""Show a Nautilus-style empty page in network:/// when nothing was found.

Nemo leaves the folder blank. This puts an icon, a message and an address field
on top of it, and hides them as soon as a computer shows up.
"""
import gettext
import subprocess

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, GObject, Gtk, Nemo, Pango

NETWORK_URI = "network:///"


def _(text):
    # Reuse the translations shipped with Nautilus, when it is installed.
    return gettext.dgettext("nautilus", text)


def _find(widget, type_name):
    if GObject.type_name(widget) == type_name:
        return widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            found = _find(child, type_name)
            if found:
                return found
    return None


def _label(text, scale, bold=False):
    label = Gtk.Label(label=text, wrap=True, justify=Gtk.Justification.CENTER)
    attrs = Pango.AttrList()
    attrs.insert(Pango.attr_scale_new(scale))
    if bold:
        attrs.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
    label.set_attributes(attrs)
    return label


class _EmptyNetwork:
    """Lives while the tab is at network:///; Nemo drops `anchor` when it leaves."""

    def __init__(self, anchor):
        self.anchor = anchor
        self.parts = []
        self.cancellable = Gio.Cancellable()
        self.folder = Gio.File.new_for_uri(NETWORK_URI)
        self.monitor = None
        anchor.connect("destroy", self._close)
        anchor.connect("parent-set", self._on_parent_set)
        GLib.idle_add(self._attach)

    def _attach(self):
        if self.cancellable.is_cancelled():
            return False
        slot = self.anchor.get_parent()
        while slot and GObject.type_name(slot) != "NemoWindowSlot":
            slot = slot.get_parent()
        overlay = slot and _find(slot, "GtkOverlay")
        if not overlay:
            return False

        page = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
        )
        icon = Gtk.Image.new_from_icon_name(
            "network-workgroup-symbolic", Gtk.IconSize.DIALOG
        )
        icon.set_pixel_size(128)
        icon.set_opacity(0.55)
        icon.set_margin_bottom(12)
        page.add(icon)
        page.add(_label(_("No Known Connections"), 1.8, bold=True))
        page.add(_label(_("Enter an address to connect to a network location."), 1.0))

        bar = Gtk.Box(
            spacing=6, margin=8, halign=Gtk.Align.START, valign=Gtk.Align.END
        )
        self.entry = Gtk.Entry(
            placeholder_text=_("Server address"),
            width_chars=28,
            tooltip_text="smb://server, sftp://server, ftp://server",
        )
        self.button = Gtk.Button(label=_("Connect"), sensitive=False)
        self.entry.connect("changed", self._on_changed)
        self.entry.connect("activate", self._on_connect)
        self.button.connect("clicked", self._on_connect)
        bar.add(self.entry)
        bar.add(self.button)

        for part in (page, bar):
            part.show_all()
            part.hide()
            part.set_no_show_all(True)
            overlay.add_overlay(part)
            self.parts.append(part)
        # Clicks on the message still reach the folder (context menu).
        overlay.set_overlay_pass_through(page, True)

        try:
            self.monitor = self.folder.monitor_directory(
                Gio.FileMonitorFlags.NONE, self.cancellable
            )
            self.monitor.connect("changed", lambda *_args: self._refresh())
        except GLib.Error:
            pass
        self._refresh()
        return False

    def _refresh(self):
        self.folder.enumerate_children_async(
            "standard::name",
            Gio.FileQueryInfoFlags.NONE,
            GLib.PRIORITY_DEFAULT,
            self.cancellable,
            self._on_enumerated,
        )

    def _on_enumerated(self, folder, result):
        try:
            children = folder.enumerate_children_finish(result)
            children.next_files_async(
                1, GLib.PRIORITY_DEFAULT, self.cancellable, self._on_files
            )
        except GLib.Error:
            pass

    def _on_files(self, children, result):
        try:
            empty = not children.next_files_finish(result)
        except GLib.Error:
            return
        for part in self.parts:
            part.set_visible(empty)

    def _uri(self):
        text = self.entry.get_text().strip()
        if text and "://" not in text:
            text = "smb://" + text.replace("\\", "/").lstrip("/")
        return text

    def _on_changed(self, _entry):
        self.button.set_sensitive(bool(self._uri()))

    def _on_connect(self, _widget):
        uri = self._uri()
        if uri:
            subprocess.Popen(["nemo", "--existing-window", uri])

    def _on_parent_set(self, anchor, _old_parent):
        # When the folder changes, Nemo removes the widget without destroying it.
        if anchor.get_parent() is None:
            self._close()

    def _close(self, *_args):
        self.cancellable.cancel()
        if self.monitor:
            self.monitor.cancel()
        for part in self.parts:
            part.destroy()
        self.parts = []


class EmptyNetworkProvider(
    GObject.GObject, Nemo.LocationWidgetProvider, Nemo.NameAndDescProvider
):
    def get_widget(self, uri, _window):
        if uri.rstrip("/") != NETWORK_URI.rstrip("/"):
            return None
        anchor = Gtk.Box(no_show_all=True)
        _EmptyNetwork(anchor)
        return anchor

    def get_name_and_desc(self):
        return ["Empty Network:::Nautilus-style message when network:/// is empty"]
