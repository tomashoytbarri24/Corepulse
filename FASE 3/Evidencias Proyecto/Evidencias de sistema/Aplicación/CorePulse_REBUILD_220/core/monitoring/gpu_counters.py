"""REBUILD 220: lectura directa de las GPU de Windows, sin abrir PowerShell.

- DXGI enumera los adaptadores reales con su LUID, memoria dedicada y
  memoria compartida máxima. El LUID es el mismo identificador que Windows
  usa en los contadores, así que cada lectura se asigna a su GPU aunque el
  equipo tenga una integrada y una dedicada.
- PDH (la API de los contadores de rendimiento) lee «GPU Engine» y
  «GPU Adapter Memory» con una consulta persistente: no lanza procesos ni
  espera un segundo por muestra. El uso es el promedio desde la lectura
  anterior, igual que en el Administrador de tareas.

Solo lee; no cambia nada de Windows. Fuera de Windows devuelve listas vacías.
"""
from __future__ import annotations

import ctypes
import math
import os
import re
import threading
from ctypes import wintypes

_LUID_RE = re.compile(r"luid_(0x[0-9a-f]+)_(0x[0-9a-f]+)_phys_(\d+)", re.I)
_ENGINE_RE = re.compile(r"_eng_(\d+)_engtype_([a-z0-9]+)", re.I)

# Fabricantes PCI conocidos.
_VENDORS = {0x8086: "Intel", 0x1002: "AMD", 0x1022: "AMD", 0x10DE: "NVIDIA", 0x1414: "Microsoft",
            0x5143: "Qualcomm", 0x13B5: "ARM"}
_GIB = 1024 ** 3
# Una dedicada real nunca tiene menos de 1 GiB propia; las integradas
# reservan 0–512 MiB (BIOS) y trabajan sobre la RAM compartida.
_INTEGRATED_MAX_DEDICATED = 1 * _GIB


def luid_key(high, low):
    """Clave de LUID con el formato de las instancias de los contadores."""
    return "0x%08x_0x%08x" % (int(high) & 0xFFFFFFFF, int(low) & 0xFFFFFFFF)


def is_integrated(adapter):
    """Integrada: Intel/AMD con poca memoria propia, o nombre típico de APU/iGPU."""
    name = str(adapter.get("name") or "").casefold()
    if any(token in name for token in ("iris", "uhd graphics", "hd graphics", "radeon(tm) graphics",
                                       "radeon graphics", "radeon vega", "arc(tm) graphics",
                                       "adreno")):
        return True
    dedicated = adapter.get("dedicatedBytes")
    vendor = adapter.get("vendor")
    return (vendor in ("Intel", "AMD", "Qualcomm") and isinstance(dedicated, (int, float))
            and dedicated < _INTEGRATED_MAX_DEDICATED and "arc(tm) a" not in name)


# --------------------------------------------------------------------- DXGI
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


class _DXGI_ADAPTER_DESC1(ctypes.Structure):
    _fields_ = [("Description", ctypes.c_wchar * 128), ("VendorId", ctypes.c_uint),
                ("DeviceId", ctypes.c_uint), ("SubSysId", ctypes.c_uint),
                ("Revision", ctypes.c_uint), ("DedicatedVideoMemory", ctypes.c_size_t),
                ("DedicatedSystemMemory", ctypes.c_size_t), ("SharedSystemMemory", ctypes.c_size_t),
                ("AdapterLuid", _LUID), ("Flags", ctypes.c_uint)]


# IID_IDXGIFactory1 {770aae78-f26f-4dba-a829-253c83d1b387}
_IID_FACTORY1 = _GUID(0x770AAE78, 0xF26F, 0x4DBA, (ctypes.c_ubyte * 8)(0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87))
_DXGI_ADAPTER_FLAG_SOFTWARE = 2
_DXGI_ERROR_NOT_FOUND = 0x887A0002


def _com_method(obj, index, restype, *argtypes):
    vtable = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    prototype = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    return prototype(vtable[index])


def _release(obj):
    if obj:
        try:
            _com_method(obj, 2, ctypes.c_ulong)(obj)
        except OSError:
            pass


