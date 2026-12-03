"""Contratos de sesiones, perfiles y reportes sin iniciar un juego real."""
import sqlite3
import time
from types import SimpleNamespace

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication

from core.health import game_sessions
from core.health import monitoring_insights
from core.health import performance
from core.health.performance import game_profile_key


class _Performance(QObject):
    changed = Signal()

    def __init__(self, game):
        super().__init__()
        self.data = {
            'probableGames': [game], 'activeName': 'Equilibrado',
            'plans': [{'guid': '11111111-1111-1111-1111-111111111111', 'name': 'Alto rendimiento'}],
        }
        self.profiles = {}

    def startGameWatch(self, _client):
        pass

    def stopGameWatch(self, _client):
        pass

    def setGamePlanProfiles(self, profiles):
        self.profiles = profiles

    def refresh(self):
        pass


class _Overlay:
    def __init__(self, pid):
        self.data = {'targetPid': pid, 'fps': 100.0, 'fpsQuality': 'VALID_HOOK'}
        self.history = False
        self.applied = None

    def setFrameHistoryEnabled(self, value):
        self.history = value

    def setDesignGame(self, key):
        self.design_game = key

    def takeFrameIntervals(self, _pid):
        return [10.0] * 600

    def applyGameProfile(self, corner, temperatures):
        self.applied = (corner, temperatures)

    def clearGameProfile(self):
        self.applied = None

    # REBUILD 214: medición de FPS sin overlay.
    active_overlay = True
    background_calls = 0
    background_stops = 0

    def overlayActive(self):
        return self.active_overlay

    def foregroundPid(self):
        return self.data['targetPid']

    def backgroundFps(self, pid):
        self.background_calls += 1
        return {'quality': 'VALID_ETW', 'fps': 144.0}

    def stopBackgroundFps(self):
        self.background_stops += 1


class _Telemetry:
    metrics = {'cpuPercent': 41.0, 'gpuPercent': 71.0, 'ramPercent': 52.0,
               'cpuTemp': 66.0, 'gpuTemp': 62.0}


def test_session_persists_real_samples_low_and_pdf(tmp_path, monkeypatch):
    QGuiApplication.instance() or QGuiApplication([])
    monkeypatch.setattr(game_sessions, '_windows_session_events', lambda *_: [])
    monkeypatch.setattr(game_sessions, '_output_dir', lambda: tmp_path)
    game = {'active': True, 'source': 'Steam', 'appid': '1234', 'name': 'Juego de prueba',
            'pid': 44221, 'executable': 'juego.exe'}
    perf, overlay = _Performance(game), _Overlay(game['pid'])
    controller = game_sessions.GameSessionsController(
        _Telemetry(), perf, overlay, database_path=tmp_path / 'sessions.sqlite3')
    try:
        now = time.time()
        controller._start(game, now)
        assert overlay.history
        for second in range(1, 13):
            controller._observe(now + second, 1.0)
        controller._finish(now + 13)
        detail = controller.data['detail']
        assert detail['name'] == game['name']
        assert detail['averageFps'] == 100.0
        assert detail['low_1'] == 100.0
        assert detail['frame_count'] == 7200
        assert detail['active_seconds'] == 12
        assert detail['gpu_peak'] == 62.0
        assert not overlay.history
        controller.exportPdf(detail['id'])
        assert (tmp_path / next(p.name for p in tmp_path.glob('CorePulse_Partida_*.pdf'))).stat().st_size > 2000
    finally:
        controller.close()
    reopened = game_sessions.GameSessionStore(tmp_path / 'sessions.sqlite3')
    try:
        assert reopened.summaries()[0]['low_1'] == 100.0
    finally:
        reopened.close()



