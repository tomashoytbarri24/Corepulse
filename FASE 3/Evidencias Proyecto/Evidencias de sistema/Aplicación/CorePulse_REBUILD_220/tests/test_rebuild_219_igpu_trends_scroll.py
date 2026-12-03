"""Contratos REBUILD 219: verificables sin hardware Windows ni PySide6.

La validación real de contadores/visualización sigue pendiente en Windows.
"""
import ast
from pathlib import Path
import math
import re

ROOT = Path(__file__).resolve().parents[1]


def gpu_functions():
    tree = ast.parse((ROOT/'core/monitoring/telemetry.py').read_text(encoding='utf-8'))
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in {
        'percentage', '_gpu_cim_rows', 'physical_gpu_names',
        'normalize_counter_payload', 'parse_windows_gpu_counters'}]
    ns = {'math': math, 're': re,
          '_GPU_LUID_RE': re.compile(r'luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_(\d+)',re.I),
          '_GPU_ENGINE_RE': re.compile(r'_eng_(\d+)_engtype_([a-z0-9]+)',re.I)}
    exec(compile(ast.Module(body=selected, type_ignores=[]), 'isolated_gpu_functions','exec'),ns)
    return ns


def test_cim_and_perflib_payload_normalization():
    funcs = gpu_functions()
    adapter = [{'name':'Intel(R) Iris(R) Xe Graphics'}, {'name':'Microsoft Remote Display Adapter'}]
    raw = {'engines': [{'Name':'pid_45_luid_0x00000000_0x000030AF_phys_0_eng_0_engtype_3D','UtilizationPercentage': 32},
                       {'InstanceName':'pid_49_luid_0x00000000_0x000030AF_phys_0_eng_0_engtype_3D','CookedValue': 21}],
           'memory':[{'Name':'luid_0x00000000_0x000030AF_phys_0','SharedUsage': 1024**3}]}
    norm=funcs['normalize_counter_payload'](raw)
    data=funcs['parse_windows_gpu_counters'](norm['engines'],norm['memory'],adapter)
    assert data['name'] == adapter[0]['name']
    assert data['usage'] == 53.0
    assert data['sharedUsed'] == 1.0


def test_igpu_idle_zero_and_missing_telemetry():
    f=gpu_functions()
    one=[{'name':'Intel Iris Xe Graphics'}]
    key='pid_20_luid_0x00000000_0x000030AF_phys_0_eng_0_engtype_3D'
    assert f['parse_windows_gpu_counters']([{'Name':key,'UtilizationPercentage':0}],[],one)['usage']==0
    assert f['parse_windows_gpu_counters']([],[],one)['usage'] is None
    assert f['parse_windows_gpu_counters']([{'Name':key,'UtilizationPercentage':60}],[],one+[{'name':'NVIDIA GeForce RTX 3050'}])['usage'] is None


def test_gpu_sources_no_simulated_sensor_data():
    code=(ROOT/'core/monitoring/telemetry.py').read_text(encoding='utf-8')
    # REBUILD 220: los mismos contadores, leídos por PDH sin PowerShell.
    reader=(ROOT/'core/monitoring/gpu_counters.py').read_text(encoding='utf-8')
    assert "GPU Engine(*)" in reader and "GPU Adapter Memory(*)" in reader
    assert "PdhAddEnglishCounterW" in reader
    assert 'def physical_gpu_names(' in code
    assert 'gpuTemp=live_gpu("temp")' in code
    assert 'gpuSharedUsed=live_gpu("sharedUsed")' in code


def test_tweaks_two_list_scrolls_and_outer_scroll():
    s=(ROOT/'ui/TweaksPage.qml').read_text(encoding='utf-8')
    assert 'id: tweaksPageScroll' in s and 'target: tweaksPageScroll' in s
    assert 'target: scroller' in s and 'target: preferencesView' in s
    assert 'ScrollBar.vertical: ScrollBar' not in s[s.index('id: preferencesView'):s.index('// Registro por elemento')]
    assert 'height: Math.max(tweaksPageScroll.height, 650)' in s


def test_trend_familiar_four_curves_without_fake_connections():
    s=(ROOT/'ui/InsightsPage.qml').read_text(encoding='utf-8')
    assert 'focusedTrend: "all"' in s
    for key in ('cpu','gpu','ram','disk'):
        assert 'key:"' + key + '"' in s
    assert 'draw(page.samples, m, false)' in s
    # REBUILD 220: los huecos ya no cortan la línea; se dibujan tenues.
    assert 'alpha * (hole ? 0.28 : 1)' in s
    assert 'ctx.rect(left, top, pw, ph)' in s
    assert "visible: page.samples.length > 0 && !page.hasTrendValue(page.samples)" in s
    assert 'target: pageScroll' in s


def test_small_screen_ai_and_other_long_pages_have_scroll_rails():
    pages={
        'AIPage.qml':'aiPageScroll', 'InsightsPage.qml':'pageScroll',
        'BenchmarkPage.qml':'scroll', 'NetworkPage.qml':'scroller',
        'ReportsPage.qml':'scroll'}
    for file, target in pages.items():
        source=(ROOT/'ui'/file).read_text(encoding='utf-8')
        assert 'ThinScroll {' in source
        assert f'target: {target}' in source
        assert re.search(r'\bid\s*:\s*' + re.escape(target) + r'\b', source)
