"""REBUILD 214: el historial de benchmark se exporta a Excel (.xlsx) sin inventar valores."""
import zipfile

from core.benchmark import _export_history_xlsx


def _entries():
    return [
        {'timestamp': '2026-11-09T21:52:34+00:00', 'kind': 'GPU', 'status': 'OK', 'method': 'V29',
         'profile': 'quick', 'renderer': 'GPU de prueba', 'summary': {'gpu_fps': 190.0, 'gpu_low_fps': None}},
        {'timestamp': '2026-10-14T02:01:13+00:00', 'kind': 'CPU_RAM_SSD', 'status': 'complete', 'method': 'CPU',
         'summary': {'cpu_ops_s': 8556837, 'ram_mib_s': 2775.2, 'ssd_read_mib_s': 420.7, 'ssd_write_mib_s': 206.2}},
    ]


def test_excel_export_writes_valid_workbook_with_three_sheets(tmp_path):
    target, count = _export_history_xlsx(str(tmp_path / 'historial'), _entries(), 'all', computer='Equipo')
    assert target.endswith('.xlsx') and count == 2
    with zipfile.ZipFile(target) as book:
        assert book.testzip() is None
        workbook = book.read('xl/workbook.xml').decode('utf-8')
        for name in ('Historial', 'Equipo', 'Fuentes'):
            assert f'name="{name}"' in workbook
        sheet = book.read('xl/worksheets/sheet1.xml').decode('utf-8')
    assert '<v>8556837</v>' in sheet and '<v>190.0</v>' in sheet
    # Lo que no se midió queda como N/A, nunca como 0.
    assert 'N/A' in sheet and '<v>0</v>' not in sheet


def test_excel_export_respects_filter(tmp_path):
    _, count = _export_history_xlsx(str(tmp_path / 'solo_gpu.xlsx'), _entries(), 'gpu')
    assert count == 1