def test_session_summary_exposes_game_icon_and_keeps_full_executable_path(tmp_path, monkeypatch):
    QGuiApplication.instance() or QGuiApplication([])
    monkeypatch.setattr(game_sessions, '_windows_session_events', lambda *_: [])
    monkeypatch.setattr(game_sessions, '_executable_artwork', lambda exe: 'file:///icon.png' if exe.endswith('Game.exe') else '')
    game = {'active': True, 'source': 'Steam', 'appid': '1234', 'name': 'Juego con icono',
            'pid': 44221, 'executable': r'C:/Juegos/Mi Carpeta Larga/Game.exe'}
    controller = game_sessions.GameSessionsController(
        _Telemetry(), _Performance(game), _Overlay(game['pid']),
        database_path=tmp_path / 'sessions.sqlite3')
    try:
        now = time.time()
        controller._start(game, now)
        controller._observe(now + 6, 1)
        sessions = controller.data['sessions']
        assert sessions[0]['iconUrl'] == 'file:///icon.png'
        reopened = game_sessions.GameSessionStore(tmp_path / 'sessions.sqlite3')
        try:
            row = reopened.db.execute('SELECT executable FROM sessions LIMIT 1').fetchone()
            assert row['executable'] == r'C:/Juegos/Mi Carpeta Larga/Game.exe'
        finally:
            reopened.close()
    finally:
        controller.close()

def test_one_percent_low_requires_real_frame_sample():
    assert game_sessions._one_percent_low([16.7] * 299) is None
    assert game_sessions._one_percent_low([16.7] * 297 + [50.0] * 3) == 20.0


def test_game_plan_switch_keeps_original_and_respects_manual_change(monkeypatch):
    original = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
    first = 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'
    second = 'cccccccc-cccc-cccc-cccc-cccccccccccc'
    plans = [{'guid': guid, 'name': name} for guid, name in
             [(original, 'Equilibrado'), (first, 'Juego 1'), (second, 'Juego 2')]]
    current = [original]
    backup = [None]
    monkeypatch.setattr(performance, '_power_state_only', lambda: (plans, current[0]))
    monkeypatch.setattr(performance, '_read_auto_power_backup', lambda: backup[0])
    monkeypatch.setattr(performance, '_save_auto_power_backup',
                        lambda original_guid, boost_guid: backup.__setitem__(
                            0, {'originalGuid': original_guid, 'boostGuid': boost_guid}))
    monkeypatch.setattr(performance, '_clear_auto_power_backup', lambda: backup.__setitem__(0, None))

    def set_active(args):
        current[0] = args[1]
        return True, '', ''

    monkeypatch.setattr(performance, '_cmd', set_active)
    assert performance._auto_power_transition(True, first)[0] == 'ACTIVO'
    assert (current[0], backup[0]['originalGuid']) == (first, original)
    assert performance._auto_power_transition(True, second)[0] == 'ACTIVO'
    assert (current[0], backup[0]['originalGuid']) == (second, original)
    assert performance._auto_power_transition(False)[0] == 'RESTAURADO'
    assert (current[0], backup[0]) == (original, None)

    assert performance._auto_power_transition(True, first)[0] == 'ACTIVO'
    current[0] = second  # cambio manual fuera de CorePulse
    assert performance._auto_power_transition(False)[0] == 'MANUAL'
    assert current[0] == second


def test_damaged_history_is_set_aside_and_new_sessions_persist(tmp_path):
    QGuiApplication.instance() or QGuiApplication([])
    database = tmp_path / 'game_sessions.sqlite3'
    database.write_bytes(b'no es una base sqlite' * 500)
    performance = _Performance({'pid': 1, 'name': 'Juego', 'active': False})
    controller = game_sessions.GameSessionsController(SimpleNamespace(metrics={}), performance,
                                                      _Overlay(1), database_path=str(database))
    try:
        assert list(tmp_path.glob('*.danada-*'))[0].read_bytes().startswith(b'no es una base')
        assert database.is_file() and 'dañado' in controller._error
        assert controller._store.summaries() == []
    finally:
        controller.close()


def test_monitoring_history_damage_cannot_block_startup(tmp_path, monkeypatch):
    QGuiApplication.instance() or QGuiApplication([])
    database = tmp_path / 'monitoring_history.sqlite3'
    database.write_bytes(b'no es una base sqlite' * 500)
    monkeypatch.setattr(monitoring_insights, '_database_path', lambda: database)
    monkeypatch.setattr(monitoring_insights.sys, 'platform', 'test')

    class Telemetry(QObject):
        metricsChanged = Signal()
        metrics = {}

    class Health(QObject):
        changed = Signal()
        data = {}

    telemetry, health = Telemetry(), Health()
    insights = monitoring_insights.MonitoringInsights(telemetry, health)
    try:
        assert list(tmp_path.glob('*.danada-*'))
        assert sqlite3.connect(database).execute('SELECT count(*) FROM alert_events').fetchone() == (0,)
    finally:
        insights._timer.stop()
        insights._closed = True


