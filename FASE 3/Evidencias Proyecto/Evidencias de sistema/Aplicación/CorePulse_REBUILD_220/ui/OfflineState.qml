import QtQuick
import QtQuick.Layouts

// REBUILD 220: aviso animado «sin Internet» para los módulos que dependen de la red.
// - blocking: cubre su contenedor y absorbe clics y rueda (el módulo queda bloqueado).
// - compact: versión horizontal para menús o tarjetas chicas.
// Se muestra solo con dos comprobaciones fallidas seguidas del detector
// `connectivity`, y desaparece con un fundido al volver la conexión.
Item {
    id: root
    property string title: "Sin conexión a Internet"
    property string message: "Este módulo necesita Internet. Volverá a estar disponible en cuanto se recupere la conexión."
    property bool blocking: true
    property bool compact: false
    readonly property bool offline: !!connectivity && !!connectivity.state && connectivity.state.offline === true
    readonly property bool checking: !!connectivity && !!connectivity.state && connectivity.state.checking === true
    readonly property color ink: themeManager.palette.ink
    readonly property color muted: themeManager.palette.muted
    readonly property color accent: themeManager.palette.cyan
    // Color de acento del tema elegido (el mismo del aviso global «Sin conexión»).
    readonly property color warn: accent

    opacity: offline ? 1 : 0
    visible: opacity > 0.01
    implicitWidth: compact ? 280 : 360
    implicitHeight: compact ? compactRow.implicitHeight + 16 : column.implicitHeight + 40
    Behavior on opacity { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

    // Fondo que tapa el módulo bloqueado y se queda con clics y rueda.
    Rectangle {
        anchors.fill: parent
        visible: root.blocking
        radius: 16
        color: Qt.alpha(themeManager.palette.panelOpaque, 0.97)
        border.width: 1
        border.color: Qt.alpha(root.warn, 0.22)
    }
    MouseArea {
        anchors.fill: parent
        enabled: root.blocking && root.visible
        acceptedButtons: Qt.AllButtons
        hoverEnabled: true
        preventStealing: true
        onWheel: function(wheel) { wheel.accepted = true }
    }

    // Fase compartida de la animación (0 → 1 en bucle).
    property real phase: 0
    NumberAnimation on phase {
        from: 0; to: 1; duration: 2400; loops: Animation.Infinite
        running: root.visible
    }

    component WifiIcon: Item {
        id: icon
        property real size: 84
        width: size; height: size

        // Anillos de radar: buscan señal sin encontrarla.
        Repeater {
            model: 2
            delegate: Rectangle {
                required property int index
                readonly property real t: (root.phase + index * 0.5) % 1
                anchors.centerIn: parent
                width: icon.size * (0.55 + 0.65 * t); height: width
                radius: width / 2
                color: "transparent"
                border.width: 1.5
                border.color: Qt.alpha(root.warn, 0.45 * (1 - t))
            }
        }
        Canvas {
            id: waves
            anchors.fill: parent
            property real phase: root.phase
            onPhaseChanged: requestPaint()
            onPaint: {
                const ctx = getContext("2d")
                const w = width, h = height
                ctx.reset()
                ctx.lineCap = "round"
                const cx = w / 2, cy = h * 0.70
                // Tres ondas: se encienden de abajo hacia arriba y se apagan.
                for (let i = 0; i < 3; i++) {
                    const r = w * (0.14 + i * 0.12)
                    const local = (waves.phase * 1.25 - i * 0.22)
                    const glow = local > 0 && local < 0.55 ? Math.sin(local / 0.55 * Math.PI) : 0
                    ctx.strokeStyle = Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.20 + 0.60 * glow)
                    ctx.lineWidth = Math.max(2, w * 0.045)
                    ctx.beginPath()
                    ctx.arc(cx, cy, r, Math.PI * 1.25, Math.PI * 1.75, false)
                    ctx.stroke()
                }
                ctx.fillStyle = Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.85)
                ctx.beginPath()
                ctx.arc(cx, cy, w * 0.035, 0, Math.PI * 2)
                ctx.fill()
                // Barra que tacha la señal, con un pulso suave.
                const pulse = 0.65 + 0.35 * Math.abs(Math.sin(waves.phase * Math.PI * 2))
                ctx.strokeStyle = Qt.rgba(root.warn.r, root.warn.g, root.warn.b, pulse)
                ctx.lineWidth = Math.max(2.5, w * 0.055)
                ctx.beginPath()
                ctx.moveTo(w * 0.26, h * 0.24)
                ctx.lineTo(w * 0.74, h * 0.80)
                ctx.stroke()
            }
        }
    }

    component RetryButton: Rectangle {
        implicitWidth: retryText.implicitWidth + 30
        implicitHeight: 32
        radius: 9
        color: retryMouse.containsMouse ? Qt.alpha(root.accent, 0.16) : Qt.alpha(root.ink, 0.06)
        border.width: 1
        border.color: Qt.alpha(root.ink, 0.10)
        Text {
            id: retryText
            anchors.centerIn: parent
            text: root.checking ? "Comprobando…" : "Reintentar"
            color: root.ink; font.pixelSize: 11; font.bold: true
        }
        MouseArea {
            id: retryMouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: !root.checking
            cursorShape: Qt.PointingHandCursor
            onClicked: connectivity.checkNow()
        }
    }

    readonly property string dots: ".".repeat(1 + Math.floor(phase * 3 % 3))

    ColumnLayout {
        id: column
        visible: !root.compact
        anchors.centerIn: parent
        width: Math.min(parent.width - 40, 380)
        spacing: 8
        WifiIcon { Layout.alignment: Qt.AlignHCenter; size: 96 }
        Text {
            Layout.fillWidth: true; Layout.topMargin: 4
            text: root.title; color: root.ink
            font.pixelSize: 19; font.bold: true
            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            text: root.message; color: root.muted
            font.pixelSize: 12; lineHeight: 1.2
            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true; Layout.topMargin: 2
            text: "Buscando conexión" + root.dots
            color: root.warn; font.pixelSize: 11; font.bold: true
            horizontalAlignment: Text.AlignHCenter
        }
        RetryButton { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6 }
    }

    RowLayout {
        id: compactRow
        visible: root.compact
        anchors.left: parent.left; anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.margins: 8
        spacing: 10
        WifiIcon { size: 46; Layout.preferredWidth: 46; Layout.preferredHeight: 46 }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Text { Layout.fillWidth: true; text: root.title; color: root.ink; font.pixelSize: 12; font.bold: true; wrapMode: Text.WordWrap }
            Text { Layout.fillWidth: true; text: root.message; color: root.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
            Text { text: "Buscando conexión" + root.dots; color: root.warn; font.pixelSize: 10; font.bold: true }
        }
    }
}
