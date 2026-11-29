"""Generación local de informes CorePulse con diseño común para todos los PDF."""
from __future__ import annotations

from datetime import datetime
import math
import os
from pathlib import Path
import re

from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices

# REBUILD 214: el motor PDF anterior (dibujado línea a línea) se reemplaza por el diseño
# común de core/health/pdf_design.py. Se conserva el nombre _PdfDocument porque lo usan
# las sesiones de juego y los registros de problemas.
from .pdf_design import (PdfDocument as _PdfDocument, professional_tip, recommendation_items,
                         state_cell, system_identity)


INK = "#17263A"
MUTED = "#617186"
NAVY = "#10233A"
BLUE = "#168FC2"
TEAL = "#159A91"
LINE = "#D7E0E9"
PALE = "#F3F7FA"
WHITE = "#FFFFFF"


def _output_dir():
    local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    return local / "CorePulse" / "reportes"


def _number(value, suffix="", digits=1):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return "N/A"
    formatted = f"{float(value):,.{digits}f}"
    formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{formatted}{suffix}"


def _text(value, fallback="N/A", limit=500):
    if value is None:
        return fallback
    if isinstance(value, bool):
        return "Sí" if value else "No"
    result = " ".join(str(value).replace("\x00", " ").split())
    return result[:limit] or fallback


def _display_time(value):
    raw = str(value or "")
    if not raw:
        return "N/A"
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed.astimezone().strftime("%d/%m/%Y %H:%M:%S")
    except (TypeError, ValueError, OverflowError):
        return raw[:40]


def _state_label(value):
    """Estados legibles; una lectura ausente nunca se presenta como correcta."""
    return {"ok": "Correcto", "attention": "Revisar", "critical": "Crítico",
            "partial": "Parcial", "unknown": "Sin datos", "na": "Sin datos"}.get(
                str(value or "").strip().lower(), "Sin datos")



_CHECK_MEANINGS = {
    'cpu': 'Temperatura del procesador en esta lectura.',
    'gpu': 'Temperatura de la tarjeta gráfica en esta lectura.',
    'ram': 'Memoria ocupada por Windows y las aplicaciones; no mide daño físico.',
    'disks': 'Estado que informan los discos; es distinto del espacio libre.',
    'space': 'Porcentaje ocupado en la unidad con menos espacio proporcional.',
    'battery': 'Capacidad máxima actual frente a la original; no es la carga de hoy.',
    'drivers': 'Cantidad de dispositivos con un error detectado por Windows; no son actualizaciones pendientes.',
    'recovery': 'Herramientas de Windows para recuperarse de un problema. No son una copia de tus archivos.',
}


def _check_meaning(row):
    state = str(row.get('state') or '').lower()
    if state not in ('ok', 'attention', 'critical'):
        return 'No se pudo comprobar esta lectura. Esto, por sí solo, no confirma una avería.'
    return _CHECK_MEANINGS.get(row.get('key'), _text(row.get('detail'), '', 250))


def _short_source(value):
    """Nombre de fuente legible en tablas: sin rutas ni detalles entre paréntesis."""
    text = _text(value, 'N/A', 120)
    text = text.replace('HardwareMonitor / LibreHardwareMonitorLib', 'LibreHardwareMonitor')
    return text.split(' (')[0].strip() or 'N/A'


def _gpu_time(data):
    """Fecha del último benchmark de GPU; si el resultado no la trae, se usa la del archivo guardado."""
    gpu = data.get('gpuResult') if isinstance(data.get('gpuResult'), dict) else {}
    value = gpu.get('completedAt') or gpu.get('startedAt')
    if value:
        return _display_time(value)
    try:
        path = Path(str(data.get('gpuResultFile') or ''))
        if path.is_file():
            return datetime.fromtimestamp(path.stat().st_mtime).strftime('%d/%m/%Y %H:%M:%S') + ' (archivo)'
    except OSError:
        pass
    return 'N/A'


def _plain_check(row):
    """Explica la lectura sin cambiar su valor, estado ni origen."""
    explanation = _check_meaning(row)
    return _text(row.get('value')) + ' · ' + _state_label(row.get('state')) + (' · ' + explanation if explanation else '')


