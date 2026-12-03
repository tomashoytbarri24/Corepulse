"""REBUILD 220: gráfica integrada con lectura directa (DXGI + PDH, sin PowerShell).

Datos simulados: este equipo de pruebas no tiene iGPU activa. La validación real
queda pendiente en un notebook (por ejemplo, Iris Xe).
"""
import json
import types
from pathlib import Path

from core.monitoring import gpu_counters, telemetry

ROOT = Path(__file__).resolve().parents[1]
INTEL = "0x00000000_0x000030af"
NVIDIA = "0x00000000_0x00011226"


def engine(pid, luid, eng, kind, value):
    high, low = luid.split("_")
    return ("pid_%d_luid_%s_%s_phys_0_eng_%d_engtype_%s" % (pid, high, low, eng, kind), value)


def test_group_by_luid_separates_two_gpus_and_uses_busiest_engine():
    sample = {"engines": [engine(10, INTEL, 0, "3D", 20.0), engine(11, INTEL, 0, "3D", 15.0),
                          engine(10, INTEL, 2, "VideoDecode", 50.0),
                          engine(12, NVIDIA, 0, "3D", 80.0)],
              "shared": [("luid_%s_%s_phys_0" % tuple(INTEL.split("_")), 2 * 1024 ** 3)],
              "dedicated": [("luid_%s_%s_phys_0" % tuple(NVIDIA.split("_")), 3 * 1024 ** 3)]}
    grouped = gpu_counters.group_by_luid(sample)
    # Motor 3D de Intel = 20 + 15 (procesos), el de vídeo 50: se toma el mayor, no la suma.
    assert grouped[INTEL]["usage"] == 50.0
    assert grouped[INTEL]["sharedBytes"] == 2 * 1024 ** 3
    assert grouped[NVIDIA]["usage"] == 80.0
    assert grouped[NVIDIA]["dedicatedBytes"] == 3 * 1024 ** 3


def test_first_pdh_sample_is_marked_warming_without_fake_zero():
    grouped = gpu_counters.group_by_luid({"engines": [], "warming": True,
                                          "shared": [("luid_0x00000000_0x000030af_phys_0", 1024.0)]})
    assert grouped[INTEL]["usage"] is None and grouped[INTEL]["warming"]


def test_integrated_detection():
    assert gpu_counters.is_integrated({"name": "Intel(R) Iris(R) Xe Graphics", "vendor": "Intel", "dedicatedBytes": 128 * 2 ** 20})
    assert gpu_counters.is_integrated({"name": "AMD Radeon(TM) Graphics", "vendor": "AMD", "dedicatedBytes": 512 * 2 ** 20})
    assert gpu_counters.is_integrated({"name": "Intel(R) UHD Graphics 630", "vendor": "Intel", "dedicatedBytes": 0})
    assert not gpu_counters.is_integrated({"name": "NVIDIA GeForce RTX 3050 Laptop GPU", "vendor": "NVIDIA", "dedicatedBytes": 4 * 2 ** 30})
    assert not gpu_counters.is_integrated({"name": "AMD Radeon RX 6600", "vendor": "AMD", "dedicatedBytes": 8 * 2 ** 30})
    assert not gpu_counters.is_integrated({"name": "Intel(R) Arc(TM) A770 Graphics", "vendor": "Intel", "dedicatedBytes": 16 * 2 ** 30})


def iris(usage=12.5, shared=1.5):
    return {"name": "Intel(R) Iris(R) Xe Graphics", "vendor": "Intel", "luid": INTEL, "integrated": True,
            "dedicatedBytes": 128 * 2 ** 20, "sharedBytes": 8 * 2 ** 30, "usage": usage,
            "sharedUsedBytes": shared * 2 ** 30, "dedicatedUsedBytes": None, "warming": False}


def rtx():
    return {"name": "NVIDIA GeForce RTX 3050 Laptop GPU", "vendor": "NVIDIA", "luid": NVIDIA, "integrated": False,
            "dedicatedBytes": 4 * 2 ** 30, "sharedBytes": 8 * 2 ** 30, "usage": 30.0,
            "sharedUsedBytes": 0.1 * 2 ** 30, "dedicatedUsedBytes": 1 * 2 ** 30, "warming": False}


def test_integrated_info_uses_cpu_package_temperature_labeled_as_shared():
    info = telemetry.integrated_gpu_info([iris()], [], {"temp": 61.0, "graphicsPower": 3.4})
    assert info["name"] == "Intel(R) Iris(R) Xe Graphics"
    assert info["usage"] == 12.5 and info["sharedUsed"] == 1.5 and info["sharedTotal"] == 8.0
    assert info["reserved"] == 0.12
    assert info["temp"] == 61.0 and info["tempShared"] is True
    assert info["powerW"] == 3.4 and info["clockMHz"] is None


