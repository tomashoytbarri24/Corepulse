"""REBUILD 214: panel rápido «Optimizar durante la partida» del overlay."""
import subprocess
import sys
import time
from types import SimpleNamespace

import psutil

from core.maintenance import game_quick
from core import overlay


def test_quick_plans_put_the_three_standard_plans_first():
    plans = [{'guid': 'aaaa', 'name': 'ChrisTitus - Ultimate Power Plan'},
             {'guid': game_quick.BALANCED, 'name': 'Equilibrado'},
             {'guid': game_quick.POWER_SAVER, 'name': 'Economizador'},
             {'guid': game_quick.HIGH_PERFORMANCE, 'name': 'Alto rendimiento'}]
    assert [p['name'] for p in game_quick.quick_plans(plans)] == ['Alto rendimiento', 'Equilibrado', 'Economizador']
    # Si Windows no tiene los tres estándar, la fila se completa con los demás planes.
    assert [p['name'] for p in game_quick.quick_plans(plans[:2])] == ['Equilibrado', 'ChrisTitus - Ultimate Power Plan']


def test_updates_are_never_touched_without_full_permissions(monkeypatch):
    calls = []
    monkeypatch.setattr(game_quick, '_run_sc', lambda *args: calls.append(args) or True)
    tweaks = game_quick.GameTweaks(elevated=False)
    assert 'permisos completos' in tweaks.pause_updates()
    assert not tweaks.updates_paused and calls == []


def test_paused_services_are_exactly_the_ones_restarted(monkeypatch):
    calls = []
    monkeypatch.setattr(game_quick, '_service_running', lambda name: name in ('wuauserv', 'BITS'))
    monkeypatch.setattr(game_quick, '_run_sc', lambda *args: calls.append(args) or True)
    tweaks = game_quick.GameTweaks(elevated=True)
    tweaks.pause_updates()
    assert tweaks.updates_paused and calls == [('stop', 'wuauserv'), ('stop', 'BITS')]
    tweaks.restore_all()
    assert not tweaks.updates_paused and calls[-2:] == [('start', 'wuauserv'), ('start', 'BITS')]


def test_game_priority_is_raised_and_restored():
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
    try:
        proc = psutil.Process(child.pid)
        original = proc.nice()
        tweaks = game_quick.GameTweaks(elevated=False)
        tweaks.raise_priority(child.pid)
        assert proc.nice() == psutil.HIGH_PRIORITY_CLASS and tweaks.priority_pid == child.pid
        tweaks.restore_all()
        assert proc.nice() == original and tweaks.priority_pid == 0
    finally:
        child.kill()


def test_heavy_scan_never_offers_the_game_or_protected_processes():
    heavy = game_quick.scan_heavy_processes(game_pid=0)
    time.sleep(0.3)
    heavy = game_quick.scan_heavy_processes(game_pid=0)
    names = {g['process'].casefold() for g in heavy}
    assert not names & game_quick._PROTECTED
    assert all(g['info'] and g['pids'] for g in heavy) and len(heavy) <= 3


def test_panel_state_marks_cpu_heat_levels():
    fake = SimpleNamespace(_quick={'ramFree': '15,9 GB', 'netDown': 'Sin descargas', 'heavy': []},
                           _tweaks=game_quick.GameTweaks(elevated=False), _ram_freed='', _ram_state='', _quick_note='')
    state = overlay.OverlayController._quick_state
    assert state(fake, {'cpuTemp': 80.0})['cpuHot'] == 0
    assert state(fake, {'cpuTemp': 91.0})['cpuHot'] == 1
    assert state(fake, {'cpuTemp': 99.0})['cpuHot'] == 2
    assert state(fake, {})['cpuHot'] == 0 and state(fake, {})['cpuTempNow'] == 'N/A'


def test_shared_state_layout_matches_native_header():
    import ctypes
    from pathlib import Path
    header = (Path(__file__).parents[1] / 'native' / 'overlay_shared.h').read_text(encoding='utf-8')
    assert f'sizeof(CorePulseOverlayState) == {ctypes.sizeof(overlay._GameState)}' in header
    assert 'CorePulseOverlayStateV5' in header and overlay.GAME_STATE_NAME.endswith('V5')
