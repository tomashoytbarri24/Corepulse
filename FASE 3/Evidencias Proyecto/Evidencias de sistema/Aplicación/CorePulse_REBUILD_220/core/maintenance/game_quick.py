"""REBUILD 214: acciones del panel rápido del overlay mientras se juega.

Todo se ejecuta solo con el panel abierto o por un clic del usuario:
- programas pesados del usuario en segundo plano (y cerrarlos a pedido),
- pausar Windows Update mientras se juega (requiere permisos completos),
- prioridad alta para el proceso del juego,
- elegir los tres planes de energía de la fila rápida.
Nada cierra procesos ni cambia servicios por su cuenta; lo que se pausa o se
sube de prioridad se restaura al terminar la partida o al cerrar CorePulse.
"""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

import psutil

HIGH_PERFORMANCE = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'
BALANCED = '381b4222-f694-41f0-9685-ff5bb260df2e'
POWER_SAVER = 'a1841308-3541-4fab-bc81-f71556f20b4a'
_STANDARD = (HIGH_PERFORMANCE, BALANCED, POWER_SAVER)

# Servicios que descargan en segundo plano. Solo se detienen los que estaban
# en ejecución y se vuelven a iniciar exactamente esos.
UPDATE_SERVICES = ('wuauserv', 'DoSvc', 'BITS')

# Nunca se ofrecen para cerrar: Windows, seguridad, controladores, CorePulse y
# antitrampas. Además se excluye todo lo que esté en la carpeta de Windows,
# lo que no pertenezca al usuario y lo que viva junto al juego.
_PROTECTED = frozenset(name.casefold() for name in (
    'system', 'registry', 'idle', 'smss.exe', 'csrss.exe', 'wininit.exe', 'winlogon.exe', 'services.exe',
    'lsass.exe', 'svchost.exe', 'dwm.exe', 'explorer.exe', 'fontdrvhost.exe', 'sihost.exe', 'ctfmon.exe',
    'taskhostw.exe', 'runtimebroker.exe', 'searchhost.exe', 'searchapp.exe', 'startmenuexperiencehost.exe',
    'shellexperiencehost.exe', 'textinputhost.exe', 'securityhealthsystray.exe', 'securityhealthservice.exe',
    'msmpeng.exe', 'nissrv.exe', 'audiodg.exe', 'spoolsv.exe', 'conhost.exe', 'dllhost.exe', 'wmiprvse.exe',
    'applicationframehost.exe', 'systemsettings.exe', 'lockapp.exe', 'widgets.exe', 'phoneexperiencehost.exe',
    'nvcontainer.exe', 'nvdisplay.container.exe', 'nvidia share.exe', 'nvidia overlay.exe', 'radeonsoftware.exe',
    'atieclxx.exe', 'atiesrxx.exe', 'amdrsserv.exe', 'igfxem.exe', 'rtkauduservice64.exe',
    'python.exe', 'pythonw.exe', 'corepulse.exe', 'presentmon-2.5.1-x64.exe', 'corepulsecaptureguard.exe',
    'corepulsehookloader-x64.exe', 'corepulsehookloader-x86.exe',
    'vgc.exe', 'vgtray.exe', 'easyanticheat.exe', 'easyanticheat_eos.exe', 'beservice.exe', 'faceit.exe',
    'faceitclient.exe', 'battleye.exe'))
_MIN_RSS = 150 * 1024 * 1024
_MIN_CPU = 3.0

_cpu_cache: dict[int, psutil.Process] = {}
_cache_lock = threading.Lock()


def _windows_dir() -> str:
    return (os.environ.get('SystemRoot') or r'C:\Windows').replace('\\', '/').casefold().rstrip('/') + '/'


def _user() -> str:
    try:
        return psutil.Process().username().casefold()
    except (psutil.Error, OSError):
        return ''


def _label(name: str) -> str:
    base = name[:-4] if name.casefold().endswith('.exe') else name
    known = {'chrome': 'Google Chrome', 'msedge': 'Microsoft Edge', 'firefox': 'Firefox', 'opera': 'Opera',
             'brave': 'Brave', 'discord': 'Discord', 'steam': 'Steam (cliente)', 'steamwebhelper': 'Steam (cliente)',
             'epicgameslauncher': 'Epic Games Launcher', 'battle.net': 'Battle.net', 'spotify': 'Spotify',
             'onedrive': 'OneDrive', 'teams': 'Microsoft Teams', 'ms-teams': 'Microsoft Teams'}
    return known.get(base.casefold(), base)


