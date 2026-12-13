"""Pruebas sin Windows ni PySide6 para la REBUILD 218."""
import ast
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def probe_functions():
    source = (ROOT/'core/monitoring/telemetry.py').read_text(encoding='utf-8')
    nodes = ast.parse(source).body
    selected = [node for node in nodes if isinstance(node, ast.FunctionDef) and node.name in
                ('percentage', '_gpu_cim_rows', 'physical_gpu_names', 'parse_windows_gpu_counters')]
    namespace = {'math': math, 're': re,
                 '_GPU_LUID_RE': re.compile(r'luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_(\d+)', re.I),
                 '_GPU_ENGINE_RE': re.compile(r'_eng_(\d+)_engtype_([a-z0-9]+)', re.I)}
    exec(compile(ast.Module(body=selected, type_ignores=[]), 'gpu_parser', 'exec'), namespace)
    return namespace['parse_windows_gpu_counters']


ADAPTER = [{'name':'Intel(R) UHD Graphics 770', 'driver':'31.0.101.XXX'}]
NAME = 'pid_471_luid_0x00000000_0x000042AB_phys_0_eng_0_engtype_3D'


def test_integrated_single_adapter_windows_gpu_utilization_and_shared_ram():
    parse = probe_functions()
    engine = [
        {'Name':NAME, 'UtilizationPercentage':12},
        {'Name': NAME.replace('pid_471','pid_99'), 'UtilizationPercentage':18},
        {'Name': NAME.replace('_eng_0_engtype_3D','_eng_2_engtype_Copy'), 'UtilizationPercentage':7},
    ]
    mem = [{'Name':'luid_0x00000000_0x000042AB_phys_0', 'SharedUsage':2*1024**3}]
    got = parse(engine, mem, ADAPTER)
    assert got['name'] == ADAPTER[0]['name']
    assert got['usage'] == 30.0   # un motor, suma de procesos, NO suma Copy
    assert got['sharedUsed'] == 2.0  # no equivale a VRAM dedicada
    assert got['source'] == 'Windows / GPU Engine (CIM)'


def test_igpu_zero_is_a_measurement():
    got = probe_functions()([{'Name':NAME,'UtilizationPercentage':0}], [], ADAPTER)
    assert got['usage'] == 0.0


def test_multiple_adapters_or_luids_never_mix():
    parse = probe_functions()
    one = [{'Name':NAME,'UtilizationPercentage':43}]
    assert parse(one, [], ADAPTER + [{'name':'NVIDIA RTX 4060'}])['usage'] is None
    two = one + [{'Name':NAME.replace('0x000042AB','0x000042AC'),'UtilizationPercentage':31}]
    assert parse(two, [], ADAPTER)['usage'] is None


def test_counters_missing_stay_na_and_invalid_values_rejected():
    parse = probe_functions()
    assert parse([], [], ADAPTER)['usage'] is None
    assert parse([{'Name':NAME,'UtilizationPercentage':'not a number'}], [], ADAPTER)['usage'] is None
    assert parse([{'Name':NAME,'UtilizationPercentage':-2}], [], ADAPTER)['usage'] is None


def test_tweaks_single_scrollbar_and_stable_drag():
    page = (ROOT/'ui/TweaksPage.qml').read_text(encoding='utf-8')
    rail = (ROOT/'ui/ThinScroll.qml').read_text(encoding='utf-8')
    assert 'target: scroller' in page
    assert 'ScrollBar.vertical: ScrollBar' not in page[page.index('id: scroller'):page.index('id: preferencesView')]
    assert 'id: dragger' in rail and 'anchors.fill: parent' in rail
    assert 'mouse.y - originY' in rail  # área inmóvil del rail; no coord local de thumb


def test_trends_four_series_and_real_gaps():
    page = (ROOT/'ui/InsightsPage.qml').read_text(encoding='utf-8')
    assert 'property string focusedTrend: "all"' in page
    for metric in ('cpu', 'gpu', 'ram', 'disk'):
        assert 'key:"' + metric + '"' in page
    assert 'draw(page.samples, m, false)' in page
    # REBUILD 220: los huecos ya no cortan la línea; se dibujan tenues.
    assert 'alpha * (hole ? 0.28 : 1)' in page
    assert 'ctx.rect(left, top, pw, ph)' in page
    assert 'ctx.fillText(percent + ' in page
    assert 'Sin valores verificables' in page
    assert 'onFocusedTrendChanged:' in page and 'trendCanvas.requestPaint()' in page
