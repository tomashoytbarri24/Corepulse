import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    signal goBack()
    signal applyTheme(string themeId)

    property var themeCatalog: []
    property string selectedThemeId: "corepulse"
    property string previewThemeId: ""
    readonly property var preview: themeCatalog.find(theme => theme.id === (previewThemeId || selectedThemeId))
        || themeCatalog[0] || themeManager.palette
    readonly property bool previewApplied: preview.id === selectedThemeId

    component Swatches: Row {
        property var paletteColors
        spacing: 5
        Repeater {
            model: [paletteColors.accent, paletteColors.cyan, paletteColors.purple]
            delegate: Rectangle {
                required property color modelData
                width: 10
                height: 10
                radius: 5
                color: modelData
            }
        }
    }

    component PaletteSample: Rectangle {
        id: sample
        required property var colors
        radius: 11
        border.width: 1
        border.color: Qt.alpha(sample.colors.cyan, 0.25)
        gradient: Gradient {
            GradientStop { position: 0; color: sample.colors.bgStart }
            GradientStop { position: 0.58; color: sample.colors.bgMid }
            GradientStop { position: 1; color: sample.colors.bgEnd }
        }
        Canvas {
            id: artwork
            anchors.fill: parent
            anchors.margins: 2
            readonly property var paletteData: sample.colors
            onPaletteDataChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                const ctx = getContext("2d")
                ctx.reset()
                const w = artwork.width, h = artwork.height
                if (w < 2 || h < 2) return
                const palette = paletteData
                const scale = Math.min(h / 196, w / 330)
                const width = w / scale
                const height = h / scale
                ctx.save()
                ctx.scale(scale, scale)

                function panel(x, y, width, height, fill, outline) {
                    ctx.beginPath()
                    ctx.roundedRect(x, y, width, height, 5, 5)
                    ctx.fillStyle = fill
                    ctx.fill()
                    if (outline) {
                        ctx.strokeStyle = outline
                        ctx.lineWidth = 1
                        ctx.stroke()
                    }
                }
                function label(text, x, y, size, color, bold) {
                    ctx.font = (bold ? "bold " : "") + size + "px 'Segoe UI'"
                    ctx.fillStyle = color
                    ctx.fillText(text, x, y)
                }

                const sidebar = Math.min(112, width * 0.21)
                const left = sidebar + 12
                const body = width - left - 8
                const chart = body * 0.64
                const top = 32
                const bottom = height - 45
                panel(2, 2, sidebar, height - 4, palette.sidebar)
                label("MONITOREO", 9, 17, 8, palette.muted, true)
                const modules = ["Resumen", "Benchmark", "Overlay", "Centro de salud", "Temas"]
                modules.forEach((name, i) => {
                    const y = 25 + 24 * i
                    if (i === 0) {
                        panel(5, y, sidebar - 7, 19, Qt.alpha(palette.cyan, 0.18))
                        ctx.fillStyle = palette.cyan
                        ctx.fillRect(5, y + 3, 2, 13)
                    }
                    label(name, 11, y + 13, 9, i === 0 ? palette.cyan : palette.muted, i === 0)
                })
                label("Core", left, 21, 17, palette.ink, true)
                label("Pulse", left + ctx.measureText("Core").width, 21, 17, "#259BEF", true)
                panel(left, top, chart, bottom - top, palette.panel, palette.panelBorder)
                label("Rendimiento", left + 8, top + 15, 11, palette.ink, true)
                const gx = left + 8, gy = top + 25
                const gw = chart - 16, gh = bottom - gy - 9
                ctx.fillStyle = palette.panelBorder
                for (let i = 0; i < 4; ++i) ctx.fillRect(gx, gy + gh * i / 3, gw, 1)
                function trace(values, color) {
                    ctx.beginPath()
                    values.forEach((value, i) => {
                        const x = gx + gw * i / (values.length - 1)
                        const y = gy + gh * (1 - value)
                        if (i === 0) ctx.moveTo(x, y)
                        else ctx.lineTo(x, y)
                    })
                    ctx.strokeStyle = color
                    ctx.lineWidth = 2
                    ctx.stroke()
                }
                trace([.23,.29,.24,.32,.68,.44,.46,.26,.32,.71,.56,.6,.4], "#E34245")
                trace([.07,.08,.12,.1,.18,.14,.25,.16,.11,.12,.24,.19,.22], "#F28C28")
                const rx = left + chart + 5
                const rw = body - chart - 5
                panel(rx, top, rw, bottom - top, palette.panel, palette.panelBorder)
                const meters = [["CPU", "#E34245", .4], ["GPU", "#F28C28", .22],
                                ["RAM", "#28B8C7", .58], ["SSD", "#A66BD6", .65]]
                meters.forEach(([name, tint, level], i) => {
                    const y = top + 13 + i * (bottom - top - 8) / 4
                    label(name, rx + 7, y, 9, palette.ink, true)
                    ctx.fillStyle = palette.panelBorder
                    ctx.fillRect(rx + 7, y + 4, rw - 14, 3)
                    ctx.fillStyle = tint
                    ctx.fillRect(rx + 7, y + 4, (rw - 14) * level, 3)
                })
                const tiles = [["Salud", "OK", "#36D6A0"], ["Alertas", "0", "#BB57EF"],
                               ["Lecturas", "7/7", "#1AB9F7"]]
                const tileWidth = (body - 10) / 3
                tiles.forEach(([title, value, tint], i) => {
                    const x = left + i * (tileWidth + 5)
                    panel(x, bottom + 5, tileWidth, 33, palette.panel, palette.panelBorder)
                    label(title, x + 7, bottom + 17, 8, palette.muted, false)
                    label(value, x + 7, bottom + 32, 13, tint, true)
                })
                ctx.restore()
            }
        }
    }

    FastFlickable {
        id: scroll
        anchors.fill: parent
        contentWidth: width
        contentHeight: content.implicitHeight + 12
        flickableDirection: Flickable.VerticalFlick
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        ColumnLayout {
            id: content
            width: Math.max(0, scroll.width - 17)
            spacing: 13

            RowLayout {
                Layout.fillWidth: true
                spacing: 11
                Glyph {
                    Layout.preferredWidth: 31
                    Layout.preferredHeight: 31
                    kind: "palette"
                    ink: themeManager.palette.cyan
                }
                Text {
                    Layout.fillWidth: true
                    text: "Temas"
                    color: themeManager.palette.ink
                    font.pixelSize: 22
                    font.bold: true
                }
                HeaderAction { label: "Volver"; onActivated: page.goBack() }
            }

            GlassPanel {
                Layout.fillWidth: true
                Layout.preferredHeight: previewLayout.implicitHeight + 28
                radius: 17
                border.width: 1
                border.color: Qt.alpha(page.preview.cyan, 0.45)
                color: themeManager.palette.panel

                GridLayout {
                    id: previewLayout
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.margins: 14
                    columns: width < 550 ? 1 : 2
                    columnSpacing: 23
                    rowSpacing: 13

                    PaletteSample {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        Layout.preferredWidth: 430
                        Layout.preferredHeight: 210
                        colors: page.preview
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        Layout.preferredWidth: 265
                        spacing: 9
                        Text {
                            text: page.previewApplied ? "Tema activo" : "Vista previa"
                            color: themeManager.palette.muted
                            font.pixelSize: 11
                            font.weight: Font.DemiBold
                        }
                        Text {
                            Layout.fillWidth: true
                            text: page.preview.title || ""
                            color: themeManager.palette.ink
                            font.pixelSize: 23
                            font.bold: true
                            elide: Text.ElideRight
                        }
                        Swatches { paletteColors: page.preview }
                        HeaderAction {
                            objectName: "applyThemePreview"
                            Layout.topMargin: 5
                            visible: !page.previewApplied
                            label: "Aplicar tema"
                            available: !page.previewApplied
                            emphasized: !page.previewApplied
                            onActivated: page.applyTheme(page.preview.id)
                        }
                    }
                }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: Math.max(1, Math.min(5, Math.floor((width + 10) / 188)))
                uniformCellWidths: true
                columnSpacing: 10
                rowSpacing: 10

                Repeater {
                    model: page.themeCatalog
                    delegate: AbstractButton {
                        id: themeCard
                        required property var modelData
                        objectName: "previewTheme_" + modelData.id
                        readonly property bool previewed: page.preview.id === modelData.id
                        readonly property bool applied: page.selectedThemeId === modelData.id
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        implicitHeight: 144
                        hoverEnabled: true
                        padding: 8
                        text: modelData.title
                        Accessible.description: applied ? "Tema activo" : "Ver vista previa"
                        onClicked: page.previewThemeId = modelData.id
                        background: Rectangle {
                            radius: 13
                            color: themeCard.previewed ? Qt.alpha(themeManager.palette.cyan, 0.12)
                                : themeCard.hovered ? themeManager.palette.panelHover : themeManager.palette.panel
                            border.width: themeCard.previewed || themeCard.activeFocus ? 2 : 1
                            border.color: themeCard.previewed || themeCard.activeFocus ? themeManager.palette.cyan : themeManager.palette.panelBorder
                        }
                        contentItem: ColumnLayout {
                            spacing: 7
                            PaletteSample {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                colors: themeCard.modelData
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    Layout.fillWidth: true
                                    text: themeCard.text
                                    color: themeManager.palette.ink
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                    elide: Text.ElideRight
                                }
                                Text {
                                    visible: themeCard.applied
                                    text: "En uso"
                                    color: themeManager.palette.cyan
                                    font.pixelSize: 10
                                    font.bold: true
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    ThinScroll {
        target: scroll
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.rightMargin: 2
    }
}

