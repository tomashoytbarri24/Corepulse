"""Telemetría REAL de CorePulse REBUILD: solo lecturas comprobadas o N/A.

Fuentes: psutil (CPU/RAM/disco), PDH de Windows (% rendimiento del CPU),
LibreHardwareMonitor/OpenHardwareMonitor (sensores CPU si están activos),
HardwareMonitor (sensores CPU/GPU Intel/AMD/NVIDIA), NVIDIA-SMI como alternativa
para NVIDIA y Storage de Windows (modelo físico).
Las sondas externas se realizan en trabajadores para no bloquear Qt.
"""
from __future__ import annotations

from concurrent.futures import Future
from concurrent.futures.thread import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
import threading
from core.runtime import console_encoding

import psutil
from core.runtime import child_command
from core.monitoring import gpu_counters
from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot


def percentage(value):
    """Porcentajes numéricos reales, rango [0, 100], nunca booleanos/NaN."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return round(number, 1) if math.isfinite(number) and 0 <= number <= 100 else None


def positive_number(value, minimum=0, maximum=None):
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number > minimum and (maximum is None or number <= maximum) else None


def ram_reading(memory):
    """Coherencia: uso, porcentaje y capacidad sobre la MISMA base disponible.

    Windows 'Available' incluye libre y caché reutilizable. No confundir
    RAM comprometida/caché con RAM físicamente en uso.
    """
    total = positive_number(getattr(memory, "total", None))
    available = getattr(memory, "available", None)
    if total is None:
        return None, None, None
    try:
        available = float(available)
    except (TypeError, ValueError, OverflowError):
        return None, None, round(total / 1024**3, 1)
    if not math.isfinite(available) or available < 0 or available > total:
        return None, None, round(total / 1024**3, 1)
    used = total - available
    return percentage(100 * used / total), round(used / 1024**3, 1), round(total / 1024**3, 1)


def estimated_cpu_ghz(base_mhz, performance_percent):
    """Estimación OS: frecuencia nominal * rendimiento respecto de frecuencia nominal.

    % Processor Performance es un contador de Windows que incluye turbo (>100%).
    NO es un sensor de reloj físico: siempre se presenta como *estimado*.
    Evita confundir el contador Processor Frequency, frecuentemente fijo en base MHz,
    con el reloj dinámico del CPU. Sin ambas magnitudes confiables: N/A.
    """
    base = positive_number(base_mhz, minimum=100, maximum=12_000)
    perf = positive_number(performance_percent, minimum=0, maximum=400)
    if base is None or perf is None:
        return None
    mhz = positive_number(base * perf / 100, minimum=100, maximum=12_000)
    return round(mhz / 1000, 2) if mhz is not None else None


def cpu_name() -> str:
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                if isinstance(value, str) and value.strip():
                    return " ".join(value.split())
        except (OSError, ImportError, ValueError):
            pass
    return (platform.processor() or "").strip() or "N/A"


# Textos de relleno que dejan las placas madre en SMBIOS cuando el PC es armado
# por piezas (ASUS: «System manufacturer / System Product Name»; AMI: «To be
# filled by O.E.M.»; Gigabyte/MSI: «Default string»). No identifican el equipo.
_SMBIOS_PLACEHOLDERS = (
    "system manufacturer", "system product name", "to be filled by o.e.m", "default string",
    "o.e.m", "oem", "not applicable", "not specified", "not available", "none", "undefined",
    "base board product name", "type1productconfigid", "system version", "x.x", "123456789",
)
_VENDOR_SHORT = (
    ("asustek", "ASUS"), ("micro-star", "MSI"), ("gigabyte", "Gigabyte"), ("asrock", "ASRock"),
    ("hewlett-packard", "HP"), ("dell", "Dell"), ("lenovo", "Lenovo"), ("biostar", "Biostar"),
)


def _smbios_text(value) -> str | None:
    text = " ".join(str(value or "").split())
    if not text:
        return None
    low = text.lower().rstrip(".")
    if any(low == p or low.startswith(p) for p in _SMBIOS_PLACEHOLDERS):
        return None
    return text


def _short_vendor(vendor: str) -> str:
    low = vendor.lower()
    for key, short in _VENDOR_SHORT:
        if key in low:
            return short
    return re.sub(r"[\s,]+(computer\s+)?(inc|corp(oration)?|co|ltd|technology)\.?$", "", vendor, flags=re.I).strip() or vendor


def describe_machine(values: dict, computer_name: str = "") -> str:
    """Nombre legible del equipo a partir de SMBIOS.

    Equipos de marca (notebooks, PCs OEM): «Fabricante Modelo». PCs armados
    con datos de relleno: «NOMBRE-PC · Placa madre», que es lo que identifica
    realmente al equipo. Nunca se muestran los textos de relleno.
    """
    vendor = _smbios_text(values.get("SystemManufacturer"))
    model = _smbios_text(values.get("SystemProductName"))
    if vendor and model:
        return model if model.lower().startswith(_short_vendor(vendor).lower()) else f"{_short_vendor(vendor)} {model}"
    board_vendor = _smbios_text(values.get("BaseBoardManufacturer"))
    board = _smbios_text(values.get("BaseBoardProduct"))
    board_name = " ".join(x for x in (_short_vendor(board_vendor) if board_vendor else None, board) if x)
    name = " ".join(str(computer_name or "").split())
    if name and board_name:
        return f"{name} · {board_name}"
    return board_name or name or model or "N/A"


def machine_model() -> str:
    if os.name == "nt":
        try:
            import winreg
            values = {}
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\BIOS") as key:
                for field in ("SystemManufacturer", "SystemProductName", "BaseBoardManufacturer", "BaseBoardProduct"):
                    try:
                        values[field], _ = winreg.QueryValueEx(key, field)
                    except OSError:
                        values[field] = None
            described = describe_machine(values, os.environ.get("COMPUTERNAME") or platform.node())
            if described != "N/A":
                return described
        except (OSError, ImportError, ValueError):
            pass
    return platform.node() or "N/A"
def system_disk() -> str:
    if os.name == "nt":
        return os.environ.get("SystemDrive", "C:") + "\\"
    return str(Path.home().anchor or "/")


def format_uptime(seconds: float | None) -> str:
    if seconds is None or not math.isfinite(seconds) or seconds < 0:
        return "N/A"
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    mins, secs = divmod(remainder, 60)
    return f"{hours:02d}:{mins:02d}:{secs:02d}"


def parse_nvidia_csv(content: str) -> dict:
    """Una GPU y sus propios campos: no mezcla uso de un adaptador con otro."""
    empty = {"name": "N/A", "usage": None, "temp": None,
             "vramUsed": None, "vramTotal": None}
    if not isinstance(content, str):
        return empty
    for line in content.splitlines():
        fields = [field.strip() for field in line.split(",")]
        if len(fields) < 3 or not fields[0]:
            continue
        temperature = positive_number(fields[2], minimum=0, maximum=125)
        # NVIDIA-SMI entrega memoria.used y memory.total en MiB, si están soportados.
        # Evitar considerar memoria inexistente, negativa o superior al total como real.
        try:
            used = float(fields[3]) if len(fields) >= 5 else None
            total = float(fields[4]) if len(fields) >= 5 else None
            if (used is None or total is None or not math.isfinite(used)
                    or not math.isfinite(total) or used < 0 or total <= 0 or used > total):
                used, total = None, None
        except (TypeError, ValueError, OverflowError):
            used, total = None, None
        data = {"name": fields[0], "usage": percentage(fields[1]),
                "temp": round(temperature, 1) if temperature is not None else None,
                "vramUsed": round(used / 1024, 2) if used is not None else None,
                "vramTotal": round(total / 1024, 2) if total is not None else None}
        if len(fields) >= 7:
            data["clockMHz"] = positive_number(fields[5], minimum=0, maximum=10000)
            data["powerW"] = positive_number(fields[6], minimum=-0.001, maximum=2000)
        return data
    return empty


def nvidia_smi_executable() -> str | None:
    """Ruta de nvidia-smi (PATH o instalación clásica del driver) o None."""
    executable = shutil.which("nvidia-smi")
    if not executable and os.name == "nt":
        installed = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "NVIDIA Corporation" / "NVSMI" / "nvidia-smi.exe"
        executable = str(installed) if installed.is_file() else None
    return executable


def query_nvidia() -> dict:
    """NVML vía nvidia-smi: uso del núcleo NVIDIA, no agregado GPU Engine de Task Manager."""
    executable = nvidia_smi_executable()
    if not executable:
        return parse_nvidia_csv("")
    try:
        result = subprocess.run(
            [executable, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total,clocks.current.graphics,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=2.5, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return parse_nvidia_csv(result.stdout) if result.returncode == 0 else parse_nvidia_csv("")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return parse_nvidia_csv("")



# La biblioteca HardwareMonitor ya es una dependencia del proyecto. Su lectura
# directa permite comprobar GPU AMD/Intel sin asumir que existe nvidia-smi.
_GPU_PACKAGE_PROBE = r'''
import json
result = {"name":"N/A", "usage":None, "temp":None, "vramUsed":None,
          "vramTotal":None, "source":"N/A", "reason":"Sin sensores GPU"}
computer = None
try:
    from HardwareMonitor.Hardware import Computer
    computer = Computer()
    computer.IsGpuEnabled = True
    computer.Open()
    samples = []
    def numeric(value, low, high):
        try:
            number = float(value)
            return number if number == number and low <= number <= high else None
        except (ValueError, TypeError, OverflowError):
            return None
    def walk(hw):
        try: hw.Update()
        except Exception: pass
        kind = str(getattr(hw, "HardwareType", "")).lower()
        name = str(getattr(hw, "Name", "") or "")
        if "gpu" in kind:
            item = {"name":name, "usage":None, "temp":None,
                    "vramUsed":None, "vramTotal":None}
            loads, temps, used, total = [], [], [], []
            for sensor in list(getattr(hw, "Sensors", ())):
                typ = str(getattr(sensor, "SensorType", "")).lower().split(".")[-1]
                label = str(getattr(sensor, "Name", "") or "").lower()
                value = getattr(sensor, "Value", None)
                if typ == "load" and ("core" in label or label in ("gpu", "gpu load", "gpu usage")):
                    v = numeric(value, 0, 100)
                    if v is not None: loads.append((0 if "core" in label else 1, v))
                elif typ == "temperature" and ("core" in label or "gpu" in label or "edge" in label):
                    v = numeric(value, 1, 125)
                    if v is not None: temps.append((0 if "core" in label else 1, v))
                elif typ == "clock" and label in ("gpu core", "gpu graphics"):
                    item["clockMHz"] = numeric(value, 1, 10000)
                elif typ == "power" and label in ("gpu package", "gpu power", "gpu total board", "gpu board power", "total board power"):
                    v = numeric(value, 0, 2000)
                    if v is not None:
                        item["powerW"] = v
                elif typ in ("smalldata", "data") and "memory" in label and "shared" not in label:
                    # REBUILD 220: "D3D Shared Memory" de una iGPU es RAM del sistema, no VRAM.
                    # LHM: SmallData=MiB, Data=GiB; never infer used from available.
                    v = numeric(value, 0, 1048576)
                    if v is None: continue
                    gib = v / 1024 if typ == "smalldata" else v
                    if "used" in label or "allocated" in label:
                        used.append(gib)
                    elif "total" in label:
                        total.append(gib)
            if loads: item["usage"] = min(loads)[1]
            if temps: item["temp"] = min(temps)[1]
            if used and total and 0 < max(total) <= 2048 and max(used) <= max(total):
                item["vramUsed"] = round(max(used), 2)
                item["vramTotal"] = round(max(total), 2)
            if any(item.get(k) is not None for k in ("usage", "temp", "vramUsed", "clockMHz", "powerW")):
                samples.append(item)
        for child in list(getattr(hw, "SubHardware", ())): walk(child)
    for hardware in list(computer.Hardware): walk(hardware)
    # Dedicated AMD/NVIDIA before integrated Intel; never combine devices.
    if samples:
        samples.sort(key=lambda x: (0 if "radeon" in x["name"].lower() or "nvidia" in x["name"].lower() else 1,
                                    -sum(x[k] is not None for k in ("usage","temp","vramUsed"))))
        result.update(samples[0])
        # REBUILD 220: también las demás GPU (integrada + dedicada), cada una por separado.
        result["all"] = samples[:4]
        result["source"] = "HardwareMonitor / LibreHardwareMonitorLib (GPU directa)"
    else:
        result["reason"] = "Motor GPU sin sensores compatibles publicados"
except Exception as exc:
    result["reason"] = type(exc).__name__ + ": " + str(exc)[:140]
finally:
    if computer is not None:
        try: computer.Close()
        except Exception: pass
print(json.dumps(result, ensure_ascii=False))
'''




# REBUILD 218: la GPU integrada sigue siendo GPU. Si LibreHardwareMonitor
# no publica sus sensores, Windows puede proporcionar uso de motores D3D y
# memoria compartida mediante sus contadores de GPU.
_GPU_LUID_RE = re.compile(r"luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_(\d+)", re.I)
_GPU_ENGINE_RE = re.compile(r"_eng_(\d+)_engtype_([a-z0-9]+)", re.I)


def _gpu_cim_rows(value):
    if isinstance(value, dict):
        return [value]
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def physical_gpu_names(adapters):
    """Adaptadores físicos distintos: ignora virtuales o entradas repetidas.

    Una salida remota o duplicada no debe inutilizar la medición de la única
    iGPU física, pero con dos GPUs físicas no se asigna un LUID a ciegas.
    """
    names = []
    for item in adapters if isinstance(adapters, list) else []:
        if not isinstance(item, dict):
            continue
        name = " ".join(str(item.get("name") or "").split())
        folded = name.casefold()
        if not name or folded in ("n/a", "unknown") or any(token in folded for token in
                ("microsoft basic", "remote display", "indirect display", "virtual display", "displaylink")):
            continue
        if folded not in {n.casefold() for n in names}:
            names.append(name)
    return names


def normalize_counter_payload(value):
    """Datos CIM/Perflib: convierte las variantes de salida de PowerShell.

    Nunca inventa muestras. El motor se decide luego por LUID y phys.
    """
    if not isinstance(value, dict):
        return {"engines": [], "memory": []}
    normalized = {"engines": [], "memory": []}
    for target, source in (("engines", "engines"), ("memory", "memory")):
        for row in _gpu_cim_rows(value.get(source)):
            name = str(row.get("Name") or row.get("InstanceName") or "")
            if not name and row.get("Path"):
                raw = str(row["Path"])
                match = re.search(r"\(([^()]*)\)", raw)
                name = match.group(1) if match else raw
            if not name:
                continue
            attr = "UtilizationPercentage" if target == "engines" else "SharedUsage"
            output = row.get(attr)
            if output is None:
                output = row.get("CookedValue")
            normalized[target].append({"Name": name, attr: output})
    return normalized


def parse_windows_gpu_counters(engine_rows, memory_rows, adapters):
    """Parsea lecturas Windows solo si hay un adaptador real e inequívoco.

    Windows identifica motores por LUID, no por el nombre comercial del GPU.
    Por ello no atribuimos contadores de varios adaptadores a uno en particular.
    Tampoco sumamos engines 3D/Copy/Video para inventar una utilización total;
    utilizamos el motor de mayor actividad, como la columna GPU de Windows.
    """
    if not isinstance(adapters, list):
        adapters = []
    real = physical_gpu_names(adapters)
    empty = {'name': real[0] if len(real) == 1 else 'N/A', 'usage': None,
             'sharedUsed': None, 'source': 'N/A',
             'reason': 'No hay un único adaptador identificado en Windows'}
    if len(real) != 1:
        return empty
    by_luid = {}
    for row in _gpu_cim_rows(engine_rows):
        name = str(row.get('Name') or '')
        luid, engine = _GPU_LUID_RE.search(name), _GPU_ENGINE_RE.search(name)
        if not luid or not engine:
            continue
        raw = row.get('UtilizationPercentage')
        usage = percentage(raw)
        if usage is None:
            continue
        adapter_id = (luid.group(1).lower(), luid.group(2))
        engine_id = (engine.group(1), engine.group(2).lower())
        per_engine = by_luid.setdefault(adapter_id, {})
        per_engine[engine_id] = min(100.0, per_engine.get(engine_id, 0.0) + usage)
    memory_by_luid = {}
    for row in _gpu_cim_rows(memory_rows):
        name = str(row.get('Name') or '')
        match = _GPU_LUID_RE.search(name)
        if not match:
            continue
        raw = row.get('SharedUsage')
        try:
            value = float(raw)
        except (ValueError, TypeError, OverflowError):
            continue
        if not math.isfinite(value) or value < 0 or value > 2**50:
            continue
        memory_by_luid[(match.group(1).lower(), match.group(2))] = value
    # Un adaptador puede publicar muchos motores, pero no distintos LUIDs.
    luids = set(by_luid) | set(memory_by_luid)
    if len(luids) != 1:
        return {**empty, 'reason': 'Contadores sin LUID único o no disponibles'}
    luid = next(iter(luids))
    engines = by_luid.get(luid, {})
    busy = round(max(engines.values()), 1) if engines else None
    shared = memory_by_luid.get(luid)
    return {'name': real[0], 'usage': busy,
            'sharedUsed': round(shared / (1024**3), 2) if shared is not None else None,
            'source': 'Windows / GPU Engine (CIM)' if busy is not None else 'N/A',
            'reason': '' if busy is not None else 'Windows no publicó la utilización de GPU'}


def _windows_gpu_snapshot():
    """REBUILD 220: GPU de Windows leídas por DXGI + PDH (sin PowerShell)."""
    try:
        return gpu_counters.read_gpu_counters()
    except Exception:
        return []


def _gib(value, minimum=0.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number / (1024 ** 3), 2) if math.isfinite(number) and number >= minimum else None


def _same_gpu(name_a, name_b):
    """Mismo adaptador aunque LHM y DXGI escriban el nombre con otros símbolos."""
    def tokens(text):
        text = re.sub(r"\((r|tm|c)\)|[®™]", " ", str(text or "").casefold())
        return [t for t in re.split(r"[^a-z0-9]+", text) if t and t not in ("graphics", "gpu", "laptop")]
    a, b = tokens(name_a), tokens(name_b)
    return bool(a) and bool(b) and (a == b or set(a) <= set(b) or set(b) <= set(a))


def find_windows_adapter(name, snapshot):
    for adapter in snapshot or []:
        if _same_gpu(name, adapter.get("name")):
            return adapter
    return None


def integrated_gpu_info(snapshot, lhm_samples=None, cpu=None):
    """Datos de la gráfica integrada, separados de la dedicada.

    - Uso y memoria compartida: contadores de Windows por LUID (exactos aunque
      haya dos GPU).
    - Temperatura, frecuencia y consumo: sensor propio si el monitor lo publica.
      Si no hay sensor propio, la temperatura es la del encapsulado de la CPU,
      porque la iGPU vive en el mismo chip; se marca como compartida.
    """
    igpu = next((a for a in snapshot or [] if a.get("integrated")), None)
    if igpu is None:
        return None
    dedicated = igpu.get("dedicatedBytes")
    info = {"present": True, "name": igpu.get("name") or "N/A", "vendor": igpu.get("vendor") or "N/A",
            "usage": percentage(igpu.get("usage")),
            "sharedUsed": _gib(igpu.get("sharedUsedBytes")),
            "sharedTotal": _gib(igpu.get("sharedBytes"), minimum=1),
            # Memoria reservada por BIOS: suele ser 0–512 MB; menos de 64 MB no se muestra.
            "reserved": _gib(dedicated, minimum=64 * 1024 ** 2),
            "temp": None, "tempShared": False, "clockMHz": None, "powerW": None,
            "source": "Windows / contadores PDH + DXGI (lectura directa)",
            "sensorSource": "N/A", "warming": bool(igpu.get("warming"))}
    sample = next((s for s in lhm_samples or [] if isinstance(s, dict)
                   and _same_gpu(s.get("name"), info["name"])), None)
    if sample:
        info["temp"] = positive_number(sample.get("temp"), minimum=0.99, maximum=125)
        info["clockMHz"] = positive_number(sample.get("clockMHz"), minimum=0, maximum=10000)
        info["powerW"] = positive_number(sample.get("powerW"), minimum=-0.001, maximum=500)
        if info["usage"] is None:
            info["usage"] = percentage(sample.get("usage"))
        info["sensorSource"] = "HardwareMonitor / LibreHardwareMonitorLib (GPU directa)"
    cpu = cpu if isinstance(cpu, dict) else {}
    if info["temp"] is None:
        shared = positive_number(cpu.get("temp"), minimum=4.99, maximum=115)
        if shared is not None:
            info["temp"], info["tempShared"] = shared, True
    if info["powerW"] is None:
        # Intel publica el consumo de la iGPU como «CPU Graphics» del procesador.
        info["powerW"] = positive_number(cpu.get("graphicsPower"), minimum=-0.001, maximum=500)
    return info


def _windows_main_gpu(snapshot):
    """Sin sensores del fabricante: GPU principal desde los contadores de Windows.

    Con LUID por adaptador ya no hace falta exigir una sola GPU física: la
    dedicada se elige primero y la integrada se informa aparte.
    """
    if not snapshot:
        return None
    main = next((a for a in snapshot if not a.get("integrated")), snapshot[0])
    result = {"name": main.get("name") or "N/A", "usage": percentage(main.get("usage")),
              "temp": None, "vramUsed": None, "vramTotal": None, "sharedUsed": None,
              "clockMHz": None, "powerW": None,
              "source": "Windows / contadores PDH + DXGI (lectura directa)", "reason": ""}
    if main.get("integrated"):
        result["sharedUsed"] = _gib(main.get("sharedUsedBytes"))
    else:
        used, total = _gib(main.get("dedicatedUsedBytes")), _gib(main.get("dedicatedBytes"), minimum=1)
        if used is not None and total is not None and used <= total:
            result["vramUsed"], result["vramTotal"] = used, total
    if result["usage"] is None and result["sharedUsed"] is None and result["vramUsed"] is None:
        result["reason"] = ("Windows aún prepara la primera muestra de GPU" if main.get("warming")
                            else "Windows no publicó la utilización de GPU")
    return result


def query_windows_gpu_counters(adapters=None):
    """Compatibilidad: lectura Windows de la GPU principal, sin PowerShell."""
    answer = _windows_main_gpu(_windows_gpu_snapshot())
    if answer is None:
        return {'name': 'N/A', 'usage': None, 'sharedUsed': None, 'source': 'N/A',
                'reason': 'Windows no publica adaptadores gráficos (DXGI)'}
    return answer


def query_gpu(adapters=None, cpu=None):
    """Sonda GPU: principal por fabricante y, aparte, la gráfica integrada si existe."""
    empty = {**parse_nvidia_csv(""), "source": "N/A", "reason": "Sin lectura GPU"}
    snapshot = _windows_gpu_snapshot() if os.name == "nt" else []
    lhm_samples = []

    def finish(main):
        main = dict(main)
        main["integrated"] = integrated_gpu_info(snapshot, lhm_samples, cpu)
        main["windowsAdapters"] = len(snapshot)
        return main

    if os.name == "nt":
        try:
            proc = subprocess.run(
                child_command('gpu-probe'),
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=8, check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            data = json.loads(lines[-1]) if lines else {"reason": (proc.stderr or "Sonda GPU sin salida")[:160]}
            lhm_samples = [s for s in data.get("all") or [] if isinstance(s, dict)][:4]
            name = str(data.get("name") or "N/A")[:160]
            usage = percentage(data.get("usage"))
            temperature = positive_number(data.get("temp"), minimum=0.99, maximum=125)
            used = positive_number(data.get("vramUsed"), minimum=-0.001, maximum=2048)
            total = positive_number(data.get("vramTotal"), minimum=0.001, maximum=2048)
            if used is None or total is None or used > total:
                used = total = None
            clock = positive_number(data.get("clockMHz"), minimum=0, maximum=10000)
            power = positive_number(data.get("powerW"), minimum=-0.001, maximum=2000)
            if name != "N/A" and any(v is not None for v in (usage, temperature, used, clock, power)):
                managed = {"name": name, "usage": usage, "temp": temperature,
                        "vramUsed": used, "vramTotal": total,
                        "clockMHz": clock, "powerW": power,
                        "source": "HardwareMonitor / LibreHardwareMonitorLib (GPU directa)", "reason": ""}
                if "nvidia" in name.casefold() and (usage is None or temperature is None or
                        managed["clockMHz"] is None or managed["powerW"] is None):
                    nv = query_nvidia()
                    if (nv["name"].casefold() == name.casefold()
                            and all(managed[k] is None or nv.get(k) is not None
                                    for k in ("usage", "temp", "vramUsed", "clockMHz", "powerW"))
                            and any(managed[k] is None and nv.get(k) is not None
                                    for k in ("usage", "temp", "clockMHz", "powerW"))):
                        return finish({**nv, "source": "NVIDIA-SMI / NVML", "reason": ""})
                win = find_windows_adapter(name, snapshot)
                if win is not None and win.get("integrated"):
                    # La GPU principal es la integrada (notebook sin dedicada):
                    # uso y RAM compartida por su LUID, sin ambigüedad.
                    if managed.get("usage") is None and win.get("usage") is not None:
                        managed["usage"] = percentage(win["usage"])
                        managed["utilSource"] = "Windows / contadores PDH + DXGI (lectura directa)"
                    managed["sharedUsed"] = _gib(win.get("sharedUsedBytes"))
                return finish(managed)
            empty["reason"] = str(data.get("reason") or "Sin sensores GPU")[:180]
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            empty["reason"] = type(exc).__name__ + ": " + str(exc)[:140]
    nv = query_nvidia()
    if any(nv[k] is not None for k in ("usage", "temp", "vramUsed")):
        return finish({**nv, "source": "NVIDIA-SMI / NVML", "reason": ""})
    # Contadores de Windows: independientes del fabricante y asignados por LUID.
    windows = _windows_main_gpu(snapshot)
    if windows is not None and any(windows.get(k) is not None for k in ("usage", "sharedUsed", "vramUsed")):
        return finish({**empty, **windows})
    if windows is not None:
        empty["reason"] = windows.get("reason") or empty["reason"]
    return finish(empty)


def parse_cpu_sensors(items):
    """Sensores CPU confirmados; descarta 0 °C, valores inválidos y sensores de GPU.

    Prioriza CPU Package / Tctl-Tdie; usa núcleos reales como respaldo.
    Si hay varios núcleos válidos, utiliza el mayor para no ocultar puntos calientes.
    """
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list):
        return {"temp": None, "ghz": None}
    temps = []
    clocks = []
    for item in items:
        if not isinstance(item, dict):
            continue
        ident = str(item.get("Identifier") or "").lower()
        name = str(item.get("Name") or "").lower()
        sensor_type = str(item.get("SensorType") or "").lower()
        # Identificadores propios de los proveedores de CPU (no GPU ni placa base).
        if not re.search(r"/(intelcpu|amdcpu|cpu)/", ident):
            continue
        if sensor_type == "temperature":
            # Distancia a TjMax NO es temperatura del procesador.
            if "distance" in name or "tjmax" in name:
                continue
            value = positive_number(item.get("Value"), minimum=0, maximum=115)
            if value is None:
                continue
            if "package" in name or "tctl" in name or "tdie" in name:
                priority = 0
            elif "core" in name or "ccd" in name:
                priority = 1
            elif "cpu" in name:
                priority = 2
            else:
                priority = 3
            temps.append((priority, value))
        elif sensor_type == "clock":
            if any(word in name for word in ("bus", "base", "ring", "uncore", "cache")):
                continue
            value = positive_number(item.get("Value"), minimum=100, maximum=12_000)
            if value is not None:
                clocks.append(value)
    temperature = None
    if temps:
        best = min(priority for priority, _ in temps)
        temperature = round(max(value for priority, value in temps if priority == best), 1)
    return {"temp": temperature,
            "ghz": round(statistics.median(clocks) / 1000, 2) if clocks else None}


def parse_cpu_extra_sensors(items):
    """Datos opcionales medidos, sin confundir CPU con GPU/SSD o sensores de placa.

    Las temperaturas por núcleo y la potencia son siempre lecturas observadas;
    nunca se calculan ni se crean filas ficticias.
    """
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list):
        return {"power": None, "coreTemps": []}
    power_samples = []
    core_rows = []
    names_seen = set()
    for sensor in items:
        if not isinstance(sensor, dict):
            continue
        ident = str(sensor.get("Identifier") or "").lower()
        if not re.search(r"/(intelcpu|amdcpu|cpu)/", ident):
            continue
        name = " ".join(str(sensor.get("Name") or "").split())[:75]
        lower = name.casefold()
        typ = str(sensor.get("SensorType") or "").casefold()
        if any(bad in lower for bad in ("gpu", "ssd", "nvme", "vrm", "distance", "tjmax")):
            continue
        if typ == "power" and ("package" in lower or "cpu" in lower):
            power = positive_number(sensor.get("Value"), minimum=0, maximum=1200)
            if power is not None:
                rank = 0 if "package" in lower else 1
                power_samples.append((rank, power))
        if typ == "temperature" and ("core" in lower or "ccd" in lower):
            temp = positive_number(sensor.get("Value"), minimum=4.99, maximum=115)
            if temp is not None and lower not in names_seen and len(core_rows) < 32:
                names_seen.add(lower)
                core_rows.append({"name": name, "value": round(temp, 1)})
    cpu_power = None
    if power_samples:
        best_rank = min(rank for rank, _ in power_samples)
        cpu_power = round(max(value for rank, value in power_samples if rank == best_rank), 1)
    return {"power": cpu_power, "coreTemps": core_rows}


def disk_display_name(raw):
    """Limpia un nombre publicado por Get-Disk, sin suponer la marca ni el medio."""
    if not isinstance(raw, str):
        return None
    value = " ".join(raw.split())
    if not value or value.lower() in ("n/a", "unknown", "null", "none"):
        return None
    return value[:110]


def query_windows_hardware(drive: str, include_disk: bool) -> dict:
    """Consulta opcional y SOLO LECTURA mediante PowerShell fuera del hilo Qt.

    No instala drivers ni arranca servicios. Solo funciona si LHM/OHM expone
    los sensores CPU en WMI. Un equipo sin monitor de sensores devuelve N/A.
    """
    empty = {"temp": None, "ghz": None, "disk": None, "baseMHz": None,
             "power": None, "coreTemps": [], "detailSource": "N/A"}
    if os.name != "nt":
        return empty
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        return empty
    letter = drive[:1].upper()
    if not (len(letter) == 1 and "A" <= letter <= "Z"):
        return empty
    script = r'''
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$sensors = @()
foreach ($ns in @('root\LibreHardwareMonitor','root\OpenHardwareMonitor')) {
  try {
    $sensors = @(Get-CimInstance -Namespace $ns -ClassName Sensor -ErrorAction Stop |
      Where-Object { $_.SensorType -in @('Temperature','Clock','Power') -and $_.Identifier -match '(?i)/(intelcpu|amdcpu|cpu)/' } |
      Select-Object Name, Identifier, SensorType, Value)
    if ($sensors.Count -gt 0) { break }
  } catch { }
}
# Nominal (MaxClockSpeed), NO velocidad instantánea ni Turbo Boost.
$baseMHz = $null
try {
  $baseMHz = Get-CimInstance Win32_Processor -ErrorAction Stop |
    Select-Object -First 1 -ExpandProperty MaxClockSpeed
} catch { }
$diskName = $null
if (WANT_DISK) {
  try {
    $diskName = Get-Partition -DriveLetter 'DRIVE_LETTER' -ErrorAction Stop |
      Get-Disk -ErrorAction Stop | Select-Object -First 1 -ExpandProperty FriendlyName
  } catch { }
}
@{ sensors = @($sensors); disk = $diskName; baseMHz = $baseMHz } | ConvertTo-Json -Depth 4 -Compress
'''.replace("WANT_DISK", "$true" if include_disk else "$false").replace("DRIVE_LETTER", letter)
    try:
        result = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=6.0, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0 or not result.stdout.strip():
            return empty
        raw = json.loads(result.stdout.lstrip("\ufeff"))
        if not isinstance(raw, dict):
            return empty
        cpu = parse_cpu_sensors(raw.get("sensors"))
        extra = parse_cpu_extra_sensors(raw.get("sensors"))
        return {"temp": cpu["temp"], "ghz": cpu["ghz"],
                "disk": disk_display_name(raw.get("disk")),
                "baseMHz": positive_number(raw.get("baseMHz"), minimum=100, maximum=12_000),
                "power": extra["power"], "coreTemps": extra["coreTemps"],
                "detailSource": "LibreHardwareMonitor/OpenHardwareMonitor (WMI)"
                  if extra["power"] is not None or extra["coreTemps"] else "N/A"}
    except (OSError, ValueError, subprocess.TimeoutExpired, UnicodeError):
        return empty


def parse_component_inventory(payload):
    """Inventario Windows/SMBIOS de SOLO LECTURA; sin campos presumidos.

    Un adaptador gráfico integrado no se etiqueta como la GPU NVIDIA medida.
    Los módulos de RAM se mantienen individuales, sin sumar capacidades
    desalineadas a la memoria utilizable que informa psutil.
    """
    empty = {"cpuManufacturer": "N/A", "cpuSocket": "N/A",
             "cpuPhysicalCores": None, "cpuLogicalThreads": None,
             "ramModules": [], "gpuAdapters": []}
    if not isinstance(payload, dict):
        return empty

    def clean(v, size=110):
        if not isinstance(v, str):
            return "N/A"
        t = " ".join(v.strip().split())[:size]
        return t if t and t.casefold() not in ("unknown", "null", "none", "n/a", "to be filled by o.e.m.") else "N/A"

    def count(v, limit=512):
        n = positive_number(v, minimum=0, maximum=limit)
        return int(n) if n is not None and float(n).is_integer() else None

    cpu = payload.get("cpu") or {}
    if isinstance(cpu, list):
        cpu = cpu[0] if cpu else {}
    if isinstance(cpu, dict):
        empty["cpuManufacturer"] = clean(cpu.get("Manufacturer"))
        empty["cpuSocket"] = clean(cpu.get("SocketDesignation"))
        empty["cpuPhysicalCores"] = count(cpu.get("NumberOfCores"))
        empty["cpuLogicalThreads"] = count(cpu.get("NumberOfLogicalProcessors"))

    modules = payload.get("memory") or []
    if isinstance(modules, dict):
        modules = [modules]
    if isinstance(modules, list):
        for slot in modules[:32]:
            if not isinstance(slot, dict):
                continue
            cap = positive_number(slot.get("Capacity"), maximum=2**50)
            speed = count(slot.get("ConfiguredClockSpeed") or slot.get("Speed"), limit=100_000)
            typ = count(slot.get("SMBIOSMemoryType"), limit=255)
            typ = {20:"DDR", 21:"DDR2", 24:"DDR3", 26:"DDR4", 34:"DDR5"}.get(typ, "N/A")
            empty["ramModules"].append({
                "slot": clean(slot.get("DeviceLocator"), 60),
                "manufacturer": clean(slot.get("Manufacturer"), 65),
                "partNumber": clean(slot.get("PartNumber"), 85),
                "capacityGB": round(cap / 1024**3, 1) if cap is not None else None,
                "speedMHz": speed, "type": typ,
            })

    adapters = payload.get("video") or []
    if isinstance(adapters, dict):
        adapters = [adapters]
    if isinstance(adapters, list):
        for card in adapters[:16]:
            if not isinstance(card, dict):
                continue
            name = clean(card.get("Name"))
            if name == "N/A":
                continue
            empty["gpuAdapters"].append({
                "name": name,
                "driver": clean(card.get("DriverVersion"), 60),
            })
    return empty


def preferred_gpu_name(adapters):
    """Return an adapter identity for UI while sensor probing is pending."""
    if not isinstance(adapters, list):
        return "N/A"
    candidates = []
    for adapter in adapters:
        if not isinstance(adapter, dict):
            continue
        name = str(adapter.get("name") or "").strip()
        folded = name.casefold()
        if not name or folded in ("n/a", "unknown", "microsoft basic display adapter"):
            continue
        # Prefer a discrete adapter on hybrid systems. Live sensor identity
        # replaces this fallback as soon as its probe returns.
        rank = (0 if any(x in folded for x in ("nvidia", "geforce", "quadro")) else
                1 if any(x in folded for x in ("radeon", "amd", "firepro")) else
                2 if any(x in folded for x in ("intel", "iris", "arc", "uhd")) else 3)
        candidates.append((rank, name))
    return min(candidates)[1] if candidates else "N/A"


def fast_gpu_adapters():
    """Read display adapter identities from User32 without waiting for PowerShell/CIM."""
    if os.name != "nt":
        return []
    try:
        import ctypes

        class DisplayDevice(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_uint32), ("DeviceName", ctypes.c_wchar * 32),
                ("DeviceString", ctypes.c_wchar * 128), ("StateFlags", ctypes.c_uint32),
                ("DeviceID", ctypes.c_wchar * 128), ("DeviceKey", ctypes.c_wchar * 128),
            ]

        enum_devices = ctypes.windll.user32.EnumDisplayDevicesW
        enum_devices.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32,
                                 ctypes.POINTER(DisplayDevice), ctypes.c_uint32]
        enum_devices.restype = ctypes.c_int
        found, seen = [], set()
        for index in range(32):
            device = DisplayDevice()
            device.cb = ctypes.sizeof(device)
            if not enum_devices(None, index, ctypes.byref(device), 0):
                break
            name = " ".join(str(device.DeviceString or "").split())
            folded = name.casefold()
            if not name or any(token in folded for token in
                               ("microsoft basic", "remote display", "indirect display")):
                continue
            if not any(token in folded for token in
                       ("nvidia", "geforce", "quadro", "amd", "radeon", "firepro",
                        "intel", "iris", "arc", "uhd graphics")):
                continue
            if folded not in seen:
                found.append({"name": name[:110], "driver": "N/A"})
                seen.add(folded)
        return found
    except (AttributeError, OSError, TypeError, ValueError):
        return []


def query_windows_component_inventory():
    """CIM una sola vez en segundo plano: CPU, DIMM y adaptadores gráficos.

    No lee ni guarda datos personales, no necesita privilegios ni cambia Windows.
    """
    defaults = parse_component_inventory({})
    if os.name != "nt":
        return defaults
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        return defaults
    script = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$cpu = @(); $memory = @(); $video = @()
try { $cpu = @(Get-CimInstance Win32_Processor -ErrorAction Stop | Select-Object -First 1 Manufacturer, SocketDesignation, NumberOfCores, NumberOfLogicalProcessors) } catch { }
try { $memory = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction Stop | Select-Object Capacity, ConfiguredClockSpeed, Speed, SMBIOSMemoryType, DeviceLocator, Manufacturer, PartNumber) } catch { }
try { $video = @(Get-CimInstance Win32_VideoController -ErrorAction Stop | Select-Object Name, DriverVersion) } catch { }
@{ cpu = @($cpu); memory = @($memory); video = @($video) } | ConvertTo-Json -Depth 4 -Compress
"""
    try:
        result = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=9.0, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0 or not result.stdout.strip():
            return defaults
        return parse_component_inventory(json.loads(result.stdout.lstrip("\ufeff")))
    except (OSError, ValueError, subprocess.TimeoutExpired, UnicodeError):
        return defaults


