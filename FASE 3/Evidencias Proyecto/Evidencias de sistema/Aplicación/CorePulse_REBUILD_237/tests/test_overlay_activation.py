"""Regression checks for startup and windowed game routing."""

from types import SimpleNamespace
import codecs
import io
import time
import threading
from concurrent.futures import Future
import psutil
import pytest

from PySide6.QtCore import QCoreApplication

from core import overlay
from core.health.fps import PresentMonFPSReader, _decoded_lines
import core.health.fps as fps_module


@pytest.fixture(autouse=True)
def _ipc_privado(monkeypatch):
    """REBUILD 214: cada prueba usa su propia memoria compartida. Con el nombre real,
    un CorePulse abierto del usuario escribía en la misma y la prueba leía su estado."""
    sufijo = f'_prueba_{time.time_ns()}'
    monkeypatch.setattr(overlay, 'GAME_STATE_NAME', overlay.GAME_STATE_NAME + sufijo)
    monkeypatch.setattr(overlay, 'GAME_ACTION_NAME', overlay.GAME_ACTION_NAME + sufijo)


def _authorize(controller, monkeypatch):
    """Routing tests model a game the user already authorized."""
    monkeypatch.setattr(controller, '_pid_game_key', lambda pid: 'juego-autorizado')
    controller._hook_games = {'juego-autorizado'}


@pytest.mark.parametrize('encoding,prefix', [
    ('utf-8', b''), ('utf-8', codecs.BOM_UTF8),
    ('utf-16-le', codecs.BOM_UTF16_LE), ('utf-16-be', codecs.BOM_UTF16_BE),
    ('utf-16-le', b''), ('utf-16-be', b''),
])
def test_presentmon_decodes_redirected_bytes_across_character_boundaries(encoding, prefix):
    class Chunks(io.BytesIO):
        def read1(self, size):
            return super().read(min(size, 3))
    original = 'Application,ProcessID\r\nJuego á.exe,42\r\n'
    assert list(_decoded_lines(Chunks(prefix + original.encode(encoding)))) == original.splitlines()


@pytest.mark.parametrize('metric,runtime', [
    ('MsBetweenPresents','PresentRuntime'), ('msBetweenPresents','Runtime'),
    ('FrameTime','PresentRuntime'),
])
def test_presentmon_accepts_official_csv_schemas_and_keeps_pid_isolation(metric, runtime):
    rows = f'Application,ProcessID,SwapChainAddress,{runtime},PresentMode,{metric}\n'
    rows += 'Juego,42,0xA,DXGI,Composed: Flip,16\n'
    rows += 'Otra app,7,0xA,DXGI,Composed: Flip,1\n'
    rows += 'Juego,42,0xA,DXGI,Composed: Flip,20\n'
    rows += 'Juego,42,0xA,DXGI,Composed: Flip,NaN\n'
    reader = PresentMonFPSReader()
    process = SimpleNamespace(stdout=io.BytesIO(codecs.BOM_UTF16_LE + rows.encode('utf-16-le')), poll=lambda: None)
    reader._process, reader._pid = process, 42
    reader._consume(process, 42)
    result = reader.snapshot(42)
    assert result['quality'] == 'VALID_ETW'
    assert result['fps'] == 55.6
    assert result['runtime'] == 'DXGI'
    assert reader.take_frame_intervals(42) == [16, 20]
    reader._process = None


def test_presentmon_reports_utf16_permission_errors():
    reader = PresentMonFPSReader()
    message = 'error: failed to start trace session: access denied.\n'
    process = SimpleNamespace(stderr=io.BytesIO(codecs.BOM_UTF16_LE + message.encode('utf-16-le')))
    reader._process = process
    reader._read_stderr(process)
    assert reader._permission_blocked
    reader._process = None