def dxgi_adapters():
    """Adaptadores físicos de DXGI; [] si DXGI no está disponible."""
    if os.name != "nt":
        return []
    try:
        dxgi = ctypes.WinDLL("dxgi")
        create = dxgi.CreateDXGIFactory1
        create.restype = ctypes.c_long
        create.argtypes = [ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
    except (OSError, AttributeError):
        return []
    factory = ctypes.c_void_p()
    if create(ctypes.byref(_IID_FACTORY1), ctypes.byref(factory)) < 0 or not factory:
        return []
    adapters, seen = [], set()
    try:
        # IDXGIFactory1::EnumAdapters1 = vtable 12; IDXGIAdapter1::GetDesc1 = vtable 10.
        enum = _com_method(factory, 12, ctypes.c_long, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))
        for index in range(16):
            adapter = ctypes.c_void_p()
            hr = enum(factory, index, ctypes.byref(adapter))
            if hr < 0 or not adapter:
                break
            try:
                desc = _DXGI_ADAPTER_DESC1()
                if _com_method(adapter, 10, ctypes.c_long, ctypes.POINTER(_DXGI_ADAPTER_DESC1))(
                        adapter, ctypes.byref(desc)) < 0:
                    continue
                vendor = _VENDORS.get(desc.VendorId, "0x%04X" % desc.VendorId)
                name = " ".join(desc.Description.split())
                if desc.Flags & _DXGI_ADAPTER_FLAG_SOFTWARE or vendor == "Microsoft" or not name:
                    continue
                key = luid_key(desc.AdapterLuid.HighPart, desc.AdapterLuid.LowPart)
                if key in seen:  # la misma GPU aparece una vez por salida en algunos equipos
                    continue
                seen.add(key)
                item = {"name": name[:160], "vendor": vendor, "luid": key,
                        "dedicatedBytes": int(desc.DedicatedVideoMemory),
                        "sharedBytes": int(desc.SharedSystemMemory)}
                item["integrated"] = is_integrated(item)
                adapters.append(item)
            finally:
                _release(adapter)
    except OSError:
        return adapters
    finally:
        _release(factory)
    return adapters


# ---------------------------------------------------------------------- PDH
class _PDH_FMT_COUNTERVALUE(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("longValue", ctypes.c_long), ("doubleValue", ctypes.c_double),
                    ("largeValue", ctypes.c_longlong), ("AnsiStringValue", ctypes.c_char_p),
                    ("WideStringValue", ctypes.c_wchar_p)]
    _anonymous_ = ("u",)
    _fields_ = [("CStatus", wintypes.DWORD), ("u", _U)]


class _PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", _PDH_FMT_COUNTERVALUE)]


_PDH_FMT_DOUBLE = 0x00000200
_PDH_FMT_NOCAP100 = 0x00008000
_PDH_MORE_DATA = 0x800007D2
_PDH_CSTATUS_VALID_DATA = 0x0
_PDH_CSTATUS_NEW_DATA = 0x1

_COUNTERS = {
    "engine": r"\GPU Engine(*)\Utilization Percentage",
    "shared": r"\GPU Adapter Memory(*)\Shared Usage",
    "dedicated": r"\GPU Adapter Memory(*)\Dedicated Usage",
}


