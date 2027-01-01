"""Varsayılan ses çıkışının anlık tepe seviyesi (Windows Core Audio, ek bağımlılık yok).

Ses kaydedilmez ve dinlenmez: yalnızca Windows'un zaten hesapladığı seviye okunur."""
from __future__ import annotations

import ctypes
import sys
import time
import uuid

_CLSID_ENUMERATOR = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
_IID_ENUMERATOR = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
_IID_METER = "{C02216F6-8C67-4B5B-9D00-D008E73E0064}"
_CLSCTX_ALL = 23


def _guid(text: str):
    return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


def _call(obj, index: int, argtypes, *args) -> int:
    """COM nesnesinin sanal tablosundaki index'inci yöntemi çağırır."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    proto = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    return proto(vtbl[index])(obj, *args)


def _release(obj) -> None:
    if obj:
        _call(obj, 2, ())


class PeakMeter:
    REOPEN_S = 5.0      # varsayılan çıkış aygıtı değişebilir

    def __init__(self):
        self._meter = None
        self._opened = 0.0

    def _open(self) -> None:
        self.close()
        self._opened = time.monotonic()
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        enum, device, meter = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        try:
            if ole32.CoCreateInstance(_guid(_CLSID_ENUMERATOR), None, _CLSCTX_ALL,
                                      _guid(_IID_ENUMERATOR), ctypes.byref(enum)) != 0:
                return
            # GetDefaultAudioEndpoint(eRender, eMultimedia)
            if _call(enum, 4, (ctypes.c_int, ctypes.c_int, ctypes.c_void_p), 0, 1, ctypes.byref(device)) != 0:
                return
            if _call(device, 3, (ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p),
                     _guid(_IID_METER), _CLSCTX_ALL, None, ctypes.byref(meter)) == 0:
                self._meter = meter
        finally:
            _release(device)
            _release(enum)

    def peak(self) -> float:
        """0..1; okunamazsa 0."""
        if sys.platform != "win32":
            return 0.0
        try:
            if time.monotonic() - self._opened > self.REOPEN_S:
                self._open()
            if self._meter is None:
                return 0.0
            value = ctypes.c_float()
            if _call(self._meter, 3, (ctypes.c_void_p,), ctypes.byref(value)) != 0:
                return 0.0
            return max(0.0, min(1.0, value.value))
        except OSError:
            return 0.0

    def close(self) -> None:
        meter, self._meter = self._meter, None
        try:
            _release(meter)
        except OSError:
            pass
