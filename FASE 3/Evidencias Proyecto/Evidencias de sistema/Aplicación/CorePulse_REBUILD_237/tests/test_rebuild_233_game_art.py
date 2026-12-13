"""REBUILD 233: restablecer la disposición de la referencia y encuadrar portadas."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / "ui/GameSessionsPage.qml").read_text(encoding="utf-8")


def columns_for_width(width):
    return 4 if width >= 1530 else (3 if width >= 930 else (2 if width >= 620 else 1))


def test_library_has_original_left_aligned_rows_and_no_upscale():
    assert "x: 0  // Como en la captura original" in UI
    assert "x: (libraryFlow.width - width) / 2" not in UI
    assert "readonly property int columns: width >= 1530 ? 4 : (width >= 930 ? 3 : (width >= 620 ? 2 : 1))" in UI
    assert "Math.min(382" in UI
    assert "Math.min(212, Math.max(168, Math.round(cardWidth * 9 / 16)))" in UI


def test_geometry_screenshot_and_responsive_windows():
    # En la captura original (biblioteca ~1160 px), 3 tarjetas ~380x210.
    width = 1160
    cols = columns_for_width(width)
    card = min(382, max(0, (width - 12 * (cols - 1)) / cols))
    height = min(212, max(168, round(card * 9 / 16)))
    assert cols == 3
    assert 375 <= card <= 382
    assert 206 <= height <= 212
    for w in (320, 600, 620, 800, 929, 930, 1090, 1160, 1510, 1530, 1800):
        col = columns_for_width(w)
        cw = min(382, max(0, (w - 12 * (col - 1)) / col))
        ch = min(212, max(168, round(cw * 9 / 16)))
        assert 0 < cw <= 382
        assert 0 < ch <= 212
        # Nunca hay desbordamiento horizontal ni expansión para llenar el resto.
        assert col * cw + (col - 1) * 12 <= w + 1e-6
        for games in range(1, 13):
            last_row = games % col or col
            end_of_last_row = last_row * cw + (last_row - 1) * 12
            assert end_of_last_row <= w + 1e-6


def test_photo_is_centered_and_cropped_inside_same_card():
    cover_start = UI.index("id: cardCover")
    cover_end = UI.index("visible: status === Image.Ready", cover_start)
    cover = UI[cover_start:cover_end]
    assert "anchors.fill: parent" in cover
    assert 'source: gameCard.modelData.coverUrl || gameCard.modelData.heroUrl || ""' in cover
    assert "fillMode: Image.PreserveAspectCrop" in cover
    assert "horizontalAlignment: Image.AlignHCenter" in cover
    assert "verticalAlignment: Image.AlignVCenter" in cover
    assert "sourceSize.width: 720" in cover
    assert 'source: gameCard.modelData.iconUrl || ""' in UI
    assert "id: cardIconFallback" in UI
    assert "fillMode: Image.PreserveAspectFit" in UI


def test_legacy_game_information_and_controls_still_present():
    for fragment in (
        "gameCard.modelData.name", "gameCard.modelData.averageFps",
        "gameCard.modelData.sessions", "gameCard.modelData.trendLabel",
        "page.openGame(gameCard.modelData.game_key)",
        "maximumLineCount: 2", "id: activeSessionCard",
    ):
        assert fragment in UI


def test_version_and_installer_are_consistent():
    assert 'VERSION = "237"' in (ROOT / "core/runtime.py").read_text(encoding="utf-8")
    installer = (ROOT / "installer/CorePulse.iss").read_text(encoding="utf-8")
    assert "AppVersion=0.237.0" in installer
    assert "AppVerName=CorePulse · Rebuild 237" in installer
