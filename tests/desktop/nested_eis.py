"""Inject keyboard and pointer events into a nested KWin session through EIS.

libei development headers are not installed on the Ubuntu host, so this helper
uses ctypes. Every function that receives a libei object declares argtypes.
`ei_seat_bind_capabilities` is variadic and is called with an explicit 0
terminator. Device pointers are referenced for the lifetime of the helper.
"""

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
        if not self.ctx or self.ei.ei_setup_backend_fd(self.ctx, self.fd) != 0:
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
        ei.ei_dispatch.restype = None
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
        ei.ei_event_unref.restype = ctypes.c_void_p
        ei.ei_device_ref.argtypes = [ctypes.c_void_p]
        ei.ei_device_ref.restype = ctypes.c_void_p
        ei.ei_device_unref.argtypes = [ctypes.c_void_p]
        ei.ei_device_unref.restype = ctypes.c_void_p
        ei.ei_unref.argtypes = [ctypes.c_void_p]
        ei.ei_unref.restype = ctypes.c_void_p
        # Variadic: capability values followed by 0.
        ei.ei_seat_bind_capabilities.restype = None
        ei.ei_seat_bind_capabilities.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        ei.ei_device_start_emulating.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        ei.ei_device_start_emulating.restype = None
        ei.ei_device_keyboard_key.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]
        ei.ei_device_keyboard_key.restype = None
        ei.ei_device_frame.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        ei.ei_device_frame.restype = None
        ei.ei_now.argtypes = [ctypes.c_void_p]
        ei.ei_now.restype = ctypes.c_uint64
        ei.ei_device_pointer_motion_absolute.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
        ei.ei_device_pointer_motion_absolute.restype = None
        ei.ei_device_button_button.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]
        ei.ei_device_button_button.restype = None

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
                            self.ei.ei_seat_bind_capabilities(seat, capability, 0)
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
        if not device:
            raise RuntimeError("EIS device is not available")
        self.ei.ei_device_frame(device, self.ei.ei_now(self.ctx))
        self.pump(0.02)

    def tap(self, *codes):
        if not self.keyboard:
            raise RuntimeError("nested KWin did not offer an EIS keyboard")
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

    def move(self, x, y):
        if not self.absolute:
            raise RuntimeError("nested KWin did not offer an absolute EIS pointer")
        self.pump(0.02)
        self.ei.ei_device_pointer_motion_absolute(self.absolute, float(x), float(y))
        self._frame(self.absolute)

    def press(self, button=None):
        device = self.pointer or self.absolute
        self.ei.ei_device_button_button(device, button or self.BTN_LEFT, True)
        self._frame(device)

    def release(self, button=None):
        device = self.pointer or self.absolute
        self.ei.ei_device_button_button(device, button or self.BTN_LEFT, False)
        self._frame(device)

    def click(self, x, y, settle=0.05):
        self.move(x, y)
        time.sleep(settle)
        self.press()
        # A physical click holds the button across at least one compositor frame.
        time.sleep(0.03)
        self.release()

    def drag(self, x1, y1, x2, y2, steps=12):
        self.move(x1, y1)
        time.sleep(0.06)
        self.press()
        time.sleep(0.05)
        for i in range(1, steps + 1):
            t = i / steps
            self.move(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
            time.sleep(0.03)
        time.sleep(0.04)
        self.release()

    def close(self):
        for device in (self.keyboard, self.pointer, self.absolute):
            if device:
                self.ei.ei_device_unref(device)
        self.keyboard = self.pointer = self.absolute = None
        if self.ctx:
            self.ei.ei_unref(self.ctx)
            self.ctx = None