def scan_heavy_processes(game_pid: int = 0, game_exe: str = '', limit: int = 3) -> list[dict]:
    """Programas del usuario que más memoria y CPU usan, agrupados por nombre."""
    windows = _windows_dir()
    user = _user()
    game_dir = str(Path(game_exe).parent).replace('\\', '/').casefold() if game_exe else ''
    own = {os.getpid()}
    try:
        own.add(os.getppid())
    except OSError:
        pass
    groups: dict[str, dict] = {}
    seen = set()
    for proc in psutil.process_iter(['pid', 'name', 'exe', 'username', 'memory_info']):
        try:
            info = proc.info
            pid = int(info.get('pid') or 0)
            name = str(info.get('name') or '')
            exe = str(info.get('exe') or '').replace('\\', '/').casefold()
            if (not name or pid in own or pid == game_pid or name.casefold() in _PROTECTED or not exe
                    or exe.startswith(windows) or (game_dir and exe.startswith(game_dir + '/'))
                    or (user and str(info.get('username') or '').casefold() != user)):
                continue
            seen.add(pid)
            with _cache_lock:
                cached = _cpu_cache.get(pid)
                if cached is None:
                    cached = _cpu_cache[pid] = proc
                    cached.cpu_percent(None)  # primera lectura: queda como base
                    cpu = 0.0
                else:
                    cpu = cached.cpu_percent(None)
            rss = int(getattr(info.get('memory_info'), 'rss', 0) or 0)
            key = _label(name)
            group = groups.setdefault(key, {'name': key, 'process': name, 'pids': [], 'rss': 0, 'cpu': 0.0})
            group['pids'].append(pid)
            group['rss'] += rss
            group['cpu'] += cpu
        except (psutil.Error, OSError, ValueError, TypeError):
            continue
    with _cache_lock:
        for pid in list(_cpu_cache):
            if pid not in seen:
                _cpu_cache.pop(pid, None)
    cores = psutil.cpu_count() or 1
    heavy = []
    for group in groups.values():
        group['cpu'] = group['cpu'] / cores
        if group['rss'] >= _MIN_RSS or group['cpu'] >= _MIN_CPU:
            heavy.append(group)
    heavy.sort(key=lambda g: (g['rss'], g['cpu']), reverse=True)
    for group in heavy:
        size = group['rss'] / 1024 ** 3
        memory = f'{size:.1f} GB'.replace('.', ',') if size >= 1 else f"{group['rss'] / 1024 ** 2:.0f} MB"
        group['info'] = f"{memory} · {group['cpu']:.0f} % CPU"
    return heavy[:limit]


def close_process_group(pids) -> tuple[int, int]:
    """Cierra los procesos indicados (los que elige el usuario). Devuelve (cerrados, bytes liberados)."""
    user = _user()
    procs, freed = [], 0
    for pid in pids or []:
        try:
            proc = psutil.Process(int(pid))
            if user and proc.username().casefold() != user:
                continue
            if proc.name().casefold() in _PROTECTED:
                continue
            freed += int(proc.memory_info().rss)
            procs.append(proc)
        except (psutil.Error, OSError, ValueError):
            continue
    for proc in procs:
        try:
            proc.terminate()
        except psutil.Error:
            pass
    gone, alive = psutil.wait_procs(procs, timeout=3)
    for proc in alive:
        try:
            proc.kill()
        except psutil.Error:
            pass
    return len(gone) + len(alive), freed


def quick_plans(plans) -> list[dict]:
    """Tres planes para la fila rápida: Alto rendimiento, Equilibrado y Economizador primero."""
    usable = [p for p in plans or [] if isinstance(p, dict) and p.get('guid')]
    by_guid = {str(p['guid']).casefold(): p for p in usable}
    chosen = [by_guid[g] for g in _STANDARD if g in by_guid]
    for plan in usable:
        if len(chosen) >= 3:
            break
        if plan not in chosen:
            chosen.append(plan)
    return chosen[:3]


def _run_sc(*args) -> bool:
    try:
        result = subprocess.run(['sc.exe', *args], capture_output=True, timeout=20, check=False,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _service_running(name: str) -> bool:
    try:
        return psutil.win_service_get(name).status() == 'running'
    except (psutil.Error, OSError, AttributeError):
        return False


class GameTweaks:
    """Cambios temporales durante la partida, siempre reversibles."""

    def __init__(self, elevated: bool):
        self.elevated = bool(elevated)
        self._stopped: list[str] = []
        self._priority: tuple[int, int] | None = None   # (pid, prioridad original)
        self._lock = threading.Lock()

    @property
    def updates_paused(self) -> bool:
        return bool(self._stopped)

    @property
    def priority_pid(self) -> int:
        return self._priority[0] if self._priority else 0

    def pause_updates(self) -> str:
        if not self.elevated:
            return 'Pausar actualizaciones requiere abrir CorePulse con permisos completos.'
        with self._lock:
            if self._stopped:
                return 'Las actualizaciones ya están en pausa.'
            running = [name for name in UPDATE_SERVICES if _service_running(name)]
            stopped = [name for name in running if _run_sc('stop', name)]
            self._stopped = stopped
        return ('Actualizaciones en pausa hasta que termines de jugar.' if stopped else
                'No había descargas de Windows activas que pausar.')

    def resume_updates(self) -> str:
        with self._lock:
            names, self._stopped = self._stopped, []
        for name in names:
            _run_sc('start', name)
        return 'Actualizaciones de Windows reanudadas.' if names else ''

    def raise_priority(self, pid: int) -> str:
        if not pid:
            return 'No hay un juego en primer plano.'
        try:
            proc = psutil.Process(int(pid))
            with self._lock:
                if self._priority and self._priority[0] != pid:
                    self._restore_priority_locked()
                if not self._priority:
                    self._priority = (int(pid), int(proc.nice()))
                proc.nice(psutil.HIGH_PRIORITY_CLASS)
            return 'Prioridad alta para el juego. Se restaura al cerrarlo.'
        except (psutil.Error, OSError, AttributeError, ValueError):
            return 'Windows no permitió cambiar la prioridad del juego.'

    def _restore_priority_locked(self):
        if self._priority:
            pid, original = self._priority
            self._priority = None
            try:
                psutil.Process(pid).nice(original)
            except (psutil.Error, OSError, ValueError):
                pass

    def restore_priority(self) -> str:
        with self._lock:
            had = bool(self._priority)
            self._restore_priority_locked()
        return 'Prioridad del juego restaurada.' if had else ''

    def restore_all(self):
        self.restore_priority()
        self.resume_updates()
