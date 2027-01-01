"""Bluetooth bağlantısını kesme (kol kapanır, pili korunur). Yalnızca Windows.

Eşleşme silinmez: PS tuşuna basınca kol yeniden bağlanır."""
from __future__ import annotations

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

_IOCTL_BTH_DISCONNECT_DEVICE = 0x41000C


def address_bytes(mac: str) -> bytes | None:
    """'AA:BB:CC:DD:EE:FF' -> BTH_ADDR (8 bayt, little-endian)."""
    text = (mac or "").replace(":", "").replace("-", "")
    if len(text) != 12:
        return None
    try:
        value = int(text, 16)
    except ValueError:
        return None
    return value.to_bytes(8, "little") if value else None


def disconnect(mac: str) -> bool:
    address = address_bytes(mac)
    if address is None or sys.platform != "win32":
        return False
    from ctypes import wintypes

    class _FindParams(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD)]

    try:
        bth = ctypes.WinDLL("bthprops.cpl")
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    except OSError as e:
        log.warning("bluetooth kitaplığı açılamadı: %s", e)
        return False
    bth.BluetoothFindFirstRadio.restype = wintypes.HANDLE
    bth.BluetoothFindFirstRadio.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.HANDLE)]
    bth.BluetoothFindNextRadio.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HANDLE)]
    bth.BluetoothFindRadioClose.argtypes = [wintypes.HANDLE]
    kernel32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                         ctypes.c_void_p, wintypes.DWORD,
                                         ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    params = _FindParams(ctypes.sizeof(_FindParams))
    radio = wintypes.HANDLE()
    find = bth.BluetoothFindFirstRadio(ctypes.byref(params), ctypes.byref(radio))
    if not find:
        return False
    ok = False
    buf = (ctypes.c_ubyte * 8).from_buffer_copy(address)
    returned = wintypes.DWORD()
    try:
        while not ok:
            ok = bool(kernel32.DeviceIoControl(radio, _IOCTL_BTH_DISCONNECT_DEVICE, buf, 8, None, 0,
                                               ctypes.byref(returned), None))
            kernel32.CloseHandle(radio)
            if ok or not bth.BluetoothFindNextRadio(find, ctypes.byref(radio)):
                break
    finally:
        bth.BluetoothFindRadioClose(find)
    return ok