def test_integrated_info_prefers_its_own_sensor():
    lhm = [{"name": "AMD Radeon(TM) Graphics", "temp": 48.0, "clockMHz": 1900.0, "powerW": 9.0}]
    amd = {**iris(), "name": "AMD Radeon(TM) Graphics", "vendor": "AMD"}
    info = telemetry.integrated_gpu_info([amd], lhm, {"temp": 70.0})
    assert info["temp"] == 48.0 and info["tempShared"] is False
    assert info["clockMHz"] == 1900.0 and info["powerW"] == 9.0


def test_no_integrated_gpu_returns_none():
    assert telemetry.integrated_gpu_info([rtx()], [], {"temp": 50}) is None


def fake_probe(monkeypatch, payload, snapshot):
    monkeypatch.setattr(telemetry, "_windows_gpu_snapshot", lambda: snapshot)
    monkeypatch.setattr(telemetry.subprocess, "run",
                        lambda *a, **k: types.SimpleNamespace(stdout=json.dumps(payload), stderr="", returncode=0))
    monkeypatch.setattr(telemetry, "query_nvidia", lambda: telemetry.parse_nvidia_csv(""))
    monkeypatch.setattr(telemetry.os, "name", "nt")


def test_dual_gpu_keeps_dedicated_as_main_and_reports_integrated_apart(monkeypatch):
    main = {"name": "NVIDIA GeForce RTX 3050 Laptop GPU", "usage": 30.0, "temp": 55.0,
            "vramUsed": 1.0, "vramTotal": 4.0, "clockMHz": 1500.0, "powerW": 40.0}
    payload = {**main, "all": [main, {"name": "Intel(R) Iris(R) Xe Graphics", "usage": None, "temp": None,
                                      "vramUsed": None, "vramTotal": None, "powerW": 2.0}]}
    fake_probe(monkeypatch, payload, [iris(), rtx()])
    result = telemetry.query_gpu([], {"temp": 66.0})
    assert result["name"].startswith("NVIDIA") and result["temp"] == 55.0
    assert result.get("sharedUsed") is None
    igpu = result["integrated"]
    assert igpu["name"] == "Intel(R) Iris(R) Xe Graphics"
    assert igpu["usage"] == 12.5 and igpu["powerW"] == 2.0
    assert igpu["temp"] == 66.0 and igpu["tempShared"]
    assert result["windowsAdapters"] == 2


def test_notebook_with_only_integrated_gpu(monkeypatch):
    payload = {"name": "Intel(R) Iris(R) Xe Graphics", "usage": None, "temp": None, "vramUsed": None,
               "vramTotal": None, "powerW": 1.8, "all": [{"name": "Intel(R) Iris(R) Xe Graphics", "powerW": 1.8}]}
    fake_probe(monkeypatch, payload, [iris(usage=7.0, shared=0.9)])
    result = telemetry.query_gpu([], {"temp": 58.0})
    assert result["usage"] == 7.0 and result["sharedUsed"] == 0.9
    assert result["integrated"]["temp"] == 58.0 and result["integrated"]["tempShared"]


def test_without_vendor_sensors_windows_counters_pick_dedicated(monkeypatch):
    # Smart App Control bloquea LibreHardwareMonitor: la sonda no responde.
    fake_probe(monkeypatch, {"name": "N/A", "reason": "bloqueado"}, [iris(), rtx()])
    result = telemetry.query_gpu([], {})
    assert result["name"].startswith("NVIDIA") and result["usage"] == 30.0
    assert result["vramUsed"] == 1.0 and result["vramTotal"] == 4.0
    assert result["integrated"]["usage"] == 12.5


def test_windows_counters_no_longer_use_powershell():
    code = (ROOT / "core/monitoring/telemetry.py").read_text(encoding="utf-8")
    assert "Get-Counter" not in code and "GPUPerformanceCounters_GPUEngine" not in code
    reader = (ROOT / "core/monitoring/gpu_counters.py").read_text(encoding="utf-8")
    assert "PdhAddEnglishCounterW" in reader and "CreateDXGIFactory1" in reader


def test_component_detail_shows_integrated_section():
    qml = (ROOT / "ui/ComponentDetail.qml").read_text(encoding="utf-8")
    assert "GRÁFICA INTEGRADA" in qml and "gpuIntegrated" in qml
    assert "chip de la CPU" in qml