def _write_next_steps(doc, checks, *, models=None, ai_text=''):
    """Recomendaciones: reglas locales de CorePulse más la sugerencia breve de la IA."""
    doc.section('Recomendaciones e instrucciones para este equipo', minimum_content=65)
    items = recommendation_items(checks, models)
    intro = 'Pasos definidos por las reglas de diagnóstico de CorePulse; ningún paso modifica Windows por sí solo.'
    if ai_text:
        intro += ' Sugerencia de CorePulse AI: «' + _text(ai_text, '', 450) + '»'
    if items:
        if hasattr(doc, 'recommendations'):
            doc.recommendations(items, intro=intro)
        else:
            doc.paragraph(intro, size=9, color=MUTED)
            for item in items:
                doc.paragraph(item['component'] + ': ' + item['steps'][0], size=8, color=MUTED, gap=2)
    else:
        doc.paragraph('No hay avisos en las comprobaciones disponibles.' if checks else 'Todavía no hay comprobaciones suficientes para orientar una revisión.', size=9)
        if ai_text:
            doc.paragraph('Sugerencia de CorePulse AI: «' + _text(ai_text, '', 450) + '»', size=9, color=MUTED)
    unknown = sum(row.get('state') not in ('ok', 'attention', 'critical') for row in checks)
    if unknown:
        label = 'comprobación sin datos' if unknown == 1 else 'comprobaciones sin datos'
        doc.paragraph(f'{unknown} {label}. El resultado solo describe lo que se pudo medir.', size=9, color=MUTED)


def _identity_meta(generated, metrics, health=None):
    """Línea de identificación del equipo como la del modelo de informe."""
    identity = system_identity()
    rows = [('Fecha', generated), ('Equipo', _text(metrics.get('computer')), '#2563EB')]
    if health is not None:
        label, color = state_cell(health.get('state'))
        coverage = _text(health.get('coverage'), '', 20)
        rows.append(('Salud general', label + (f' · {coverage} lecturas' if coverage else ''), color))
    rows += [('Tipo de equipo', identity.get('formFactor') or 'N/A'), ('Placa base', identity.get('board') or 'N/A'),
             ('BIOS', identity.get('bios') or 'N/A'), ('Windows', identity.get('windows') or 'N/A')]
    return rows, identity