def _played_session(store, name, started, fps_values, executable='C:/Juegos/juego.exe'):
    game = {'name': name, 'source': 'Steam', 'executable': executable}
    session = store.start(game, started, 'Equilibrado')
    total = 0.0
    for i, fps in enumerate(fps_values, 1):
        total += fps
        store.sample(session, started + i * 5, {'fps': fps, 'cpu': 30, 'gpu': 80, 'ram': 40,
                                                'cpu_temp': 60, 'gpu_temp': 65},
                     {'active_seconds': i * 5, 'fps_sum': total, 'fps_count': i, 'fps_min': None,
                      'fps_max': None, 'frame_count': 0, 'cpu_peak': 60, 'gpu_peak': 65})
    store.finish(session, started + len(fps_values) * 5, None, 0)
    return session


def test_library_groups_by_game_with_best_worst_and_trend(tmp_path, monkeypatch):
    monkeypatch.setattr(game_sessions, '_cached_cover', lambda source, name: '')
    monkeypatch.setattr(game_sessions, '_session_icon', lambda executable: '')
    store = game_sessions.GameSessionStore(tmp_path / 's.sqlite3')
    base = 1_790_000_000
    for i, fps in enumerate([100, 102, 98, 120, 125, 130]):
        _played_session(store, 'Juego A', base + i * 3600, [fps, fps])
    _played_session(store, 'Juego B', base + 99_000, [60, 60])
    library = {row['name']: row for row in store.library()}
    a = library['Juego A']
    assert a['sessions'] == 6 and a['played'] == 60
    assert a['best']['fps'] == 130 and a['worst']['fps'] == 98
    assert a['trend'] == 'up'
    # Con una sola partida no se inventa tendencia.
    assert library['Juego B']['trend'] == '' and library['Juego B']['sessions'] == 1
    store.close()


def test_view_reuses_queries_until_the_database_changes(tmp_path, monkeypatch):
    QGuiApplication.instance() or QGuiApplication([])
    monkeypatch.setattr(game_sessions, '_cached_cover', lambda source, name: '')
    monkeypatch.setattr(game_sessions, '_session_icon', lambda executable: '')
    game = {'name': 'Juego A', 'source': 'Steam', 'executable': 'C:/Juegos/a.exe', 'pid': 10, 'active': False}
    controller = game_sessions.GameSessionsController(_Telemetry(), _Performance(game), _Overlay(10),
                                                      database_path=tmp_path / 's.sqlite3')
    calls = []
    original = controller._store.library
    controller._store.library = lambda: calls.append(1) or original()
    # Sin escrituras nuevas, varias actualizaciones no vuelven a consultar la base.
    controller._refresh_view(); controller._refresh_view(); controller._refresh_view()
    assert calls == []
    _played_session(controller._store, 'Juego A', 1_790_000_000, [90])
    controller._refresh_view(); controller._refresh_view()
    assert len(calls) == 1 and controller.data['library'][0]['name'] == 'Juego A'
    controller.selectGame(game_profile_key({'name': 'Juego A', 'source': 'Steam', 'executable': 'C:/Juegos/juego.exe'}))
    assert all(row['name'] == 'Juego A' for row in controller.data['sessions'])
    controller.close()


def test_battlenet_game_is_detected_by_install_markers_not_folder_name(tmp_path):
    """REBUILD 214: WoW instalado en una carpeta propia (p. ej. D:/juegos) se reconoce."""
    performance._battlenet_root.cache_clear()
    root = tmp_path / 'juegos' / 'World of Warcraft'
    (root / '_retail_' / 'Utils').mkdir(parents=True)
    (root / '.build.info').write_text('x', encoding='utf-8')
    (root / '.product.db').write_text('x', encoding='utf-8')
    exe = str(root / '_retail_' / 'Wow.exe')
    assert performance._game_source(exe, 'wow.exe') == 'Battle.net'
    assert performance._store_game_details(exe, 'Battle.net')[0] == 'World of Warcraft'
    # Ayudantes del juego y carpetas sin las marcas de Battle.net no cuentan.
    assert performance._game_source(str(root / '_retail_' / 'Utils' / 'WowVoiceProxy.exe'), 'wowvoiceproxy.exe') is None
    other = tmp_path / 'otro' / 'Juego.exe'
    other.parent.mkdir()
    assert performance._game_source(str(other), 'juego.exe') is None