def find_gpu_driver(gpu_name, adapters):
    """Asocia driver solo por identidad explícita; evita confundir dGPU/iGPU."""
    if not isinstance(gpu_name, str) or not isinstance(adapters, list):
        return "N/A"
    requested = " ".join(gpu_name.casefold().split())
    if requested in ("n/a", ""):
        return "N/A"
    for adapter in adapters:
        if not isinstance(adapter, dict):
            continue
        observed = " ".join(str(adapter.get("name") or "").casefold().split())
        if observed == requested:
            return adapter.get("driver") or "N/A"
    return "N/A"


# Sensor CPU de la versión clásica de CorePulse (HardwareMonitor). Se consulta
# en un subproceso para aislar el runtime .NET del hilo gráfico Qt.
# No instala software, inicia drivers adicionales ni escribe en Windows.
def _cpu_enum_name(value):
    return str(value or '').split('.')[-1].strip()

def _cpu_valid(value):
    try:
        number = float(value)
        return round(number, 1) if 5.0 <= number <= 115.0 else None
    except (TypeError, ValueError, OverflowError):
        return None

def _cpu_valid_power(value):
    try:
        number = float(value)
        return round(number, 1) if 0.0 < number <= 1200.0 else None
    except (TypeError, ValueError, OverflowError):
        return None

