"""Diagnóstico integral CorePulse, base REBUILD 206, SMART REBUILD 207.

Orquesta pruebas existentes SIN ejecutarlas en el hilo GUI ni inventar lecturas.
La prueba de audio es guiada: reproducir un tono no prueba que se haya oído.
La comparación de sesiones se calcula localmente, nunca se envía a la IA
sin el consentimiento independiente definido en core/ai.py.
"""
from __future__ import annotations

from datetime import datetime
import math

from PySide6.QtCore import QObject, Property, Signal, Slot


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        return None
    try:
        return float(value) if math.isfinite(float(value)) else None
    except (TypeError, ValueError, OverflowError):
        return None


def diagnostic_check(key, title, value='N/A', state='na', detail='', source='N/A', model='', route=''):
    return dict(key=key, title=title, value=str(value), state=state,
                detail=str(detail), source=str(source), model=str(model), route=str(route))


def summarize_suite(checks):
    checks = list(checks)
    totals = {name: sum(c.get('state') == name for c in checks)
              for name in ('critical', 'attention', 'ok', 'na')}
    state = ('critical' if totals['critical'] else 'attention' if totals['attention'] else
             'partial' if totals['na'] else 'ok')
    headline = {'critical': 'Atención prioritaria', 'attention': 'Revisión recomendada',
                'partial': 'Revisión con datos pendientes', 'ok': 'Sin incidencias detectadas'}[state]
    verified = len(checks) - totals['na']
    return dict(headline=headline, state=state, verified=verified, total=len(checks),
                coverage=f'{verified}/{len(checks)}', critical=totals['critical'],
                attention=totals['attention'], unknown=totals['na'], checks=checks,
                note='Las medidas son reales cuando la fuente está disponible. Un benchmark lento aislado no demuestra un fallo físico.')


def local_explanation(checks):
    problems = [c for c in checks if c.get('state') in ('critical', 'attention')]
    missing = [c for c in checks if c.get('state') == 'na']
    if problems:
        intro = 'La revisión encontró ' + str(len(problems)) + ' punto(s) que conviene revisar. '
        parts = [f"{c['title']}: {c.get('detail') or c.get('value') or 'Requiere verificación'}." for c in problems[:4]]
        intro += ' '.join(parts)
        intro += ' Las recomendaciones son preventivas: confirma el síntoma antes de modificar Windows o comprar componentes.'
    elif missing:
        intro = ('No se observaron incidencias en las pruebas verificadas, pero faltaron ' +
                 str(len(missing)) + ' resultados. No es posible asegurar que todo está perfecto.')
    else:
        intro = 'Las comprobaciones realizadas no detectaron incidencias. Esto no descarta fallas intermitentes.'
    return intro + ' Los detalles técnicos y la fuente de cada prueba están disponibles en «Parámetros utilizados».'


