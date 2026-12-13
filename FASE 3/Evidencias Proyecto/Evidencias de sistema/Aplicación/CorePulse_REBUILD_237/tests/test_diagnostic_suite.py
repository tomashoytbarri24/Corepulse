"""Pruebas de orquestación REBUILD 206 (también ejecutables sin Qt en CI)."""
import importlib
import importlib.util
from pathlib import Path
import sys
import types


def load_controller(monkeypatch):
    class BoundSignal:
        def __init__(self):
            self.callbacks = []
        def connect(self, callback):
            self.callbacks.append(callback)
        def disconnect(self, callback):
            self.callbacks.remove(callback)
        def emit(self, *args):
            for callback in tuple(self.callbacks):
                callback(*args)

    class SignalDescriptor:
        def __init__(self, *args):
            self.key = None
        def __set_name__(self, owner, name):
            self.key = name
        def __get__(self, obj, owner):
            if obj is None:
                return self
            return obj.__dict__.setdefault(self.key, BoundSignal())
    class QObject:
        def __init__(self, parent=None):
            self.parent = parent
    def property_stub(*args, **kwargs):
        return lambda function: property(function)
    def slot_stub(*args, **kwargs):
        return lambda function: function
    fakecore = types.ModuleType('PySide6.QtCore')
    fakecore.QObject, fakecore.Signal = QObject, SignalDescriptor
    fakecore.Property, fakecore.Slot = property_stub, slot_stub
    fakepyside = types.ModuleType('PySide6')
    fakepyside.QtCore = fakecore
    monkeypatch.setitem(sys.modules, 'PySide6', fakepyside)
    monkeypatch.setitem(sys.modules, 'PySide6.QtCore', fakecore)

    # Stubs only for algorithmic orchestration tests: real Bench is exercised in Windows.
    fakebench = types.ModuleType('core.benchmark')
    fakebench.METHOD, fakebench.GPU_METHOD = 'CPU_M1', 'GPU_M1'
    fakebench._history_summary = lambda kind, data: {
        'gpu_fps': data.get('frames_per_s') if isinstance(data, dict) else None
    }
    monkeypatch.setitem(sys.modules, 'core.benchmark', fakebench)
    source = Path(__file__).resolve().parents[1] / 'core' / 'health' / 'diagnostic_suite.py'
    spec = importlib.util.spec_from_file_location('suite_test_target', source)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, BoundSignal


def test_cpu_gpu_audio_and_history_sequence(monkeypatch):
    mod, Signal = load_controller(monkeypatch)

    class Health:
        def __init__(self):
            self.diagnosticChanged = Signal()
            self.diagnostic = {'status': 'idle'}
            self.data = {'checks': []}
            self.storage = types.SimpleNamespace(data={'physical': []})
        def runDiagnostic(self):
            self.diagnostic = {'status': 'running', 'progress': 0}
            self.diagnosticChanged.emit()
    class Bench:
        def __init__(self):
            self.changed = Signal()
            self.data = {'busy': False, 'history': []}
            self.cpu_count = 0
            self.gpu_count = 0
        def start(self):
            self.cpu_count += 1
            self.data.update(busy=True, progress=0, stage='CPU')
            self.changed.emit()
        def startGpu(self, profile):
            assert profile == 'standard'
            self.gpu_count += 1
            self.data.update(busy=True, stage='GPU', progress=0)
            self.changed.emit()
        def cancel(self):
            self.data['busy'] = False
    class Audio:
        def __init__(self):
            self.changed = Signal()
            self.data = {'busy': False, 'outputDevice': 'Auriculares',
                         'inputDevice': 'Micrófono', 'outputAvailable': True,
                         'inputAvailable': True, 'pending': '', 'answers': {}}
            self.last_play = ''
        def refresh(self):
            self.data['busy'] = True
            self.changed.emit()
        def play(self, ch):
            self.last_play = ch
            self.data['busy'] = True
            self.changed.emit()
        def confirm(self, answer):
            self.next_answer = answer
            self.data['busy'] = True
            self.changed.emit()
        def cancel(self):
            self.data['busy'] = False
    class Insights:
        def local_diagnostic_comparison(self):
            return {'sessionsCompared': 3, 'assessedAreas': 3, 'cpuHeatSessions': 2}
    health, bench, audio = Health(), Bench(), Audio()
    metrics = {'cpuName': 'Intel i7', 'gpuName': 'RTX 2070', 'cpuTemp': 60, 'gpuTemp': 55}
    suite = mod.DiagnosticSuite(health, bench, audio, Insights(), types.SimpleNamespace(metrics=metrics))
    suite.start()
    assert suite.data['status'] == 'running'
    assert suite.data['phase'] == 'health'
    health.diagnostic = {'status': 'complete', 'progress': 100, 'summary': {
        'checks': [{'key': 'cpu', 'title': 'Temperatura CPU', 'value': '60 °C',
                    'state': 'ok', 'source': 'sensor', 'detail': 'Lectura real'}]}}
    health.diagnosticChanged.emit()
    assert suite.data['phase'] == 'cpu_ram_disk' and bench.cpu_count == 1

    bench.data.update(busy=True, progress=34, stage='Ejecutando RAM')
    bench.changed.emit()
    assert suite.data['icon'] == 'ram'
    assert suite.data['progress'] > 12

    bench.data.update(busy=False, result={
        'status': 'complete', 'method': 'CPU_M1',
        'cpu': {'status': 'OK', 'operationsPerSecond': 1000, 'method': 'CPU'},
        'ram': {'status': 'OK', 'mibPerSecond': 200, 'method': 'RAM'},
        'ssd': {'status': 'OK', 'readMiBPerSecond': 90, 'writeMiBPerSecond': 80, 'integrity': 'PASS'}})
    bench.changed.emit()
    assert suite.data['phase'] == 'gpu' and bench.gpu_count == 1

    bench.data.update(busy=False, gpuResult={'status': 'OK', 'profile': 'standard',
         'renderer': 'NVIDIA RTX 2070', 'benchmark_method': 'GPU_M1',
         'frames_per_s': 61.0, 'session': {'stability': 'ESTABLE'}})
    bench.changed.emit()
    assert suite.data['phase'] == 'audio-refresh'
    assert any(x['key'] == 'trends' and x['state'] == 'attention' for x in suite._checks)

    audio.data.update(busy=False)
    audio.changed.emit()
    assert audio.last_play == 'left'
    audio.data.update(busy=False, pending='left')
    audio.changed.emit()
    assert suite.data['awaitingAudio'] is True
    suite.answerAudio('Sí')
    audio.data.update(busy=False, pending='', answers={'left': 'VERIFICADO'})
    audio.changed.emit()
    assert audio.last_play == 'right'
    audio.data.update(busy=False, pending='right')
    audio.changed.emit()
    suite.answerAudio('No')
    audio.data.update(busy=False, pending='', answers={
         'left': 'VERIFICADO', 'right': 'PROBLEMA REPORTADO'})
    audio.changed.emit()
    assert suite.data['phase'] == 'microphone-offer'
    suite.skipMicrophone()
    assert suite.data['status'] == 'partial'
    assert suite.data['progress'] == 100
    assert 'Parámetros utilizados' in suite.data['feedback']
    assert any(x['key'] == 'audio_output' and x['state'] == 'attention'
               for x in suite.data['checks'])
    assert all('source' in item and 'consolidatedAt' in item
               for item in suite.data['parameters'])


