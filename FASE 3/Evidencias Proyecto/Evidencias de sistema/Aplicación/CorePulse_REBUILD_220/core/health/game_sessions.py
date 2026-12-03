"""Sesiones de juegos reales, perfiles y coincidencias técnicas locales.

Reutiliza el detector de juegos, la telemetría y la captura ETW del overlay.
Ninguna muestra ausente se convierte en cero ni una coincidencia en causa.
"""
from __future__ import annotations

from array import array
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import gc
import math
import os
from pathlib import Path
import shutil
import sqlite3
import statistics
import subprocess
import time

from PySide6.QtCore import QObject, Property, QSettings, QTimer, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices

from core.runtime import quarantine_database
from .performance import game_profile_key, _cached_cover, _executable_artwork, steam_hero_for_executable, official_hero
from .report import _PdfDocument, _output_dir, _number


def _database_path():
    local = Path(os.environ.get('LOCALAPPDATA') or (Path.home() / 'AppData' / 'Local'))
    return local / 'CorePulse' / 'rebuild' / 'game_sessions.sqlite3'


def _real(value, lower=0, upper=100000):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and lower <= number <= upper else None


def _date(value):
    return datetime.fromtimestamp(float(value)).strftime('%d/%m/%Y %H:%M') if value else 'N/A'


def _duration(seconds):
    minutes, sec = divmod(max(0, int(seconds or 0)), 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02d}:{minutes:02d}:{sec:02d}'


def _played(seconds):
    minutes = max(0, int(seconds or 0)) // 60
    hours, minutes = divmod(minutes, 60)
    return f'{hours} h {minutes:02d} min' if hours else f'{minutes} min'


def _session_icon(executable):
    path = str(executable or '').strip()
    return _executable_artwork(path) if path else ''


def _one_percent_low(intervals):
    """FPS equivalentes al tiempo medio del 1 % de fotogramas más lentos."""
    if len(intervals) < 300:
        return None
    slowest = sorted((float(x) for x in intervals if 0 < x < 10000), reverse=True)
    if len(slowest) < 300:
        return None
    count = max(1, math.ceil(len(slowest) * .01))
    mean_ms = sum(slowest[:count]) / count
    return round(1000 / mean_ms, 1) if mean_ms > 0 else None


