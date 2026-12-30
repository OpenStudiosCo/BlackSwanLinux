"""Inject keyboard and pointer events into a nested KWin session through EIS."""

import ctypes
import time

from gi.repository import Gio, GLib


class NestedEis:
    KEYBOARD = 4
    POINTER = 1
    POINTER_ABSOLUTE = 2
    BTN_LEFT = 0x110
    KEY_ESC = 1
    KEY_LEFTALT = 56
    KEY_D = 32

    def __init__(self, capabilities=3):
        self.ei = ctypes.CDLL("libei.so.1")
        self._bind()
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        reply, self.fdlist = self.bus.call_with_unix_fd_list_sync(
            "org.kde.KWin", "/org/kde/KWin/EIS/RemoteDesktop", "org.kde.KWin.EIS.RemoteDesktop",
            "connectToEIS", GLib.Variant("(i)", (capabilities,)), GLib.VariantType("(hi)"),
            Gio.DBusCallFlags.NONE, 3000, None, None)
        index, self.serial = reply.unpack()
        self.fd = self.fdlist.get(index)
        self.ctx = self.ei.ei_new_sender(None)
        if self.ei.ei_setup_backend_fd(self.ctx, self.fd) != 0:
            raise RuntimeError("KWin EIS backend setup failed")
        self.keyboard = None
        self.pointer = None
        self.absolute = None
        self.sequence = 1
        self._wait_devices()

    def _bind(self):
        ei = self.ei
        ei.ei_new_sender.restype = ctypes.c_void_p
        ei.ei_new_sender.argtypes = [ctypes.c_void_p]
        ei.ei_setup_backend_fd.argtypes = [ctypes.c_void_p, ctypes.c_int]
        ei.ei_setup_backend_fd.restype = ctypes.c_int
        ei.ei_dispatch.argtypes = [ctypes.c_void_p]
        ei.ei_get_event.argtypes = [ctypes.c_void_p]
        ei.ei_get_event.restype = ctypes.c_void_p
        ei.ei_event_get_type.argtypes = [ctypes.c_void_p]
        ei.ei_event_get_type.restype = ctypes.c_int
        ei.ei_event_get_seat.argtypes = [ctypes.c_void_p]
        ei.ei_event_get_seat.restype = ctypes.c_void_p
        ei.ei_event_get_device.argtypes = [ctypes.c_void_p]
        ei.ei_event_get_device.restype = ctypes.c_void_p
        ei.ei_device_has_capability.argtypes = [ctypes.c_void_p, ctypes.c_int]
        ei.ei_device_has_capability.restype = ctypes.c_bool
        ei.ei_seat_has_capability.argtypes = [ctypes.c_void_p, ctypes.c_int]
        ei.ei_seat_has_capability.restype = ctypes.c_bool
        ei.ei_event_unref.argtypes = [ctypes.c_void_p]
        ei.ei_device_ref.argtypes = [ctypes.c_void_p]
        ei.ei_device_ref.restype = ctypes.c_void_p
        ei.ei_seat_bind_capabilities.restype = None
        ei.ei_seat_bind_capabilities.argtypes = None
        ei.ei_device_start_emulating.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        ei.ei_device_keyboard_key.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]
        ei.ei_device_frame.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        ei.ei_now.argtypes = [ctypes.c_void_p]
        ei.ei_now.restype = ctypes.c_uint64
        ei.ei_device_pointer_motion_absolute.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
        ei.ei_device_button_button.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]

    def pump(self, seconds=0.05):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.ei.ei_dispatch(self.ctx)
            while True:
                event = self.ei.ei_get_event(self.ctx)
                if not event:
                    break
                kind = self.ei.ei_event_get_type(event)
                if kind == 3:
                    seat = self.ei.ei_event_get_seat(event)
                    for capability in range(1, 12):
                        if self.ei.ei_seat_has_capability(seat, capability):
                            self.ei.ei_seat_bind_capabilities(seat, ctypes.c_int(capability), ctypes.c_int(0))
                if kind == 8:
                    device = self.ei.ei_event_get_device(event)
                    if self.ei.ei_device_has_capability(device, self.KEYBOARD):
                        self.keyboard = self.ei.ei_device_ref(device)
                        self.ei.ei_device_start_emulating(self.keyboard, self.sequence)
                        self.sequence += 1
                    if self.ei.ei_device_has_capability(device, self.POINTER):
                        self.pointer = self.ei.ei_device_ref(device)
                        self.ei.ei_device_start_emulating(self.pointer, self.sequence)
                        self.sequence += 1
                    if self.ei.ei_device_has_capability(device, self.POINTER_ABSOLUTE):
                        self.absolute = self.ei.ei_device_ref(device)
                        self.ei.ei_device_start_emulating(self.absolute, self.sequence)
                        self.sequence += 1
                self.ei.ei_event_unref(event)
            time.sleep(0.01)

    def _wait_devices(self):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not (self.keyboard and self.absolute):
            self.pump(0.05)
        if not self.keyboard:
            raise RuntimeError("nested KWin did not offer an EIS keyboard")

    def _frame(self, device):
        self.ei.ei_device_frame(device, self.ei.ei_now(self.ctx))
        self.pump(0.02)

    def tap(self, *codes):
        self.pump(0.05)
        for code in codes:
            self.ei.ei_device_keyboard_key(self.keyboard, code, True)
            self._frame(self.keyboard)
        for code in reversed(codes):
            self.ei.ei_device_keyboard_key(self.keyboard, code, False)
            self._frame(self.keyboard)

    def escape(self):
        self.tap(self.KEY_ESC)

    def discard(self):
        self.tap(self.KEY_LEFTALT, self.KEY_D)

    def click(self, x, y):
        if not self.absolute:
            raise RuntimeError("nested KWin did not offer an absolute EIS pointer")
        self.pump(0.05)
        self.ei.ei_device_pointer_motion_absolute(self.absolute, float(x), float(y))
        self._frame(self.absolute)
        time.sleep(0.05)
        button = self.pointer or self.absolute
        self.ei.ei_device_button_button(button, self.BTN_LEFT, True)
        self._frame(button)
        self.ei.ei_device_button_button(button, self.BTN_LEFT, False)
        self._frame(button)