class _MemorySettings:
    def __init__(self):
        self.values = {}

    def value(self, key, default=None, type=None):
        return self.values.get(key, default)

    def setValue(self, key, value):
        self.values[key] = value


def _background_controller(tmp_path, monkeypatch, enabled):
    QGuiApplication.instance() or QGuiApplication([])
    monkeypatch.setattr(game_sessions, '_cached_cover', lambda source, name: '')
    monkeypatch.setattr(game_sessions, '_session_icon', lambda executable: '')
    monkeypatch.setattr(game_sessions, '_windows_session_events', lambda *args: [])
    game = {'name': 'Juego', 'source': 'Steam', 'executable': 'C:/Juegos/j.exe', 'pid': 10, 'active': True}
    overlay = _Overlay(10)
    overlay.active_overlay = False      # overlay oculto
    overlay.data = {'targetPid': 10, 'fps': None, 'fpsQuality': 'UNAVAILABLE'}
    settings = _MemorySettings()
    controller = game_sessions.GameSessionsController(_Telemetry(), _Performance(game), overlay,
                                                      database_path=tmp_path / 's.sqlite3', settings=settings)
    controller.setBackgroundFps(enabled)
    return controller, overlay, settings


def test_background_fps_off_by_default_never_touches_the_reader(tmp_path, monkeypatch):
    controller, overlay, settings = _background_controller(tmp_path, monkeypatch, False)
    controller._tick(); controller._tick()
    assert overlay.background_calls == 0
    assert controller._active['fps_count'] == 0
    controller.close()


def test_background_fps_records_without_overlay_and_stops_with_the_game(tmp_path, monkeypatch):
    controller, overlay, settings = _background_controller(tmp_path, monkeypatch, True)
    assert settings.values['sessions/backgroundFps'] is True
    controller._tick(); controller._tick()
    assert overlay.background_calls >= 1
    assert controller._active['fps_count'] >= 1 and controller._active['fps_sum'] >= 144
    controller.setBackgroundFps(False)
    assert overlay.background_stops == 1
    controller.close()


def _image_bytes(width, height):
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage, QColor
    QGuiApplication.instance() or QGuiApplication([])
    image = QImage(width, height, QImage.Format.Format_RGB32)
    import random
    rnd = random.Random(7)
    for _ in range(6000):                 # ruido para que el PNG supere el tamaño mínimo
        image.setPixelColor(rnd.randrange(width), rnd.randrange(height),
                            QColor(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    data = QByteArray(); buffer = QBuffer(data); buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, 'PNG')
    return bytes(data)


def test_steam_hero_uses_only_panoramic_images_from_the_local_cache(tmp_path, monkeypatch):
    """REBUILD 214: la hero sale de la caché local de Steam y debe ser panorámica."""
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'local'))
    steam = tmp_path / 'Steam'
    cache = steam / 'appcache' / 'librarycache' / '880940'
    cache.mkdir(parents=True)
    monkeypatch.setattr(performance, '_steam_roots', lambda steamapps=None: [steam])
    (cache / 'library_hero.jpg').write_bytes(_image_bytes(1200, 900))       # no es panorámica
    assert performance.steam_hero('880940') == ''
    (cache / 'library_hero.jpg').write_bytes(_image_bytes(1920, 620))
    assert performance.steam_hero('880940').endswith('880940/library_hero.jpg')
    assert performance.steam_hero('no-es-id') == ''


def test_steam_hero_download_is_validated_and_cached(tmp_path, monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'local'))
    monkeypatch.setattr(performance, '_steam_roots', lambda steamapps=None: [])
    calls = []
    def fake_get(url, hosts, limit=None):
        calls.append(url)
        return _image_bytes(1920, 620)
    monkeypatch.setattr(performance, '_get_limited_bytes', fake_get)
    hero = performance.fetch_steam_hero('730')
    assert hero.endswith('heroes/730.png') and calls[0].endswith('/steam/apps/730/library_hero.jpg')
    # La segunda vez sale de la caché, sin volver a descargar.
    assert performance.fetch_steam_hero('730') == hero and len(calls) == 1
    monkeypatch.setattr(performance, '_get_limited_bytes', lambda url, hosts, limit=None: _image_bytes(800, 800))
    assert performance.fetch_steam_hero('440') == ''