def test_presentmon_reports_lost_events_instead_of_waiting_forever():
    reader = PresentMonFPSReader()
    process = SimpleNamespace(stderr=io.BytesIO(b'warning: 400 ETW events were lost.\n'),poll=lambda: None)
    reader._process, reader._pid = process, 42
    reader._read_stderr(process)
    assert 'eventos ETW' in reader.snapshot(42)['reason']
    assert reader.snapshot(42)['fps'] is None
    reader._process = None


def test_capture_restart_waits_for_own_session_cleanup_without_blocking_ui(monkeypatch):
    reader = PresentMonFPSReader()
    waiting, release, launched = threading.Event(), threading.Event(), threading.Event()
    calls = []
    class Process:
        def __init__(self, old=False):
            self.old=old
            self.stdout=io.BytesIO(b'ProcessID,SwapChainAddress,MsBetweenPresents\n')
            self.stderr=io.BytesIO()
        def terminate(self): calls.append('terminate-old' if self.old else 'terminate-new')
        def wait(self, timeout=None):
            if self.old:
                waiting.set(); release.wait(2)
            return 0
        def poll(self): return None
    reader._process, reader._pid = Process(old=True), 42
    monkeypatch.setattr(reader,'_guard',lambda *args: calls.append(args[0]))
    def popen(*args,**kwargs):
        calls.append('launch'); launched.set(); return Process()
    monkeypatch.setattr(fps_module.subprocess,'Popen',popen)
    try:
        start=time.monotonic()
        reader._start(43)
        assert time.monotonic()-start < .25
        assert waiting.wait(1)
        assert not launched.is_set()
        release.set()
        assert launched.wait(2)
        assert calls.index('terminate-old') < calls.index('--stop-owner') < calls.index('launch')
    finally:
        release.set(); reader.shutdown()
        reader._worker.shutdown(wait=True)


def test_pending_capture_launch_is_cancelled_when_target_disappears(monkeypatch):
    reader = PresentMonFPSReader()
    entered, release = threading.Event(), threading.Event()
    def guard(*args):
        entered.set(); release.wait(2)
    monkeypatch.setattr(reader,'_guard',guard)
    monkeypatch.setattr(fps_module.subprocess,'Popen',lambda *args,**kwargs: pytest.fail('Stale launch'))
    reader._start(42)
    assert entered.wait(1)
    reader.close()
    release.set()
    reader._worker.shutdown(wait=True)
    assert reader._process is None and reader._pid == 0


class _Hotkeys:
    def __init__(self, *_args):
        pass

    def start(self):
        pass

    def change(self, *_args):
        pass

    def stop(self):
        pass


class _Performance:
    def __init__(self):
        self.data = {'probableGames': [], 'plans': []}
        self.clients = set()

    def startGameWatch(self, name):
        self.clients.add(name)

    def stopGameWatch(self, name):
        self.clients.discard(name)


def test_fps_display_holds_exact_sample_without_smoothing():
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    try:
        assert controller._fps_for_display(42, 165.0, 10.0) == 165.0
        assert controller._fps_for_display(42, 154.3, 10.5) == 165.0
        assert controller._fps_for_display(42, 154.3, 11.21) == 154.3
        assert controller._fps_for_display(42, None, 11.3) is None
        assert controller._fps_for_display(43, 92.0, 11.4) == 92.0
    finally:
        controller.close()
        app.processEvents()


def test_live_fps_history_is_raw_while_osd_number_is_readable(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (43210, 'SampleGame.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: False)
    performance = _Performance()
    performance.data['probableGames'] = [{'active': True, 'pid': 43210}]
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), performance)
    _authorize(controller, monkeypatch)
    current = [165.0]
    monkeypatch.setattr(controller, '_game_actions', lambda pid: (True, current[0], 0, 1))
    try:
        controller._enabled = True
        controller._publish()
        assert controller.data['fps'] == 165.0
        assert controller.data['fpsValue'] == '165.0 FPS'
        current[0] = 154.3
        controller._publish()
        state = overlay._GameState.from_buffer_copy(controller._game_state_map[:])
        assert controller.data['fps'] == 154.3
        assert controller.data['fpsValue'] == '165.0 FPS'
        assert state.fps == b'165.0'
        controller._visible_fps_at -= 1.3
        controller._publish()
        state = overlay._GameState.from_buffer_copy(controller._game_state_map[:])
        assert state.fps == b'154.3'
    finally:
        controller.close()
        app.processEvents()