def _cpu_score(sensor):
    name = str(sensor.get('sensor') or '').casefold()
    hw = str(sensor.get('hardware') or '').casefold()
    hw_type = str(sensor.get('hardware_type') or '').casefold()
    ident = str(sensor.get('identifier') or '').casefold()
    text = f'{name} {hw} {hw_type} {ident}'
    if any((part in text for part in ('gpu', 'nvidia', 'radeon gpu', 'nvme', 'ssd', 'hdd', 'storage', 'battery', 'ambient', 'pch', 'vrm', 'mos', 'distance to tjmax', 'tjmax'))):
        return -1000
    priority = 100 if hw_type == 'cpu' else 0
    if '/cpu/' in ident or '/intelcpu/' in ident or '/amdcpu/' in ident:
        priority += 90
    if any((token in hw for token in ('intel', 'ryzen', 'processor', 'cpu'))):
        priority += 40
    for token, points in (('cpu package', 170), ('cpu (tctl/tdie)', 165), ('tctl/tdie', 160), ('cpu core', 150), ('core max', 145), ('core average', 135), ('tdie', 125), ('tctl', 120), ('cpu temperature', 115), ('cpu temp', 115), ('package', 90), ('cpu', 85)):
        if token in name:
            priority += points
            break
    return priority

def _read_cpu_computer(computer):
    rows = []
    power_rows = []
    graphics_rows = []
    core_rows = []
    core_names = set()

    def walk(hw):
        try:
            hw.Update()
        except Exception:
            # Un proveedor persistente conserva Value: no publicarlo como fresco
            # si esta actualización falló.
            return
        hw_name = str(getattr(hw, 'Name', '') or '')
        hw_type = _cpu_enum_name(getattr(hw, 'HardwareType', ''))
        for item in list(getattr(hw, 'Sensors', ())):
            kind = _cpu_enum_name(getattr(item, 'SensorType', '')).casefold()
            if kind not in ('temperature', 'power'):
                continue
            name = str(getattr(item, 'Name', '') or '')[:75]
            ident = str(getattr(item, 'Identifier', '') or '')
            from_cpu = hw_type.casefold() == 'cpu' or any((token in ident.casefold() for token in ('/intelcpu/', '/amdcpu/', '/cpu/')))
            from_ec = hw_type.casefold() in ('superio', 'embeddedcontroller', 'ec') and any((label in name.casefold() for label in ('cpu package', 'cpu temp', 'cpu temperature', 'cpu core')))
            if not (from_cpu or from_ec):
                continue
            record = {'sensor': name, 'hardware': hw_name, 'hardware_type': hw_type, 'identifier': ident}
            if kind == 'power':
                watts = _cpu_valid_power(getattr(item, 'Value', None))
                if watts is not None and 'graphics' in name.casefold():
                    # REBUILD 220: consumo de la gráfica integrada (Intel lo publica en la CPU).
                    graphics_rows.append(watts)
                    continue
                if watts is not None and ('package' in name.casefold() or 'cpu' in name.casefold()):
                    power_rows.append((0 if 'package' in name.casefold() else 1, watts))
                continue
            value = _cpu_valid(getattr(item, 'Value', None))
            if value is None:
                continue
            record['temp'] = value
            rank = _cpu_score(record)
            if rank >= 90:
                rows.append((rank, record))
                lower = name.casefold()
                if ('core' in lower or 'ccd' in lower) and lower not in core_names and (len(core_rows) < 32):
                    core_names.add(lower)
                    core_rows.append({'name': name, 'value': value})
        for child in list(getattr(hw, 'SubHardware', ())):
            walk(child)
    for hardware in list(computer.Hardware):
        walk(hardware)
    power = None
    if power_rows:
        best = min((rank for rank, _ in power_rows))
        power = max((value for rank, value in power_rows if rank == best))
    if rows:
        selected = max(rows, key=lambda item: (item[0], item[1]['temp']))[1]
        selected['source'] = 'HardwareMonitor / LibreHardwareMonitorLib (lectura directa)'
        selected['power'] = power
        selected['graphicsPower'] = max(graphics_rows) if graphics_rows else None
        selected['coreTemps'] = core_rows
        return selected
    else:
        return {'temp': None, 'power': power, 'graphicsPower': max(graphics_rows) if graphics_rows else None,
                'coreTemps': core_rows, 'reason': 'El motor abrió, pero no publicó temperatura CPU válida'}

