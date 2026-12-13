"""Regresión del encabezado de las tarjetas de Limpieza (REBUILD 237)."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cleanup = (root / 'ui/CleanupPage.qml').read_text(encoding='utf-8')
glyphs = (root / 'ui/Glyph.qml').read_text(encoding='utf-8')


def heading_component():
    return cleanup.split('component CleanupSectionHeading: RowLayout {', 1)[1].split('    FastFlickable {', 1)[0]


def test_title_left_icon_last_on_right_edge():
    component = heading_component()
    assert component.index('Text {') < component.index('Glyph {')
    assert 'Layout.fillWidth: true' in component.split('Text {', 1)[1].split('Glyph {', 1)[0]
    assert 'Layout.minimumWidth: 0' in component
    assert 'Layout.preferredWidth: 22' in component
    assert component.index('Glyph {') < component.rindex('}')
    assert 'Rectangle {' not in component  # Sin placa alrededor del icono.


def test_different_temporaries_icon_and_other_cards():
    assert 'label: "Archivos temporales"; iconKind: "file_clock"' in cleanup
    assert 'case "file_clock":' in glyphs
    assert 'kind: "broom"' in cleanup  # Icono principal, distinto.
    for kind in ('ram', 'layers', 'storage', 'duplicate', 'trash', 'network'):
        assert f'iconKind: "{kind}"' in cleanup


def test_cleaning_actions_still_wired():
    for action in ('cleanup.analyze()', 'cleanup.cleanRamSafely()', 'cleanup.cleanRam()',
                   'cleanup.analyzeCache()', 'cleanup.analyzeStorage()',
                   'cleanup.analyzeDuplicates()', 'cleanup.analyzeRecycleBin()',
                   'cleanup.flushDns()'):
        assert f'onClicked: {action}' in cleanup
    assert 'component ActionButton: CorePulseButton' in cleanup