def test_overlay_starts_with_existing_game_and_routes_windowed_frames(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (43210, 'SampleGame.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: False)
    performance = _Performance()
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), performance)
    _authorize(controller, monkeypatch)
    attempted = []
    monkeypatch.setattr(controller, '_scan_launches', lambda: None)
    monkeypatch.setattr(controller, '_schedule_game_hook',
                        lambda pid, **_kwargs: attempted.append(pid))
    monkeypatch.setattr(controller, '_game_actions', lambda pid: (False, None, 0, 0))
    monkeypatch.setattr(controller._fps_reader, 'snapshot', lambda pid: {'quality': 'UNAVAILABLE'})
    try:
        controller.startAutoWatch()
        assert not controller.data['active']
        assert 'overlay' not in performance.clients
        assert controller._launch_watch.isActive()

        # El primer sondeo detecta un juego que ya estaba abierto, sin mostrar
        # el OSD sobre el escritorio mientras no haya ninguno.
        observed = {(43210, 100.0)}
        controller._launch_scan_future = Future()
        controller._launch_scan_future.set_result(observed)
        controller._finish_launch_scan()
        assert controller.data['active']
        assert controller.data['activationMode'] == 'game'
        assert 'overlay' in performance.clients
        assert controller.data['osd']['mode'] == 'osd'
        assert controller.data['targetPid'] == 43210

        performance.data['probableGames'] = [{'active': True, 'pid': 43210}]
        controller._publish()
        assert attempted[-1] == 43210
        state = overlay._GameState.from_buffer_copy(controller._game_state_map[:])
        assert state.targetPid == 43210
        assert not state.flags & 16  # host fallback owns the visible surface
        assert controller.data['osd']['mode'] == 'osd'  # host fallback before first hooked frame
        assert controller.data['renderMode'] == 'ventana'
        controller._set(quickPanelVisible=True)
        controller._publish()
        state = overlay._GameState.from_buffer_copy(controller._game_state_map[:])
        assert state.flags & 2
        assert not state.flags & 16
        assert controller.data['osd']['mode'] == 'panel'
        monkeypatch.setattr(controller, '_game_actions', lambda pid: (True, 60.0, 0, 1))
        controller._publish()
        state = overlay._GameState.from_buffer_copy(controller._game_state_map[:])
        assert state.flags & 16  # the hooked renderer is now the only surface
        assert controller.data['osd']['mode'] == 'hidden'
        assert controller.data['renderMode'] == 'juego'
    finally:
        controller.close()
        app.processEvents()


def test_multiple_loaded_graphics_apis_are_available_for_fallback():
    modules = {'d3d12.dll', 'd3d11.dll', 'd3d9.dll', 'opengl32.dll'}
    assert overlay._renderer_candidates(modules) == [
        'D3D12', 'D3D11', 'D3D9', 'OpenGL'
    ]


