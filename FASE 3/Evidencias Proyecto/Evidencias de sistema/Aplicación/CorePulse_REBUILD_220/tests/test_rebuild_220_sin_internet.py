"""REBUILD 220: módulos que usan Internet sin conexión (contratos de QML)."""
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "ui"


def read(name):
    return (UI / name).read_text(encoding="utf-8")


def test_offline_state_uses_shared_detector_and_blocks_input():
    qml = read("OfflineState.qml")
    assert "connectivity.state.offline === true" in qml
    assert "connectivity.checkNow()" in qml
    assert "onWheel" in qml and "Animation.Infinite" in qml


def test_ai_page_is_fully_blocked_offline():
    qml = read("AIPage.qml")
    block = qml[qml.rindex("OfflineState {"):]
    assert "anchors.fill: parent" in block and "z: 80" in block


def test_speedtest_card_blocked_but_rest_of_network_page_visible():
    qml = read("NetworkPage.qml")
    assert qml.count("OfflineState {") == 1
    assert qml.index("OfflineState {") < qml.index("id: speedContents")


def test_diagnostic_hides_ai_parts_and_account_menu_offline():
    qml = read("Main.qml")
    assert "visible:diagnosticPage.finished && !window.internetOffline" in qml
    assert "visible: !window.internetOffline && aiMatches && aiDiagnostic.status === 'ready'" in qml
    assert "title:\"Cuenta sin conexión\"" in qml
    assert "enabled:!(parent.needsInternet && window.internetOffline)" in qml
    # La ventana global de «Sin conexión» se mantiene.
    assert "visible: window.internetOffline && !window.offlineNoticeDismissed" in qml


def test_trends_continuous_smooth_line_with_faint_holes_and_selected_fill():
    qml = read("InsightsPage.qml")
    assert "bezierCurveTo" in qml and "Fritsch-Carlson" in qml
    assert "alpha * (hole ? 0.28 : 1)" in qml
    # Sin puntos sueltos: ya no se dibujan círculos por tramo de una muestra.
    assert "ctx.arc(" not in qml[qml.index("function draw(rows"):qml.index("// Las cuatro métricas")]
    assert "const selected = !comparison && page.focusedTrend === metric.key" in qml
    assert "width: Math.max(0, pageScroll.width - 12)" in qml