# Compatibilidad del diagnóstico de una sola lectura; la app usa cpu-stream.
_CPU_PACKAGE_PROBE = "from core.monitoring.telemetry import run_cpu_sensor_worker; run_cpu_sensor_worker()"


def _read_cpu_wmi_fast(searcher_factory=None):
    """Alternativa de solo CPU, sin abrir PowerShell ni esperar el inventario CIM."""
    if searcher_factory is None:
        try:
            import clr
            clr.AddReference('System.Management')
            from System.Management import ManagementObjectSearcher
            from System import TimeSpan
            def searcher_factory(namespace, query):
                searcher = ManagementObjectSearcher(namespace, query)
                searcher.Options.Timeout = TimeSpan.FromMilliseconds(700)
                return searcher
        except Exception:
            return None
    for namespace in (r'root\LibreHardwareMonitor', r'root\OpenHardwareMonitor'):
        searcher = records = None
        try:
            searcher = searcher_factory(namespace,
                "SELECT Name,Identifier,Parent,Value FROM Sensor WHERE SensorType='Temperature'")
            records = searcher.Get()
            candidates = []
            for item in records:
                try:
                    ident = str(item['Identifier'] or '')
                    parent = str(item['Parent'] or '')
                    if not any(token in (ident+' '+parent).casefold()
                               for token in ('/intelcpu/', '/amdcpu/', '/cpu/')):
                        continue
                    value = _cpu_valid(item['Value'])
                    if value is None:
                        continue
                    sample = {'temp': value, 'sensor': str(item['Name'] or '')[:80],
                        'hardware': parent or 'CPU WMI', 'hardware_type': 'Cpu',
                        'identifier': ident,
                        'source': 'LibreHardwareMonitor/OpenHardwareMonitor (WMI)'}
                    rank = _cpu_score(sample)
                    if rank >= 90:
                        candidates.append((rank, value, sample))
                except Exception:
                    continue
                finally:
                    try:
                        item.Dispose()
                    except Exception:
                        pass
            if candidates:
                return max(candidates, key=lambda row: (row[0],row[1]))[2]
        except Exception:
            continue
        finally:
            for resource in (records, searcher):
                if resource is not None:
                    try:
                        resource.Dispose()
                    except Exception:
                        pass
    return None


