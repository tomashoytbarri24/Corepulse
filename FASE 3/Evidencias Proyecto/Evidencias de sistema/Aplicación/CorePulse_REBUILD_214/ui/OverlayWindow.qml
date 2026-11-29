import QtQuick
import QtQuick.Window

// REBUILD 201: overlay de CorePulse dibujado con Qt, sin CorePulseOverlayHost.exe.
// Tres modos según overlay.py (data.osd.mode): «line» (minimalista), «osd»
// (panel avanzado) y «panel» (panel rápido con mouse). Ventana sin bordes,
// siempre encima, sin foco; deja pasar los clics salvo sobre el botón con rayo
// y en el panel rápido.
Window {
    id: win
    readonly property var info: (overlayController && overlayController.data && overlayController.data.osd) || ({})
    readonly property var design: (overlayController && overlayController.data && overlayController.data.design) || ({})
    readonly property string mode: info.mode || "hidden"
    readonly property var screenRect: info.screen || [0, 0, 1920, 1080]
    readonly property var theme: info.theme || ["#0F1828", "#1B1025", "#28B6EA"]
    readonly property real base: Math.max(0.8, Math.min(2.2, screenRect[2] * 0.25 / 382))
    readonly property real factor: base * (design.scale || 70) / 100
    readonly property real panelScale: Math.max(0.6, Math.min(2.2, Math.min(screenRect[2] * 0.57, screenRect[2] - 24) / 1000))
    readonly property real margin: 0  // REBUILD 214: en las esquinas queda pegado al borde
    readonly property bool showButton: overlayController.data.quickButton !== false
    readonly property var metrics: design.metrics || ["fps", "cpu", "gpu", "ram"]
    readonly property bool hover: !!overlayController.data.lineButtonHover
    readonly property Item activeSurface: mode === "line" ? lineSurface : mode === "osd" ? osdSurface : panelSurface
    // Centro del botón en coordenadas de la ventana (overlay.py deja pasar los clics fuera de él).
    // REBUILD 214: suma de posiciones (reactiva). mapToItem se evaluaba una sola vez y, al
    // ensancharse la línea con los valores reales, el rayo quedaba fuera de la zona de clic.
    property real buttonX: mode === "line" && showButton ? lineSurface.x + lineRow.x + lineButton.x + lineButton.width / 2
                         : mode === "osd" && showButton ? 357 * factor : -1000
    property real buttonY: mode === "line" ? height / 2 : 20 * factor
    property real buttonRadius: showButton && (mode === "line" || mode === "osd") ? 11 * factor : 0

    transientParent: null
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
           | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    color: "transparent"
    visible: mode !== "hidden"
    width: Math.max(1, Math.ceil(activeSurface.width))
    height: Math.max(1, Math.ceil(activeSurface.height))
    x: mode === "panel" ? screenRect[0] + (screenRect[2] - width) / 2
       : screenRect[0] + margin + Math.max(0, screenRect[2] - width - 2 * margin) * (design.x === undefined ? 1000 : design.x) / 1000
    y: mode === "panel" ? screenRect[1] + 16 * panelScale
       : screenRect[1] + margin + Math.max(0, screenRect[3] - height - 2 * margin) * (design.y === undefined ? 0 : design.y) / 1000
    Component.onCompleted: overlayController.registerLineWindow(win)

    // REBUILD 214: botón del panel rápido con los colores del tema.
    component PanelButton: Rectangle {
        id: pb
        property string label: ""
        property string extra: ""
        property string action: ""
        property string value: ""
        property color tone: "#28B6EA"
        property color base: "#0F1828"
        property bool on: false
        radius: 7
        color: Qt.tint(pb.base, Qt.alpha(tone, on ? 0.30 : (pbMouse.containsMouse ? 0.20 : 0.12)))
        border.width: pbMouse.containsMouse ? 1.6 : 1
        border.color: Qt.alpha(tone, on || pbMouse.containsMouse ? 0.9 : 0.35)
        Text { x: 10; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 20 - extraText.width; text: pb.label; elide: Text.ElideRight
               color: pb.on ? "#F1F8FF" : Qt.tint("#FFFFFF", Qt.alpha(pb.tone, 0.25)); font.pixelSize: 12; font.weight: Font.DemiBold; font.family: "Segoe UI" }
        Text { id: extraText; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
               text: pb.extra; color: "#37CBB8"; font.pixelSize: 11; font.bold: true; font.family: "Segoe UI" }
        MouseArea { id: pbMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: overlayController.panelAction(pb.action, pb.value) }
    }

    function tint(key) {
        return key === "fps" ? "#27B6F0" : key === "cpu" ? (info.cpuColor || "#29B7F0")
             : key === "gpu" ? (info.gpuColor || "#A66BD6") : key === "ram" ? "#37CBB8" : "#A66BD6"
    }
    function value(key) {
        return key === "fps" ? (info.fpsFull || "N/A") : key === "cpu" ? (info.cpu || "N/A")
             : key === "gpu" ? (info.gpu || "N/A") : key === "ram" ? (info.ramPercent || "N/A") : (info.disk || "N/A")
    }

    component Bolt: Rectangle {
        id: bolt
        property real unit: 1
        width: 22 * unit; height: width; radius: width / 2
        color: win.hover ? "#1C5678" : "#16344E"
        border.width: 1.2; border.color: "#27B6F0"
        Canvas {
            id: boltCanvas
            anchors.fill: parent
            onPaint: {
                const g = getContext("2d"); g.reset()
                g.fillStyle = win.hover ? "#A0ECFF" : "#27B6F0"
                const c = width / 2, s = width / 22
                g.beginPath(); g.moveTo(c + 2.6 * s, c - 7.5 * s); g.lineTo(c - 4.2 * s, c + 1.2 * s); g.lineTo(c + 1 * s, c + 1.2 * s); g.closePath(); g.fill()
                g.beginPath(); g.moveTo(c - 1 * s, c - 1.2 * s); g.lineTo(c + 4.2 * s, c - 1.2 * s); g.lineTo(c - 2.6 * s, c + 7.5 * s); g.closePath(); g.fill()
            }
        }
        Connections { target: win; function onHoverChanged() { boltCanvas.requestPaint() } }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: overlayController.openQuickPanel() }
    }
    component Label: Text { color: "#AABCCF"; font.pixelSize: 9 * win.factor; font.bold: true; font.family: "Segoe UI"; anchors.verticalCenter: parent.verticalCenter }
    component Value: Text { color: "#F1F8FF"; font.pixelSize: 12 * win.factor; font.weight: Font.DemiBold; font.family: "Segoe UI"; anchors.verticalCenter: parent.verticalCenter }
    component Dot: Text { text: "•"; color: "#5A6B82"; font.pixelSize: 12 * win.factor; anchors.verticalCenter: parent.verticalCenter }

    // ---------------------------------------------------------------- Minimalista
    Rectangle {
        id: lineSurface
        visible: win.mode === "line"
        width: lineRow.implicitWidth + 30 * win.factor
        height: 34 * win.factor
        radius: height / 2
        color: Qt.rgba(0.06, 0.09, 0.15, (win.design.opacity || 94) / 100)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        Row {
            id: lineRow
            anchors.verticalCenter: parent.verticalCenter
            x: 16 * win.factor
            spacing: 6 * win.factor
            Label { text: "FPS" }
            Text { text: win.info.fps || "N/A"; color: win.info.fpsColor || "#AABCCF"; font.pixelSize: 15 * win.factor; font.bold: true; font.family: "Segoe UI"; anchors.verticalCenter: parent.verticalCenter }
            Dot { visible: win.design.frametime !== false }
            Label { text: "FT"; visible: win.design.frametime !== false }
            Value { text: win.info.ft || "N/A"; visible: win.design.frametime !== false }
            Repeater {
                model: win.metrics.filter(function(k) { return k !== "fps" })
                delegate: Row {
                    required property string modelData
                    spacing: 6 * win.factor
                    anchors.verticalCenter: parent.verticalCenter
                    Dot {}
                    Label { text: modelData === "disk" ? "DISCO" : modelData.toUpperCase() }
                    Value { text: modelData === "cpu" ? (win.info.cpu || "N/A") : modelData === "gpu" ? (win.info.gpu || "N/A")
                                : modelData === "ram" ? (win.info.ram || "N/A") : (win.info.disk || "N/A") }
                    Text {
                        visible: (modelData === "cpu" ? win.info.cpuTemp : modelData === "gpu" ? win.info.gpuTemp : "") ? true : false
                        text: modelData === "cpu" ? (win.info.cpuTemp || "") : (win.info.gpuTemp || "")
                        color: "#AABCCF"; font.pixelSize: 10 * win.factor; font.family: "Segoe UI"; anchors.verticalCenter: parent.verticalCenter
                    }
                    Rectangle {
                        visible: modelData === "ram"
                        width: 32 * win.factor; height: 5 * win.factor; radius: height / 2; color: "#26334A"
                        anchors.verticalCenter: parent.verticalCenter
                        Rectangle { width: parent.width * Math.max(0, Math.min(1, (win.info.ramPct || 0) / 100)); height: parent.height; radius: parent.radius; color: "#36D6A0" }
                    }
                }
            }
            Item { width: win.showButton ? 4 * win.factor : 0; height: 1 }
            Bolt { id: lineButton; unit: win.factor; visible: win.showButton; anchors.verticalCenter: parent.verticalCenter }
        }
    }

    // ---------------------------------------------------------------- Avanzado
    Rectangle {
        id: osdSurface
        visible: win.mode === "osd"
        readonly property real tileH: win.info.compact ? 52 : 70
        readonly property real logicalH: 40 + tileH + 12 + (win.design.frametime !== false ? 76 : 0)
        width: 382 * win.factor; height: logicalH * win.factor
        radius: 18 * win.factor
        opacity: (win.design.opacity || 94) / 100
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.tint(win.theme[0], Qt.alpha(win.theme[2], 0.12)) }
            GradientStop { position: 1; color: Qt.tint(win.theme[1], Qt.alpha(win.theme[0], 0.65)) }
        }
        Item {
            width: 382; height: osdSurface.logicalH
            scale: win.factor; transformOrigin: Item.TopLeft
            Text { x: 14; y: 9; text: "Core"; color: "#F1F8FF"; font.pixelSize: 17; font.bold: true; font.family: "Segoe UI" }
            Text { x: 53; y: 9; text: "Pulse"; color: "#27B6F0"; font.pixelSize: 17; font.bold: true; font.family: "Segoe UI" }
            Bolt { x: 346; y: 9; unit: 1; visible: win.showButton }
            Repeater {
                model: win.metrics
                delegate: Rectangle {
                    required property string modelData
                    required property int index
                    readonly property real tileW: (354 - (win.metrics.length - 1) * (win.design.gap || 8)) / win.metrics.length
                    x: 14 + index * (tileW + (win.design.gap || 8)); y: 40
                    width: tileW; height: osdSurface.tileH; radius: 10
                    color: Qt.alpha(win.tint(modelData), 0.14)
                    Text { x: 8; y: 7; text: modelData === "disk" ? "DISCO" : modelData.toUpperCase(); color: win.tint(modelData); font.pixelSize: 10; font.family: "Segoe UI" }
                    Text { x: 8; y: 22; width: parent.width - 12; text: win.value(modelData); color: "#F1F8FF"; font.pixelSize: modelData === "fps" ? 22 : 16; font.bold: true; elide: Text.ElideRight; font.family: "Segoe UI" }
                    Text {
                        x: 8; y: 50
                        visible: !win.info.compact && !!win.info.temps && (modelData === "cpu" || modelData === "gpu")
                        text: (modelData === "cpu" ? win.info.cpuTempFull : win.info.gpuTempFull) || "N/A"
                        color: "#AABCCF"; font.pixelSize: 10; font.family: "Segoe UI"
                    }
                }
            }
            Text {
                x: 14; y: 40 + osdSurface.tileH + 12
                visible: win.design.frametime !== false
                text: "Frametime  " + (win.info.ft || "N/A")
                color: "#AABCCF"; font.pixelSize: 10; font.family: "Segoe UI"
            }
            FrametimeChart {
                x: 14; y: 40 + osdSurface.tileH + 31; width: 354; height: 44
                visible: win.design.frametime !== false
                samples: overlayController.data.frameTimes || []
                grid: Qt.rgba(1, 1, 1, 0.08); muted: "#AABCCF"
            }
        }
    }

    // ---------------------------------------------------------------- Panel rápido
    // REBUILD 214: «Optimizar durante la partida». Misma geometría que
    // native/overlay_layout.h (1000 × 356) y colores del tema de CorePulse.
    Item {
        id: panelSurface
        readonly property var quick: win.info.quick || ({})
        readonly property color base: win.theme[0]
        readonly property color depth: win.theme[1]
        readonly property color accent: win.theme[2]
        readonly property color danger: "#F36B75"
        readonly property color warn: "#E9B768"
        readonly property color teal: "#37CBB8"
        readonly property color muted: "#AABCCF"
        readonly property color ink: "#F1F8FF"
        visible: win.mode === "panel"
        width: 1000 * win.panelScale; height: 356 * win.panelScale

        Item {
            width: 1000; height: 356
            scale: win.panelScale; transformOrigin: Item.TopLeft
            Rectangle {
                anchors.fill: parent; radius: 18
                color: Qt.alpha(Qt.tint(panelSurface.base, Qt.alpha(panelSurface.depth, 0.35)), 0.965)
                border.width: 1.2; border.color: Qt.alpha(Qt.tint(panelSurface.base, Qt.alpha(panelSurface.accent, 0.45)), 0.86)
            }
            // Tarjetas del equipo.
            Repeater {
                model: [
                    {label: "CPU", value: win.info.cpu, name: win.info.cpuName, detail: win.info.cpuTempFull, color: win.info.cpuColor || "#29B7F0"},
                    {label: "GPU", value: win.info.gpu, name: win.info.gpuName, detail: win.info.gpuTempFull, color: win.info.gpuColor || "#A66BD6"},
                    {label: "RAM", value: win.info.ramPercent, name: win.info.ramInfo, detail: "Memoria física", color: "#37CBB8"},
                    {label: "DISCO", value: win.info.disk, name: win.info.diskName, detail: win.info.diskInfo, color: "#A66BD6"}
                ]
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    x: 12 + (index % 2) * 286; y: 8 + Math.floor(index / 2) * 108; width: 274; height: 100; radius: 12
                    color: Qt.tint(panelSurface.base, Qt.alpha(modelData.color, 0.12))
                    border.width: 1; border.color: Qt.alpha(modelData.color, 0.35)
                    Text { x: 14; y: 12; text: modelData.label; color: modelData.color; font.pixelSize: 12; font.weight: Font.DemiBold; font.family: "Segoe UI" }
                    Text { anchors.right: parent.right; anchors.rightMargin: 13; y: 5; text: modelData.value || "N/A"; color: modelData.color; font.pixelSize: 22; font.bold: true; font.family: "Segoe UI" }
                    Text { x: 14; y: 40; width: parent.width - 28; text: modelData.name || ""; color: panelSurface.ink; font.pixelSize: 12; elide: Text.ElideRight; font.family: "Segoe UI" }
                    Text { x: 14; y: 70; width: parent.width - 28; text: modelData.detail || ""; color: panelSurface.muted; font.pixelSize: 12; elide: Text.ElideRight; font.family: "Segoe UI" }
                }
            }
            // Programas pesados.
            Text { x: 14; y: 228; text: "Programas pesados en segundo plano"; color: panelSurface.muted; font.pixelSize: 11; font.family: "Segoe UI" }
            Text { x: 14; y: 256; visible: !(panelSurface.quick.heavy || []).length; text: "No hay programas pesados abiertos."; color: panelSurface.muted; font.pixelSize: 12; font.family: "Segoe UI" }
            Repeater {
                model: (panelSurface.quick.heavy || []).slice(0, 3)
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    x: 12; y: 248 + index * 34; width: 560; height: 30; radius: 7
                    color: Qt.tint(panelSurface.base, Qt.alpha(panelSurface.muted, 0.07))
                    Text { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 240; text: modelData.name; color: panelSurface.ink; font.pixelSize: 12; elide: Text.ElideRight; font.family: "Segoe UI" }
                    Text { x: 260; anchors.verticalCenter: parent.verticalCenter; width: 210; text: modelData.info; color: panelSurface.muted; font.pixelSize: 11; elide: Text.ElideRight; font.family: "Segoe UI" }
                    PanelButton { base: panelSurface.base; x: 478; y: 4; width: 78; height: 22; label: "Cerrar"; tone: panelSurface.danger; action: "KILL"; value: String(index) }
                }
            }
            // Cabecera.
            Text { x: 590; y: 6; text: "Optimizar durante la partida"; color: panelSurface.ink; font.pixelSize: 13; font.weight: Font.DemiBold; font.family: "Segoe UI" }
            Rectangle {
                x: 958; y: 2; width: 28; height: 23; radius: 6
                color: closeMouse.containsMouse ? Qt.alpha(panelSurface.danger, 0.25) : "transparent"
                Text { anchors.centerIn: parent; text: "×"; color: panelSurface.muted; font.pixelSize: 16 }
                MouseArea { id: closeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: overlayController.panelAction("CLOSE", "") }
            }
            // Estado.
            Repeater {
                model: [
                    {label: "RAM libre", value: panelSurface.quick.ramFree || "N/A", tone: panelSurface.teal, alert: false},
                    {label: "CPU", value: panelSurface.quick.cpuTempNow || "N/A",
                     tone: panelSurface.quick.cpuHot === 2 ? panelSurface.danger : panelSurface.quick.cpuHot === 1 ? panelSurface.warn : panelSurface.accent,
                     alert: !!panelSurface.quick.cpuHot},
                    {label: "Descargas", value: panelSurface.quick.netDown || "N/A", tone: panelSurface.accent, alert: false}
                ]
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    x: 588 + index * 136; y: 32; width: 128; height: 54; radius: 8
                    color: Qt.tint(panelSurface.base, Qt.alpha(modelData.tone, modelData.alert ? 0.26 : 0.10))
                    Text { x: 10; y: 7; text: modelData.label; color: modelData.alert ? modelData.tone : panelSurface.muted; font.pixelSize: 11; font.family: "Segoe UI" }
                    Text { x: 10; y: 24; width: parent.width - 20; text: modelData.value; color: modelData.alert ? modelData.tone : panelSurface.ink; font.pixelSize: 16; font.bold: true; elide: Text.ElideRight; font.family: "Segoe UI" }
                }
            }
            // Aviso de temperatura o resultado de la última acción.
            Rectangle {
                visible: !!panelSurface.quick.cpuHot
                readonly property color tone: panelSurface.quick.cpuHot === 2 ? panelSurface.danger : panelSurface.warn
                x: 588; y: 94; width: 400; height: 28; radius: 7
                color: Qt.tint(panelSurface.base, Qt.alpha(tone, 0.20))
                Text { x: 10; anchors.verticalCenter: parent.verticalCenter; width: 262; text: "CPU cerca de su límite: puede bajar los FPS"; color: parent.tone; font.pixelSize: 11; elide: Text.ElideRight; font.family: "Segoe UI" }
                PanelButton { base: panelSurface.base; x: 278; y: 4; width: 118; height: 20; label: "Plan equilibrado"; tone: parent.tone; action: "BALANCED" }
            }
            Text {
                visible: !panelSurface.quick.cpuHot && !!panelSurface.quick.note
                x: 592; y: 101; width: 394; text: panelSurface.quick.note || ""; color: panelSurface.muted; font.pixelSize: 11; elide: Text.ElideRight; font.family: "Segoe UI"
            }
            // Acciones rápidas.
            Text { x: 590; y: 130; text: "Acciones rápidas"; color: panelSurface.muted; font.pixelSize: 11; font.family: "Segoe UI" }
            PanelButton {
                base: panelSurface.base; x: 588; y: 148; width: 196; height: 28; action: "RAM"
                readonly property string ramState: panelSurface.quick.ramState || ""
                tone: ramState === "error" ? panelSurface.danger : panelSurface.teal
                on: ramState === "running" || ramState === "done"
                label: ramState === "running" ? "Liberando RAM…" : ramState === "done" ? "RAM liberada" : ramState === "error" ? "Requiere permisos" : "Liberar RAM"
                extra: ramState === "done" ? (panelSurface.quick.ramFreed || "") : ""
            }
            PanelButton { base: panelSurface.base; tone: panelSurface.accent;
                x: 792; y: 148; width: 196; height: 28; action: "UPDATES"; on: !!panelSurface.quick.updatesPaused
                label: panelSurface.quick.updatesPaused ? "Actualizaciones en pausa" : panelSurface.quick.canPauseUpdates ? "Pausar actualizaciones" : "Pausar act. (permisos)"
            }
            PanelButton { base: panelSurface.base; tone: panelSurface.accent; x: 588; y: 182; width: 196; height: 28; action: "PRIORITY"; on: !!panelSurface.quick.priorityHigh
                          label: panelSurface.quick.priorityHigh ? "Prioridad alta activa" : "Prioridad alta al juego" }
            PanelButton { base: panelSurface.base; tone: panelSurface.accent; x: 792; y: 182; width: 196; height: 28; label: "Abrir CorePulse"; action: "OPEN" }
            // Energía.
            Text { x: 590; y: 218; text: "Energía · Windows"; color: panelSurface.muted; font.pixelSize: 11; font.family: "Segoe UI" }
            Repeater {
                model: (win.info.plans || []).slice(0, 3)
                delegate: PanelButton { base: panelSurface.base; tone: panelSurface.accent;
                    required property var modelData
                    required property int index
                    x: 588 + index * 136; y: 236; width: 128; height: 28
                    label: modelData.name; on: !!modelData.active; action: "APPLY"; value: modelData.guid
                }
            }
            Text { x: 592; y: 242; visible: (win.info.plans || []).length === 0; text: "Cargando planes..."; color: panelSurface.muted; font.pixelSize: 11; font.family: "Segoe UI" }
        }
    }
}
