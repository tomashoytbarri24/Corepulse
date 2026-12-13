"""Contratos locales de UI y de prioridad de diagnóstico CorePulse 208."""
from pathlib import Path
from core.ai import first_party_diagnostic_advice


def test_diagnostic_does_not_redirect_to_crystaldiskinfo():
    value = first_party_diagnostic_advice(
        "GPU estable. Para revisar SMART instala CrystalDiskInfo. El disco sigue sin estado SMART verificable.")
    assert 'GPU estable.' in value
    assert 'CrystalDiskInfo' not in value
    assert 'Almacenamiento (salud SMART)' in value
    assert 'N/A' in value


def test_non_external_report_is_preserved_verbatim():
    source = 'SMART no disponible. Revisa Almacenamiento en CorePulse.'
    assert first_party_diagnostic_advice(source) == source


def test_ui_prioritizes_corepulse_and_keeps_tutorials_optional():
    root=Path(__file__).resolve().parents[1]
    qml=(root/'ui/Main.qml').read_text(encoding='utf8')
    assert 'Leer análisis completo' not in qml
    assert 'Abrir en CorePulse' in qml
    assert 'Tutorial en YouTube' in qml
    assert 'diagnosticPage.openCategory(modelData.key)' in qml
    assert "Text { text:'Core'; color:'#FFFFFF'" in qml
    assert "Text { text:'Pulse'; color:window.brandBlue" in qml
    assert 'Qt.alpha(window.activeTheme.panelRaised,0.40)' not in qml


def test_server_and_client_prompts_prioritize_first_party():
    root=Path(__file__).resolve().parents[1]
    policy=(root/'core/ai.py').read_text(encoding='utf8')
    worker=(root/'cloud/corepulse-ai/src/index.mjs').read_text(encoding='utf8')
    assert 'CorePulse es la herramienta principal' in policy
    assert 'CorePulse es la herramienta principal' in worker


def test_rebuild_212_compact_result_keeps_one_short_conclusion():
    root = Path(__file__).resolve().parents[1]
    qml = (root / 'ui/Main.qml').read_text(encoding='utf8')
    assert 'Layout.preferredHeight: diagnosticPage.finished ? 210 : 430' in qml
    assert 'width: diagnosticPage.finished ? 184 : 320' in qml
    assert 'function aiQuickSummary(value)' in qml
    assert 'Sugerencia breve de IA:' in qml
    assert 'aiExpanded' not in qml
    assert 'visible:diagnosticPage.aiExpanded' not in qml
    assert 'function scrollToSection(target)' in qml
    assert 'id: audioQuestionPanel' in qml
    assert 'audioQuestionPanel.mapToItem(diagnosticContent' in qml


def test_rebuild_209_summaries_are_collapsed_until_requested():
    root = Path(__file__).resolve().parents[1]
    qml = (root / 'ui/Main.qml').read_text(encoding='utf8')
    assert 'property bool findingsExpanded: false' in qml
    assert 'property bool tutorialsExpanded: false' in qml
    assert 'issueChecks.slice(0, 3)' in qml
    assert "tutorialCatalog().filter(function(x) { return x.state === 'critical' || x.state === 'attention' }).slice(0,2)" in qml
    assert 'Ver más puntos a revisar' in qml
    assert 'Ver todos los tutoriales' in qml
    assert 'id: findingSummaryPanel' not in qml
    assert 'id: tutorialSummaryPanel' in qml
    assert 'id: parameterSummaryPanel' in qml
    assert 'Parámetros y fuentes utilizadas' in qml
    assert 'const priority = {critical:0, attention:1, na:2, ok:3}' in qml


def test_rebuild_209_prompts_request_short_human_readable_reports():
    root = Path(__file__).resolve().parents[1]
    client = (root / 'core/ai.py').read_text(encoding='utf8')
    worker = (root / 'cloud/corepulse-ai/src/index.mjs').read_text(encoding='utf8')
    assert 'Máximo 450 caracteres' in client
    assert 'EXACTAMENTE tres líneas' in client
    assert 'EXACTAMENTE tres líneas' in worker
    assert 'hasta 450 caracteres' in worker
    assert 'No inventes sensores' in worker