class ReportExporter(QObject):
    changed = Signal()

    def __init__(self, telemetry, system_health, insights, windows_health=None, parent=None,
                 ai_controller=None, benchmark_controller=None, diagnostic_suite=None):
        super().__init__(parent)
        self.telemetry = telemetry
        self.system_health = system_health
        self.insights = insights
        self.windows_health = windows_health
        self.ai_controller = ai_controller
        self.benchmark_controller = benchmark_controller
        self.diagnostic_suite = diagnostic_suite
        self._data = {"busy": False, "status": "Listo para generar un informe.", "path": "", "kind": "",
                      "diagnosticBusy": False, "diagnosticStatus": "", "diagnosticPath": "", "diagnosticRunId": 0}
        self._last_diagnostic_run_id = 0
        try:
            if self.diagnostic_suite is not None:
                self.diagnostic_suite.changed.connect(self._on_diagnostic_changed)
            else:
                self.system_health.diagnosticChanged.connect(self._on_diagnostic_changed)
        except (AttributeError, RuntimeError):
            pass

    @Property("QVariantMap", notify=changed)
    def data(self):
        return self._data

    def _set(self, **values):
        self._data = {**self._data, **values}
        self.changed.emit()

    def _current_diagnostic(self):
        if self.diagnostic_suite is not None:
            return dict(getattr(self.diagnostic_suite, 'data', {}) or {})
        return dict(getattr(self.system_health, 'diagnostic', {}) or {})

    def _on_diagnostic_changed(self):
        diagnostic = self._current_diagnostic()
        run_id = int(diagnostic.get("runId") or 0)
        if diagnostic.get("status") in ("complete", "partial") and run_id > self._last_diagnostic_run_id:
            self.generateDiagnostic()

    def _write(self, filename, title, subtitle, builder):
        folder = _output_dir()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / filename
        document = None
        try:
            document = _PdfDocument(path, title, subtitle)
            builder(document)
            document.finish()
            document = None
            if not path.is_file() or path.stat().st_size < 1200:
                raise OSError("El PDF generado está vacío o incompleto")
            return path
        except Exception:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def _benchmark_data(self):
        return dict(getattr(self.benchmark_controller, "data", {}) or {})

    @staticmethod
    def _gpu_summary(result):
        scenes = [row for row in (result.get("scenes") or [])
                  if isinstance(row, dict) and row.get("status") == "OK"]
        fps = [row.get("frames_per_s") for row in scenes if isinstance(row.get("frames_per_s"), (int, float))]
        lows = [row.get("one_percent_low_fps") for row in scenes if isinstance(row.get("one_percent_low_fps"), (int, float))]
        return scenes, (sum(fps) / len(fps) if fps else result.get("frames_per_s", result.get("value"))), (sum(lows) / len(lows) if lows else result.get("one_percent_low_fps"))

    @staticmethod
    def _scene_label(key):
        labels = {"avenue": "Avenida de neón", "district": "Distrito financiero",
                  "skyline": "Horizonte nocturno", "megacity": "Megaciudad"}
        return labels.get(str(key or ""), str(key or "Escena"))

    def _append_benchmarks(self, doc, data, *, include_history=True):
        cpu = data.get('result') if isinstance(data.get('result'), dict) else {}
        gpu = data.get('gpuResult') if isinstance(data.get('gpuResult'), dict) else {}
        cpu_ok = cpu.get('status') == 'complete'
        gpu_ok = gpu.get('status') in ('OK', 'PARTIAL') and gpu.get('benchmark_method')
        history = [row for row in (data.get('history') or []) if isinstance(row, dict)]
        doc.note('Cómo leer esta prueba: CPU es el procesador y GPU la tarjeta gráfica. FPS son imágenes por segundo; el 1 % Low resume los momentos más lentos de cada escena. MiB/s expresa datos transferidos por segundo. Para comparar, usa el mismo método, equipo y configuración.')
        if not cpu_ok and not gpu_ok:
            doc.paragraph('No hay una prueba completada disponible para mostrar resultados detallados.', color=MUTED)
        cpu_row = cpu.get('cpu') if isinstance(cpu.get('cpu'), dict) else {}
        ram_row = cpu.get('ram') if isinstance(cpu.get('ram'), dict) else {}
        disk_row = cpu.get('ssd') if isinstance(cpu.get('ssd'), dict) else {}
        scenes, fps, low = self._gpu_summary(gpu)
        if cpu_ok:
            doc.section('Procesador, memoria y disco')
            doc.cards([
                ('Procesador', _number(cpu_row.get('operationsPerSecond'), '', 0), 'cálculos por segundo'),
                ('Memoria RAM', _number(ram_row.get('mibPerSecond'), ' MiB/s', 1), 'datos copiados por segundo'),
                ('Lectura del disco', _number(disk_row.get('readMiBPerSecond'), ' MiB/s', 1), 'datos leídos por segundo'),
                ('Escritura del disco', _number(disk_row.get('writeMiBPerSecond'), ' MiB/s', 1), 'datos escritos por segundo'),
            ])
            doc.paragraph('En estas mediciones, más operaciones o datos por segundo significan más rendimiento bajo las mismas condiciones. No son una puntuación universal de calidad.', size=9, color=MUTED)
            doc.table([('Prueba realizada', _display_time(cpu.get('completedAt'))),
                       ('Verificación de los datos del disco', 'Correcta' if disk_row.get('integrity') == 'PASS' else _text(disk_row.get('integrity')))])
        if gpu_ok:
            doc.section('Tarjeta gráfica')
            doc.cards([
                ('FPS promedio', _number(fps, ' FPS', 1), 'fluidez media de las escenas'),
                ('1 % Low', _number(low, ' FPS', 1), 'rendimiento en momentos lentos'),
                ('Resolución', _text(gpu.get('render_resolution') or gpu.get('resolution'), 'N/A', 25), 'tamaño de la imagen'),
                ('Estado', 'Completo' if gpu.get('status') == 'OK' else 'Parcial', 'escenas disponibles'),
            ])
            doc.paragraph('Un promedio alto puede esconder tirones. Por eso se muestra también el 1 % Low. Aquí ambos valores son el promedio de las escenas que terminaron correctamente.', size=9, color=MUTED)
            doc.table([('Tarjeta utilizada', _text(gpu.get('renderer'), 'N/A', 180))])
            if scenes:
                doc.bar_chart('Fluidez por escena (FPS)', [(self._scene_label(row.get('key')), row.get('frames_per_s')) for row in scenes[:8]])
        if cpu_ok or gpu_ok:
            doc._new_page()
            doc.section('Detalles técnicos - para soporte')
            doc.paragraph('Esta sección permite repetir y comparar la prueba. Puedes consultar primero el resumen de la página anterior.', size=9, color=MUTED)
            if cpu_ok:
                doc.table([
                    ('Método del procesador', _text(cpu_row.get('method'), 'Cálculos enteros por bloques', 240)),
                    ('Método de memoria', _text(ram_row.get('method'), 'Copias verificadas; influido por cachés', 240)),
                    ('Método de disco', _text(disk_row.get('method'), 'Archivo temporal y lectura verificada', 240)),
                ])
            if gpu_ok:
                session = gpu.get('session') if isinstance(gpu.get('session'), dict) else {}
                doc.table([
                    ('Perfil y motor gráfico', _text(gpu.get('profile') or data.get('gpuProfile'), 'N/A').title() + ' · ' + _text(gpu.get('api'), 'DirectX 11')),
                    ('Nivel de compatibilidad', _text(gpu.get('feature_level'))),
                    ('Modo de pantalla', _text(gpu.get('window_mode'))),
                    ('Selección de gráfica', _text(gpu.get('adapter_selection_reason') or gpu.get('adapter_selection'), 'N/A', 250)),
                    ('Temperatura máxima', _number(session.get('gpu_temp_max_c'), ' °C', 0)),
                    ('Frecuencia media', _number(session.get('gpu_clock_avg_mhz'), ' MHz', 0)),
                    ('Consumo medio', _number(session.get('gpu_power_avg_w'), ' W', 1)),
                    ('Estabilidad observada', _text(session.get('stability'))),
                    ('Duración', _number(gpu.get('duration_s'), ' s', 1)),
                    ('Fecha', _gpu_time(data)),
                ])
                if scenes:
                    doc.section('Tiempos de cada escena')
                    doc.paragraph('Frametime es lo que tarda una imagen en mostrarse: menos milisegundos significa más fluidez. p95 es el tiempo por debajo del cual quedó el 95 % de las imágenes medidas.', size=8, color=MUTED)
                    doc.table([(self._scene_label(row.get('key')), _number(row.get('frames_per_s'), ' FPS', 1) + ' de media · ' + _number(row.get('one_percent_low_fps'), ' FPS', 1) + ' 1 % Low · ' + _number(row.get('frametime_avg_ms'), ' ms', 2) + ' por imagen · p95 ' + _number(row.get('frametime_p95_ms'), ' ms', 2)) for row in scenes[:8]])
                if session.get('warnings'):
                    doc.section('Condiciones observadas')
                    for warning in list(session.get('warnings') or [])[:5]:
                        doc.paragraph(_text(warning, '', 300), size=8, color=MUTED)
        if include_history and history:
            doc.section('Pruebas guardadas recientes')
            rows=[]
            for row in history[:12]:
                summary = row.get('summary') if isinstance(row.get('summary'), dict) else {}
                label = 'Gráfica' if row.get('kind') == 'GPU' else 'Procesador, memoria y disco'
                value = _number(summary.get('gpu_fps'), ' FPS', 1) if row.get('kind') == 'GPU' else _number(summary.get('cpu_ops_s'), ' cálculos/s', 0)
                rows.append((_display_time(row.get('timestamp')), label + ' · ' + value))
            doc.table(rows, label_width_ratio=0.28)
        doc.note('N/A significa que la prueba no entregó esa lectura; no equivale a cero. Los resultados describen esta ejecución y pueden cambiar por la temperatura, las aplicaciones abiertas, Windows y sus cachés.')

    def _storage_rows(self):
        storage = getattr(self.system_health, 'storage', None)
        data = dict(getattr(storage, 'data', {}) or {})
        volumes = [v for v in data.get('volumes') or [] if isinstance(v, dict)]
        rows = []
        for disk in [d for d in data.get('physical') or [] if isinstance(d, dict)]:
            mounts = [v for v in volumes if v.get('physicalId') == disk.get('id')]
            kind = ' · '.join(x for x in (_text(disk.get('media'), ''), _text(disk.get('bus'), '')) if x and x != 'N/A')
            where = ' '.join('[' + _text(v.get('mount'), '') + ']' for v in mounts)
            space = '; '.join(_text(v.get('used'), '') + ' / ' + _text(v.get('total'), '') + ' (' + _number(v.get('usedPct'), ' %', 0) + ')'
                              for v in mounts) or 'N/A'
            number = disk.get('diskNumber')
            health = _text(disk.get('health'))
            state = 'ok' if health.lower() in ('correcto', 'saludable', 'healthy') else ('na' if health == 'N/A' else 'attention')
            rows.append(('Disco ' + str(number) if isinstance(number, int) else 'Disco',
                         ' '.join(x for x in (_text(disk.get('name')), ('· ' + kind) if kind else '', where) if x),
                         state_cell(state, health), space,
                         _text(disk.get('smartSource'), 'Windows Storage', 60)))
        return rows

    def _build_system_report(self, doc):
        metrics = dict(getattr(self.telemetry, 'metrics', {}) or {})
        health = dict(getattr(self.system_health, 'data', {}) or {})
        diagnostic = self._current_diagnostic()
        if diagnostic.get('status') in ('complete', 'partial') and isinstance(diagnostic.get('summary'), dict) and diagnostic['summary'].get('checks'):
            health = diagnostic['summary']
        checks = [row for row in (health.get('checks') or []) if isinstance(row, dict)]
        generated = getattr(doc, 'generated', datetime.now().strftime('%d/%m/%Y %H:%M:%S'))
        meta, identity = _identity_meta(generated, metrics, health)
        if hasattr(doc, 'meta'):
            doc.meta(meta)
        doc.cards([('Resultado', _state_label(health.get('state')), 'Estado de las lecturas revisadas'),
                   ('Lecturas disponibles', _text(health.get('coverage'), 'N/A', 24), 'Comprobaciones con información')])
        doc.paragraph(_text(health.get('headline'), 'Información insuficiente', 180), size=10, bold=True)
        doc.paragraph('Este informe explica lo que se pudo comprobar. No sustituye una revisión técnica ni garantiza que no existan otros problemas.', size=9, color=MUTED)

        doc.section('Resumen de componentes clave')
        cpu_temp_source = _short_source(metrics.get('cpuTempSource') or metrics.get('tempSource'))
        gpu_source = _short_source(metrics.get('gpuSensorSource') or metrics.get('gpuUtilSource'))
        if hasattr(doc, 'grid'):
            doc.grid(('Componente', 'Modelo detectado', 'Uso / Estado', 'Temperatura / Capacidad', 'Fuente'), [
                ('CPU', _text(metrics.get('cpuName'), 'N/A', 120), _number(metrics.get('cpuPercent'), ' %', 0),
                 _number(metrics.get('cpuTemp'), ' °C', 1), cpu_temp_source),
                ('GPU', _text(metrics.get('gpuName'), 'N/A', 120), _number(metrics.get('gpuPercent'), ' %', 0),
                 _number(metrics.get('gpuTemp'), ' °C', 1), gpu_source),
                ('RAM', 'Memoria del sistema', _number(metrics.get('ramPercent'), ' %', 0),
                 _number(metrics.get('ramUsed'), ' GB', 1) + ' / ' + _number(metrics.get('ramTotal'), ' GB', 1), 'psutil'),
            ], [14, 38, 13, 19, 16])
        doc.paragraph('Los porcentajes de uso cambian al abrir y cerrar programas: no son porcentajes de salud.', size=8, color=MUTED)

        storage_rows = self._storage_rows()
        if storage_rows and hasattr(doc, 'grid'):
            doc.section('Salud y espacio de almacenamiento (S.M.A.R.T.)')
            doc.grid(('Unidad', 'Modelo / Punto de montaje', 'Salud S.M.A.R.T.', 'Espacio ocupado', 'Fuente'),
                     storage_rows, [11, 37, 15, 21, 16])

        if checks:
            doc.section('Comprobaciones del equipo')
            if hasattr(doc, 'grid'):
                doc.grid(('Comprobación', 'Valor', 'Estado', 'Qué significa'),
                         [(_text(r.get('title'), 'Indicador', 85), _text(r.get('value')), state_cell(r.get('state')), _check_meaning(r))
                          for r in checks], [26, 18, 16, 40])
            else:
                doc.table([(_text(row.get('title'), 'Indicador', 85), _plain_check(row)) for row in checks], label_width_ratio=0.29)

        ai_state = dict(getattr(self.ai_controller, 'state', {}) or {})
        ai = ai_state.get('diagnostic') if isinstance(ai_state.get('diagnostic'), dict) else {}
        ai_text = ''
        if diagnostic.get('status') in ('complete', 'partial') and int(ai.get('runId') or 0) == int(diagnostic.get('runId') or 0):
            ai_text = _text(ai.get('text'), '', 450)
        models = {'cpu': _text(metrics.get('cpuName'), '', 80), 'gpu': _text(metrics.get('gpuName'), '', 80)}
        _write_next_steps(doc, checks, models=models, ai_text=ai_text)

        windows = dict(getattr(self.windows_health, 'data', {}) or {})
        doc.section('Información adicional de Windows', minimum_content=90)
        labels = [('startup', 'Programas que se abren al iniciar'), ('services', 'Servicios de Windows'),
                  ('events', 'Eventos registrados'), ('drivers', 'Dispositivos con errores')]
        for key, label in labels:
            section = windows.get(key) if isinstance(windows.get(key), dict) else {}
            doc.paragraph(label + ': ' + _text(section.get('metric')), size=9, bold=True, gap=3)
            if key == 'events':
                doc.paragraph('Los registros de Windows ayudan a investigar problemas. Su cantidad no equivale a averías confirmadas.', size=8, color=MUTED)
            elif key == 'services':
                doc.paragraph('Un servicio detenido puede ser normal: muchos se activan solo cuando hacen falta.', size=8, color=MUTED)
            names = [_text(item.get('primary'), '', 160) for item in (section.get('items') or [])[:3] if isinstance(item, dict)]
            if names:
                doc.paragraph('Ejemplos: ' + '; '.join(names), size=8, color=MUTED)
        try:
            from core.maintenance.audio_test import evidence_rows, recent_audio_result
            audio = recent_audio_result()
            rows = evidence_rows(audio)
        except Exception:
            audio, rows = {}, []
        doc.section('Prueba de sonido')
        if str(audio.get('status') or 'NO EVALUADO') == 'NO EVALUADO':
            doc.paragraph('No se realizó una prueba de sonido. Esto no indica que exista un problema de audio.', size=9, color=MUTED)
        else:
            doc.table(rows[:8])
        data = self._benchmark_data()
        cpu = data.get('result') if isinstance(data.get('result'), dict) else {}
        gpu = data.get('gpuResult') if isinstance(data.get('gpuResult'), dict) else {}
        doc.section('Último benchmark guardado')
        saved = []
        if cpu.get('status') == 'complete':
            saved.append(('Procesador, memoria y disco', 'Prueba completada', _display_time(cpu.get('completedAt'))))
        if gpu.get('status') in ('OK', 'PARTIAL') and gpu.get('benchmark_method'):
            scenes, fps, low = self._gpu_summary(gpu)
            saved.append(('Tarjeta gráfica (DirectX 11)', _number(fps, ' FPS', 1) + ' de media · ' + _number(low, ' FPS', 1) + ' 1 % Low',
                          _gpu_time(self._benchmark_data())))
        if saved and hasattr(doc, 'grid'):
            doc.grid(('Prueba', 'Resultado', 'Fecha'), saved, [32, 44, 24])
            doc.paragraph('Estos resultados pueden pertenecer a otra fecha. Para métodos, escenas y detalles, genera el informe desde Benchmark.', size=8, color=MUTED)
        elif saved:
            doc.table([(a, b + ' · ' + c) for a, b, c in saved])
        else:
            doc.paragraph('No hay pruebas de rendimiento guardadas disponibles.', size=9, color=MUTED)
        if hasattr(doc, 'tip'):
            doc.tip(*professional_tip(checks))
        if hasattr(doc, 'sources'):
            storage_update = dict(getattr(getattr(self.system_health, 'storage', None), 'data', {}) or {}).get('lastUpdate')
            doc.sources([
                ('Temperatura de CPU', cpu_temp_source, generated),
                ('GPU', gpu_source, generated),
                ('Uso de CPU y RAM', 'psutil', generated),
                ('Discos y SMART', 'Windows Storage (Get-PhysicalDisk)', (generated[:11] + str(storage_update)[:8]) if storage_update and len(str(storage_update)) <= 8 else _text(storage_update, generated)),
                ('Placa base, BIOS y tipo de equipo', identity.get('source') or 'Registro de Windows', generated),
                ('Comprobaciones de salud', 'Centro de salud / diagnóstico de CorePulse',
                 _display_time(diagnostic.get('completedAt')) if diagnostic.get('completedAt') else generated),
            ])

    @Slot()
    def generate(self):
        if self._data.get("busy"):
            return
        self._set(busy=True, status="Generando informe del equipo…", path="", kind="system")
        try:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = self._write(f"CorePulse_Informe_{stamp}.pdf", "Informe del equipo",
                               "Qué se pudo comprobar y qué conviene revisar", self._build_system_report)
            self._set(busy=False, status="Informe del equipo generado.", path=str(path), kind="system")
        except Exception as error:
            self._set(busy=False, status=f"No se generó el informe ({type(error).__name__}: {error}).", path="", kind="system")

    @Slot()
    def generateBenchmark(self):
        if self._data.get("busy"):
            return
        data = self._benchmark_data()
        cpu = data.get("result") if isinstance(data.get("result"), dict) else {}
        gpu = data.get("gpuResult") if isinstance(data.get("gpuResult"), dict) else {}
        history = data.get("history") or []
        if cpu.get("status") != "complete" and gpu.get("status") not in ("OK", "PARTIAL") and not history:
            self._set(status="Ejecuta un benchmark para generar su informe.", path="", kind="benchmark")
            return
        self._set(busy=True, status="Preparando informe de benchmark…", path="", kind="benchmark")

        def build(doc):
            metrics = dict(getattr(self.telemetry, "metrics", {}) or {})
            meta, identity = _identity_meta(doc.generated, metrics)
            doc.meta(meta)
            doc.grid(('Componente', 'Modelo detectado'), [
                ('CPU', _text(metrics.get("cpuName"), "N/A", 120)),
                ('GPU', _text(metrics.get("gpuName"), "N/A", 130)),
                ('RAM', _number(metrics.get("ramTotal"), ' GB', 1) + ' en total'),
            ], [20, 80])
            self._append_benchmarks(doc, data)
            doc.sources([('Procesador, memoria y disco', 'Benchmark local de CorePulse', _display_time((data.get('result') or {}).get('completedAt'))),
                         ('Tarjeta gráfica', 'Escena DirectX 11 de CorePulse + NVIDIA-SMI/sensores', _gpu_time(data)),
                         ('Placa base, BIOS y tipo de equipo', identity.get('source') or 'Registro de Windows', doc.generated)])

        try:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = self._write(f"CorePulse_Benchmark_{stamp}.pdf", "Informe de benchmark",
                               "CPU, memoria, almacenamiento y GPU · mediciones locales", build)
            self._set(busy=False, status="Informe de benchmark generado.", path=str(path), kind="benchmark")
        except Exception as error:
            self._set(busy=False, status=f"No se generó el informe ({type(error).__name__}: {error}).", path="", kind="benchmark")

    def _build_diagnostic_report(self, doc, diagnostic):
        metrics = dict(getattr(self.telemetry, "metrics", {}) or {})
        summary = diagnostic.get("summary") if isinstance(diagnostic.get("summary"), dict) else {}
        checks = [row for row in (summary.get("checks") or diagnostic.get("checks") or []) if isinstance(row, dict)]
        state = str(summary.get("state") or "partial")
        generated = getattr(doc, 'generated', datetime.now().strftime('%d/%m/%Y %H:%M:%S'))
        meta, identity = _identity_meta(generated, metrics, summary)
        if hasattr(doc, 'meta'):
            doc.meta(meta)
        doc.cards([
            ("Resultado", _state_label(state), "Estado del equipo"),
            ("Lecturas disponibles", _text(summary.get("coverage"), "N/A", 20), "con datos"),
            ("Críticas", _text(summary.get("critical", 0), "0", 12), "requieren atención"),
            ("Por revisar", _text(summary.get("attention", 0), "0", 12), "observaciones")
        ])
        doc.section("Resumen del diagnóstico")
        doc.table([
            ("Estado de ejecución", "Completo" if diagnostic.get("status") == "complete" else "Parcial"),
            ("Finalizado", _display_time(diagnostic.get("completedAt"))),
            ("Resultado de salud", _text(summary.get("headline"), "Información insuficiente", 120)),
            ("Nota", _text(summary.get("note"), "Las lecturas dependen de las fuentes disponibles en Windows.", 350))
        ])
        doc.section("Indicadores evaluados")
        if checks:
            doc.table([(_text(row.get("title"), "Indicador", 100), _plain_check(row)) for row in checks],
                      label_width_ratio=0.30, headers=('Indicador', 'Resultado y explicación'))
        else:
            doc.paragraph("La ejecución no recibió indicadores verificables. Los campos ausentes se conservan como N/A.", size=9, color=MUTED)
        ai_state = dict(getattr(self.ai_controller, "state", {}) or {})
        ai_report = ai_state.get("diagnostic") if isinstance(ai_state.get("diagnostic"), dict) else {}
        same_run = int(ai_report.get("runId") or 0) == int(diagnostic.get("runId") or 0)
        ai_text = _text(ai_report.get("text"), "", 450) if same_run else ''
        models = {'cpu': _text(metrics.get('cpuName'), '', 80), 'gpu': _text(metrics.get('gpuName'), '', 80)}
        _write_next_steps(doc, checks, models=models, ai_text=ai_text)
        if same_run and not ai_text and ai_report.get("statusText"):
            doc.paragraph("CorePulse AI: " + _text(ai_report.get("statusText"), "", 300), size=8, color=MUTED)
        if hasattr(doc, 'tip'):
            doc.tip(*professional_tip(checks))
        if hasattr(doc, 'sources'):
            doc.sources([(_text(row.get('title'), 'Indicador', 60), _text(row.get('source'), 'N/A', 80),
                          _display_time(row.get('consolidatedAt')) if row.get('consolidatedAt') else _display_time(diagnostic.get('completedAt')))
                         for row in checks[:20]] + [('Placa base, BIOS y tipo de equipo', identity.get('source') or 'Registro de Windows', generated)])
        doc.note("Informe independiente del benchmark. Presenta únicamente las lecturas y comprobaciones disponibles durante esta ejecución. N/A significa que Windows o el dispositivo no proporcionó un dato verificable.")

    @Slot()
    def generateDiagnostic(self):
        if self._data.get("busy"):
            self._set(diagnosticStatus="Hay otro informe en preparación; inténtalo de nuevo en un momento.")
            return
        diagnostic = self._current_diagnostic()
        if diagnostic.get("status") not in ("complete", "partial"):
            self._set(diagnosticStatus="Ejecuta y termina un diagnóstico antes de generar su informe.", diagnosticPath="")
            return
        run_id = int(diagnostic.get("runId") or 0)
        self._set(busy=True, diagnosticBusy=True, diagnosticStatus="Preparando PDF del diagnóstico…", diagnosticPath="")
        try:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = self._write(f"CorePulse_Diagnostico_{stamp}.pdf", "Informe de diagnóstico",
                               "Comprobaciones del equipo y pasos recomendados",
                               lambda doc: self._build_diagnostic_report(doc, diagnostic))
            self._last_diagnostic_run_id = max(self._last_diagnostic_run_id, run_id)
            self._set(busy=False, diagnosticBusy=False, diagnosticStatus="Informe de diagnóstico generado.",
                      diagnosticPath=str(path), diagnosticRunId=run_id)
        except Exception as error:
            self._set(busy=False, diagnosticBusy=False, diagnosticStatus=f"No se generó el PDF del diagnóstico ({type(error).__name__}: {error}).",
                      diagnosticPath="", diagnosticRunId=run_id)

    @Slot()
    def openDiagnostic(self):
        path = str(self._data.get("diagnosticPath") or "")
        if path and Path(path).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    @Slot()
    def openReportsFolder(self):
        folder = _output_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        except OSError as error:
            self._set(status=f"No se pudo abrir la carpeta de reportes ({type(error).__name__}: {error}).")

    @Slot()
    def openLast(self):
        path = str(self._data.get("path") or "")
        if path and Path(path).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