def smart_disk_check(disk):
    """Un informe por disco físico; Windows Health ≠ página SMART completa.

    No se convierte ausencia de contadores en salud perfecta, ni la tasa de
    ocupación en deterioro. No se publican números de serie.
    """
    disk = disk if isinstance(disk, dict) else {}
    name = str(disk.get('name') or '').strip()[:100] or 'Disco sin modelo identificado'
    health = str(disk.get('health') or 'N/A')
    source = str(disk.get('smartSource') or 'Windows Storage')
    direct = 'NVMe SMART directo' in source
    segments = []
    alerts = []
    urgent = []
    evidence = False

    def count(key):
        value = finite(disk.get(key))
        return int(value) if value is not None and value >= 0 else None

    warning = count('nvmeCriticalWarning') if direct else None
    if warning is not None:
        evidence = True
        segments.append('Avisos NVMe: ' + (hex(warning) if warning else 'ninguno'))
        if warning & 0x1:
            alerts.append('reserva disponible por debajo del umbral del fabricante')
        if warning & 0x2:
            alerts.append('alerta térmica del controlador')
        if warning & 0x4:
            urgent.append('fiabilidad de los medios degradada')
        if warning & 0x8:
            urgent.append('unidad en modo solo lectura')
        if warning & 0x10:
            urgent.append('fallo de protección de memoria volátil')
        if warning & ~0x1F:
            alerts.append('avisos NVMe adicionales: ' + hex(warning & ~0x1F))

    spare = count('nvmeAvailableSparePercent') if direct else None
    if spare is not None and 0 <= spare <= 100:
        evidence = True
        segments.append(f'Reserva disponible {spare} %')
        # Este porcentaje no es la vida útil del SSD.
        if spare == 0:
            urgent.append('reserva disponible agotada')
        elif spare <= 10:
            alerts.append('reserva disponible baja (confirmar umbral del fabricante)')

    wear = count('wearPercent')
    if wear is not None and 0 <= wear <= 100:
        evidence = True
        segments.append(f'Desgaste estimado {wear} %')
        if wear >= 90:
            alerts.append('desgaste estimado alto; no equivale por sí solo a fallo')

    errors = count('nvmeMediaErrors') if direct else None
    if errors is not None:
        evidence = True
        segments.append(f'Errores de integridad de medios (acumulados): {errors}')
        if errors > 0:
            alerts.append('errores de integridad acumulados; revisar evolución y respaldos')
    for field, label in (
        ('readErrorsUncorrected', 'Lecturas no corregidas'),
        ('writeErrorsUncorrected', 'Escrituras no corregidas')
    ):
        value = count(field)
        if value is not None:
            evidence = True
            segments.append(f'{label}: {value}')
            if value > 0:
                alerts.append(f'{label.lower()} registradas; comprobar si aumentan')

    hours = count('powerOnHours')
    if hours is not None:
        segments.append(f'Horas encendido: {hours}')
    temperature = finite(disk.get('temperatureC'))
    if temperature is not None and -20 <= temperature <= 150:
        segments.append(f'Temperatura instantánea: {temperature:.1f} °C')
        if temperature >= 75:
            alerts.append('temperatura actual elevada para revisar con el fabricante')
    if health == 'Crítico':
        urgent.append('Windows Storage marca la unidad como crítica')
    elif health == 'Advertencia':
        alerts.append('Windows Storage marca la unidad en advertencia')

    status = ('critical' if urgent else 'attention' if alerts else
              'ok' if evidence else 'na')
    detail = (('Aviso: ' + '; '.join(urgent + alerts) + '. ') if urgent or alerts else '')
    detail += (' · '.join(segments) + '. ') if segments else ''
    detail += ('Windows Storage: ' + health + '. ')
    if not evidence:
        detail += 'SMART detallado no confirmado para este disco; el estado global de Windows no lo sustituye.'
    else:
        detail += ('Datos SMART NVMe directos. ' if direct else 'Contadores parciales de Windows Storage; SMART completo no confirmado. ') + 'Los errores son acumulados, no una predicción de falla.'
    display = ('ATENCIÓN' if status == 'critical' else 'Revisar SMART' if status == 'attention' else
               'Sin alertas en datos SMART disponibles' if status == 'ok' else 'SMART detallado N/A')
    return diagnostic_check('smart_disk', f'SMART · {name}', display, status,
                            detail, source, name, 'storage')