def run_cpu_sensor_worker(stream=False, parent_pid=None, computer_factory=None, stop_event=None):
    """Mantiene abierto el monitor CPU; EC/SuperIO solo si la CPU no publica datos."""
    stop = stop_event or threading.Event()
    computer = board = None
    started = time.monotonic()
    next_reopen = 0.0
    native_provider = computer_factory is None
    try:
        if computer_factory is None:
            from HardwareMonitor.Hardware import Computer
            computer_factory = Computer
        while not stop.is_set() and (not parent_pid or psutil.pid_exists(parent_pid)):
            try:
                if computer is None:
                    computer = computer_factory()
                    computer.IsCpuEnabled = True
                    computer.IsMotherboardEnabled = False
                    computer.IsControllerEnabled = False
                    computer.Open()
                sample = _read_cpu_computer(computer)
                if native_provider and sample.get('temp') is None:
                    wmi_sample = _read_cpu_wmi_fast()
                    if wmi_sample is not None:
                        sample = wmi_sample
                # La primera respuesta nunca espera a detectar toda la placa base.
                if sample.get('temp') is None and board is not None:
                    fallback = _read_cpu_computer(board)
                    if fallback.get('temp') is not None:
                        sample = fallback
                if not stream and sample.get('temp') is None:
                    board = computer_factory()
                    board.IsCpuEnabled = False
                    board.IsMotherboardEnabled = True
                    board.IsControllerEnabled = True
                    board.Open()
                    fallback = _read_cpu_computer(board)
                    if fallback.get('temp') is not None:
                        sample = fallback
                print(json.dumps(sample, ensure_ascii=False), flush=True)
                if not stream:
                    return
                if sample.get('temp') is None:
                    if board is None:
                        board = computer_factory()
                        board.IsCpuEnabled = False
                        board.IsMotherboardEnabled = True
                        board.IsControllerEnabled = True
                        board.Open()
                    now = time.monotonic()
                    if now >= next_reopen:
                        computer.Close()
                        computer = None
                        next_reopen = now + (3.0 if now - started < 30 else 15.0)
            except Exception as error:
                print(json.dumps({'temp': None, 'reason': f'{type(error).__name__}: {str(error)[:160]}'},
                                 ensure_ascii=False), flush=True)
                if not stream:
                    return
                if computer is not None:
                    try:
                        computer.Close()
                    except Exception:
                        pass
                    computer = None
            if stop.wait(0.8):
                break
    finally:
        for provider in (computer, board):
            if provider is not None:
                try:
                    provider.Close()
                except Exception:
                    pass