class GameSessionStore:
    """SQLite local: 100 sesiones, muestras cada cinco segundos y eventos."""

    def __init__(self, path=None):
        target = str(path or _database_path())
        if target != ':memory:':
            Path(target).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(target, timeout=2)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY, game_key TEXT NOT NULL, name TEXT NOT NULL,
                source TEXT NOT NULL, executable TEXT NOT NULL, started REAL NOT NULL,
                ended REAL, last_seen REAL NOT NULL, status TEXT NOT NULL,
                active_seconds INTEGER NOT NULL DEFAULT 0, fps_sum REAL NOT NULL DEFAULT 0,
                fps_count INTEGER NOT NULL DEFAULT 0, fps_min REAL, fps_max REAL,
                low_1 REAL, frame_count INTEGER NOT NULL DEFAULT 0,
                cpu_peak REAL, gpu_peak REAL, plan_name TEXT NOT NULL DEFAULT 'N/A');
            CREATE TABLE IF NOT EXISTS samples (
                id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                ts REAL NOT NULL, fps REAL, cpu REAL, gpu REAL, ram REAL,
                cpu_temp REAL, gpu_temp REAL);
            CREATE INDEX IF NOT EXISTS samples_session ON samples(session_id, ts);
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                ts REAL NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS events_session ON events(session_id, ts);
        ''')
        self.db.execute("UPDATE sessions SET status='interrumpida', ended=last_seen WHERE status='en curso'")
        self.db.commit()
        # REBUILD 214: cada escritura sube la revisión; la interfaz reutiliza sus
        # consultas mientras no cambie, para no leer SQLite en cada actualización.
        self.revision = 0

    def start(self, game, now, plan_name):
        self.revision += 1
        with self.db:
            cur = self.db.execute('''INSERT INTO sessions(game_key,name,source,executable,started,last_seen,status,plan_name)
                VALUES(?,?,?,?,?,?,?,?)''', (game_profile_key(game), str(game.get('name') or '')[:120],
                str(game.get('source') or '')[:50], str(game.get('executable') or ''),
                now, now, 'en curso', plan_name[:100]))
        return cur.lastrowid

    def sample(self, session_id, now, values, aggregates):
        self.revision += 1
        with self.db:
            self.db.execute('''INSERT INTO samples(session_id,ts,fps,cpu,gpu,ram,cpu_temp,gpu_temp)
                VALUES(?,?,?,?,?,?,?,?)''', (session_id, now, values['fps'], values['cpu'],
                values['gpu'], values['ram'], values['cpu_temp'], values['gpu_temp']))
            self.db.execute('''UPDATE sessions SET last_seen=?,active_seconds=?,fps_sum=?,fps_count=?,
                fps_min=?,fps_max=?,frame_count=?,cpu_peak=?,gpu_peak=? WHERE id=?''',
                (now, aggregates['active_seconds'], aggregates['fps_sum'], aggregates['fps_count'],
                 aggregates['fps_min'], aggregates['fps_max'], aggregates['frame_count'],
                 aggregates['cpu_peak'], aggregates['gpu_peak'], session_id))

    def event(self, session_id, ts, kind, title, detail):
        self.revision += 1
        with self.db:
            self.db.execute('INSERT INTO events(session_id,ts,kind,title,detail) VALUES(?,?,?,?,?)',
                            (session_id, ts, kind, title[:100], detail[:250]))

    def finish(self, session_id, now, low_1, frame_count):
        self.revision += 1
        with self.db:
            self.db.execute("UPDATE sessions SET ended=?,last_seen=?,status='finalizada',low_1=?,frame_count=? WHERE id=?",
                            (now, now, low_1, frame_count, session_id))
            self.db.execute('''DELETE FROM sessions WHERE id NOT IN
                (SELECT id FROM sessions ORDER BY started DESC LIMIT 100)''')

    def summaries(self, game_key=''):
        if game_key:
            return [self._summary(row) for row in self.db.execute(
                'SELECT * FROM sessions WHERE game_key=? ORDER BY started DESC LIMIT 30', (game_key,))]
        return [self._summary(row) for row in self.db.execute(
            'SELECT * FROM sessions ORDER BY started DESC LIMIT 30')]

    def library(self):
        """Resumen por juego con dos consultas sobre como máximo 100 partidas.

        No mide nada nuevo: agrega lo que ya se guardó al terminar cada partida.
        """
        games = {}
        for row in self.db.execute('''
                SELECT game_key, COUNT(*) AS sessions, SUM(active_seconds) AS played,
                       MAX(started) AS last_started, SUM(fps_sum) AS fps_sum, SUM(fps_count) AS fps_count,
                       AVG(low_1) AS low_avg, MAX(cpu_peak) AS cpu_peak, MAX(gpu_peak) AS gpu_peak
                FROM sessions GROUP BY game_key ORDER BY last_started DESC'''):
            item = dict(row)
            item['averageFps'] = round(item['fps_sum'] / item['fps_count'], 1) if item['fps_count'] else None
            item['low_avg'] = round(item['low_avg'], 1) if item['low_avg'] is not None else None
            item['playedLabel'] = _played(item['played'])
            item['lastLabel'] = _date(item['last_started'])
            item.update(best=None, worst=None, trend='', trendLabel='Faltan partidas para ver la tendencia')
            games[item['game_key']] = item
        per_game = {}
        for row in self.db.execute('''
                SELECT game_key, name, source, executable, started, fps_sum, fps_count FROM sessions
                ORDER BY started'''):
            game = games.get(row['game_key'])
            if game is None:
                continue
            game.update(name=row['name'], source=row['source'], executable=row['executable'])
            if row['fps_count']:
                per_game.setdefault(row['game_key'], []).append((row['started'], row['fps_sum'] / row['fps_count']))
        for key, rows in per_game.items():
            game = games[key]
            values = [fps for _, fps in rows]
            if len(rows) >= 2:  # mejor y peor solo tienen sentido con dos partidas o más
                best, worst = max(rows, key=lambda r: r[1]), min(rows, key=lambda r: r[1])
                game['best'] = {'fps': round(best[1], 1), 'label': _date(best[0])}
                game['worst'] = {'fps': round(worst[1], 1), 'label': _date(worst[0])}
            # Tendencia solo con datos suficientes: últimas 3 partidas frente a las 5 anteriores.
            if len(values) >= 4:
                recent = sum(values[-3:]) / 3
                older = values[-8:-3]
                base = sum(older) / len(older)
                change = (recent - base) / base * 100 if base else 0
                if change >= 5:
                    game['trend'], game['trendLabel'] = 'up', f'Rinde mejor: +{change:.0f} % en las últimas partidas'
                elif change <= -5:
                    game['trend'], game['trendLabel'] = 'down', f'Rinde peor: {change:.0f} % en las últimas partidas'
                else:
                    game['trend'], game['trendLabel'] = 'same', 'Rendimiento estable en las últimas partidas'
        result = []
        for game in games.values():
            game['coverUrl'] = _cached_cover(game.get('source') or '', game.get('name') or '')
            game['heroUrl'] = (steam_hero_for_executable(game.get('executable') or '')
                               if game.get('source') == 'Steam'
                               else official_hero(game.get('source') or '', game.get('name') or ''))
            game['iconUrl'] = '' if game['coverUrl'] else _session_icon(game.get('executable'))
            result.append(game)
        return result

    @staticmethod
    def _summary(row):
        item = dict(row)
        item['averageFps'] = round(item['fps_sum'] / item['fps_count'], 1) if item['fps_count'] else None
        item['duration'] = _duration((item['ended'] or item['last_seen']) - item['started'])
        item['startedLabel'] = _date(item['started'])
        item['iconUrl'] = _session_icon(item.get('executable'))
        return item

    def detail(self, session_id):
        row = self.db.execute('SELECT * FROM sessions WHERE id=?', (session_id,)).fetchone()
        if row is None:
            return {}
        result = self._summary(row)
        result['samples'] = [dict(sample) for sample in self.db.execute(
            'SELECT ts,fps,cpu,gpu,ram,cpu_temp,gpu_temp FROM samples WHERE session_id=? ORDER BY ts', (session_id,))]
        result['events'] = [dict(event) for event in self.db.execute(
            'SELECT ts,kind,title,detail FROM events WHERE session_id=? ORDER BY ts', (session_id,))]
        return result

    def close(self):
        self.db.close()


def _windows_session_events(started, ended, executable):
    """Consulta tardía y acotada; solo fechas/códigos, nunca mensajes privados."""
    if os.name != 'nt' or not executable or ended <= started:
        return []
    power = shutil.which('powershell.exe') or shutil.which('powershell')
    if not power:
        return []
    exe = executable.replace("'", "''")
    script = ("$start=[DateTimeOffset]::FromUnixTimeSeconds(" + str(int(started)) + ").LocalDateTime;"
              "$end=[DateTimeOffset]::FromUnixTimeSeconds(" + str(int(ended + 10)) + ").LocalDateTime;"
              "$exe='" + exe + "';$rows=@();"
              "$w=@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-WHEA-Logger';StartTime=$start;EndTime=$end} -MaxEvents 30 -ErrorAction SilentlyContinue);"
              "foreach($e in $w){$rows+=@{ts=([DateTimeOffset]$e.TimeCreated).ToUnixTimeSeconds();kind='whea';id=$e.Id}};"
              "$a=@(Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='Application Error';Id=1000;StartTime=$start;EndTime=$end} -MaxEvents 30 -ErrorAction SilentlyContinue);"
              "foreach($e in $a){if($e.Properties.Count -gt 0 -and [string]$e.Properties[0].Value -ieq $exe){$rows+=@{ts=([DateTimeOffset]$e.TimeCreated).ToUnixTimeSeconds();kind='app';id=$e.Id}}};"
              "ConvertTo-Json -InputObject @($rows) -Compress -Depth 3")
    try:
        result = subprocess.run([power, '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, text=True, encoding='utf-8', errors='replace',
                                timeout=15, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            return []
        import json
        rows = json.loads(result.stdout.lstrip('\ufeff') or '[]')
        return rows if isinstance(rows, list) else []
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


class GameSessionsController(QObject):
    changed = Signal()
    # REBUILD 214: al terminar una partida de 2 minutos o más (nombre, minutos jugados).
    gameFinished = Signal(str, int)

    def __init__(self, telemetry, performance, overlay, parent=None, database_path=None, settings=None):
        super().__init__(parent)
        self._telemetry, self._performance, self._overlay = telemetry, performance, overlay
        # REBUILD 214: medir FPS sin overlay es opcional y viene apagado.
        self._settings = settings if settings is not None else QSettings('CorePulse', 'CorePulseRebuild')
        self._background_fps = self._settings.value('sessions/backgroundFps', False, type=bool)
        self._background_in_use = False
        self._background_status = ''
        self._background_permission = False
        self._closed = False
        self._error = ''
        # Un historial dañado jamás impide abrir CorePulse. Se aparta para que
        # las sesiones nuevas vuelvan a guardarse; un bloqueo no lo daña.
        self._store = None
        damaged = False
        try:
            self._store = GameSessionStore(database_path)
        except sqlite3.OperationalError as error:
            self._use_temporary_sessions(error)
        except OSError as error:
            self._use_temporary_sessions(error)
        except sqlite3.DatabaseError:
            damaged = True
        if damaged:
            gc.collect()  # Windows no renombra un archivo con conexiones abiertas.
            try:
                moved = quarantine_database(database_path or _database_path())
                self._store = GameSessionStore(database_path)
                self._error = 'El historial estaba dañado; se apartó como ' + moved.name + '.'
            except (sqlite3.DatabaseError, OSError) as error:
                self._use_temporary_sessions(error)
        self._active = None
        self._frames = array('f')
        self._frame_count = 0
        self._frame_overflow = False
        self._fps_recent = []
        self._last_drop = 0.0
        self._drop_streak = 0
        self._heat = {'cpu': [0.0, False], 'gpu': [0.0, False]}
        self._missing_since = 0.0
        self._last_tick = time.time()
        self._last_sample = 0.0
        self._last_values = None
        self._selected_id = 0
        self._pdf_path = ''
        self._game_filter = ''
        self._view_cache = {}
        self._event_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='corepulse-game-events')
        self._event_futures = []
        self._data = {}
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._performance.startGameWatch('game-sessions')
        self._performance.changed.connect(self._refresh_view)
        self._timer.start()
        self._refresh_view()

    def _use_temporary_sessions(self, error):
        self._store = GameSessionStore(':memory:')
        self._error = 'Historial persistente no disponible (' + type(error).__name__ + '). Sesiones temporales.'

    @Property('QVariantMap', notify=changed)
    def data(self):
        return self._data

    def _choose_game(self):
        state = self._performance.data or {}
        games = [row for row in (state.get('probableGames') or [])
                 if isinstance(row, dict) and row.get('active') and game_profile_key(row)]
        target = int((self._overlay.data or {}).get('targetPid') or 0)
        for row in games:
            if target and row.get('pid') == target:
                return row
        if self._active:
            for row in games:
                if row.get('pid') == self._active['pid']:
                    return row
        return games[0] if games else None

    def _start(self, game, now):
        key = game_profile_key(game)
        plan = str((self._performance.data or {}).get('activeName') or 'N/A')
        session_id = self._store.start(game, now, plan)
        self._active = {'id': session_id, 'key': key, 'pid': int(game['pid']),
                        'name': game['name'], 'source': game['source'],
                        'executable': game['executable'], 'started': now,
                        'fps_sum': 0.0, 'fps_count': 0, 'fps_min': None, 'fps_max': None,
                        'active_seconds': 0, 'cpu_peak': None, 'gpu_peak': None}
        self._frames = array('f')
        self._frame_count = 0
        self._frame_overflow = False
        self._fps_recent = []
        self._last_drop = 0
        self._drop_streak = 0
        self._heat = {'cpu': [0.0, False], 'gpu': [0.0, False]}
        self._last_sample = 0.0
        self._last_values = None
        self._missing_since = 0.0
        self._selected_id = session_id
        self._overlay.setFrameHistoryEnabled(True)
        self._overlay.setDesignGame(key)
        self._refresh_view()

    def _event(self, now, kind, title, detail):
        if self._active:
            self._store.event(self._active['id'], now, kind, title, detail)

    def _background_reading(self, pid):
        """FPS sin overlay (opción del usuario): (en primer plano, fps o None)."""
        foreground = self._overlay.foregroundPid() == pid
        if not foreground:
            self._background_status = 'Medición en pausa: el juego no está en primer plano.'
            return False, None
        reading = self._overlay.backgroundFps(pid) or {}
        self._background_in_use = True
        self._background_permission = bool(reading.get('permissionRequired'))
        if self._background_permission:
            self._background_status = ('Windows no permite leer los fotogramas de esta cuenta. Pulsa «Dar permiso» '
                                       '(una sola vez, pide UAC) o abre CorePulse con permisos completos.')
            return True, None
        if reading.get('quality') == 'VALID_ETW':
            self._background_status = 'Midiendo FPS en segundo plano.'
            return True, _real(reading.get('fps'), .1, 2000)
        self._background_status = 'Esperando fotogramas del juego…'
        return True, None

    def _stop_background(self):
        if self._background_in_use:
            self._overlay.stopBackgroundFps()
            self._background_in_use = False

    def _observe(self, now, dt):
        active = self._active
        metrics = self._telemetry.metrics or {}
        overlay = self._overlay.data or {}
        if self._background_fps and not self._overlay.overlayActive():
            foreground, fps = self._background_reading(active['pid'])
        elif self._overlay.overlayActive():
            self._stop_background()
            foreground = int(overlay.get('targetPid') or 0) == active['pid']
            fps = (_real(overlay.get('fps'), .1, 2000)
                   if foreground and overlay.get('fpsQuality') in ('VALID_HOOK', 'VALID_ETW') else None)
        else:
            # REBUILD 214: sin overlay ni medición de FPS igual se cuenta el tiempo en primer plano
            # (antes quedaba en 0). Solo consulta la ventana activa, sin leer fotogramas.
            self._stop_background()
            foreground, fps = self._overlay.foregroundPid() == active['pid'], None
        if foreground:
            active['active_seconds'] += max(0, min(2, dt))
        if fps is not None:
            baseline = statistics.median(self._fps_recent) if len(self._fps_recent) >= 12 else None
            self._drop_streak = self._drop_streak + 1 if baseline and baseline >= 30 and fps < baseline * .55 else 0
            if self._drop_streak >= 2 and now - self._last_drop > 20:
                self._event(now, 'fps', 'Caída de FPS observada',
                            f'{fps:.1f} FPS frente a una mediana reciente de {baseline:.1f} FPS.')
                self._last_drop = now
                self._drop_streak = 0
            self._fps_recent.append(fps)
            self._fps_recent = self._fps_recent[-40:]
            active['fps_sum'] += fps
            active['fps_count'] += 1
            active['fps_min'] = fps if active['fps_min'] is None else min(active['fps_min'], fps)
            active['fps_max'] = fps if active['fps_max'] is None else max(active['fps_max'], fps)
        elif not foreground:
            self._drop_streak = 0
        intervals = self._overlay.takeFrameIntervals(active['pid']) if foreground else []
        if intervals:
            self._frame_count += len(intervals)
            if not self._frame_overflow:
                if len(self._frames) + len(intervals) <= 2_000_000:
                    self._frames.extend(intervals)
                else:
                    self._frames = array('f')
                    self._frame_overflow = True
            median = statistics.median(intervals)
            threshold = max(50.0, median * 2.0)
            slow = [v for v in intervals if v >= threshold]
            if len(slow) >= 3 and now - self._last_drop > 20:
                self._event(now, 'frames', 'Fotogramas lentos',
                            f'{len(slow)} intervalos sobre {threshold:.0f} ms; máximo {max(slow):.1f} ms.')
                self._last_drop = now
        values = {
            'fps': fps, 'cpu': _real(metrics.get('cpuPercent'), 0, 100),
            'gpu': _real(metrics.get('gpuPercent'), 0, 100),
            'ram': _real(metrics.get('ramPercent'), 0, 100),
            'cpu_temp': _real(metrics.get('cpuTemp'), 1, 125),
            'gpu_temp': _real(metrics.get('gpuTemp'), 1, 125),
        }
        self._last_values = values
        for key, threshold, label in (('cpu', 90, 'CPU'), ('gpu', 85, 'GPU')):
            temp = values[key + '_temp']
            if temp is not None:
                active[key + '_peak'] = temp if active[key + '_peak'] is None else max(active[key + '_peak'], temp)
            state = self._heat[key]
            if foreground and temp is not None and temp >= threshold:
                if not state[0]:
                    state[0] = now
                if not state[1] and now - state[0] >= 20:
                    self._event(now, 'thermal', 'Temperatura elevada de ' + label,
                                f'{label} a {temp:.1f} °C durante al menos 20 segundos medidos.')
                    state[1] = True
            else:
                state[0], state[1] = 0.0, False
        if now - self._last_sample >= 5:
            self._store.sample(active['id'], now, values, {**active, 'frame_count': self._frame_count})
            self._last_sample = now
            self._refresh_view()

    def _finish(self, now):
        active = self._active
        if not active:
            return
        self._overlay.setFrameHistoryEnabled(False)
        self._overlay.setDesignGame('')
        if self._last_values is not None and now > self._last_sample:
            self._store.sample(active['id'], now, self._last_values,
                               {**active, 'frame_count': self._frame_count})
        low = None if self._frame_overflow else _one_percent_low(self._frames)
        self._store.finish(active['id'], now, low, self._frame_count)
        self._active = None
        self._stop_background()
        self._background_status = ''
        # Lo que el panel rápido cambió durante la partida vuelve a como estaba.
        restore = getattr(self._overlay, 'restoreGameTweaks', None)
        if callable(restore):
            restore()
        played = int(active.get('active_seconds') or 0)
        if played >= 120:
            self.gameFinished.emit(str(active.get('name') or 'Juego'), played // 60)
        self._event_futures.append((active['id'], self._event_pool.submit(
            _windows_session_events, active['started'], now, active['executable'])))
        self._refresh_view()

    def _finish_event_queries(self):
        for session_id, future in list(self._event_futures):
            if not future.done():
                continue
            self._event_futures.remove((session_id, future))
            try:
                rows = future.result()
            except Exception:
                rows = []
            for row in rows[:40]:
                if not isinstance(row, dict):
                    continue
                ts = _real(row.get('ts'), 1, 4102444800)
                if ts is None:
                    continue
                if row.get('kind') == 'whea':
                    self._store.event(session_id, ts, 'windows', 'Evento de hardware de Windows',
                                      'WHEA ID ' + str(row.get('id'))[:8] + ' registrado durante la sesión; coincidencia temporal, no causa confirmada.')
                elif row.get('kind') == 'app':
                    self._store.event(session_id, ts, 'windows', 'Cierre de aplicación registrado',
                                      'Application Error ID 1000 para el ejecutable de este juego.')
            if rows:
                self._refresh_view()

    def _tick(self):
        if self._closed:
            return
        now = time.time()
        dt = now - self._last_tick
        self._last_tick = now
        self._finish_event_queries()
        game = self._choose_game()
        if self._active:
            same = game and game_profile_key(game) == self._active['key'] and int(game['pid']) == self._active['pid']
            if not same:
                if not self._missing_since:
                    self._missing_since = now
                if now - self._missing_since >= 5:
                    self._finish(now)
            else:
                self._missing_since = 0.0
                self._observe(now, dt)
        elif game:
            self._start(game, now)

    def _cached(self, name, key, load):
        """Reutiliza una consulta mientras la base y la selección no cambien."""
        stamp = (self._store.revision, key)
        cached = self._view_cache.get(name)
        if cached and cached[0] == stamp:
            return cached[1]
        value = load()
        self._view_cache[name] = (stamp, value)
        return value

    def _refresh_view(self):
        sessions = self._cached('sessions', self._game_filter, lambda: self._store.summaries(self._game_filter))
        library = self._cached('library', '', self._store.library)
        if sessions and self._selected_id not in {row['id'] for row in sessions}:
            self._selected_id = sessions[0]['id']
        elif not self._selected_id and sessions:
            self._selected_id = sessions[0]['id']
        detail = self._cached('detail', self._selected_id, lambda: self._store.detail(self._selected_id))
        choices = {}
        if self._active:
            choices[self._active['key']] = {'key': self._active['key'], 'name': self._active['name']}
        for row in sessions:
            choices.setdefault(row['game_key'], {'key': row['game_key'], 'name': row['name']})
        self._data = {
            'active': bool(self._active), 'activeName': self._active['name'] if self._active else '',
            'activeGame': (self._performance.data or {}).get('activeGame') or {
                'active': False, 'name': '', 'source': '', 'artUrl': '', 'artKind': '',
                'session': 'N/A', 'state': 'N/A', 'pid': 0, 'executable': ''},
            'sessions': sessions, 'detail': detail, 'selectedId': self._selected_id,
            'library': library, 'gameFilter': self._game_filter,
            'activeKey': self._active['key'] if self._active else '',
            'gameChoices': list(choices.values()),
            'autoPowerStatus': (self._performance.data or {}).get('autoPowerStatus') or '',
            'message': self._error, 'pdfPath': self._pdf_path,
            'backgroundFps': self._background_fps,
            'backgroundFpsPermission': bool(self._background_fps and self._background_permission),
            'backgroundFpsStatus': (self._background_status if self._background_fps and self._active
                                    else ('Se activará en la próxima partida.' if self._background_fps else '')),
        }
        self.changed.emit()

    @Slot()
    def refresh(self):
        self._view_cache.clear()
        self._performance.refresh()
        self._refresh_view()

    @Slot(int)
    def selectSession(self, session_id):
        self._selected_id = int(session_id)
        self._refresh_view()

    @Slot(bool)
    def setBackgroundFps(self, enabled):
        """Opción del usuario: medir FPS durante la partida sin mostrar el overlay."""
        self._background_fps = bool(enabled)
        self._settings.setValue('sessions/backgroundFps', self._background_fps)
        if not self._background_fps:
            self._stop_background()
            self._background_status = ''
        self._refresh_view()

    @Slot(str)
    def selectGame(self, game_key):
        """Filtra el historial por juego; una cadena vacía vuelve a mostrar todos."""
        self._game_filter = '' if str(game_key or '') == self._game_filter else str(game_key or '')
        self._refresh_view()

    @Slot(int)
    def exportPdf(self, session_id):
        detail = self._store.detail(int(session_id or self._selected_id))
        if not detail:
            self._error = 'Selecciona una sesión para generar su informe.'
            self._refresh_view()
            return
        folder = _output_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            filename = f"CorePulse_Partida_{int(detail['id'])}_{datetime.now():%Y%m%d_%H%M%S}.pdf"
            path = folder / filename
            doc = _PdfDocument(path, 'Informe de partida', detail['name'][:70])
            try:
                self._write_session_report(doc, detail)
            finally:
                doc.finish()
            self._pdf_path = str(path)
            self._error = 'Informe de partida generado.'
        except (OSError, ValueError) as error:
            self._error = 'No se pudo generar el PDF: ' + type(error).__name__
        self._refresh_view()

    def _write_session_report(self, doc, detail):
        """REBUILD 214: informe completo con lo que se guardó de la partida (sin estimar nada)."""
        from .pdf_design import equipment_meta, recommendation_items, professional_tip, state_cell, TIPS
        metrics = self._telemetry.metrics or {}
        samples = detail.get('samples') or []
        in_progress = detail.get('status') == 'en curso'
        status = {'en curso': 'En curso (informe parcial)', 'finalizada': 'Finalizada',
                  'interrumpida': 'Interrumpida (CorePulse se cerró antes)'}.get(detail.get('status'), detail.get('status') or 'N/A')

        def stats(key):
            values = [s[key] for s in samples if isinstance(s.get(key), (int, float))]
            if not values:
                return None
            return {'avg': sum(values) / len(values), 'max': max(values), 'min': min(values), 'n': len(values)}

        cpu_t, gpu_t, cpu_u, gpu_u, ram_u, fps_s = (stats(k) for k in ('cpu_temp', 'gpu_temp', 'cpu', 'gpu', 'ram', 'fps'))
        state = 'critical' if cpu_t and cpu_t['max'] >= 95 else ('attention' if (cpu_t and cpu_t['max'] >= 90) or (gpu_t and gpu_t['max'] >= 85) else ('ok' if samples else 'na'))
        label, color = state_cell(state, {'critical': 'Revisar refrigeración', 'attention': 'Atención preventiva',
                                          'ok': 'Sin alertas', 'na': 'Sin datos'}[state])
        doc.meta(equipment_meta(doc.generated, [('Juego', detail['name'][:70], '#2563EB'),
                                                ('Estado', label, color),
                                                ('Inicio', detail['startedLabel'])]))
        doc.cards([
            ('FPS medios', _number(detail['averageFps'], ' FPS'), 'muestras verificadas'),
            ('1 % low', _number(detail['low_1'], ' FPS'), 'momentos más lentos'),
            ('Duración', detail['duration'], status.split(' (')[0].lower()),
            ('Tiempo activo', _duration(detail['active_seconds']), 'juego en primer plano'),
        ])
        if in_progress:
            doc.note('La partida sigue abierta: este informe muestra lo registrado hasta ahora. Genera otro al cerrar el juego para tener el resumen completo y el 1 % low.')

        doc.section('Resumen de la partida')
        doc.table([('Inicio', detail['startedLabel']), ('Estado', status),
                   ('Origen del juego', detail.get('source') or 'N/A'),
                   ('Plan de energía al iniciar', detail.get('plan_name') or 'N/A'),
                   ('Muestras guardadas', f"{len(samples)} (una cada 5 s)"),
                   ('Lecturas de FPS', str(detail.get('fps_count') or 0)),
                   ('Fotogramas ETW', str(detail.get('frame_count') or 0)),
                   ('FPS mínimo / máximo (lecturas por segundo)', (_number(detail.get('fps_min'), ' FPS') + ' / ' + _number(detail.get('fps_max'), ' FPS'))
                    if detail.get('fps_count') else 'N/A')])
        if detail.get('status') == 'interrumpida' and detail.get('low_1') is None:
            doc.paragraph('El 1 % low se calcula al cerrar el juego. Esta partida quedó interrumpida porque CorePulse se cerró antes, '
                          'por eso aparece N/A.', size=8, color='#64748B')

        doc.section('Uso y temperaturas durante la partida')
        def row(name, s, suffix, warn=None):
            if not s:
                return (name, 'N/A', 'N/A', 'N/A', '0')
            peak = _number(s['max'], suffix)
            if warn is not None and s['max'] >= warn:
                peak = (peak, '#DC2626' if s['max'] >= warn + 5 else '#D97706')
            return (name, _number(s['avg'], suffix), peak, _number(s['min'], suffix), str(s['n']))
        doc.grid(('Métrica', 'Media', 'Máxima', 'Mínima', 'Lecturas'), [
            row('FPS', fps_s, ' FPS'), row('Temperatura CPU', cpu_t, ' °C', 90), row('Temperatura GPU', gpu_t, ' °C', 85),
            row('Uso de CPU', cpu_u, ' %'), row('Uso de GPU', gpu_u, ' %'), row('RAM ocupada', ram_u, ' %', 90)],
            [28, 18, 18, 18, 18])
        doc.paragraph('Valores calculados con las muestras guardadas cada 5 s (por eso pueden diferir del mínimo y máximo por segundo del resumen). '
                      'Modelos: CPU ' + str(metrics.get('cpuName') or 'N/A') + ' · GPU ' + str(metrics.get('gpuName') or 'N/A') + '.', size=8, color='#64748B')

        def chunks(key, parts=8):
            pts = [(s['ts'], s[key]) for s in samples if isinstance(s.get(key), (int, float))]
            if len(pts) < 4:
                return []
            step = max(1, math.ceil(len(pts) / parts))
            first = pts[0][0]
            out = []
            for i in range(0, len(pts), step):
                block = pts[i:i + step]
                offset = int(block[0][0] - first)
                out.append((f'Desde {offset // 60}:{offset % 60:02d}', sum(v for _, v in block) / len(block)))
            return out
        charts = [('FPS medios por tramo de la partida', chunks('fps'), ' FPS'),
                  ('Temperatura de CPU por tramo', chunks('cpu_temp'), ' °C'),
                  ('Temperatura de GPU por tramo', chunks('gpu_temp'), ' °C')]
        charts = [c for c in charts if c[1]]
        if charts:
            doc.section('Evolución durante la partida')
            for title, rows, suffix in charts:
                doc.bar_chart(title, rows, suffix=suffix)

        doc.section('Incidencias registradas')
        events = detail.get('events') or []
        if events:
            doc.grid(('Hora', 'Incidencia', 'Detalle'),
                     [(_date(e['ts']), e['title'], e['detail']) for e in events[:30]], [18, 28, 54])
            doc.paragraph('Una incidencia cercana a una caída de FPS es una coincidencia temporal, no una causa demostrada.', size=8, color='#64748B')
        else:
            doc.paragraph('No se registraron caídas de FPS, fotogramas lentos, temperaturas sostenidas ni eventos de Windows en esta partida.', size=9)

        game = next((g for g in self._store.library() if g['game_key'] == detail.get('game_key')), None)
        if game and game['sessions'] > 1:
            doc.section('Historial de este juego')
            doc.table([('Partidas registradas', str(game['sessions'])), ('Tiempo jugado en total', game['playedLabel']),
                       ('FPS medios de todas las partidas', _number(game['averageFps'], ' FPS')),
                       ('Mejor partida', (_number(game['best']['fps'], ' FPS') + ' · ' + game['best']['label']) if game.get('best') else 'N/A'),
                       ('Peor partida', (_number(game['worst']['fps'], ' FPS') + ' · ' + game['worst']['label']) if game.get('worst') else 'N/A'),
                       ('Tendencia', game.get('trendLabel') or 'N/A')])

        # Recomendaciones con las mismas reglas de los demás informes.
        checks = []
        if cpu_t and cpu_t['max'] >= 90:
            checks.append({'key': 'cpu', 'title': 'Temperatura CPU', 'state': 'critical' if cpu_t['max'] >= 95 else 'attention',
                           'model': metrics.get('cpuName') or ''})
        if gpu_t and gpu_t['max'] >= 85:
            checks.append({'key': 'gpu', 'title': 'Temperatura GPU', 'state': 'critical' if gpu_t['max'] >= 90 else 'attention',
                           'model': metrics.get('gpuName') or ''})
        if ram_u and ram_u['avg'] >= 90:
            checks.append({'key': 'ram', 'title': 'Memoria RAM', 'state': 'attention'})
        items = recommendation_items(checks)
        if not detail.get('fps_count'):
            items.append({'component': 'Medición de FPS', 'state': 'na', 'action': 'Activar la medición en Sesiones de juego',
                          'steps': ['Enciende el interruptor «Medir FPS» junto al título de Sesiones de juego, o muestra el overlay.',
                                    'Si aparece «Dar permiso», acéptalo una vez (Windows pide confirmación).',
                                    'Juega con el juego en primer plano; el 1 % low necesita al menos 300 fotogramas.'],
                          'supplies': [], 'tutorial': ''})
        doc.section('Recomendaciones e instrucciones')
        if items:
            if cpu_t and cpu_t['max'] >= 95:
                doc.paragraph(f"La CPU llegó a {cpu_t['max']:.0f} °C (media {cpu_t['avg']:.0f} °C). Cerca de su límite térmico el procesador "
                              'reduce su velocidad para protegerse, lo que puede bajar los FPS.', size=9, bold=True)
            doc.recommendations(items, intro='Pasos según los datos de esta partida; ningún paso modifica Windows por sí solo.')
        else:
            doc.paragraph('No hay avisos: temperaturas y uso dentro de rangos normales en las lecturas disponibles.', size=9)
        tip, source = professional_tip(checks)
        doc.tip(tip if checks else TIPS.get('default', tip), source)
        doc.sources([('FPS, 1 % low y fotogramas', 'Eventos de presentación de Windows (ETW · PresentMon)', detail['startedLabel']),
                     ('Temperaturas y uso', str(metrics.get('cpuTempSource') or 'Telemetría de CorePulse') + ' · cada 5 s', detail['startedLabel']),
                     ('Incidencias de Windows', 'Visor de eventos (WHEA, Application Error)', detail['startedLabel']),
                     ('Plan de energía', 'Windows (powercfg)', detail['startedLabel'])])
        doc.note('N/A significa que no hubo una lectura verificable; no equivale a cero.')

    @Slot()
    def openLastPdf(self):
        if self._pdf_path and Path(self._pdf_path).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._pdf_path))

    @Slot()
    def close(self):
        if self._closed:
            return
        self._timer.stop()
        self._finish(time.time())
        self._closed = True
        self._performance.stopGameWatch('game-sessions')
        self._event_pool.shutdown(wait=False, cancel_futures=True)
        self._store.close()