class PdhGpuReader:
    """Consulta PDH persistente. Thread-safe; una lectura por llamada a sample()."""

    def __init__(self):
        self._lock = threading.Lock()
        self._query = None
        self._counters = {}
        self._failed = False
        self._primed = False

    def _open(self):
        pdh = ctypes.WinDLL("pdh")
        pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
        pdh.PdhOpenQueryW.restype = wintypes.DWORD
        pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_size_t,
                                              ctypes.POINTER(ctypes.c_void_p)]
        pdh.PdhAddEnglishCounterW.restype = wintypes.DWORD
        pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
        pdh.PdhCollectQueryData.restype = wintypes.DWORD
        pdh.PdhGetFormattedCounterArrayW.argtypes = [ctypes.c_void_p, wintypes.DWORD,
                                                     ctypes.POINTER(wintypes.DWORD),
                                                     ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        pdh.PdhGetFormattedCounterArrayW.restype = wintypes.DWORD
        pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
        pdh.PdhCloseQuery.restype = wintypes.DWORD
        self._pdh = pdh
        query = ctypes.c_void_p()
        if pdh.PdhOpenQueryW(None, 0, ctypes.byref(query)) != 0:
            raise OSError("PdhOpenQuery falló")
        self._query = query
        for key, path in _COUNTERS.items():
            handle = ctypes.c_void_p()
            # Nombre en inglés: funciona aunque Windows esté en español.
            if pdh.PdhAddEnglishCounterW(query, path, 0, ctypes.byref(handle)) == 0:
                self._counters[key] = handle
        if not self._counters:
            raise OSError("Windows no publica contadores de GPU")

    def _array(self, handle):
        size, count = wintypes.DWORD(0), wintypes.DWORD(0)
        status = self._pdh.PdhGetFormattedCounterArrayW(handle, _PDH_FMT_DOUBLE | _PDH_FMT_NOCAP100,
                                                         ctypes.byref(size), ctypes.byref(count), None)
        if status != _PDH_MORE_DATA or not size.value:
            return []
        buffer = (ctypes.c_byte * size.value)()
        status = self._pdh.PdhGetFormattedCounterArrayW(handle, _PDH_FMT_DOUBLE | _PDH_FMT_NOCAP100,
                                                         ctypes.byref(size), ctypes.byref(count), buffer)
        if status != 0:
            return []
        items = ctypes.cast(buffer, ctypes.POINTER(_PDH_FMT_COUNTERVALUE_ITEM_W))
        rows = []
        for i in range(count.value):
            item = items[i]
            if item.FmtValue.CStatus in (_PDH_CSTATUS_VALID_DATA, _PDH_CSTATUS_NEW_DATA):
                rows.append((item.szName or "", item.FmtValue.doubleValue))
        return rows

    def sample(self):
        """{'engines': [(instancia, %)], 'shared': [...], 'dedicated': [...]} o None."""
        if os.name != "nt":
            return None
        with self._lock:
            if self._failed:
                return None
            try:
                if self._query is None:
                    self._open()
                if self._pdh.PdhCollectQueryData(self._query) != 0:
                    return None
                if not self._primed:
                    # Los porcentajes necesitan dos muestras: la primera solo fija la base.
                    self._primed = True
                    return {"engines": [], "shared": self._array(self._counters["shared"]) if "shared" in self._counters else [],
                            "dedicated": self._array(self._counters["dedicated"]) if "dedicated" in self._counters else [],
                            "warming": True}
                return {key if key != "engine" else "engines": self._array(handle)
                        for key, handle in self._counters.items()}
            except (OSError, AttributeError, ValueError):
                self._failed = True
                self.close()
                return None

    def close(self):
        if self._query is not None:
            try:
                self._pdh.PdhCloseQuery(self._query)
            except (OSError, AttributeError):
                pass
            self._query = None
            self._counters = {}


def group_by_luid(sample):
    """Agrupa una muestra PDH por adaptador: uso (motor más ocupado) y memoria en bytes.

    Igual que el Administrador de tareas: suma los procesos de cada motor y toma el
    motor de mayor actividad; nunca suma motores distintos (3D + vídeo + copia).
    """
    result = {}
    if not isinstance(sample, dict):
        return result
    engines = {}
    for name, value in sample.get("engines") or []:
        luid, engine = _LUID_RE.search(str(name)), _ENGINE_RE.search(str(name))
        if not luid or not engine or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            continue
        key = (luid.group(1).lower() + "_" + luid.group(2).lower())
        engine_id = (luid.group(3), engine.group(1), engine.group(2).lower())
        per = engines.setdefault(key, {})
        per[engine_id] = min(100.0, per.get(engine_id, 0.0) + float(value))
    for key, per in engines.items():
        result.setdefault(key, {})["usage"] = round(max(per.values()), 1) if per else None
    for field in ("shared", "dedicated"):
        for name, value in sample.get(field) or []:
            luid = _LUID_RE.search(str(name))
            if not luid or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value < 2 ** 50:
                continue
            key = luid.group(1).lower() + "_" + luid.group(2).lower()
            slot = result.setdefault(key, {})
            slot[field + "Bytes"] = slot.get(field + "Bytes", 0.0) + float(value)
    if sample.get("warming"):
        for slot in result.values():
            slot.setdefault("usage", None)
            slot["warming"] = True
    return result


_READER = PdhGpuReader()


def read_gpu_counters():
    """Adaptadores DXGI con su lectura PDH: lista de dicts (uno por GPU física)."""
    adapters = dxgi_adapters()
    if not adapters:
        return []
    grouped = group_by_luid(_READER.sample())
    for adapter in adapters:
        slot = grouped.get(adapter["luid"], {})
        adapter["usage"] = slot.get("usage")
        adapter["sharedUsedBytes"] = slot.get("sharedBytes")
        adapter["dedicatedUsedBytes"] = slot.get("dedicatedBytes")
        adapter["warming"] = bool(slot.get("warming"))
    return adapters