class CpuSensorStream:
    """Un proceso .NET por apertura de la app, con lecturas frescas y cierre acotado."""
    def __init__(self):
        self._lock = threading.Lock()
        self._latest = None
        self._closed = threading.Event()
        self._process = None
        self._heartbeat = time.monotonic()
        self._thread = threading.Thread(target=self._run, name='corepulse-cpu-stream', daemon=True)
        self._thread.start()
        threading.Thread(target=self._watchdog, name='corepulse-cpu-watchdog', daemon=True).start()

    def _kill_if_stalled(self, now):
        process = self._process
        if process is not None and now - self._heartbeat > 8 and process.poll() is None:
            try:
                process.kill()
            except OSError:
                pass

    def _watchdog(self):
        while not self._closed.wait(1):
            self._kill_if_stalled(time.monotonic())

    def _run(self):
        while not self._closed.is_set():
            process = None
            try:
                process = subprocess.Popen(child_command('cpu-stream', str(os.getpid())),
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, encoding='utf-8', errors='replace', bufsize=1,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                self._process = process
                self._heartbeat = time.monotonic()
                if self._closed.is_set():
                    process.terminate()
                    break
                for line in process.stdout:
                    if self._closed.is_set():
                        break
                    if len(line) > 65536:
                        continue
                    try:
                        sample = json.loads(line)
                        if not isinstance(sample, dict):
                            continue
                        with self._lock:
                            self._latest = (time.monotonic(), sample)
                            self._heartbeat = self._latest[0]
                    except (ValueError, TypeError):
                        continue
            except (OSError, ValueError):
                pass
            finally:
                if process is not None and process.poll() is None:
                    try:
                        process.kill()
                        process.wait(timeout=2)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                self._process = None
            if self._closed.wait(2):
                break

    def latest(self, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            value = self._latest
        if value is None or not 0 <= now - value[0] <= 3.0:
            return None
        return dict(value[1])

    def close(self):
        self._closed.set()
        process = self._process
        if process is not None and process.poll() is None:
            try:
                process.stdin.close()
                process.wait(timeout=0.4)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                if process.poll() is None:
                    try:
                        process.kill()
                    except OSError:
                        pass


_CPU_PACKAGE_PROBE_CACHE = {"at": 0.0, "data": None}


def query_packaged_cpu_temperature():
    """Lee CPU mediante el motor antiguo: Intel/AMD y EC/SuperIO de OEM.

    Fail closed: nunca usa temperatura GPU/SSD ni valores ausentes como CPU.
    La caché permite lecturas más frecuentes sin lanzar procesos .NET a cada segundo
    (2 s con lectura válida y 20 s con fallo).
    """
    if os.name != "nt":
        return {"temp": None, "reason": "Windows requerido"}
    cache = _CPU_PACKAGE_PROBE_CACHE
    now = time.monotonic()
    ttl = 2.0 if cache["data"] and cache["data"].get("temp") is not None else 20.0
    if cache["at"] > 0 and now - cache["at"] < ttl:
        return dict(cache["data"])
    try:
        proc = subprocess.run(
            child_command('cpu-probe'),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=8, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
        data = json.loads(lines[-1]) if lines else {"temp": None, "reason": (proc.stderr or "Sin salida del monitor")[:160]}
        temp = positive_number(data.get("temp"), minimum=4.99, maximum=115)
        if temp is None or not data.get("sensor") or not data.get("hardware"):
            result = {"temp": None, "reason": str(data.get("reason") or "Sensor CPU no disponible")[:180]}
        else:
            # La sonda aislada filtra otros tipos de hardware por identificador.
            extra = parse_cpu_extra_sensors(
                [{"Identifier": "/cpu/0/power/0", "SensorType": "Power", "Name": "CPU Package",
                  "Value": data.get("power")}] +
                [{"Identifier": "/cpu/0/temperature/" + str(i), "SensorType": "Temperature",
                  "Name": item.get("name"), "Value": item.get("value")}
                 for i, item in enumerate((data.get("coreTemps") or [])[:32]) if isinstance(item, dict)]
            )
            result = {"temp": round(temp, 1),
                      "source": "HardwareMonitor / LibreHardwareMonitorLib (directo)",
                      "sensor": str(data["hardware"]) + " / " + str(data["sensor"]),
                      "identifier": str(data.get("identifier") or ""),
                      "power": extra["power"], "coreTemps": extra["coreTemps"]}
    except (OSError, ValueError, subprocess.TimeoutExpired, UnicodeError) as exc:
        result = {"temp": None, "reason": type(exc).__name__ + ": " + str(exc)[:150]}
    cache.update(at=time.monotonic(), data=result)
    return dict(result)


def query_hardware_with_legacy(drive, include_disk):
    """Lee fuentes reales: sonda directa preferida y WMI como alternativa.

    Algunas instancias externas WMI no publican nuevas muestras con frecuencia.
    La sonda .NET aislada obtiene una muestra de CPU cuando está disponible;
    si falla, mantenemos WMI sin inferir temperaturas desde GPU/SSD.
    """
    data = query_windows_hardware(drive, include_disk)
    direct = query_packaged_cpu_temperature()
    if direct.get("temp") is not None:
        data["temp"] = direct["temp"]
        data["tempSource"] = direct["source"] + " · " + direct["sensor"]
    elif data["temp"] is not None:
        data["tempSource"] = "LibreHardwareMonitor/OpenHardwareMonitor (WMI)"
    else:
        data["tempSource"] = "N/A · " + str(direct.get("reason") or "Sensor CPU no disponible")[:180]
    if direct.get("power") is not None:
        data["power"] = direct["power"]
        data["detailSource"] = "HardwareMonitor / LibreHardwareMonitorLib (directo)"
    if direct.get("coreTemps"):
        data["coreTemps"] = direct["coreTemps"]
        data["detailSource"] = "HardwareMonitor / LibreHardwareMonitorLib (directo)"
    return data


class WindowsCpuFrequency:
    """Lee exclusivamente % Processor Performance vía PDH (sin bloqueo).

    La velocidad derivada usa la frecuencia NOMINAL de Windows (WMI) y esta
    medida del rendimiento. No confundir con un sensor de MHz por núcleo.
    """
    def __init__(self):
        self._pdh = self._query = self._counter = None
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes
            pdh = ctypes.WinDLL("pdh.dll")
            pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
            pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
            pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
            pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
            for fn in (pdh.PdhOpenQueryW, pdh.PdhAddEnglishCounterW, pdh.PdhCollectQueryData,
                       pdh.PdhCloseQuery):
                fn.restype = ctypes.c_long
            query = ctypes.c_void_p()
            counter = ctypes.c_void_p()
            if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)) != 0:
                return
            if pdh.PdhAddEnglishCounterW(query,
                                        r"\Processor Information(_Total)\% Processor Performance",
                                        None, ctypes.byref(counter)) != 0:
                pdh.PdhCloseQuery(query)
                return
            self._pdh, self._query, self._counter = pdh, query, counter
            pdh.PdhCollectQueryData(query)  # Primera muestra sin usar datos incompletos.
        except (OSError, AttributeError, ValueError):
            self.close()

    def read_performance_percent(self):
        if self._pdh is None or self._query is None:
            return None
        try:
            import ctypes
            from ctypes import wintypes
            class FormattedValue(ctypes.Structure):
                _fields_ = [("CStatus", wintypes.DWORD), ("doubleValue", ctypes.c_double)]
            self._pdh.PdhGetFormattedCounterValue.argtypes = [
                ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(FormattedValue)]
            self._pdh.PdhGetFormattedCounterValue.restype = ctypes.c_long
            if self._pdh.PdhCollectQueryData(self._query) != 0:
                return None
            value = FormattedValue()
            # PDH_FMT_DOUBLE=0x200. No coerción de contadores inválidos.
            if self._pdh.PdhGetFormattedCounterValue(self._counter, 0x00000200, None,
                                                      ctypes.byref(value)) != 0:
                return None
            if value.CStatus not in (0, 1):
                return None
            return positive_number(value.doubleValue, minimum=0, maximum=400)
        except (OSError, AttributeError, ValueError, TypeError):
            return None

    def close(self):
        if self._pdh is not None and self._query is not None:
            try:
                self._pdh.PdhCloseQuery(self._query)
            except (OSError, AttributeError):
                pass
        self._pdh = self._query = self._counter = None


def build_available_readings(metrics: dict, *, cpu_pending: bool = False,
                             gpu_pending: bool = False) -> tuple[list[dict], str]:
    """Las 7 comprobaciones del monitor histórico, sin fabricar sensores.

    Lectura ausente => No disponible. Solo se marca Evaluando durante la
    primera consulta asíncrona. Las estimaciones de frecuencia son visibles
    y están etiquetadas como tales, nunca se hacen pasar por reloj físico.
    """
    def valid(value, low, high):
        return (isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value) and low <= value <= high)

    def item(key, name, value, source, available, pending=False):
        return {"id": key, "name": name, "value": value if available else "N/A",
                "source": source or "N/A",
                "status": "Disponible" if available else ("Evaluando" if pending else "No disponible")}

    cpu_use = valid(metrics.get("cpuPercent"), 0, 100)
    cpu_ghz = valid(metrics.get("cpuGHz"), 0.1, 12)
    cpu_temp = valid(metrics.get("cpuTemp"), 1, 115)
    ram_use = valid(metrics.get("ramPercent"), 0, 100)
    gpu_use = valid(metrics.get("gpuPercent"), 0, 100)
    gpu_temp = valid(metrics.get("gpuTemp"), 1, 125)
    vram_used = metrics.get("gpuVramUsed")
    vram_total = metrics.get("gpuVramTotal")
    vram_ok = (valid(vram_total, 0.001, 2048) and valid(vram_used, 0, 2048)
               and vram_used <= vram_total)
    clock_source = metrics.get("cpuClockSource") or "N/A"
    clock_suffix = " (est.)" if clock_source.startswith("Estimación") else ""
    gpu_source = metrics.get("gpuSensorSource") or "N/A"
    if gpu_source == "N/A" and metrics.get("gpuSensorReason"):
        gpu_source = "N/A · " + str(metrics["gpuSensorReason"])[:140]

    rows = [
        item("cpuPercent", "Uso de CPU", f'{metrics["cpuPercent"]:.1f}%' if cpu_use else "N/A", "Windows / psutil", cpu_use),
        item("cpuGHz", "Frecuencia de CPU", f'{metrics["cpuGHz"]:.2f} GHz{clock_suffix}' if cpu_ghz else "N/A",
             clock_source, cpu_ghz, cpu_pending),
        item("cpuTemp", "Temperatura de CPU", f'{metrics["cpuTemp"]:.1f} °C' if cpu_temp else "N/A",
             metrics.get("cpuTempSource"), cpu_temp, cpu_pending),
        item("ramPercent", "Uso de RAM", f'{metrics["ramPercent"]:.1f}%' if ram_use else "N/A",
             "Windows / psutil (total - disponible)", ram_use),
        item("gpuPercent", "Uso de GPU", f'{metrics["gpuPercent"]:.1f}%' if gpu_use else "N/A",
             metrics.get("gpuUtilSource") or gpu_source, gpu_use, gpu_pending),
        item("gpuTemp", "Temperatura de GPU", f'{metrics["gpuTemp"]:.1f} °C' if gpu_temp else "N/A",
             gpu_source, gpu_temp, gpu_pending),
        item("gpuVram", "Memoria de video (VRAM)",
             f'{vram_used:.2f} / {vram_total:.2f} GiB' if vram_ok else "N/A",
             gpu_source, vram_ok, gpu_pending),
    ]
    count = sum(row["status"] == "Disponible" for row in rows)
    return rows, f"{count}/7"