def test_cancel_and_missing_values_not_invented(monkeypatch):
    mod, Signal = load_controller(monkeypatch)
    assert mod.summarize_suite([mod.diagnostic_check('x','X',state='na')])['state'] == 'partial'
    assert mod.finite(float('nan')) is None
    assert mod.finite(True) is None
    assert mod.compare_benchmarks('cpu', {'summary': {'cpu_ops_s': 100}}, []) is None
    assert mod.DiagnosticSuite._answer_state('VERIFICADO') == 'ok'
    assert mod.DiagnosticSuite._answer_state('PROBLEMA REPORTADO') == 'attention'


def test_historical_method_and_renderer_filter(monkeypatch):
    mod, Signal = load_controller(monkeypatch)
    past = [
        {'kind': 'GPU', 'method': 'GPU_M1', 'profile': 'standard',
         'renderer': 'GPU A', 'summary': {'gpu_fps': 100}},
        {'kind': 'GPU', 'method': 'GPU_M1', 'profile': 'standard',
         'renderer': 'GPU A', 'summary': {'gpu_fps': 95}},
        {'kind': 'GPU', 'method': 'GPU_M1', 'profile': 'standard',
         'renderer': 'GPU B', 'summary': {'gpu_fps': 800}},
        {'kind': 'GPU', 'method': 'OLD', 'profile': 'standard',
         'renderer': 'GPU A', 'summary': {'gpu_fps': 10}},
    ]
    result = mod.compare_benchmarks('gpu',
           {'profile': 'standard', 'renderer': 'GPU A', 'summary': {'gpu_fps': 50}}, past)
    assert result['delta'] < -35
    assert result['n'] == 2


def test_smart_reports_exact_nvme_without_inferring_health(monkeypatch):
    mod, _ = load_controller(monkeypatch)
    unit = {'name': 'Samsung NVMe 980 1TB', 'health': 'Correcto',
            'healthKnown': True, 'smartSource': 'NVMe SMART directo · Windows Storage',
            'nvmeCriticalWarning': 0, 'nvmeMediaErrors': 0,
            'nvmeAvailableSparePercent': 100, 'wearPercent': 2,
            'powerOnHours': 1290}
    check = mod.smart_disk_check(unit)
    assert check['state'] == 'ok'
    assert check['model'] == unit['name']
    assert '1290' in check['detail']
    assert '100 %' in check['detail']
    assert 'SMART' in check['title']

    unit['nvmeCriticalWarning'] = 0xC  # fiabilidad degradada + sólo lectura
    check = mod.smart_disk_check(unit)
    assert check['state'] == 'critical'
    assert 'solo lectura' in check['detail']


def test_smart_unavailable_is_not_healthy(monkeypatch):
    mod, _ = load_controller(monkeypatch)
    disk = {'name': 'KINGSTON SATA SSD', 'health': 'Correcto',
            'healthKnown': True, 'smartSource': 'Windows Storage',
            'wearPercent': None, 'readErrorsUncorrected': None,
            'writeErrorsUncorrected': None}
    check = mod.smart_disk_check(disk)
    assert check['state'] == 'na'
    assert 'no confirmado' in check['detail']
    disk['health'] = 'Advertencia'
    assert mod.smart_disk_check(disk)['state'] == 'attention'
    disk['health'] = 'Crítico'
    assert mod.smart_disk_check(disk)['state'] == 'critical'


def test_smart_media_errors_and_wear_are_distinguished(monkeypatch):
    mod, _ = load_controller(monkeypatch)
    disk = {'name': 'NVMe X', 'health': 'Correcto',
            'smartSource': 'NVMe SMART directo · Windows Storage',
            'nvmeCriticalWarning': 0, 'nvmeMediaErrors': 3,
            'wearPercent': 92}
    value = mod.smart_disk_check(disk)
    assert value['state'] == 'attention'
    assert 'acumulados' in value['detail']
    assert 'desgaste' in value['detail']
