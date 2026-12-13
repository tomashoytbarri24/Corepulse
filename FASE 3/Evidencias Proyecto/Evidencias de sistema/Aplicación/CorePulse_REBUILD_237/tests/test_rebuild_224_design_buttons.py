"""REBUILD 224: shared action styling, without invoking Qt or Windows."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'ui'


def q(name):
    return (UI / name).read_text(encoding='utf-8')


def test_shared_button_owns_theme_states_and_keyboard_access():
    src = q('CorePulseButton.qml')
    for token in ('AbstractButton {', 'themeManager.palette.panelBorder',
                  'themeManager.palette.panel', 'themeManager.palette.action',
                  'themeManager.palette.actionText', 'hoverEnabled: true',
                  'focusPolicy: Qt.StrongFocus', 'control.enabled',
                  'control.hovered', 'control.selected', 'control.showToggle'):
        assert token in src, token
    assert 'border.color: "white"' not in src
    assert 'Math.random' not in src


def test_standard_button_families_delegate_to_same_component():
    families = {
        'GameSessionsPage.qml': 'ActionButton',
        'BenchmarkPage.qml': 'ActionButton',
        'CleanupPage.qml': 'ActionButton',
        'AIPage.qml': 'ActionButton',
        'NetworkPage.qml': 'MiniButton',
        'HealthPage.qml': 'OutlineButton',
        'ReportsPage.qml': 'ReportButton',
        'OverlayDesigner.qml': 'ActionButton',
        'TweaksPage.qml': 'SoftButton',
        'OfflineState.qml': 'RetryButton',
    }
    for file, name in families.items():
        assert f'component {name}: CorePulseButton' in q(file), file
    assert q('HeaderAction.qml').lstrip().startswith('import QtQuick')
    assert 'CorePulseButton {' in q('HeaderAction.qml')


def test_game_sessions_fps_and_optimization_keep_their_actions():
    src = q('GameSessionsPage.qml')
    assert 'id: fpsSwitch' in src
    assert 'showToggle: true' in src
    assert 'selected: on' in src
    assert 'onClicked: gameSessions.setBackgroundFps(!on)' in src
    assert 'onClicked: gameBoost.setEnabled(!gameBoost.enabled)' in src
    assert 'label: gameBoost.enabled ? "Desactivar optimización" : "Activar optimización"' in src
    assert 'id: activeSessionCard' in src
    assert 'source: gameCard.modelData.coverUrl || gameCard.modelData.heroUrl' in src


def test_action_callbacks_remain_connected():
    checks = {
        'HeaderAction.qml': ['onClicked: activated()'],
        'BenchmarkPage.qml': ['onClicked: activated()'],
        'TweaksPage.qml': ['onClicked: activated()'],
        'NetworkPage.qml': ['onClicked: activated()'],
        'OfflineState.qml': ['onClicked: connectivity.checkNow()'],
        'GameSessionsPage.qml': ['onClicked: page.closeGame()', 'onClicked: gameBoost.setEnabled(!gameBoost.enabled)'],
    }
    for file, callbacks in checks.items():
        text = q(file)
        for callback in callbacks:
            assert callback in text, (file, callback)


def test_install_version_is_updated_without_losing_rules():
    assert 'VERSION = "237"' in (ROOT/'core/runtime.py').read_text(encoding='utf-8')
    installer = (ROOT/'installer/CorePulse.iss').read_text(encoding='utf-8')
    assert 'AppVersion=0.237.0' in installer
    assert (ROOT/'Reglas para crear Versiones nuevas.txt').is_file()
    assert (ROOT/'versiones/HISTORIAL.md').is_file()