def compare_benchmarks(kind, current, history):
    """Solo compara versiones/perfiles homogéneos; caída sostenida no implica avería."""
    from core.benchmark import METHOD, GPU_METHOD
    method = GPU_METHOD if kind == 'gpu' else METHOD
    field = 'gpu_fps' if kind == 'gpu' else 'cpu_ops_s'
    same_kind = 'GPU' if kind == 'gpu' else 'CPU_RAM_SSD'
    profile = str(current.get('profile') or 'standard') if kind == 'gpu' else 'standard'
    renderer = str(current.get('renderer') or '').casefold()
    rows = [r for r in history if isinstance(r, dict) and r.get('kind') == same_kind and
            r.get('method') == method and
            (kind != 'gpu' or (r.get('profile') == profile and
                str(r.get('renderer') or '').casefold() == renderer))]
    now = finite((current.get('summary') or {}).get(field))
    if now is None or now <= 0 or len(rows) < 2:
        return None
    # El historial pasado se capturó ANTES de iniciar esta batería de pruebas.
    older = [finite((r.get('summary') or {}).get(field)) for r in rows[:4]]
    older = [n for n in older if n is not None and n > 0]
    if len(older) < 2:
        return None
    older.sort()
    baseline = older[len(older) // 2]
    delta = (now / baseline - 1) * 100
    return dict(delta=round(delta, 1), baseline=round(baseline, 2),
                current=round(now, 2), n=len(older), field=field,
                method=method, profile=profile)


class DiagnosticSuite(QObject):
    changed = Signal()

    def __init__(self, system_health, benchmark, audio, insights, telemetry, parent=None):
        super().__init__(parent)
        self.health, self.benchmark, self.audio = system_health, benchmark, audio
        self.insights, self.telemetry = insights, telemetry
        self._phase = 'idle'
        self._checks = []
        self._parameters = []
        self._benchmark_history_before = []
        self._audio_channel = ''
        self._audio_answer = ''
        self._audio_left = None
        self._audio_right = None
        self._audio_mic = None
        self._cancelled = False
        self._thermal_stop_reason = ''
        self._data = dict(status='idle', progress=0, phase='idle', icon='scan', stage='Pulsa el círculo para iniciar.',
                          runId=0, completedAt='', summary={}, checks=[], parameters=[],
                          feedback='', audioPrompt='', awaitingAudio=False)
        self.health.diagnosticChanged.connect(self._on_health)
        self.benchmark.changed.connect(self._on_benchmark)
        self.audio.changed.connect(self._on_audio)
        if hasattr(self.telemetry, 'metricsChanged'):
            self.telemetry.metricsChanged.connect(self._thermal_guard)

    @Property('QVariantMap', notify=changed)
    def data(self):
        return dict(self._data)

    def _update(self, **kwargs):
        new_data = {**self._data, **kwargs}
        if new_data != self._data:
            self._data = new_data
            self.changed.emit()

    def _stage(self, phase, progress, label, icon):
        self._phase = phase
        self._update(phase=phase, progress=int(progress), stage=label, icon=icon,
                     awaitingAudio=False, audioPrompt='')

    def _add(self, check):
        item = dict(check)
        item['consolidatedAt'] = datetime.now().astimezone().isoformat(timespec='seconds')
        self._checks.append(item)
        self._parameters.append({k: item.get(k, '') for k in
                                 ('title', 'value', 'state', 'source', 'detail', 'model', 'consolidatedAt')})

    @Slot()
    def start(self):
        if self._data.get('status') == 'running':
            return
        if (self.benchmark.data.get('busy') or self.audio.data.get('busy') or
                self.health.diagnostic.get('status') == 'running'):
            self._update(stage='Termina la prueba activa de Salud, Benchmark o Audio antes de iniciar el diagnóstico.')
            return
        self._checks = []
        self._parameters = []
        self._cancelled = False
        self._thermal_stop_reason = ''
        self._audio_left = self._audio_right = self._audio_mic = None
        self._benchmark_history_before = list(self.benchmark.data.get('history') or [])
        self._stage('health', 0, 'Revisando temperaturas, discos, Windows y batería…', 'scan')
        self._update(status='running', runId=self._data['runId'] + 1, completedAt='',
                     summary={}, checks=[], parameters=[], feedback='')
        self.health.runDiagnostic()

    @Slot()
    def cancel(self):
        if self._data.get('status') != 'running':
            return
        self._cancelled = True
        if self.benchmark.data.get('busy'):
            self.benchmark.cancel()
        if self.audio.data.get('busy'):
            self.audio.cancel()
        self._phase = 'cancelled'
        self._update(status='cancelled', phase='cancelled', icon='scan',
                     stage='Diagnóstico cancelado por el usuario.',
                     awaitingAudio=False, audioPrompt='', progress=self._data['progress'])

    def _thermal_guard(self):
        """Interrumpe la carga GPU ante una muestra térmica realmente disponible."""
        if self._phase != 'gpu' or self._data.get('status') != 'running' or self._thermal_stop_reason:
            return
        metrics = getattr(self.telemetry, 'metrics', {}) or {}
        cpu_temp, gpu_temp = finite(metrics.get('cpuTemp')), finite(metrics.get('gpuTemp'))
        if gpu_temp is not None and gpu_temp >= 92:
            self._thermal_stop_reason = f'GPU {gpu_temp:.1f} °C durante la prueba.'
        elif cpu_temp is not None and cpu_temp >= 95:
            self._thermal_stop_reason = f'CPU {cpu_temp:.1f} °C durante la prueba.'
        if self._thermal_stop_reason:
            self._update(stage='Carga gráfica cancelándose por límite térmico preventivo…')
            self.benchmark.cancel()

    def _on_health(self):
        if self._phase != 'health' or self._data.get('status') != 'running':
            return
        diag = self.health.diagnostic
        if diag.get('status') == 'running':
            # Progreso confirmado por fuentes locales, sin temporizador cosmético.
            self._update(progress=min(12, round((diag.get('progress') or 0) * 0.12)),
                         stage=diag.get('stage') or self._data['stage'])
            return
        if diag.get('status') not in ('complete', 'partial'):
            return
        for check in (diag.get('summary') or self.health.data).get('checks') or []:
            if isinstance(check, dict):
                item = dict(check)
                item['model'] = self._model_for(check.get('key'))
                self._add(item)
        # La página SMART detallada se atribuye a cada dispositivo físico.
        # Nunca presentar salud global de Windows como SMART completo.
        for disk in ((getattr(self.health.storage, 'data', {}) or {}).get('physical') or []):
            if isinstance(disk, dict):
                self._add(smart_disk_check(disk))
        # Identificar el dispositivo PnP exacto cuando Windows devuelve su nombre
        # y código, para que la búsqueda de tutorial no se limite a "drivers".
        drivers = (getattr(getattr(self.health, 'windows', None), 'data', {}) or {}).get('drivers') or {}
        if isinstance(drivers, dict):
            for item in (drivers.get('items') or [])[:5]:
                if not isinstance(item, dict):
                    continue
                model = str(item.get('primary') or '').strip()
                if not model or model.upper() == 'N/A':
                    continue
                self._add(diagnostic_check('driver_device', 'Dispositivo con error de controlador',
                         str(item.get('secondary') or 'Error PnP confirmado'), 'attention',
                         'Windows informa un código de dispositivo diferente de cero.',
                         'Win32_PnPEntity / ConfigManagerErrorCode', model, 'health'))
        self._stage('cpu_ram_disk', 12, 'Benchmark de CPU, RAM y disco…', 'cpu')
        self.benchmark.start()

    def _model_for(self, key):
        metrics = getattr(self.telemetry, 'metrics', {}) or {}
        if key == 'cpu':
            return str(metrics.get('cpuName') or '')[:120]
        if key == 'gpu':
            return str(metrics.get('gpuName') or '')[:120]
        if key == 'ssd':
            return ''  # El disco temporal no se vincula a un modelo físico sin evidencia
        if key == 'disks':
            physical = (self.health.storage.data or {}).get('physical') or []
            real_disks = [disk for disk in physical if isinstance(disk, dict)]
            affected = [disk for disk in real_disks if disk.get('health') in ('Advertencia', 'Crítico')]
            exact = affected if affected else real_disks
            return str(exact[0].get('name') or '')[:120] if len(exact) == 1 else ''
        if key == 'space':
            # Un volumen lógico no prueba a qué dispositivo físico pertenece.
            return ''
        if key == 'audio':
            return str((self.audio.data or {}).get('outputDevice') or '')[:120]
        if key == 'ram':
            return str(metrics.get('ramName') or 'Memoria RAM')[:120]
        return ''

    def _on_benchmark(self):
        if self._data.get('status') != 'running' or self._cancelled:
            return
        if self._phase not in ('cpu_ram_disk', 'gpu'):
            return
        data = self.benchmark.data
        if data.get('busy'):
            if self._phase == 'cpu_ram_disk':
                label = str(data.get('stage') or '')
                progress = max(0, min(100, int(data.get('progress') or 0)))
                if 'RAM' in label.upper() and 'CPU' not in label.upper():
                    icon = 'ram'
                elif 'SSD' in label.upper() or 'DISCO' in label.upper():
                    icon = 'storage'
                else:
                    icon = 'cpu'
                self._update(icon=icon, progress=12 + round(progress * 0.43), stage=label or 'Evaluando CPU/RAM/SSD…')
            else:
                progress = max(0, min(100, int(data.get('progress') or 0)))
                self._update(icon='gpu', progress=55 + round(progress * 0.22),
                             stage=str(data.get('stage') or 'Ejecutando escenas gráficas DirectX…'))
            return
        if self._phase == 'cpu_ram_disk':
            result = data.get('result') if not data.get('error') else {}
            result = result if isinstance(result, dict) and result.get('status') == 'complete' else {}
            for key, label, metric, suffix in (
                ('cpu', 'Benchmark CPU', 'operationsPerSecond', ' iteraciones/s'),
                ('ram', 'Benchmark RAM', 'mibPerSecond', ' MiB/s'),
                ('ssd', 'Prueba de lectura y escritura del disco', 'readMiBPerSecond', ' MiB/s')):
                row = result.get(key) if isinstance(result, dict) else None
                row = row if isinstance(row, dict) else {}
                number = finite(row.get(metric))
                write_number = finite(row.get('writeMiBPerSecond')) if key == 'ssd' else None
                passed = row.get('status') == 'OK' and number is not None
                integrity = row.get('integrity')
                problem = key == 'ssd' and integrity not in (None, 'PASS')
                detail = (str(row.get('method') or '') + (' · Integridad: ' + str(integrity) if integrity else '')) if passed else str(row.get('reason') or data.get('error') or 'Prueba no verificable.')
                display = (f'Lectura {number:,.1f} / Escritura {write_number:,.1f} MiB/s'
                           if key == 'ssd' and passed and write_number is not None else
                           f'{number:,.1f}{suffix}' if passed else 'N/A')
                self._add(diagnostic_check('bench_' + key, label, display,
                         'attention' if problem else 'ok' if passed else 'na', detail,
                         'Benchmark local CorePulse / ' + str(result.get('method') or 'N/A'), self._model_for(key)))
            if result:
                cpu_rate = finite((result.get('cpu') or {}).get('operationsPerSecond'))
                if cpu_rate:
                    trend = compare_benchmarks('cpu', {'summary': {'cpu_ops_s': cpu_rate}},
                                               self._benchmark_history_before)
                    if trend:
                        state = 'attention' if trend['delta'] <= -35 else 'ok'
                        self._add(diagnostic_check('bench_cpu_history', 'Evolución benchmark CPU',
                             f"{trend['delta']:+.1f} % frente al histórico", state,
                             f"Comparación con {trend['n']} ejecuciones previas del mismo método. Una caída puede tener causas de carga, energía o temperatura.",
                             'Historial local CorePulse / ' + trend['method'], self._model_for('cpu')))
            if not result:
                self._add(diagnostic_check('benchmark_missing', 'Ejecución de benchmark CPU/RAM/SSD',
                                           'N/A', 'na', str(data.get('error') or data.get('stage') or 'No disponible'), 'Benchmark CorePulse'))
            self._stage('gpu', 55, 'Preparando benchmark de GPU con DirectX…', 'gpu')
            # Umbral de seguridad: no intensificar la carga si los sensores ya indican calor extremo.
            metric = getattr(self.telemetry, 'metrics', {}) or {}
            cpu_temp, gpu_temp = finite(metric.get('cpuTemp')), finite(metric.get('gpuTemp'))
            if ((cpu_temp is not None and cpu_temp >= 95) or
                    (gpu_temp is not None and gpu_temp >= 90)):
                self._add(diagnostic_check('bench_gpu', 'Benchmark GPU', 'Omitido por seguridad', 'na',
                        'La temperatura medida era demasiado alta antes de iniciar carga gráfica.',
                        'Telemetría CorePulse', self._model_for('gpu')))
                self._next_trends()
                return
            self.benchmark.startGpu('standard')
        elif self._phase == 'gpu':
            if self._thermal_stop_reason:
                self._add(diagnostic_check('bench_gpu', 'Benchmark GPU', 'Cancelado por temperatura',
                         'attention', self._thermal_stop_reason + ' El test no confirma daño físico.',
                         'Telemetría CorePulse / límites preventivos', self._model_for('gpu')))
                self._next_trends()
                return
            gpu = data.get('gpuResult') if not data.get('error') else {}
            gpu = gpu if isinstance(gpu, dict) and gpu.get('status') in ('OK', 'PARTIAL') else {}
            session = gpu.get('session') or {}
            from core.benchmark import _history_summary
            rates = _history_summary('GPU', gpu) if gpu else {}
            fps = finite(rates.get('gpu_fps'))
            stability = str(session.get('stability') or '')
            issue = stability in ('THROTTLING', 'RELOJ_BAJO')
            on_battery = session.get('on_battery') is True
            state = 'attention' if issue or on_battery else 'ok' if fps is not None and gpu.get('status') == 'OK' else 'na'
            detail = ((('Estabilidad: ' + stability + '. ') if stability else '') +
                      ('FPS reales por Present: promedio de escenas y método homogéneo. ' if fps is not None else
                       str(data.get('error') or data.get('stage') or gpu.get('reason') or 'FPS no confirmados.')))
            if on_battery:
                detail += ' Equipo a batería: repite enchufado antes de comparar rendimiento.'
            self._add(diagnostic_check('bench_gpu', 'Benchmark GPU', f'{fps:.1f} FPS' if fps is not None else 'N/A',
                         state, detail, 'Benchmark DirectX CorePulse / ' + str(gpu.get('benchmark_method') or 'N/A'),
                         str(gpu.get('renderer') or self._model_for('gpu'))))
            if fps is not None and gpu.get('status') == 'OK':
                trend = compare_benchmarks('gpu', {'profile': 'standard',
                    'renderer': str(gpu.get('renderer') or ''),
                    'summary': {'gpu_fps': fps}}, self._benchmark_history_before)
                if trend:
                    self._add(diagnostic_check('bench_gpu_history', 'Evolución benchmark GPU',
                         f"{trend['delta']:+.1f} % frente al histórico",
                         'attention' if trend['delta'] <= -35 else 'ok',
                         f"Comparación con {trend['n']} ejecuciones del mismo renderer, perfil y método. No prueba daño físico por sí sola.",
                         'Historial local CorePulse / ' + trend['method'],
                         str(gpu.get('renderer') or self._model_for('gpu'))))
            self._next_trends()

    def _next_trends(self):
        self._stage('trends', 78, 'Comparando lecturas y sesiones anteriores de Windows…', 'trend_up')
        try:
            comparison = self.insights.local_diagnostic_comparison()
        except (AttributeError, OSError, RuntimeError, ValueError):
            comparison = None
        if comparison and comparison.get('sessionsCompared', 0) >= 2:
            sessions = int(comparison['sessionsCompared'])
            categories = [
                ('cpuHeatSessions', 'temperatura CPU alta sostenida'),
                ('gpuHeatSessions', 'temperatura GPU alta sostenida'),
                ('ramHighSessions', 'RAM con ocupación alta sostenida'),
                ('diskAlmostFullSessions', 'disco casi lleno'),
                ('batteryAlertSessions', 'alertas de batería'),
                ('diskAlertSessions', 'alertas físicas de discos'),
            ]
            findings = [f'{label} ({comparison[key]} sesiones)' for key, label in categories
                        if int(comparison.get(key) or 0) > 0]
            trend_model = (self._model_for('cpu') if comparison.get('cpuHeatSessions') else
                           self._model_for('gpu') if comparison.get('gpuHeatSessions') else
                           self._model_for('disks') if comparison.get('diskAlertSessions') else '')
            self._add(diagnostic_check('trends', 'Tendencias entre sesiones', f'{sessions} sesiones analizadas',
                     'attention' if findings else 'ok' if comparison.get('assessedAreas', 0) else 'na',
                     ', '.join(findings) if findings else 'Sin episodios persistentes verificados en las áreas con datos.',
                     'SQLite local CorePulse / arranques Windows; muestras reales; ventanas >= 180 s / 300 s', trend_model))
        else:
            self._add(diagnostic_check('trends', 'Tendencias entre sesiones', 'N/A', 'na',
                    'Se necesitan al menos dos arranques de Windows con lecturas verificadas.',
                    'Historial local CorePulse / SQLite'))
        self._stage('audio-refresh', 88, 'Detectando dispositivos de audio de Windows…', 'headphones')
        self.audio.refresh()

    def _on_audio(self):
        if self._data.get('status') != 'running' or self._cancelled:
            return
        phase = self._phase
        if not phase.startswith('audio') and not phase.startswith('microphone'):
            return
        audio = self.audio.data
        if audio.get('busy'):
            return
        if phase == 'audio-refresh':
            self._add(diagnostic_check('audio_devices', 'Dispositivos de audio',
                str(audio.get('outputDevice') or 'N/A'),
                'ok' if audio.get('outputAvailable') else 'na',
                'Salida predeterminada: ' + str(audio.get('outputDevice') or 'N/A') +
                ' · Entrada: ' + str(audio.get('inputDevice') or 'N/A'),
                'Windows Core Audio / endpoint predeterminado', str(audio.get('outputDevice') or '')))
            if not audio.get('outputAvailable'):
                self._add(diagnostic_check('audio_output', 'Audio izquierdo y derecho', 'N/A', 'na',
                                          'No hay salida activa para reproducir los tonos.', 'Windows Core Audio'))
                self._audio_microphone_step()
            else:
                self._play_channel('left')
        elif phase in ('audio-play-left', 'audio-play-right', 'microphone-replay'):
            expected = 'left' if phase == 'audio-play-left' else 'right' if phase == 'audio-play-right' else 'microphone'
            if audio.get('pending') == expected:
                self._phase = 'audio-await-' + expected
                label = {'left': '¿Escuchaste el tono por la izquierda?',
                         'right': '¿Escuchaste el tono por la derecha?',
                         'microphone': '¿Se escuchó tu grabación correctamente?'}[expected]
                self._update(phase=self._phase, stage='Esperando confirmación del usuario',
                             awaitingAudio=True, audioPrompt=label,
                             progress=92 if expected == 'left' else 95 if expected == 'right' else 98)
            else:
                if expected == 'left':
                    self._audio_left = 'na'
                    self._play_channel('right')
                elif expected == 'right':
                    self._audio_right = 'na'
                    self._finish_audio_output()
                    self._audio_microphone_step()
                else:
                    self._audio_mic = 'na'
                    self._finish_microphone()
        elif phase in ('audio-confirm-left', 'audio-confirm-right', 'microphone-confirm'):
            expected = 'left' if phase == 'audio-confirm-left' else 'right' if phase == 'audio-confirm-right' else 'microphone'
            if audio.get('pending') == expected:
                # No inferir la confirmación hasta que el backend registre la respuesta.
                self._update(stage=str(audio.get('message') or 'Confirmación de audio pendiente'))
                return
            result = (audio.get('answers') or {}).get(expected)
            value = self._answer_state(result)
            if expected == 'left':
                self._audio_left = value
                self._play_channel('right')
            elif expected == 'right':
                self._audio_right = value
                self._finish_audio_output()
                self._audio_microphone_step()
            else:
                self._audio_mic = value
                self._finish_microphone()
        elif phase == 'microphone-record':
            if audio.get('hasRecording'):
                self._stage('microphone-replay', 97, 'Reproduciendo la muestra del micrófono…', 'headphones')
                self.audio.replay()
            else:
                self._audio_mic = 'na'
                self._finish_microphone()

    @staticmethod
    def _answer_state(answer):
        value = str(answer or '').casefold()
        if value in ('sí', 'si', 'verificado'):
            return 'ok'
        if value in ('no', 'problema reportado'):
            return 'attention'
        return 'na'

    def _play_channel(self, channel):
        self._audio_channel = channel
        self._stage('audio-play-' + channel, 90 if channel == 'left' else 94,
                    'Reproduciendo canal izquierdo…' if channel == 'left' else 'Reproduciendo canal derecho…',
                    'headphones')
        self.audio.play(channel)

    @Slot(str)
    def answerAudio(self, answer):
        if self._data.get('status') != 'running':
            return
        if self._phase not in ('audio-await-left', 'audio-await-right', 'audio-await-microphone'):
            return
        if answer not in ('Sí', 'No', 'No estoy seguro'):
            return
        previous = self._phase
        self._phase = ('microphone-confirm' if previous == 'audio-await-microphone'
                       else 'audio-confirm-' + previous.removeprefix('audio-await-'))
        self._update(phase=self._phase, awaitingAudio=False,
                     audioPrompt='', stage='Registrando respuesta auditiva…')
        self.audio.confirm(answer)

    def _finish_audio_output(self):
        values = (self._audio_left, self._audio_right)
        state = ('attention' if 'attention' in values else 'ok' if values == ('ok', 'ok') else 'na')
        detail = f'Confirmación humana: izquierda {self._audio_left or "N/A"}; derecha {self._audio_right or "N/A"}. La reproducción sola no acredita calidad sonora.'
        self._add(diagnostic_check('audio_output', 'Prueba de audio estéreo',
                'Ambos canales verificados' if state == 'ok' else 'Requiere revisión' if state == 'attention' else 'Incompleto',
                state, detail, 'Core Audio WASAPI / respuesta del usuario', self._model_for('audio')))

    def _audio_microphone_step(self):
        info = self.audio.data
        if not info.get('inputAvailable'):
            self._add(diagnostic_check('microphone', 'Micrófono', 'N/A', 'na',
                     'Sin entrada predeterminada confirmada.', 'Windows Core Audio'))
            self._finish_all()
            return
        self._phase = 'microphone-offer'
        self._update(phase=self._phase, progress=97, icon='headphones',
                     stage='Prueba opcional de micrófono (no graba sin tu elección).',
                     awaitingAudio=True, audioPrompt='¿Quieres probar el micrófono durante 5 segundos?')

    @Slot()
    def recordMicrophone(self):
        if self._phase != 'microphone-offer' or self._data.get('status') != 'running':
            return
        self._stage('microphone-record', 97, 'Grabando 5 segundos localmente; di unas palabras…', 'headphones')
        self.audio.record()

    @Slot()
    def skipMicrophone(self):
        if self._phase != 'microphone-offer' or self._data.get('status') != 'running':
            return
        self._audio_mic = 'na'
        self._finish_microphone()

    def _finish_microphone(self):
        state = self._audio_mic or 'na'
        data = self.audio.data
        capture = data.get('captureSignal') or 'N/A'
        self._add(diagnostic_check('microphone', 'Prueba de micrófono',
                'Audio confirmado' if state == 'ok' else 'No se oyó la muestra' if state == 'attention' else 'Sin verificar',
                state, 'Señal capturada: ' + capture + '. Respuesta del usuario: ' + state + '.',
                'WASAPI / prueba local en memoria / respuesta del usuario',
                str(data.get('inputDevice') or '')))
        self._finish_all()

    def _finish_all(self):
        self._phase = 'complete'
        checks = list(self._checks)
        summary = summarize_suite(checks)
        self._update(status='complete' if summary['unknown'] == 0 else 'partial',
                     phase='complete', progress=100, icon='health_shield',
                     stage='Diagnóstico integral finalizado.', summary=summary,
                     checks=checks, parameters=list(self._parameters),
                     feedback=local_explanation(checks),
                     awaitingAudio=False, audioPrompt='',
                     completedAt=datetime.now().astimezone().isoformat(timespec='seconds'))

    @Slot()
    def close(self):
        self.cancel()
        linked = [(self.health.diagnosticChanged, self._on_health),
                  (self.benchmark.changed, self._on_benchmark),
                  (self.audio.changed, self._on_audio)]
        if hasattr(self.telemetry, 'metricsChanged'):
            linked.append((self.telemetry.metricsChanged, self._thermal_guard))
        for signal, method in linked:
            try:
                signal.disconnect(method)
            except (RuntimeError, TypeError):
                pass
