"""REBUILD 229: proof of auto/manual transitions, independent of Qt/Windows.

Executes the real methods from overlay.py using a small fake controller. It does
not simulate hardware or claim an end-to-end test of the in-game renderer.
"""
import ast
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / 'core/overlay.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)
CLASS = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'OverlayController')


def methods(*names):
    items = []
    for member in CLASS.body:
        if isinstance(member, ast.FunctionDef) and member.name in names:
            member.decorator_list = []
            items.append(member)
    namespace = {'os': SimpleNamespace(name='nt')}
    exec(compile(ast.fix_missing_locations(ast.Module(body=items, type_ignores=[])),
                 str(ROOT / 'core/overlay.py'), 'exec'), namespace)
    return namespace


FN = methods('startAutoWatch', '_finish_launch_scan', 'start', 'hide')


class Timer:
    def __init__(self):
        self.started = False

    def isActive(self):
        return self.started

    def start(self):
        self.started = True

    def stop(self):
        self.started = False


class Future:
    def __init__(self, result):
        self._result = result

    def done(self):
        return True

    def result(self):
        return self._result


class FakeController:
    startAutoWatch = FN['startAutoWatch']
    _finish_launch_scan = FN['_finish_launch_scan']
    start = FN['start']
    hide = FN['hide']

    def __init__(self):
        self._closed = False
        self._enabled = False
        self._activation_mode = 'manual'
        self._auto_games = set()
        self._suppressed_games = set()
        self._launch_baseline = None
        self._launch_scan_future = None
        self._launch_watch = Timer()
        self._push = Timer()
        self._quick_started_overlay = False
        self._frame_line = []
        self._fps_reader = SimpleNamespace(close=lambda: None)
        self._performance = SimpleNamespace(startGameWatch=lambda x: None,
                                            stopGameWatch=lambda x: None)
        self._game_actions_map = None
        self.data = {'active': False}
        self.published = []
        self.scans = 0

    def _scan_launches(self):
        self.scans += 1

    def _ensure_game_ipc(self):
        return True

    def _set(self, **kwargs):
        self.data.update(kwargs)

    def _publish(self):
        self.published.append(self._activation_mode)

    def _update_surface(self, mode, *_args, **_kwargs):
        self.data['surface'] = mode

    def _write_game_state(self, *_args, **_kwargs):
        return None

    def scan_result(self, observed):
        self._launch_scan_future = Future(observed)
        self._finish_launch_scan()


def test_starts_hidden_even_with_monitor_running():
    c = FakeController()
    c.startAutoWatch()
    assert c._launch_watch.isActive()
    assert c.scans == 1
    assert not c._enabled
    assert not c.published
    c.scan_result(set())
    assert not c._enabled


def test_game_already_open_activates_auto_mode_on_first_scan():
    c = FakeController()
    c.startAutoWatch()
    c.scan_result({(1234, 11.0)})
    assert c._enabled and c._activation_mode == 'game'
    assert c.data['activationMode'] == 'game'
    assert c._auto_games == {(1234, 11.0)}


def test_manual_hide_does_not_restart_same_game_but_next_game_can():
    c = FakeController()
    first = {(1234, 11.0)}
    second = {(1234, 11.0), (9876, 12.0)}
    c.scan_result(first)
    c.hide()
    assert not c._enabled and c._suppressed_games == first
    c.scan_result(first)
    assert not c._enabled
    c.scan_result(second)
    assert c._enabled and c._activation_mode == 'game'
    c.scan_result(set())
    assert not c._enabled and c.data['surface'] == 'hidden'
    assert not c._suppressed_games


def test_manual_activation_requires_no_game():
    c = FakeController()
    c.start()
    assert c._enabled and c._activation_mode == 'manual'
    c.scan_result(set())
    assert c._enabled  # Manual display is controlled by the user.
    c.hide()
    assert not c._enabled


def test_launchers_are_excluded_from_auto_trigger():
    assert 'if name in _LAUNCHER_EXES:\n        return False' in SOURCE
    assert "'steam.exe', 'epicgameslauncher.exe'" in SOURCE


def test_auto_overlay_is_gated_to_foreground_game():
    assert "if self._activation_mode == 'game' and not auto_foreground:" in SOURCE
    assert "measure_pid = 0" in SOURCE
    assert "'hidden' if self._activation_mode == 'game' and not auto_foreground" in SOURCE