def test_official_hero_catalog_for_battlenet_and_riot(tmp_path, monkeypatch):
    """REBUILD 217: banners oficiales elegidos a mano para juegos fuera de Steam."""
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'local'))
    calls = []
    def fake_get(url, hosts, limit=None):
        calls.append((url, hosts))
        return _image_bytes(2600, 1260)          # 2,06:1, como el fondo de WoW
    monkeypatch.setattr(performance, '_get_limited_bytes', fake_get)
    assert performance.official_hero('Battle.net', 'World of Warcraft') == ''
    hero = performance.fetch_official_hero('Battle.net', 'World of Warcraft')
    assert hero.endswith('heroes/battle-net-world-of-warcraft.jpg')
    assert 'blz-contentstack-images.akamaized.net' in calls[0][0] and calls[0][1] is performance._BLIZZARD_IMAGE_HOSTS
    # Se guarda reducida a 2560 px y sale de la caché sin volver a descargar.
    from PySide6.QtGui import QImageReader
    import urllib.parse, urllib.request
    path = urllib.request.url2pathname(urllib.parse.urlparse(hero).path)
    assert QImageReader(path).size().width() == 2560
    assert performance.official_hero('Battle.net', 'world of warcraft') == hero
    assert performance.fetch_official_hero('Battle.net', 'World of Warcraft') == hero and len(calls) == 1
    # Overwatch usa la imagen de Steam; Valorant y LoL, el CDN oficial de Riot.
    performance.fetch_official_hero('Battle.net', 'Overwatch')
    assert calls[-1][0].endswith('/steam/apps/2357570/library_hero.jpg')
    performance.fetch_official_hero('Riot Games', 'VALORANT')
    assert calls[-1][0].startswith('https://cmsassets.rgpub.io/') and calls[-1][1] is performance._OFFICIAL_IMAGE_HOSTS
    # Fuera del catálogo no se descarga nada; una imagen no panorámica se rechaza.
    before = len(calls)
    assert performance.fetch_official_hero('Epic Games', 'Fortnite') == '' and len(calls) == before
    monkeypatch.setattr(performance, '_get_limited_bytes', lambda url, hosts, limit=None: _image_bytes(1600, 900))
    assert performance.fetch_official_hero('Riot Games', 'League of Legends') == ''
    assert performance._hero_key({'source': 'Riot Games', 'name': 'League of Legends'}) == 'Riot Games|league of legends'
    assert performance._hero_key({'source': 'Steam', 'appid': '730'}) == '730'
    assert performance._hero_key({'source': 'Epic Games', 'name': 'Fortnite'}) == ''


def test_hero_catalog_has_100_verified_games_and_matches_other_stores():
    """REBUILD 217: los 100 más jugados; los de Steam se reconocen aunque se abran desde otra tienda."""
    from core.health import hero_catalog
    assert len(set(hero_catalog.STEAM_APPIDS.values())) + len(hero_catalog.OFFICIAL_IMAGES) == 100
    entry = performance._official_hero_entry
    url, hosts = entry('Epic Games', 'Grand Theft Auto V')
    assert url.endswith('/steam/apps/3240220/library_hero.jpg') and hosts is performance._STEAM_IMAGE_HOSTS
    assert entry('Battle.net', 'Call of Duty®')[0].endswith('/steam/apps/1938090/library_hero.jpg')
    assert entry('Microsoft Store / Xbox', 'Minecraft')[1] == {'www.minecraft.net'}
    assert entry('Battle.net', 'StarCraft II')[0].startswith('https://blz-contentstack-images.akamaized.net/')
    # Desde Steam se usa el App ID local; fuera del catálogo no hay banner.
    assert entry('Steam', 'Counter-Strike 2') is None
    assert entry('Epic Games', 'Fortnite') is None and entry('Riot Games', '') is None
    for key, (url, provider) in hero_catalog.OFFICIAL_IMAGES.items():
        assert url.startswith('https://') and provider in performance._HERO_PROVIDER_HOSTS, key