def test_failed_loader_uses_host_for_fullscreen_osd_and_mouse_panel(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (43210, 'SampleGame.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: True)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    _authorize(controller, monkeypatch)
    monkeypatch.setattr(controller, '_game_actions', lambda pid: (False, None, 0, 0))
    monkeypatch.setattr(controller._fps_reader, 'snapshot',
                        lambda pid: {'quality': 'UNAVAILABLE'})
    monkeypatch.setattr(controller, '_schedule_game_hook', lambda pid, **kwargs: None)
    try:
        controller._enabled = True
        controller._inject_result = 'LOADER_9_WINERR_5'
        controller._publish()
        assert controller.data['osd']['mode'] == 'osd'
        assert controller.data['renderMode'] == 'respaldo externo'
        assert 'Error de Windows 5' in controller.data['hookDetail']
        controller._set(quickPanelVisible=True)
        controller._publish()
        assert controller.data['osd']['mode'] == 'panel'
    finally:
        controller.close()
        app.processEvents()


def test_overlay_disk_uses_model_mapped_to_system_volume():
    storage = SimpleNamespace(data={'volumes': [
        {'mount': 'C:\\', 'physicalName': 'SKHynix_HFS512GDE9X084N'},
        {'mount': 'D:\\', 'physicalName': 'MSI M450 1TB'},
    ]})
    assert overlay._overlay_disk_name({'diskLabel': 'C:\\', 'diskName': 'N/A'}, storage) == \
        'SKHynix_HFS512GDE9X084N'
    assert overlay._overlay_disk_name({'diskLabel': 'E:\\', 'diskName': 'N/A'}, storage) == \
        'Unidad E:\\'


def test_capture_tool_is_not_targeted_as_game_with_panel_open(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (54321, 'SnippingTool.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: True)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    attempted = []
    monkeypatch.setattr(controller, '_schedule_game_hook',
                        lambda pid, **kwargs: attempted.append(pid))
    try:
        controller._enabled = True
        controller._set(quickPanelVisible=True)
        controller._publish()
        assert attempted == []
        assert controller.data['targetPid'] == 0
    finally:
        controller.close()
        app.processEvents()


def test_presentmon_warning_is_not_permission_failure_but_denial_is():
    reader = PresentMonFPSReader()
    process = SimpleNamespace(stderr=['warning: requires Performance Log Users\n'])
    reader._process = process
    reader._read_stderr(process)
    assert not reader._permission_blocked

    process = SimpleNamespace(stderr=['error: failed to start trace session: access denied.\n'])
    reader._process = process
    reader._read_stderr(process)
    assert reader._permission_blocked
    assert 'Windows denegó' in reader._error
    reader._process = None
    assert reader.snapshot(0)['permissionRequired'] is True


def test_stalled_graphics_api_schedules_the_next_one(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    _authorize(controller, monkeypatch)
    calls = []
    finished = Future()
    finished.set_result('LOADED_D3D11')
    monkeypatch.setattr(controller._executor, 'submit',
                        lambda fn, pid, tried, allowed: calls.append((pid, tried)) or finished)
    try:
        controller._hook_attempted_pid = 43210
        controller._inject_result = 'LOADED_D3D12'
        controller._hook_attempted_at = time.monotonic() - 7
        controller._schedule_game_hook(43210)
        assert calls == [(43210, ('D3D12',))]
    finally:
        controller.close()
        app.processEvents()


class _FakeSettings:
    def __init__(self):
        self.values = {}

    def setValue(self, key, value):
        self.values[key] = value

    def sync(self):
        pass


def _foreground_game(monkeypatch, controller, pid=43210, fullscreen=True):
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (pid, 'juego.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: fullscreen)
    monkeypatch.setattr(controller, '_game_actions', lambda target: (False, None, 0, 0))
    monkeypatch.setattr(controller, '_pid_game_key', lambda target: 'c:\\juegos\\juego.exe')
    monkeypatch.setattr(controller._fps_reader, 'snapshot', lambda target: {'quality': 'UNAVAILABLE'})
    monkeypatch.setattr(controller, '_settings', _FakeSettings())
    return controller


def _controller():
    QCoreApplication.instance() or QCoreApplication([])
    performance = SimpleNamespace(data={'probableGames': []}, startGameWatch=lambda client: None,
                                  stopGameWatch=lambda client: None)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), performance)
    controller._hook_games = set()
    return controller


def test_fullscreen_game_is_never_touched_without_user_permission(monkeypatch):
    controller = _controller()
    _foreground_game(monkeypatch, controller)
    monkeypatch.setattr(overlay, '_inject_game_hook', lambda *args: pytest.fail('Injected'))
    monkeypatch.setattr(controller, '_schedule_game_hook', lambda *args, **kwargs: pytest.fail('Scheduled'))
    try:
        controller._enabled = True
        controller._publish()
        assert controller.data['inGameHook'] == 'DESACTIVADO'
        assert controller.data['osd']['mode'] == 'osd'  # external host is the visible surface
        assert not overlay._GameState.from_buffer_copy(controller._game_state_map[:]).flags & 16
    finally:
        controller._enabled = False
        controller.close()


def test_permission_is_explicit_per_game_and_can_be_revoked(monkeypatch):
    controller = _controller()
    _foreground_game(monkeypatch, controller)
    attempted = []
    monkeypatch.setattr(controller, '_schedule_game_hook', lambda pid, **kwargs: attempted.append(pid))
    monkeypatch.setattr(overlay, '_game_is_protected', lambda *args: False)
    try:
        controller._enabled = True
        controller._publish()
        assert not attempted and controller.data['lastGameKey'].endswith('juego.exe')
        controller.setHookAllowed(True)
        assert 'overlay/hookGames' in controller._settings.values
        controller._publish()
        assert attempted == [43210] and controller.data['lastGameAllowed']
        controller.setHookAllowed(False)
        attempted.clear()
        controller._publish()
        assert not attempted and not controller.data['lastGameAllowed']
    finally:
        controller._enabled = False
        controller.close()


def test_protected_game_cannot_be_authorized(monkeypatch):
    controller = _controller()
    _foreground_game(monkeypatch, controller)
    monkeypatch.setattr(overlay, '_game_is_protected', lambda *args: True)
    try:
        controller._set(lastGameKey='c:\\juegos\\juego.exe')
        controller.setHookAllowed(True)
        assert not controller._hook_games
        assert 'antitrampas' in controller.data['message']
    finally:
        controller.close()


def test_loader_refuses_unauthorized_and_protected_processes(monkeypatch):
    process = psutil.Process()
    key = overlay._game_key(process.exe())
    monkeypatch.setattr(overlay.subprocess, 'run', lambda *args, **kwargs: pytest.fail('Loader started'))
    assert overlay._inject_game_hook(process.pid) == 'DESACTIVADO'
    assert overlay._inject_game_hook(process.pid, allowed=frozenset({'otro.exe'})) == 'DESACTIVADO'
    monkeypatch.setattr(overlay, '_game_is_protected', lambda *args: True)
    assert overlay._inject_game_hook(process.pid, allowed=frozenset({key})) == 'PROTECTED'


@pytest.mark.parametrize('layout', [
    ('Juego', 'EasyAntiCheat', 'Launcher.exe'),
    ('Juego', 'BattlEye', 'BEClient_x64.dll'),
])
def test_anticheat_is_found_in_the_game_folder_before_it_loads(tmp_path, layout):
    root = tmp_path.joinpath(*layout[:-1])
    root.mkdir(parents=True)
    (root / layout[-1]).write_bytes(b'')
    binary = tmp_path / 'Juego' / 'Binaries' / 'Win64'
    binary.mkdir(parents=True)
    assert overlay._folder_has_anticheat(binary / 'juego.exe')


def test_folder_scan_stops_at_the_shared_library_root(tmp_path):
    common = tmp_path / 'steamapps' / 'common'
    (common / 'OtroJuego' / 'EasyAntiCheat').mkdir(parents=True)
    (common / 'EasyAntiCheat_compartido').mkdir()
    game = common / 'Juego'
    game.mkdir()
    assert not overlay._folder_has_anticheat(game / 'juego.exe')


def test_known_protected_title_is_refused_by_name_without_scanning(monkeypatch):
    monkeypatch.setattr(overlay, '_folder_has_anticheat', lambda exe: pytest.fail('Scanned'))
    assert overlay._game_is_protected('C:/Juegos/Counter-Strike/CS2.EXE')


def test_rebuild_197_frames_mark_windowed_program_as_game_and_never_rule(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    monkeypatch.setattr(overlay, '_foreground_process', lambda: (5150, 'IndieGame.exe'))
    monkeypatch.setattr(overlay, '_foreground_fullscreen', lambda: False)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    monkeypatch.setattr(controller, '_scan_launches', lambda: None)
    monkeypatch.setattr(controller, '_game_actions', lambda pid: (False, None, 0, 0))
    monkeypatch.setattr(controller, '_pid_game_key', lambda pid: 'd:/juegos/indiegame.exe' if pid else '')
    monkeypatch.setattr(controller._fps_reader, 'snapshot', lambda pid: {'quality': 'VALID_ETW', 'fps': 75.0})
    clock = [100.0]
    monkeypatch.setattr(overlay.time, 'monotonic', lambda: clock[0])
    try:
        controller._enabled = True
        controller._publish()
        assert controller.data['targetPid'] == 0
        assert controller.data['measurePid'] == 5150
        clock[0] += 2.5
        controller._publish()
        assert controller.data['targetPid'] == 5150
        controller.setMeasureRule('never')
        controller._publish()
        assert controller.data['measurePid'] == 0 and controller.data['targetPid'] == 0
    finally:
        controller._settings.remove('overlay/fpsNever')
        controller.close()
        app.processEvents()


def test_rebuild_200_overlay_style_minimal_sets_flag_and_options(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setattr(overlay, 'GlobalHotkeys', _Hotkeys)
    controller = overlay.OverlayController(SimpleNamespace(metrics={}), _Performance())
    try:
        controller.setStyle('minimal')
        assert controller.data['style'] == 'minimal'
        controller._enabled = True
        controller._publish()
        assert controller._config['style'] == 'minimal'
        controller.setStyle('otro')
        assert controller.data['style'] == 'minimal'
        controller.setStyle('advanced')
        assert controller.data['style'] == 'advanced'
    finally:
        controller._settings.remove('overlay/style')
        controller.close()
        app.processEvents()



# ---- REBUILD 214: pruebas del diseño del OSD y del lector de fotogramas, antes en
# test_game_capture.py (los registros de problemas se eliminaron).
from types import SimpleNamespace as _SimpleNamespace  # noqa: E402
import ctypes as _ctypes  # noqa: E402
import io as _io  # noqa: E402
import time as _time  # noqa: E402
import pytest as _pytest  # noqa: E402
from PySide6.QtCore import QCoreApplication as _QCoreApplication, QSettings as _QSettings  # noqa: E402
from core import overlay as _overlay_module  # noqa: E402



def test_design_validation_bounds_duplicates_and_empty_metrics():
    value = _overlay_module.normalize_design(dict(scale=900, opacity=0, gap=-8, x=float('nan'),
                                          y=1500, metrics=['disk','fps','disk','unknown']))
    assert value == dict(scale=160, opacity=25, gap=0, x=1000, y=1000,
                         metrics=['disk','fps'], frametime=True)
    assert _overlay_module.normalize_design({'metrics':[]})['metrics'] == ['fps']
    assert _overlay_module.normalize_design({'metrics':'fps'})['metrics'] == ['fps','cpu','gpu','ram']


def test_timed_frame_reader_is_independent_of_session_consumer():
    reader = PresentMonFPSReader()
    reader._pid = 42
    reader._timeline_frames.extend([(1,10,'main'),(2,50,'main'),(2,1,'other')])
    reader._frame_intervals.extend([(10,'main'),(50,'main'),(1,'other')])
    assert reader.take_timed_frame_intervals(99) == []
    assert reader.take_timed_frame_intervals(42) == [(1,10),(2,50)]
    assert reader.take_frame_intervals(42) == [10,50]
    assert reader.take_timed_frame_intervals(42) == []
    reader.close()


def test_presentmon_event_clock_keeps_original_spacing(monkeypatch):
    reader=PresentMonFPSReader()
    raw=(b'ProcessID,SwapChainAddress,MsBetweenPresents,TimeInSeconds\n'
         b'42,main,16.7,12.000\n42,main,80,12.080\n42,main,16.7,12.0967\n')
    process=_SimpleNamespace(stdout=_io.BytesIO(raw),poll=lambda:None)
    reader._pid,reader._process=42,process
    clock=iter([100,100.2,100.4])
    monkeypatch.setattr('core.health.fps.time.monotonic',lambda:next(clock))
    reader._consume(process,42)
    rows=reader.take_timed_frame_intervals(42)
    assert rows[1][0]-rows[0][0] == _pytest.approx(.080)
    assert rows[2][0]-rows[1][0] == _pytest.approx(.0167)
    assert [r[1] for r in rows]==[16.7,80,16.7]
    reader._process=None


def test_native_ipc_transports_design_and_unchanged_frame_peaks(tmp_path,monkeypatch):
    app = _QCoreApplication.instance() or _QCoreApplication([])
    class Keys:
        def __init__(self,*a):pass
        def start(self):pass
        def stop(self):pass
        def change(self,*a):pass
    monkeypatch.setattr(_overlay_module,'GlobalHotkeys',Keys)
    monkeypatch.setattr(_overlay_module,'QSettings',lambda *a:_QSettings(str(tmp_path/'settings.ini'),_QSettings.IniFormat))
    monkeypatch.setattr(_overlay_module,'GAME_STATE_NAME',_overlay_module.GAME_STATE_NAME+str(_time.time_ns()))
    monkeypatch.setattr(_overlay_module,'GAME_ACTION_NAME',_overlay_module.GAME_ACTION_NAME+str(_time.time_ns()))
    performance=_SimpleNamespace(stopGameWatch=lambda *a:None)
    controller=_overlay_module.OverlayController(_SimpleNamespace(metrics={}),performance)
    try:
        controller.setDesign(dict(scale=130,opacity=60,gap=12,x=200,y=400,metrics=['gpu','fps'],frametime=True))
        controller.saveDesign('steam:sample')
        controller.setDesignGame('steam:sample')
        controller._frame_line.extend([(1,16.7),(2,140)])
        controller._write_game_state(42,{},99,'E34245','76B900',[])
        state=_overlay_module._GameState.from_buffer_copy(controller._game_state_map[:])
        assert _ctypes.sizeof(state)==2308
        assert state.designScale==130 and state.designOpacity==60
        assert state.designX==200 and state.designY==400
        assert list(state.metricOrder)[:2]==[2,0]
        assert state.frameCount==2 and state.frameMs[1]==140
        assert state.cpuRgb==0xE34245 and state.gpuRgb==0x76B900
        controller.setDesignGame('')
        assert controller.data['design']['scale']==70
        controller.setDesignGame('steam:sample')
        assert controller.data['design']['scale']==130
        controller.inheritDesign('steam:sample')
        assert controller.data['design']['scale']==70
    finally:
        controller.close()
        app.processEvents()


def test_rebuild_199_etw_session_name_is_unique_per_start_and_kept_on_focus_loss():
    from pathlib import Path
    source = (Path(__file__).parents[1] / 'core' / 'health' / 'fps.py').read_text(encoding='utf-8')
    assert 'f"CorePulseOverlay_{os.getpid()}_{generation}"' in source
    reader = PresentMonFPSReader()
    sentinel = object()
    reader._process, reader._pid = sentinel, 42
    reader.snapshot(0)  # otra ventana al frente: la captura no se cierra
    assert reader._process is sentinel and reader._pid == 42
    reader._process = None
    guard = (Path(__file__).parents[1] / 'native' / 'capture_guard.cpp').read_text(encoding='utf-8')
    assert 'stop_owned_by(pid,false,nullptr)' in guard
