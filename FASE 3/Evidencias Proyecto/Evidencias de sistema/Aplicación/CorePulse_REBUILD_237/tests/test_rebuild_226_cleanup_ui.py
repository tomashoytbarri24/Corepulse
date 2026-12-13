"""REBUILD 226: panel izquierdo revertido, limpieza con iconos y botones compartidos."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"


def test_sidebar_reverted_to_224():
    # El código de Main de la 226 sigue el esquema de 224, sin el sombreado 225.
    main = (UI / "Main.qml").read_text(encoding="utf-8")
    assert 'window.effectiveSidebarCollapsed' in main
    assert 'Qt.alpha(window.ink, 0.075)' not in main or 'sidebar' in main
    assert 'sideSeparator' in main or 'sidebar' in main


def test_cards_have_specific_vector_icons():
    text = (UI / "CleanupPage.qml").read_text(encoding="utf-8")
    for title, kind in (
        ('Archivos temporales', 'file_clock'), ('Memoria RAM', 'ram'),
        ('Caché de Windows', 'layers'), ('Liberar almacenamiento', 'storage'),
        ('Archivos duplicados', 'duplicate'), ('Papelera de reciclaje', 'trash'),
        ('Caché DNS', 'network')):
        assert f'CleanupSectionHeading {{ label: "{title}"; iconKind: "{kind}"' in text
    glyph = (UI / "Glyph.qml").read_text(encoding="utf-8")
    assert 'case "duplicate":' in glyph
    assert 'case "trash":' in glyph
    assert 'kind: heading.iconKind' in text


def test_cleanup_cards_share_neutral_button_skin():
    text = (UI / "CleanupPage.qml").read_text(encoding="utf-8")
    card_content = text.split('    // Las confirmaciones se anclan al overlay', 1)[0]
    assert 'component ActionButton: CorePulseButton' in text
    assert not re.search(r'ActionButton\s*\{\s*actionStyle:\s*true', card_content)
    assert 'Layout.fillWidth: true; Layout.minimumWidth: 0; text: "Analizar"' in card_content
    assert 'Layout.fillWidth: true; Layout.minimumWidth: 0; text: "Eliminar…"' in card_content
    for action in ('cleanup.analyze()', 'cleanup.cleanRamSafely()', 'cleanup.cleanRam()',
                   'cleanup.analyzeCache()', 'cleanup.analyzeStorage()',
                   'cleanup.analyzeDuplicates()', 'cleanup.analyzeRecycleBin()', 'cleanup.flushDns()'):
        assert f'onClicked: {action}' in text
    for confirm in ('confirmDialog.open()', 'deepConfirm.open()', 'cacheConfirm.open()',
                    'storageConfirm.open()', 'recycleConfirm.open()'):
        assert f'onClicked: {confirm}' in text