class Telemetry(QObject):
    metricsChanged = Signal()
    historyChanged = Signal()
    startupChanged = Signal()

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._started_at = time.monotonic()
        self._startup_ready = False
        self._cpu_stream = CpuSensorStream() if os.name == 'nt' else None
        self._executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="corepulse-sensors")
        self._gpu_future: Future | None = None
        self._hardware_future: Future | None = None
        self._inventory_future: Future | None = None
        self._inventory = parse_component_inventory({})
        # Get the logo/model from the Windows display API immediately. The richer
        # CIM inventory remains asynchronous and later supplies driver details.
        self._inventory["gpuAdapters"] = fast_gpu_adapters()
        self._inventory_requested = False
        self._inventory_ready = False
        self._gpu_next_poll = 0.0
        self._hardware_next_poll = 0.0
        self._disk_next_attempt = 0.0
        self._gpu = {**parse_nvidia_csv(""), "source": "N/A", "reason": "Sin lectura GPU"}
        self._hardware = {"temp": None, "ghz": None, "disk": None, "baseMHz": None,
                          "tempSource": "N/A", "power": None, "coreTemps": [],
                          "detailSource": "N/A"}
        self._gpu_sample_time = 0.0
        self._gpu_field_time: dict[str, float] = {}
        # REBUILD 220: gráfica integrada aparte de la principal (equipos con dos GPU).
        self._igpu: dict | None = None
        self._igpu_time = 0.0
        self._windows_gpu_count = 0
        self._cpu_sensor_time = 0.0
        self._cpu_freq = WindowsCpuFrequency()
        self._history_cpu: list[float | None] = []
        self._history_gpu: list[float | None] = []
        self._name = cpu_name()
        self._computer = machine_model()
        self._system_disk = system_disk()
        self._cpu_physical = psutil.cpu_count(logical=False)
        self._cpu_logical = psutil.cpu_count(logical=True)
        self._metrics = self._empty_metrics()
        psutil.cpu_percent(interval=None)  # línea base, no se muestra como muestra real
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self._cpu_timer = QTimer(self)
        self._cpu_timer.setInterval(100)
        self._cpu_timer.timeout.connect(self._cpu_tick)
        self._cpu_timer.start()
        self.refresh()  # datos iniciales (lecturas externas llegan asincrónicamente)

    @Property(bool, notify=startupChanged)
    def startupReady(self):
        return self._startup_ready

    def _apply_cpu_stream(self, metrics, now):
        sample = self._cpu_stream.latest(now) if self._cpu_stream else None
        if not sample:
            return False
        temp = positive_number(sample.get('temp'), minimum=4.99, maximum=115)
        if temp is None or not sample.get('sensor') or not sample.get('hardware'):
            return False
        extra = parse_cpu_extra_sensors(
            [{'Identifier': '/cpu/0/power/0', 'SensorType': 'Power', 'Name': 'CPU Package',
              'Value': sample.get('power')}] +
            [{'Identifier': '/cpu/0/temperature/' + str(i), 'SensorType': 'Temperature',
              'Name': item.get('name'), 'Value': item.get('value')}
             for i, item in enumerate((sample.get('coreTemps') or [])[:32]) if isinstance(item, dict)])
        source = ('LibreHardwareMonitor/OpenHardwareMonitor (WMI)' if
                  sample.get('source') == 'LibreHardwareMonitor/OpenHardwareMonitor (WMI)' else
                  'HardwareMonitor / LibreHardwareMonitorLib (directo)')
        metrics.update(cpuTemp=round(temp, 1),
            cpuTempSource=source + ' · ' +
                          str(sample['hardware'])[:100] + ' / ' + str(sample['sensor'])[:80],
            cpuPackagePower=extra['power'], cpuCoreTemps=extra['coreTemps'],
            cpuDetailSource=source,
            cpuGraphicsPower=positive_number(sample.get('graphicsPower'), minimum=-0.001, maximum=500))
        return True

    def _cpu_tick(self):
        now = time.monotonic()
        before = (self._metrics.get('cpuTemp'), self._metrics.get('cpuTempSource'))
        ready = self._apply_cpu_stream(self._metrics, now)
        if before != (self._metrics.get('cpuTemp'), self._metrics.get('cpuTempSource')):
            self.metricsChanged.emit()
        if not self._startup_ready and (ready or self._metrics.get('cpuTemp') is not None or now - self._started_at >= 2.5):
            self._startup_ready = True
            self._cpu_timer.setInterval(250)
            self.startupChanged.emit()

    def _empty_metrics(self) -> dict:
        return {
            "computer": self._computer, "cpuName": self._name,
            "cpuPercent": None, "cpuGHz": None, "cpuTemp": None,
            "cpuArchitecture": platform.machine() or "N/A",
            "cpuManufacturer": "N/A", "cpuSocket": "N/A",
            "cpuPhysicalCores": self._cpu_physical, "cpuLogicalThreads": self._cpu_logical,
            "cpuBaseGHz": None, "cpuPackagePower": None, "cpuCoreTemps": [],
            "cpuDetailSource": "N/A",
            "gpuName": "N/A", "gpuPercent": None, "gpuTemp": None,
            "gpuDriver": "N/A", "gpuAdapters": [], "inventoryReady": self._inventory_ready,
            "gpuVramUsed": None, "gpuVramTotal": None, "gpuSharedUsed": None,
            "gpuIsIntegrated": False, "gpuIntegrated": None, "gpuTempShared": False, "cpuGraphicsPower": None,
            "ramPercent": None, "ramUsed": None, "ramTotal": None,
            "ramAvailable": None, "ramModules": [],
            "diskPercent": None, "diskUsed": None, "diskTotal": None,
            "diskName": "N/A", "diskLabel": self._system_disk,
            "cpuClockSource": "N/A", "cpuTempSource": "N/A",
            "gpuUtilSource": "N/A", "gpuSensorSource": "N/A", "gpuSensorReason": "", "diskNameSource": "N/A",
            "uptime": "N/A", "uptimeSeconds": None, "coverage": "0/7", "readings": [],
            "coverageDetail": "Ver las 7 lecturas", "health": "N/A", "alerts": "N/A",
        }

    @Property("QVariantMap", notify=metricsChanged)
    def metrics(self):
        return self._metrics

    @Property("QVariantList", notify=historyChanged)
    def cpuHistory(self):
        return self._history_cpu

    @Property("QVariantList", notify=historyChanged)
    def gpuHistory(self):
        return self._history_gpu

    @Slot()
    def refresh(self):
        # NVIDIA, WMI e inventario solo en trabajadores; nunca bloquear Qt.
        now = time.monotonic()
        if self._inventory_future is not None and self._inventory_future.done():
            try:
                updated_inventory = self._inventory_future.result()
                if not updated_inventory.get("gpuAdapters"):
                    updated_inventory["gpuAdapters"] = self._inventory.get("gpuAdapters", [])
                self._inventory = updated_inventory
            except Exception:
                self._inventory = parse_component_inventory({})
                self._inventory["gpuAdapters"] = fast_gpu_adapters()
            self._inventory_future = None
            self._inventory_ready = True
        # El inventario es de consulta única: no volver a lanzar PowerShell cada segundo.
        if not self._inventory_requested:
            self._inventory_requested = True
            self._inventory_future = self._executor.submit(query_windows_component_inventory)
        if self._gpu_future is not None and self._gpu_future.done():
            try:
                candidate = self._gpu_future.result()
                if isinstance(candidate.get("integrated"), dict):
                    self._igpu, self._igpu_time = candidate["integrated"], now
                if isinstance(candidate.get("windowsAdapters"), int):
                    self._windows_gpu_count = candidate["windowsAdapters"]
                # Una sonda vacía (o que terminó con error) no borra una
                # lectura real mientras se intenta la siguiente muestra.
                if candidate.get("name") != "N/A" and any(
                    candidate.get(key) is not None
                    for key in ("usage", "temp", "vramUsed", "sharedUsed", "clockMHz", "powerW")
                ):
                    # No conservar VRAM, temperatura ni reloj de otra GPU si
                    # cambia el adaptador observado (por ejemplo, híbridos).
                    if self._gpu.get('name', 'N/A').casefold() != candidate['name'].casefold():
                        for key in ('usage', 'temp', 'vramUsed', 'vramTotal',
                                    'sharedUsed', 'clockMHz', 'powerW'):
                            self._gpu[key] = None
                        self._gpu_field_time.clear()
                    self._gpu.update(name=candidate["name"],
                                     source=candidate.get("source", "N/A"),
                                     utilSource=candidate.get("utilSource") or candidate.get("source", "N/A"),
                                     reason=candidate.get("reason", ""))
                    for key in ("usage", "temp", "vramUsed", "vramTotal",
                                "sharedUsed", "clockMHz", "powerW"):
                        if candidate.get(key) is not None:
                            self._gpu[key] = candidate[key]
                            self._gpu_field_time[key] = now
                    self._gpu_sample_time = now
                elif candidate.get('reason'):
                    self._gpu['reason'] = str(candidate['reason'])[:180]
            except Exception:
                pass
            self._gpu_future = None
        if self._gpu_future is None and now >= self._gpu_next_poll:
            # La iGPU comparte el chip con la CPU: su temperatura de respaldo y el
            # consumo «CPU Graphics» salen del sensor CPU ya abierto.
            cpu_now = {"temp": self._metrics.get("cpuTemp"),
                       "graphicsPower": self._metrics.get("cpuGraphicsPower")}
            self._gpu_future = self._executor.submit(query_gpu, list(self._inventory.get('gpuAdapters') or []), cpu_now)
            self._gpu_next_poll = now + 5.0  # antes cada 4 s: ahora GPU NVIDIA más actual
        if self._hardware_future is not None and self._hardware_future.done():
            try:
                updated = self._hardware_future.result()
                self._hardware.update({k: v for k, v in updated.items()
                                       if k in ("temp", "ghz", "tempSource", "power", "coreTemps", "detailSource")})
                self._cpu_sensor_time = now
                if updated.get("disk"):
                    self._hardware["disk"] = updated["disk"]
                if updated.get("baseMHz") is not None:
                    self._hardware["baseMHz"] = updated["baseMHz"]
            except Exception:
                self._hardware["temp"] = self._hardware["ghz"] = None
                self._hardware["power"], self._hardware["coreTemps"] = None, []
                self._hardware["detailSource"] = "N/A"
                self._cpu_sensor_time = 0.0
            self._hardware_future = None
        if self._hardware_future is None and now >= self._hardware_next_poll:
            include_disk = self._hardware["disk"] is None and now >= self._disk_next_attempt
            self._hardware_future = self._executor.submit(query_windows_hardware, self._system_disk, include_disk)
            self._hardware_next_poll = now + 4.0
            if include_disk:
                self._disk_next_attempt = now + 60.0

        metrics = self._empty_metrics()
        metrics.update(self._inventory)
        # Psutil conoce al menos el número de procesadores del sistema si CIM falla.
        if metrics.get("cpuPhysicalCores") is None:
            metrics["cpuPhysicalCores"] = self._cpu_physical
        if metrics.get("cpuLogicalThreads") is None:
            metrics["cpuLogicalThreads"] = self._cpu_logical
        # CIM identifies the adapter before usage/temperature sensor probes finish.
        inventory_gpu_name = preferred_gpu_name(self._inventory.get("gpuAdapters"))
        display_gpu_name = self._gpu.get("name") if self._gpu.get("name") not in (None, "N/A") else inventory_gpu_name
        metrics["gpuDriver"] = find_gpu_driver(display_gpu_name, self._inventory["gpuAdapters"])
        base_mhz = self._hardware.get("baseMHz")
        metrics["cpuBaseGHz"] = round(base_mhz / 1000, 2) if positive_number(base_mhz, 100, 12000) else None
        # La sonda puede tardar hasta ocho segundos; el sondeo cada cinco
        # segundos dejaba huecos N/A incluso con el sensor funcionando.
        if self._gpu_sample_time > 0 and now - self._gpu_sample_time <= 20.0:
            def live_gpu(key):
                return self._gpu.get(key) if now - self._gpu_field_time.get(key, 0) <= 20.0 else None
            metrics.update(gpuSensorSource=self._gpu.get("source", "N/A"),
                           gpuSensorReason=self._gpu.get("reason", ""),
                           gpuName=display_gpu_name, gpuPercent=live_gpu("usage"),
                           gpuTemp=live_gpu("temp"), gpuVramUsed=live_gpu("vramUsed"),
                           gpuVramTotal=live_gpu("vramTotal"),
                           gpuSharedUsed=live_gpu("sharedUsed"),
                           gpuClockMHz=live_gpu("clockMHz"), gpuPowerW=live_gpu("powerW"))
            if metrics["gpuPercent"] is not None:
                metrics["gpuUtilSource"] = self._gpu.get("utilSource", self._gpu.get("source", "N/A"))
        else:
            # Si deja de responder, no mantenemos un porcentaje viejo como si fuera actual.
            metrics["gpuName"] = display_gpu_name
            metrics["gpuSensorReason"] = self._gpu.get('reason') or "Lectura GPU no actualizada"
        # REBUILD 220: gráfica integrada. Si es la única GPU, la principal ES la
        # integrada y su temperatura de respaldo es la del chip de la CPU.
        igpu = self._igpu if self._igpu and now - self._igpu_time <= 20.0 else None
        main_is_igpu = bool(igpu) and _same_gpu(metrics.get("gpuName"), igpu.get("name"))
        metrics["gpuIsIntegrated"] = main_is_igpu
        if igpu:
            metrics["gpuIntegrated"] = {**igpu, "isMain": main_is_igpu}
            if main_is_igpu:
                if metrics.get("gpuPercent") is None and igpu.get("usage") is not None:
                    metrics["gpuPercent"] = igpu["usage"]
                    metrics["gpuUtilSource"] = igpu.get("source", "N/A")
                if metrics.get("gpuSharedUsed") is None:
                    metrics["gpuSharedUsed"] = igpu.get("sharedUsed")
                for key, metric in (("clockMHz", "gpuClockMHz"), ("powerW", "gpuPowerW")):
                    if metrics.get(metric) is None and igpu.get(key) is not None:
                        metrics[metric] = igpu[key]
                if metrics.get("gpuTemp") is None and igpu.get("temp") is not None:
                    metrics["gpuTemp"] = igpu["temp"]
                    metrics["gpuTempShared"] = bool(igpu.get("tempShared"))
        if now - self._cpu_sensor_time <= 12.0:
            metrics["cpuTemp"] = self._hardware["temp"]
            metrics["cpuTempSource"] = self._hardware.get("tempSource", "N/A")
            metrics["cpuPackagePower"] = self._hardware.get("power")
            metrics["cpuCoreTemps"] = self._hardware.get("coreTemps", [])
            metrics["cpuDetailSource"] = self._hardware.get("detailSource", "N/A")
        self._apply_cpu_stream(metrics, now)
        metrics["diskName"] = self._hardware["disk"] or "N/A"
        if self._hardware["disk"]:
            metrics["diskNameSource"] = "Windows Get-Disk"
        try:
            metrics["cpuPercent"] = percentage(psutil.cpu_percent(interval=None))
        except (OSError, ValueError):
            pass
        # 1) Reloj de núcleos medido por sensor CPU (si está vigente).
        clock = self._hardware["ghz"] if now - self._cpu_sensor_time <= 12.0 else None
        if clock is not None:
            metrics["cpuClockSource"] = "Clocks CPU medidos por monitor WMI"
        else:
            # 2) Estimación a partir de DOS datos reales de Windows: frecuencia
            # nominal WMI + % Processor Performance PDH (incluye Turbo Boost).
            perf = self._cpu_freq.read_performance_percent()
            clock = estimated_cpu_ghz(self._hardware["baseMHz"], perf)
            if clock is not None:
                metrics["cpuClockSource"] = "Estimación Windows PDH (% rendimiento × nominal)"
        # No mostrar CPU nominal como si fuera frecuencia instantánea.
        metrics["cpuGHz"] = clock
        try:
            memory = psutil.virtual_memory()
            metrics["ramPercent"], metrics["ramUsed"], metrics["ramTotal"] = ram_reading(memory)
            available = positive_number(memory.available, minimum=-1)
            if metrics["ramTotal"] is not None and available is not None and available <= memory.total:
                metrics["ramAvailable"] = round(available / (1024**3), 1)
        except (OSError, ValueError, AttributeError):
            pass
        try:
            disk = psutil.disk_usage(self._system_disk)
            metrics.update(diskPercent=percentage(disk.percent),
                           diskUsed=round(disk.used / (1024**3), 1),
                           diskTotal=round(disk.total / (1024**3), 1))
        except (OSError, ValueError):
            pass
        try:
            uptime_seconds = max(0, time.time() - psutil.boot_time())
            metrics["uptime"] = format_uptime(uptime_seconds)
            metrics["uptimeSeconds"] = int(uptime_seconds)
        except (OSError, ValueError):
            pass

        readings, metrics["coverage"] = build_available_readings(
            metrics,
            cpu_pending=self._cpu_sensor_time <= 0 and self._hardware_future is not None,
            gpu_pending=self._gpu_sample_time <= 0 and self._gpu_future is not None,
        )
        metrics["readings"] = readings
        missing = 7 - int(metrics["coverage"].split("/", 1)[0])
        metrics["coverageDetail"] = ("7 métricas verificadas" if missing == 0
                                      else f"{missing} pendientes o no disponibles")
        self._metrics = metrics
        self._history_cpu = (self._history_cpu + [metrics["cpuPercent"]])[-60:]
        self._history_gpu = (self._history_gpu + [metrics["gpuPercent"]])[-60:]
        self.metricsChanged.emit()
        self.historyChanged.emit()

    @Slot()
    def close(self):
        self._timer.stop()
        self._cpu_timer.stop()
        if self._cpu_stream:
            self._cpu_stream.close()
        self._cpu_freq.close()
        self._executor.shutdown(wait=False, cancel_futures=True)
