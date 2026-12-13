import QtQuick
import QtQuick.Controls
import QtQuick.Effects

Item {
    id: page
    signal goBack()

    readonly property var sessionState: gameSessions.data || ({})
    readonly property var selected: sessionState.detail || ({})
    readonly property var activeGame: sessionState.activeGame || ({active:false, name:"", source:"", artUrl:"", artKind:"", session:"N/A", state:"N/A"})
    readonly property var library: sessionState.library || []
    readonly property string gameFilter: sessionState.gameFilter || ""
    property bool showAllSessions: false
    onGameFilterChanged: showAllSessions = false
    readonly property string activeKey: sessionState.activeKey || ""
    readonly property var filteredGame: {
        for (let i = 0; i < library.length; ++i) if (library[i].game_key === gameFilter) return library[i]
        return ({})
    }
    readonly property string filteredName: filteredGame.name || ""
    // REBUILD 214: al tocar un juego se abre su vista propia (no se despliega abajo).
    readonly property bool gameView: !!gameFilter && !!filteredGame.game_key
    onGameViewChanged: scroller.contentY = 0
    function openGame(key) { gameSessions.selectGame(key) }
    function closeGame() { if (gameFilter) gameSessions.selectGame("") }
    readonly property var colors: themeManager.palette
    readonly property color ink: colors.ink
    readonly property color muted: colors.muted
    readonly property color edge: colors.panelBorder
    readonly property color accent: colors.cyan
    readonly property color panel: colors.panel
    readonly property color raised: colors.panelRaised
    // REBUILD 214: fondo opaco de las portadas grandes. panelRaised es semitransparente y el
    // fundido de la portada no tapaba la imagen; mezclado sobre el panel queda igual a la vista.
    readonly property color solidBanner: {
        const top = Qt.tint(page.panel, Qt.alpha(page.accent, 0.05))
        const base = Qt.tint(colors.bgMid || "#141826", page.raised)
        const a = top.a
        return Qt.rgba(top.r * a + base.r * (1 - a), top.g * a + base.g * (1 - a), top.b * a + base.b * (1 - a), 1)
    }

    function value(number, suffix, digits) {
        return typeof number === "number" && isFinite(number) ? Number(number).toFixed(digits || 0) + suffix : "N/A"
    }
    function hasUnavailableFps(sessions) {
        for (let i = 0; i < sessions.length; ++i) {
            const row = sessions[i]
            if (typeof row.averageFps !== "number" || !isFinite(row.averageFps) ||
                    typeof row.low_1 !== "number" || !isFinite(row.low_1)) return true
        }
        return false
    }
    function timeLabel(seconds) {
        if (typeof seconds !== "number" || !isFinite(seconds)) return "N/A"
        return new Date(seconds * 1000).toLocaleString(Qt.locale("es_CL"), "dd/MM/yyyy hh:mm")
    }
    // ---- Gráfico de la partida (REBUILD 214)
    property string chartMetric: "fps"
    property var hoverPoint: null
    property string hoverLabel: ""
    readonly property var chartMetrics: [
        {key:"fps", label:"FPS", suffix:" FPS", color:colors.cyan},
        {key:"cpu_temp", label:"Temp. CPU", suffix:" °C", color:"#F28B6B"},
        {key:"gpu_temp", label:"Temp. GPU", suffix:" °C", color:"#F2B35E"},
        {key:"cpu", label:"Uso CPU", suffix:" %", color:"#8FA8FF"},
        {key:"gpu", label:"Uso GPU", suffix:" %", color:"#B88CFF"},
        {key:"ram", label:"RAM", suffix:" %", color:"#5ED6A6"}
    ]
    // Se recalcula solo cuando cambian la partida, sus datos o la métrica; no con cada
    // actualización de la app ni al mover el mouse.
    property var chartSeries: ({points: [], events: [], ceiling: 60, first: 0, last: 1, color: colors.cyan, suffix: " FPS", label: "FPS"})
    readonly property string chartKey: (selected.id || 0) + ":" + (selected.last_seen || 0) + ":" + (selected.events || []).length + ":" + chartMetric
    onChartKeyChanged: rebuildChart()
    function rebuildChart() {
        const metric = chartMetrics.find(m => m.key === chartMetric) || chartMetrics[0]
        const samples = selected.samples || []
        const points = []
        let ceiling = metric.suffix === " %" ? 100 : (metric.key === "fps" ? 60 : 90)
        for (const s of samples) {
            const v = s[metric.key]
            if (typeof v === "number" && isFinite(v) && typeof s.ts === "number") {
                points.push({ts: s.ts, v: v})
                if (metric.suffix !== " %") ceiling = Math.max(ceiling, v)
            }
        }
        if (metric.suffix !== " %") ceiling = Math.ceil(ceiling * 1.08)
        const first = points.length ? points[0].ts : 0
        const last = points.length ? points[points.length - 1].ts : 1
        const events = (selected.events || []).filter(e => typeof e.ts === "number" && e.ts >= first && e.ts <= last)
        chartSeries = {points: points, events: events, ceiling: ceiling, first: first, last: Math.max(last, first + 1),
                       color: metric.color, suffix: metric.suffix, label: metric.label}
        hoverPoint = null
        fpsChart.requestPaint()
    }
    function chartX(ts, w) { return (ts - chartSeries.first) / (chartSeries.last - chartSeries.first) * w }
    function chartY(v, h, ceiling) { return h - 8 - Math.max(0, v) / ceiling * (h - 24) }
    function eventColor(kind) {
        return kind === "thermal" ? "#F2994A" : (kind === "windows" ? "#B88CFF" : "#F2C94C")
    }
    function updateHover(mx, w) {
        const pts = chartSeries.points
        if (pts.length < 2) { hoverPoint = null; return }
        const ts = chartSeries.first + Math.max(0, Math.min(1, mx / w)) * (chartSeries.last - chartSeries.first)
        let lo = 0, hi = pts.length - 1
        while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (pts[mid].ts < ts) lo = mid; else hi = mid }
        const p = Math.abs(pts[lo].ts - ts) <= Math.abs(pts[hi].ts - ts) ? pts[lo] : pts[hi]
        if (hoverPoint && hoverPoint.ts === p.ts) return
        hoverPoint = p
        const minute = Math.floor((p.ts - chartSeries.first) / 60)
        const second = Math.floor((p.ts - chartSeries.first) % 60)
        let label = "Minuto " + minute + ":" + (second < 10 ? "0" : "") + second + " · " + value(p.v, chartSeries.suffix, 1)
        // Incidencia a menos de 15 s de este punto.
        for (const ev of chartSeries.events) if (Math.abs(ev.ts - p.ts) <= 15) label += "\n" + ev.title
        hoverLabel = label
    }
    Component.onCompleted: { closeGame(); rebuildChart(); performanceHealth.startGameWatch("sessions-page") }
    Component.onDestruction: performanceHealth.stopGameWatch("sessions-page")

    component ActionButton: CorePulseButton {
        property string label: ""
        text: label
        implicitHeight: 38
        font.pixelSize: 12
    }

    FastFlickable {
        anchors.fill: parent
        id: scroller
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        contentWidth: width
        contentHeight: content.implicitHeight + 18

        Column {
            id: content
            width: scroller.width - 12
            spacing: 15

        Row {
            visible: page.gameView
            width: parent.width; height: 56; spacing: 14
            ActionButton { y: 9; label: "← Sesiones de juego"; onClicked: page.closeGame() }
            Column {
                width: Math.max(0, parent.width - 200); spacing: 3; y: 4
                Text { width: parent.width; text: page.filteredName; color: page.ink; font.pixelSize: 24; font.weight: Font.Bold; elide: Text.ElideRight }
                Text { width: parent.width; text: "Detalle del juego · partidas, FPS, gráficos e incidencias"; color: page.muted; font.pixelSize: 13; elide: Text.ElideRight }
            }
        }

        Row {
            visible: !page.gameView
            width: parent.width
            height: 56
            spacing: 14
            Glyph { width: 38; height: 38; y: 7; kind: "game_history"; ink: page.accent }
            Column {
                width: Math.max(0, parent.width - 38 - 14 * 3 - refreshHeaderButton.width - backHeaderButton.width)  // REBUILD 214: sin hueco a la derecha
                spacing: 3
                Text { width: parent.width; text: "Sesiones de juego"; color: page.ink; font.pixelSize: 26; font.weight: Font.Bold; elide: Text.ElideRight }
                Text { width: parent.width; text: "FPS reales, gráficos e incidencias de cada partida"; color: page.muted; font.pixelSize: 13; elide: Text.ElideRight }
            }
            HeaderAction { id: refreshHeaderButton; label: "Actualizar"; onActivated: gameSessions.refresh() }
            HeaderAction { id: backHeaderButton; label: "Volver"; onActivated: page.goBack() }
        }

        // REBUILD 214: medición de FPS y optimización, bajo el título y sobre la partida en curso.
        Row {
            visible: !page.gameView
            spacing: 12
            // REBUILD 224: estado de FPS dentro del botón compartido; conserva
            // la indicación de encendido y la misma acción sin estilos paralelos.
            CorePulseButton {
                id: fpsSwitch
                readonly property bool on: !!sessionState.backgroundFps
                text: "Medir FPS"
                selected: on
                showToggle: true
                implicitHeight: 38
                font.pixelSize: 12
                onClicked: gameSessions.setBackgroundFps(!on)
            }
            ActionButton {
                id: boostButton
                anchors.verticalCenter: parent.verticalCenter
                label: gameBoost.enabled ? "Desactivar optimización" : "Activar optimización"
                selected: gameBoost.enabled
                onClicked: gameBoost.setEnabled(!gameBoost.enabled)
            }
        }

        Rectangle {
            visible: !!sessionState.backgroundFps && !page.gameView
            width: parent.width; height: visible ? Math.max(38, fpsStatus.implicitHeight + 16) : 0; radius: 10
            color: Qt.alpha(page.accent, 0.08); border.color: Qt.alpha(page.accent, 0.35)
            Text {
                id: fpsStatus
                anchors.left: parent.left; anchors.right: permissionButton.left; anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 12; anchors.rightMargin: 10
                wrapMode: Text.WordWrap; color: page.muted; font.pixelSize: 12
                text: sessionState.backgroundFpsStatus || "Medición activa: en cada partida se registran FPS y 1 % low aunque el overlay esté oculto."
            }
            ActionButton {
                id: permissionButton
                visible: !!sessionState.backgroundFpsPermission
                width: visible ? implicitWidth : 0; implicitHeight: 30
                anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                label: "Dar permiso"
                onClicked: overlayController.allowFpsWithoutAdmin()
            }
        }

        GlassPanel {
            id: activeSessionCard
            visible: !page.gameView
            width: parent.width; height: 224; radius: 16; clip: true
            Column {
                anchors.fill: parent; anchors.margins: 12; spacing: 9
                Row {
                    width: parent.width; height: 49; spacing: 6
                    Column {
                        width: parent.width * 0.52; spacing: 3
                        Text { text: page.activeGame.active ? "PARTIDA EN CURSO" : "SIN PARTIDA ACTIVA"; color: page.accent; font.pixelSize: 10; font.weight: Font.Bold }
                        Text { text: page.activeGame.active ? (page.activeGame.name || sessionState.activeName) : "El historial se guarda automáticamente"; color: page.ink; font.pixelSize: 15; font.weight: Font.DemiBold; elide: Text.ElideRight; width: parent.width }
                    }
                    Rectangle { width: 1; height: 38; color: page.edge }
                    Column {
                        width: parent.width * 0.18; spacing: 3
                        Text { text: "PARTIDAS"; color: page.muted; font.pixelSize: 9; font.weight: Font.Bold }
                        Text { text: (sessionState.sessions || []).length; color: page.ink; font.pixelSize: 18; font.weight: Font.Bold }
                    }
                    Column {
                        width: parent.width * 0.22; spacing: 3
                        Text { text: "PLAN"; color: page.muted; font.pixelSize: 9; font.weight: Font.Bold }
                        Text { text: sessionState.autoPowerStatus || "ESPERANDO"; color: page.ink; font.pixelSize: 13; font.weight: Font.DemiBold; elide: Text.ElideRight; width: parent.width }
                    }
                }
                Rectangle {
                    id: activeGameArtwork
                    width: parent.width; height: 142; radius: 12
                    color: page.activeGame.active ? page.solidBanner : 'transparent'; clip: true
                    layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software; layer.smooth: true  // sin GPU queda el recorte rectangular
                        // REBUILD 214: recorte con esquinas redondeadas (clip solo recorta en rectángulo).
                        layer.effect: MultiEffect { maskEnabled: true; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0; maskSource: activeMask }
                    Rectangle {
                        anchors.fill: parent; visible: page.activeGame.active && !activeGameCover.visible && !activeHero.visible
                        color: page.panel
                    }
                    Rectangle {
                        anchors.fill: parent; visible: page.activeGame.active && !activeGameCover.visible && !activeHero.visible
                        gradient: Gradient {
                            GradientStop { position: 0; color: Qt.alpha(page.ink, 0.035) }
                            GradientStop { position: 1; color: Qt.alpha(page.accent, 0.05) }
                        }
                    }
                    Image {
                        // REBUILD 214: imagen panorámica de Steam (library_hero) a todo el ancho.
                        id: activeHero
                        anchors.fill: parent
                        source: page.activeGame.active ? (page.activeGame.heroUrl || "") : ""
                        sourceSize.width: 1920
                        fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: true
                        visible: status === Image.Ready
                    }
                    // REBUILD 214: portada con su proporción real a la derecha, fundida con el fondo.
                    Image {
                        id: activeGameCover
                        readonly property real ratio: implicitHeight > 0 ? implicitWidth / implicitHeight : 16 / 9
                        anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                        width: Math.min(parent.width * 0.72, parent.height * ratio)
                        source: page.activeGame.active && page.activeGame.artKind === "cover" ? (page.activeGame.artUrl || "") : ""
                        sourceSize.width: 1280
                        fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: true
                        visible: status === Image.Ready && page.activeGame.artKind === "cover" && !activeHero.visible
                        // Funde el borde izquierdo de la portada con el fondo del tema.
                        Rectangle {
                            anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                            width: Math.min(parent.width * 0.45, 240)
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: activeGameArtwork.color }
                                GradientStop { position: 1; color: Qt.alpha(activeGameArtwork.color, 0) }
                            }
                        }
                    }
                    Rectangle {
                        anchors.fill: parent
                        visible: page.activeGame.active
                        gradient: Gradient {
                            GradientStop { position: 0; color: "#00000000" }
                            GradientStop { position: 1; color: "#C6000000" }
                        }
                    }
                    Image {
                        visible: page.activeGame.active && page.activeGame.artKind === "icon" && !activeGameCover.visible
                        source: page.activeGame.artUrl || ""
                        width: 66; height: 66; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 16
                        fillMode: Image.PreserveAspectFit; asynchronous: true
                    }
                    Glyph {
                        visible: !page.activeGame.active || (!activeGameCover.visible && !activeHero.visible && page.activeGame.artKind !== "icon")
                        width: 34; height: 34; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 19
                        kind: "game_history"; ink: Qt.alpha(page.ink, 0.70)
                    }
                    Column {
                        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                        anchors.margins: 14; spacing: 3
                        Text { text: page.activeGame.active ? (page.activeGame.name || sessionState.activeName) : "Esperando un juego"; color: "white"; font.pixelSize: 18; font.bold: true; width: parent.width; elide: Text.ElideRight }
                        Text { visible: !!page.activeGame.active; text: (page.activeGame.state || "En ejecución") + " · " + (page.activeGame.source || "Origen local") + " · " + (page.activeGame.session || "N/A"); color: "#E0E7EF"; font.pixelSize: 11; width: parent.width; elide: Text.ElideRight }
                        Text { visible: !page.activeGame.active; text: "Activa un juego para ver aquí su portada, sesión y estado actual."; color: page.muted; font.pixelSize: 11; width: parent.width; elide: Text.ElideRight }
                    }
                }
                // Máscara de esquinas redondeadas de «activeGameArtwork» (debe ser hermana, no hija).
                Rectangle { id: activeMask; width: activeGameArtwork.width; height: activeGameArtwork.height; radius: activeGameArtwork.radius; visible: false; layer.enabled: true }
            }
        }


        Rectangle {
            visible: !!sessionState.message
            width: parent.width; height: visible ? 36 : 0; radius: 9
            color: Qt.alpha(page.accent, 0.10)
            Text { anchors.fill: parent; anchors.margins: 9; verticalAlignment: Text.AlignVCenter; color: page.muted; text: sessionState.message || ""; font.pixelSize: 12; elide: Text.ElideRight }
        }

                Item {
                    width: parent.width; height: sessionBody.implicitHeight
                    Column {
                        id: sessionBody
                        width: parent.width; spacing: 14
                        // REBUILD 214: biblioteca por juego. Sale de las partidas ya guardadas
                        // (una consulta agrupada en caché); no mide ni descarga nada nuevo.
                        Item {
                            visible: page.library.length > 0 && !page.gameView
                            width: parent.width; height: visible ? libraryColumn.implicitHeight : 0
                            Column {
                                id: libraryColumn
                                width: parent.width; spacing: 10
                                Row {
                                    width: parent.width; height: 24
                                    Text { width: parent.width - 220; text: "Tus juegos"; color: page.ink; font.pixelSize: 17; font.weight: Font.Bold }
                                    Text { width: 220; horizontalAlignment: Text.AlignRight; text: page.library.length + (page.library.length === 1 ? " juego" : " juegos") + " · toca uno para filtrar"; color: page.muted; font.pixelSize: 11; anchors.verticalCenter: parent.verticalCenter }
                                }
                                // REBUILD 233: restaura la disposición de la captura de referencia.
                                // Se mantiene la cuadrícula alineada a la izquierda; nunca se centran
                                // las filas ni se agrandan las tarjetas para llenar un hueco.
                                // SOLO la imagen se recorta al centro, dentro del tamaño de la tarjeta.
                                Column {
                                    id: libraryFlow
                                    width: parent.width
                                    spacing: 12
                                    readonly property real cardSpacing: 12
                                    readonly property int columns: width >= 1530 ? 4 : (width >= 930 ? 3 : (width >= 620 ? 2 : 1))
                                    readonly property real cardWidth: Math.min(382, Math.max(0, (width - cardSpacing * (columns - 1)) / columns))
                                    readonly property real cardHeight: Math.min(212, Math.max(168, Math.round(cardWidth * 9 / 16)))
                                    Repeater {
                                        model: Math.ceil(page.library.length / libraryFlow.columns)
                                        delegate: Row {
                                            id: gameRow
                                            required property int index
                                            readonly property int rowIndex: index
                                            readonly property int itemCount: Math.min(libraryFlow.columns, page.library.length - rowIndex * libraryFlow.columns)
                                            width: itemCount * libraryFlow.cardWidth + Math.max(0, itemCount - 1) * libraryFlow.cardSpacing
                                            x: 0  // Como en la captura original: fila incompleta a la izquierda.
                                            spacing: libraryFlow.cardSpacing
                                            Repeater {
                                                model: page.library.slice(gameRow.rowIndex * libraryFlow.columns,
                                                                          (gameRow.rowIndex + 1) * libraryFlow.columns)
                                                delegate: Item {
                                                    id: cardSlot
                                                    required property var modelData
                                                    width: libraryFlow.cardWidth
                                                    height: libraryFlow.cardHeight
                                            Rectangle { id: cardMask; anchors.fill: parent; radius: 13; visible: false; layer.enabled: true }
                                        Rectangle {
                                            id: gameCard
                                            readonly property var modelData: cardSlot.modelData
                                            readonly property bool chosen: page.gameFilter === modelData.game_key
                                            anchors.fill: parent; radius: 13; clip: true
                                            color: page.panel
                                            layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software; layer.smooth: true  // sin GPU queda el recorte rectangular
                                                // REBUILD 214: recorte con esquinas redondeadas (clip solo recorta en rectángulo).
                                                layer.effect: MultiEffect { maskEnabled: true; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0; maskSource: cardMask }
                                            Image {
                                                id: cardCover
                                                anchors.fill: parent
                                                // La tarjeta mantiene su geometría. Solo la portada se
                                                // adapta a ella: encuadre central y sin deformaciones.
                                                // Un icono del .exe jamás se amplía como portada.
                                                source: gameCard.modelData.coverUrl || gameCard.modelData.heroUrl || ""
                                                sourceSize.width: 720
                                                fillMode: Image.PreserveAspectCrop
                                                horizontalAlignment: Image.AlignHCenter
                                                verticalAlignment: Image.AlignVCenter
                                                smooth: true
                                                asynchronous: true; cache: true
                                                visible: status === Image.Ready
                                            }
                                            Rectangle {
                                                anchors.fill: parent; visible: !cardCover.visible
                                                color: page.panel
                                            }
                                            Rectangle {
                                                anchors.fill: parent; visible: !cardCover.visible
                                                gradient: Gradient {
                                                    GradientStop { position: 0; color: Qt.alpha(page.ink, 0.03) }
                                                    GradientStop { position: 1; color: Qt.alpha(page.accent, 0.05) }
                                                }
                                            }
                                            Image {
                                                id: cardIconFallback
                                                source: gameCard.modelData.iconUrl || ""
                                                anchors.centerIn: parent
                                                width: Math.min(58, parent.width * 0.20)
                                                height: width
                                                sourceSize.width: 96
                                                fillMode: Image.PreserveAspectFit
                                                asynchronous: true; cache: true
                                                visible: !cardCover.visible && status === Image.Ready
                                            }
                                            Glyph {
                                                anchors.centerIn: parent
                                                width: 34; height: 34
                                                kind: "game_history"
                                                ink: Qt.alpha(page.muted, 0.6)
                                                visible: !cardCover.visible && !cardIconFallback.visible
                                            }
                                            Rectangle {
                                                anchors.fill: parent
                                                gradient: Gradient {
                                                    GradientStop { position: 0.12; color: "#08000000" }
                                                    GradientStop { position: 0.44; color: "#50000000" }
                                                    GradientStop { position: 1; color: "#DF000000" }
                                                }
                                            }
                                            Rectangle {
                                                visible: page.activeKey === gameCard.modelData.game_key
                                                anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 10
                                                width: liveText.implicitWidth + 14; height: 20; radius: 10; color: "#D92E9E5B"
                                                Text { id: liveText; anchors.centerIn: parent; text: "JUGANDO"; color: "white"; font.pixelSize: 9; font.bold: true }
                                            }
                                            Column {
                                                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                                                anchors.margins: 13; spacing: 4
                                                Text {
                                                    width: parent.width
                                                    text: gameCard.modelData.name || "Juego"
                                                    color: "white"; font.pixelSize: 15; font.bold: true
                                                    wrapMode: Text.WordWrap
                                                    maximumLineCount: 2
                                                    elide: Text.ElideRight
                                                }
                                                Text {
                                                    width: parent.width; elide: Text.ElideRight; color: "#E0E7EF"; font.pixelSize: 11
                                                    text: gameCard.modelData.sessions + (gameCard.modelData.sessions === 1 ? " partida" : " partidas") + " · " + gameCard.modelData.playedLabel + " · última " + gameCard.modelData.lastLabel.split(" ")[0]
                                                }
                                                Row {
                                                    spacing: 10
                                                    width: parent.width
                                                    Text { text: page.value(gameCard.modelData.averageFps, " FPS", 1); color: "#7FE3F0"; font.pixelSize: 14; font.bold: true }
                                                    Text {
                                                        width: Math.max(0, parent.width - x)
                                                        elide: Text.ElideRight
                                                        visible: !!gameCard.modelData.best
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        text: gameCard.modelData.best ? "mejor " + page.value(gameCard.modelData.best.fps, "", 0) + " · peor " + page.value(gameCard.modelData.worst.fps, "", 0) : ""
                                                        color: "#C9D3DE"; font.pixelSize: 10
                                                    }
                                                }
                                                Text {
                                                    width: parent.width; elide: Text.ElideRight; font.pixelSize: 10
                                                    text: (gameCard.modelData.trend === "up" ? "▲ " : gameCard.modelData.trend === "down" ? "▼ " : gameCard.modelData.trend === "same" ? "● " : "") + gameCard.modelData.trendLabel
                                                    color: gameCard.modelData.trend === "up" ? "#6EE7A0" : gameCard.modelData.trend === "down" ? "#F7A072" : "#AEB8C4"
                                                }
                                            }
                                            MouseArea {
                                                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                onClicked: page.openGame(gameCard.modelData.game_key)
                                            }
                                        }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        // REBUILD 214: detalle del juego elegido. Usa el resumen de la biblioteca
                        // y las partidas ya filtradas; no hace consultas nuevas.
                        GlassPanel {
                            id: gameDetailPanel
                            visible: !!page.gameFilter && !!page.filteredGame.game_key
                            width: parent.width; height: visible ? gameDetailColumn.implicitHeight + 28 : 0; radius: 15; clip: true
                            Column {
                                id: gameDetailColumn
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 14
                                spacing: 12
                                Rectangle {
                                    // REBUILD 214: la portada se muestra con su proporción real a la derecha
                                    // (antes se recortaba a una franja de 120 px y cortaba logos como el del LoL).
                                    id: detailBanner
                                    width: parent.width; height: 190; radius: 11; clip: true
                                    color: page.solidBanner
                                    layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software; layer.smooth: true  // sin GPU queda el recorte rectangular
                                        // REBUILD 214: recorte con esquinas redondeadas (clip solo recorta en rectángulo).
                                        layer.effect: MultiEffect { maskEnabled: true; maskThresholdMin: 0.5; maskSpreadAtMin: 1.0; maskSource: detailMask }
                                    Rectangle {
                                        anchors.fill: parent; visible: !detailCover.visible && !detailHero.visible
                                        gradient: Gradient {
                                            GradientStop { position: 0; color: Qt.alpha(page.accent, 0.22) }
                                            GradientStop { position: 1; color: page.raised }
                                        }
                                    }
                                    Image {
                                        // REBUILD 214: imagen panorámica de Steam (library_hero) a todo el ancho.
                                        id: detailHero
                                        anchors.fill: parent
                                        source: page.filteredGame.heroUrl || page.filteredGame.coverUrl || ""
                                        sourceSize.width: 1920
                                        fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: true
                                        visible: status === Image.Ready
                                    }
                                    Image {
                                        id: detailCover
                                        readonly property real ratio: implicitHeight > 0 ? implicitWidth / implicitHeight : 16 / 9
                                        anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                                        width: Math.min(parent.width * 0.72, parent.height * ratio)
                                        source: page.filteredGame.coverUrl || page.filteredGame.heroUrl || ""; sourceSize.width: 1280
                                        fillMode: Image.PreserveAspectCrop; asynchronous: true; visible: status === Image.Ready && !detailHero.visible
                                        // Funde el borde izquierdo de la portada con el fondo del tema.
                                        Rectangle {
                                            anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                                            width: Math.min(parent.width * 0.45, 260)
                                            gradient: Gradient {
                                                orientation: Gradient.Horizontal
                                                GradientStop { position: 0; color: detailBanner.color }
                                                GradientStop { position: 1; color: Qt.alpha(detailBanner.color, 0) }
                                            }
                                        }
                                    }
                                    Image {
                                        source: page.filteredGame.iconUrl || ""
                                        width: 80; height: 80
                                        anchors.centerIn: parent
                                        fillMode: Image.PreserveAspectFit
                                        asynchronous: true
                                        visible: !detailHero.visible && !detailCover.visible && status === Image.Ready
                                    }
                                    Rectangle {
                                        anchors.fill: parent
                                        gradient: Gradient {
                                            orientation: Gradient.Horizontal
                                            GradientStop { position: 0; color: "#A6000000" }
                                            GradientStop { position: 0.52; color: "#05000000" }
                                        }
                                    }
                                    Column {
                                        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; anchors.leftMargin: 18; spacing: 4
                                        Text { text: page.filteredGame.name || ""; color: "white"; font.pixelSize: 22; font.bold: true }
                                        Text { text: (page.filteredGame.source || "Origen local") + " · " + page.filteredGame.sessions + (page.filteredGame.sessions === 1 ? " partida" : " partidas") + " · " + page.filteredGame.playedLabel + " jugados"; color: "#E0E7EF"; font.pixelSize: 12 }
                                        Text {
                                            text: page.filteredGame.trendLabel || ""; font.pixelSize: 12
                                            color: page.filteredGame.trend === "up" ? "#6EE7A0" : page.filteredGame.trend === "down" ? "#F7A072" : "#C9D3DE"
                                        }
                                    }
                                }
                                // Máscara de esquinas redondeadas de «detailBanner» (debe ser hermana, no hija).
                                Rectangle { id: detailMask; width: detailBanner.width; height: detailBanner.height; radius: detailBanner.radius; visible: false; layer.enabled: true }
                                Flow {
                                    width: parent.width; spacing: 10
                                    Repeater {
                                        model: [
                                            {t:"FPS medios", v: page.value(page.filteredGame.averageFps, " FPS", 1), s:"todas las partidas", accent:true},
                                            {t:"1 % low medio", v: page.value(page.filteredGame.low_avg, " FPS", 1), s:"momentos más lentos"},
                                            {t:"Mejor partida", v: page.filteredGame.best ? page.value(page.filteredGame.best.fps, " FPS", 1) : "N/A", s: page.filteredGame.best ? page.filteredGame.best.label : "desde 2 partidas"},
                                            {t:"Peor partida", v: page.filteredGame.worst ? page.value(page.filteredGame.worst.fps, " FPS", 1) : "N/A", s: page.filteredGame.worst ? page.filteredGame.worst.label : "desde 2 partidas"},
                                            {t:"CPU máxima", v: page.value(page.filteredGame.cpu_peak, " °C", 1), s:"temperatura registrada"},
                                            {t:"GPU máxima", v: page.value(page.filteredGame.gpu_peak, " °C", 1), s:"temperatura registrada"}
                                        ]
                                        delegate: Rectangle {
                                            required property var modelData
                                            width: (gameDetailColumn.width - 10 * 5) / 6; height: 72; radius: 10
                                            color: page.raised; border.color: page.edge
                                            Column {
                                                anchors.fill: parent; anchors.margins: 10; spacing: 3
                                                Text { text: modelData.t; color: page.muted; font.pixelSize: 10; font.weight: Font.Bold }
                                                Text { text: modelData.v; color: modelData.accent ? page.accent : page.ink; font.pixelSize: 17; font.bold: true; elide: Text.ElideRight; width: parent.width }
                                                Text { text: modelData.s; color: page.muted; font.pixelSize: 10; elide: Text.ElideRight; width: parent.width }
                                            }
                                        }
                                    }
                                }
                                Text { text: "FPS medios por partida · barras claras: 1 % low"; color: page.muted; font.pixelSize: 11 }
                                Canvas {
                                    id: gameFpsChart
                                    width: parent.width; height: 110
                                    // Partidas del juego en orden cronológico (como mucho 30, ya cargadas).
                                    readonly property var rows: (sessionState.sessions || []).slice().reverse()
                                    readonly property string key: page.gameFilter + ":" + rows.length + ":" + (rows.length ? rows[rows.length - 1].id : 0)
                                    onKeyChanged: requestPaint()
                                    onWidthChanged: requestPaint()
                                    onPaint: {
                                        const ctx = getContext("2d")
                                        ctx.clearRect(0, 0, width, height)
                                        const data = rows.filter(r => typeof r.averageFps === "number" && isFinite(r.averageFps))
                                        ctx.strokeStyle = Qt.alpha(page.edge, 0.85); ctx.lineWidth = 1
                                        ctx.beginPath(); ctx.moveTo(0, height - 16); ctx.lineTo(width, height - 16); ctx.stroke()
                                        ctx.fillStyle = page.muted; ctx.font = "10px 'Segoe UI'"
                                        if (!data.length) { ctx.fillText("N/A · todavía no hay partidas con FPS verificables", 8, height / 2); return }
                                        let top = 60
                                        for (const r of data) top = Math.max(top, r.averageFps)
                                        top *= 1.12
                                        const slot = width / data.length, bar = Math.max(6, Math.min(46, slot * 0.6))
                                        for (let i = 0; i < data.length; ++i) {
                                            const r = data[i], x = i * slot + (slot - bar) / 2
                                            const h = r.averageFps / top * (height - 30)
                                            ctx.fillStyle = page.accent
                                            ctx.fillRect(x, height - 16 - h, bar, h)
                                            if (typeof r.low_1 === "number" && isFinite(r.low_1)) {
                                                const lh = r.low_1 / top * (height - 30)
                                                ctx.fillStyle = Qt.alpha("#FFFFFF", 0.35)
                                                ctx.fillRect(x, height - 16 - lh, bar, lh)
                                            }
                                            ctx.fillStyle = page.ink
                                            if (slot > 34) ctx.fillText(Math.round(r.averageFps), x, height - 20 - h)
                                            ctx.fillStyle = page.muted
                                            if (slot > 52) ctx.fillText((r.startedLabel || "").slice(0, 5), x, height - 3)
                                        }
                                    }
                                }
                                Text {
                                    visible: typeof page.filteredGame.averageFps !== "number"
                                    width: parent.width; wrapMode: Text.WordWrap; color: page.muted; font.pixelSize: 11
                                    text: "N/A en FPS: las partidas se guardaron sin fotogramas verificables. Los FPS se miden mientras el overlay o la captura de fotogramas de Windows están activos durante el juego."
                                }
                                Text { text: "La partida más reciente de este juego se muestra abajo, con su gráfico e incidencias."; color: page.muted; font.pixelSize: 11 }
                            }
                        }
                        // REBUILD 214: el historial y el detalle se abren al tocar un juego.
                        Text {
                            visible: page.library.length > 0 && !page.gameFilter
                            width: parent.width; wrapMode: Text.WordWrap
                            text: "Toca la tarjeta de un juego para ver sus partidas, FPS, gráfico e incidencias."
                            color: page.muted; font.pixelSize: 12
                        }
                        Text { visible: !(sessionState.sessions || []).length; text: "Abre un juego para comenzar a registrar la primera sesión."; color: page.muted; font.pixelSize: 14 }
                        Column {
                            id: historySection
                            width: parent.width; spacing: 14
                            visible: !!page.gameFilter
                            height: visible ? implicitHeight : 0
                            Rectangle {
                                width: parent.width; height: 40; radius: 9; color: page.raised
                                Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 14; color: page.ink; text: page.gameFilter ? "Partidas de " + page.filteredName : "Historial de partidas"; font.pixelSize: 15; font.weight: Font.DemiBold; width: parent.width - 300; elide: Text.ElideRight }
                                Text { visible: !page.gameFilter; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 14; color: page.muted; text: "Guardado local · hasta 100 partidas"; font.pixelSize: 12 }
                                ActionButton {
                                    visible: !!page.gameFilter
                                    implicitHeight: 30
                                    anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 6
                                    label: "Ver todos los juegos"
                                    onClicked: gameSessions.selectGame("")
                                }
                            }
                            Text {
                                visible: page.hasUnavailableFps(sessionState.sessions || [])
                                width: parent.width
                                wrapMode: Text.WordWrap
                                text: "N/A significa que faltaron fotogramas verificables; no indica 0 FPS. El 1 % low necesita al menos 300 fotogramas."
                                color: page.muted
                                font.pixelSize: 12
                            }
                            Repeater {
                                // REBUILD 214: 6 partidas a la vista; el resto bajo demanda.
                                model: page.showAllSessions ? (sessionState.sessions || []) : (sessionState.sessions || []).slice(0, 6)
                                delegate: Rectangle {
                                    required property var modelData
                                    width: sessionBody.width; height: 69; radius: 12
                                    color: page.selected.id === modelData.id ? Qt.alpha(page.accent, 0.14) : page.panel
                                    border.color: page.selected.id === modelData.id ? page.accent : page.edge
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: gameSessions.selectSession(modelData.id) }
                                    Row {
                                        anchors.fill: parent; anchors.margins: 14; spacing: 17
                                        Column {
                                            width: Math.max(220, parent.width * 0.50); spacing: 5
                                            Row {
                                                width: parent.width
                                                spacing: 10
                                                Image {
                                                    id: gameIcon
                                                    width: 22; height: 22
                                                    source: modelData.iconUrl || ""
                                                    fillMode: Image.PreserveAspectFit
                                                    asynchronous: true
                                                    smooth: true
                                                    visible: status === Image.Ready && !!source
                                                }
                                                Rectangle {
                                                    width: 22; height: 22; radius: 6
                                                    visible: !gameIcon.visible
                                                    color: Qt.alpha(page.accent, 0.14)
                                                    border.color: Qt.alpha(page.accent, 0.35)
                                                    Glyph { anchors.centerIn: parent; width: 14; height: 14; kind: "gamepad"; ink: page.accent }
                                                }
                                                Text {
                                                    width: parent.width - x
                                                    text: modelData.name
                                                    color: page.ink
                                                    font.pixelSize: 15
                                                    font.weight: Font.DemiBold
                                                    elide: Text.ElideRight
                                                    verticalAlignment: Text.AlignVCenter
                                                }
                                            }
                                            Text { text: modelData.startedLabel + "  ·  " + modelData.duration + "  ·  " + modelData.source; color: page.muted; font.pixelSize: 12 }
                                        }
                                        Text { width: 118; text: page.value(modelData.averageFps, " FPS", 1); color: page.accent; font.pixelSize: 17; font.weight: Font.Bold }
                                        Text { width: 125; text: "1 % low  " + page.value(modelData.low_1, "", 1); color: page.ink; font.pixelSize: 13 }
                                    }
                                }
                            }
                            ActionButton {
                                visible: (sessionState.sessions || []).length > 6
                                label: page.showAllSessions ? "Mostrar solo las 6 más recientes" : "Ver las " + (sessionState.sessions || []).length + " partidas"
                                onClicked: page.showAllSessions = !page.showAllSessions
                            }
                            GlassPanel {
                                visible: !!page.selected.id
                                width: parent.width; height: visible ? 372 : 0; radius: 15
                                Column {
                                    anchors.fill: parent; anchors.margins: 18; spacing: 12
                                    Row {
                                        width: parent.width; height: 39; spacing: 9
                                        Text { width: Math.max(160, parent.width - 270); text: page.selected.name || ""; color: page.ink; font.pixelSize: 18; font.weight: Font.Bold; elide: Text.ElideRight }
                                        ActionButton { width: 120; label: "Informe PDF"; enabled: !!page.selected.id; onClicked: gameSessions.exportPdf(page.selected.id) }
                                        ActionButton { width: 115; label: "Abrir PDF"; enabled: !!sessionState.pdfPath; onClicked: gameSessions.openLastPdf() }
                                    }
                                    Row {
                                        spacing: 28
                                        Text { text: "FPS medios  " + page.value(page.selected.averageFps, "", 1); color: page.accent; font.pixelSize: 14 }
                                        Text { text: "1 % low  " + page.value(page.selected.low_1, "", 1); color: page.ink; font.pixelSize: 14 }
                                        Text { text: "CPU máx.  " + page.value(page.selected.cpu_peak, " °C", 1); color: page.ink; font.pixelSize: 14 }
                                        Text { text: "GPU máx.  " + page.value(page.selected.gpu_peak, " °C", 1); color: page.ink; font.pixelSize: 14 }
                                    }
                                    // REBUILD 214: misma serie guardada cada 5 s; solo cambia qué se dibuja.
                                    Row {
                                        width: parent.width; height: 30; spacing: 6
                                        Repeater {
                                            model: page.chartMetrics
                                            delegate: Rectangle {
                                                required property var modelData
                                                readonly property bool on: page.chartMetric === modelData.key
                                                width: metricText.implicitWidth + 20; height: 28; radius: 8
                                                color: on ? Qt.alpha(page.accent, 0.16) : "transparent"
                                                border.width: 1; border.color: on ? page.accent : page.edge
                                                Text { id: metricText; anchors.centerIn: parent; text: modelData.label; color: parent.on ? page.accent : page.muted; font.pixelSize: 12; font.weight: Font.DemiBold }
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.chartMetric = modelData.key }
                                            }
                                        }
                                    }
                                    Item {
                                        width: parent.width; height: 150
                                        Canvas {
                                            id: fpsChart
                                            anchors.fill: parent
                                            onWidthChanged: requestPaint()
                                            onPaint: {
                                                const ctx = getContext("2d")
                                                ctx.clearRect(0, 0, width, height)
                                                ctx.strokeStyle = Qt.alpha(page.edge, 0.85)
                                                ctx.lineWidth = 1
                                                for (let y of [16, 58, 100, 142]) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(width,y); ctx.stroke() }
                                                const series = page.chartSeries
                                                if (series.points.length < 2) return
                                                // Incidencias en su minuto real de la partida.
                                                for (const ev of series.events) {
                                                    const x = page.chartX(ev.ts, width)
                                                    ctx.strokeStyle = Qt.alpha(page.eventColor(ev.kind), 0.75)
                                                    ctx.setLineDash([3, 3]); ctx.lineWidth = 1
                                                    ctx.beginPath(); ctx.moveTo(x, 8); ctx.lineTo(x, height); ctx.stroke()
                                                    ctx.setLineDash([])
                                                    ctx.fillStyle = page.eventColor(ev.kind)
                                                    ctx.beginPath(); ctx.moveTo(x - 5, 0); ctx.lineTo(x + 5, 0); ctx.lineTo(x, 8); ctx.closePath(); ctx.fill()
                                                }
                                                // Como mucho un punto por píxel: con partidas largas se dibuja lo justo.
                                                const step = Math.max(1, Math.ceil(series.points.length / Math.max(1, width)))
                                                ctx.strokeStyle = series.color
                                                ctx.lineWidth = 2.2
                                                ctx.beginPath()
                                                let started = false
                                                for (let i = 0; i < series.points.length; i += step) {
                                                    const p = series.points[i]
                                                    const x = page.chartX(p.ts, width)
                                                    const y = page.chartY(p.v, height, series.ceiling)
                                                    if (started) ctx.lineTo(x, y); else { ctx.moveTo(x, y); started = true }
                                                }
                                                ctx.stroke()
                                            }
                                        }
                                        Text { x: 4; y: 2; text: page.value(page.chartSeries.ceiling, page.chartSeries.suffix, 0); color: page.muted; font.pixelSize: 9; visible: page.chartSeries.points.length > 1 }
                                        Text {
                                            anchors.centerIn: parent; visible: page.chartSeries.points.length < 2
                                            text: "N/A · no hay lecturas de " + page.chartSeries.label.toLowerCase() + " en esta partida"
                                            color: page.muted; font.pixelSize: 12
                                        }
                                        // Lectura al pasar el mouse: solo se mueven una línea y una etiqueta.
                                        Rectangle {
                                            id: hoverLine
                                            visible: chartHover.containsMouse && page.hoverPoint !== null
                                            width: 1; height: parent.height; color: Qt.alpha(page.ink, 0.5)
                                            x: page.hoverPoint ? page.chartX(page.hoverPoint.ts, parent.width) : 0
                                        }
                                        Rectangle {
                                            visible: hoverLine.visible
                                            width: hoverText.implicitWidth + 16; height: hoverText.implicitHeight + 10; radius: 7
                                            color: page.raised; border.color: page.edge
                                            x: Math.min(parent.width - width, Math.max(0, hoverLine.x + 8))
                                            y: 10
                                            Text {
                                                id: hoverText; anchors.centerIn: parent
                                                text: page.hoverLabel; color: page.ink; font.pixelSize: 11; lineHeight: 1.15
                                            }
                                        }
                                        MouseArea {
                                            id: chartHover
                                            anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
                                            onPositionChanged: (mouse) => page.updateHover(mouse.x, width)
                                        }
                                    }
                                    Row {
                                        spacing: 14
                                        visible: (page.selected.events || []).length > 0
                                        Text { text: "Incidencias:"; color: page.muted; font.pixelSize: 11 }
                                        Text { text: "▼ Rendimiento"; color: page.eventColor("fps"); font.pixelSize: 11 }
                                        Text { text: "▼ Temperatura"; color: page.eventColor("thermal"); font.pixelSize: 11 }
                                        Text { text: "▼ Windows"; color: page.eventColor("windows"); font.pixelSize: 11 }
                                        Text { text: "· pasa el mouse para ver el detalle"; color: page.muted; font.pixelSize: 11 }
                                    }
                                    Text { text: "" + (page.selected.fps_count || 0) + " lecturas FPS  ·  " + (page.selected.frame_count || 0) + " fotogramas ETW  ·  " + (page.selected.events || []).length + " incidencias"; color: page.muted; font.pixelSize: 12 }
                                }
                            }
                            // REBUILD 214: incidencias de la partida (antes en su propia pestaña).
                            Text {
                                visible: !!page.selected.id
                                text: (page.selected.events || []).length ? "Incidencias de esta partida" : "No se registraron incidencias verificables en esta partida."
                                color: (page.selected.events || []).length ? page.ink : page.muted
                                font.pixelSize: (page.selected.events || []).length ? 15 : 12
                                font.weight: Font.DemiBold
                            }
                            Repeater {
                                model: page.selected.events || []
                                delegate: Rectangle {
                                    required property var modelData
                                    width: parent.width; height: eventText.implicitHeight + 18; radius: 10
                                    color: page.panel; border.color: page.edge
                                    Rectangle { x: 0; y: 8; width: 3; height: parent.height - 16; radius: 2; color: page.eventColor(modelData.kind) }
                                    Column {
                                        id: eventText
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                        anchors.leftMargin: 14; anchors.rightMargin: 12; spacing: 3
                                        Row {
                                            spacing: 12
                                            Text { text: modelData.title; color: page.ink; font.pixelSize: 13; font.weight: Font.DemiBold }
                                            Text { text: page.timeLabel(modelData.ts); color: page.muted; font.pixelSize: 11 }
                                        }
                                        Text { width: parent.width; text: modelData.detail; color: page.muted; font.pixelSize: 12; wrapMode: Text.WordWrap }
                                    }
                                }
                            }
                            Text { width: parent.width; wrapMode: Text.WordWrap; text: "Una incidencia cercana a una caída coincide en el tiempo, pero no confirma la causa."; color: page.muted; font.pixelSize: 12 }
                        }
                    }
                }

            }
        ThinScroll {
            target: scroller
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.right: parent.right
        }
    }
}


