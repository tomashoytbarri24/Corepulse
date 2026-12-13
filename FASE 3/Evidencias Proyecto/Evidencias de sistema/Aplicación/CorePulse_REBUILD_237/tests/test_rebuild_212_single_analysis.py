"""Contrato de interfaz: un informe legible y fuentes al final."""
from pathlib import Path


def test_single_analysis_sources_only_at_bottom():
    qml = (Path(__file__).resolve().parents[1] / 'ui' / 'Main.qml').read_text(encoding='utf-8')
    start = qml.index('id: diagnosticPage')
    end = qml.index('id:componentDetail', start)
    body = qml[start:end]
    assert 'Leer análisis completo' not in body
    assert 'aiExpanded' not in body
    assert body.count('id: aiSummaryPanel') == 1
    assert body.count('id: tutorialSummaryPanel') == 1
    assert body.count('id: parameterSummaryPanel') == 1
    assert body.index('id: aiSummaryPanel') < body.index('id: tutorialSummaryPanel')
    assert body.index('id: tutorialSummaryPanel') < body.index('id: parameterSummaryPanel')
    assert body.index('id: repeatMouse') < body.index('id: parameterSummaryPanel')
    assert 'Fuente: ' not in body[:body.index('id: parameterSummaryPanel')]
    assert 'Fuente: ' in body[body.index('id: parameterSummaryPanel'):]
    assert 'check.source' not in body[:body.index('id: tutorialSummaryPanel')]
    assert 'Parámetros y fuentes utilizadas' in body
    assert 'Sugerencia breve de IA:' in body
