#!/usr/bin/env python3
"""Register a StatusNotifier item that never answers property or method calls."""

import time

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

WATCHER = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"
ITEM_NAME = "org.blackswan.HungStatusNotifier"
ITEM_PATH = "/StatusNotifierItem"


class HungItem(dbus.service.Object):
    @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ss", out_signature="v")
    def Get(self, _interface, _name):
        time.sleep(30)
        return ""

    @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="s", out_signature="a{sv}")
    def GetAll(self, _interface):
        time.sleep(30)
        return {}

    @dbus.service.method("org.kde.StatusNotifierItem", in_signature="ii", out_signature="")
    def Activate(self, _x, _y):
        time.sleep(30)

    @dbus.service.method("org.kde.StatusNotifierItem", in_signature="ii", out_signature="")
    def SecondaryActivate(self, _x, _y):
        time.sleep(30)

    @dbus.service.method("org.kde.StatusNotifierItem", in_signature="ii", out_signature="")
    def ContextMenu(self, _x, _y):
        time.sleep(30)


def main():
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    name = dbus.service.BusName(ITEM_NAME, bus)
    HungItem(bus, ITEM_PATH)
    watcher = bus.get_object(WATCHER, WATCHER_PATH)
    watcher.RegisterStatusNotifierItem(ITEM_NAME, dbus_interface=WATCHER)
    print("hung-status-notifier-ready", flush=True)
    GLib.MainLoop().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
