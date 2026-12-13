import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    signal goBack()
    property string section: "alerts"
    readonly property var theme: themeManager.palette
    readonly property var info: monitoringInsights && monitoringInsights.data ? monitoringInsights.data : ({samples:[], events:[], active:[], lastUpdate:"N/A", status:"N/A"})
    readonly property var samples: info.samples || []
    readonly property var comparisonSamples: info.comparisonSamples || []
    readonly property var sessions: info.sessions || []
    readonly property var selectedSession: info.selectedSession || ({})
    readonly property var comparisonSession: info.comparisonSession || ({})
    // Tendencias dibuja exclusivamente muestras verificables persistidas cada 30 s.
    // No se añade un tramo de telemetría por segundo ni se rellenan valores N/A.
    readonly property var active: info.active || []
    readonly property var events: info.events || []
    // REBUILD 214: estado de la alerta en español (antes «CRITICAL», «ATTENTION»…).
    function stateLabel(state) {
        const labels = {critical: "CRÍTICA", attention: "ATENCIÓN", resolved: "RESUELTA", ok: "CORRECTA"}
        return labels[String(state || "").toLowerCase()] || "SIN DATOS"
    }
    readonly property string title: section === "trends" ? "Tendencias" : section === "alert_history" ? "Historial de alertas" : "Alertas técnicas"
    // REBUILD 219: las cuatro curvas vuelven a verse juntas con la misma escala.
    // Tocar una leyenda RESALTA esa métrica, no oculta las demás.
    property string focusedTrend: "all"
    onFocusedTrendChanged: if (trendCanvas) trendCanvas.requestPaint()
    onSectionChanged: if (section === "trends" && trendCanvas) trendCanvas.requestPaint()
    readonly property var trendOptions: [
        {key:"cpu", label:"CPU", color:"#4EDDC8"},
        {key:"gpu", label:"GPU", color:"#B48BFA"},
        {key:"ram", label:"RAM", color:"#68A9F5"},
        {key:"disk", label:"Disco", color:"#E9B86B"}
    ]
    function latestTrendValue(key) {
        for (let i = samples.length - 1; i >= 0; --i) {
            const value = samples[i] && samples[i][key]
            if (typeof value === 'number' && isFinite(value) && value >= 0 && value <= 100)
                return Number(value).toFixed(0) + '%'
        }
        return 'N/A'
    }
    function hasTrendValue(rows) {
        return (rows || []).some(function(row) {
            return page.trendOptions.some(function(metric) {
                const v = row && row[metric.key]
                return typeof v === 'number' && isFinite(v) && v >= 0 && v <= 100
            })
        })
    }
    property bool confirmClear: false
    onConfirmClearChanged: {
        if (confirmClear) clearDialog.open()
        else clearDialog.close()
    }

    function sessionTime(ts) {
        if (typeof ts !== "number" || !isFinite(ts) || ts <= 0) return "N/A"
        const date = new Date(ts * 1000)
        function two(number) { return number < 10 ? "0" + number : String(number) }
        return two(date.getDate()) + "/" + two(date.getMonth()+1) + "/" + date.getFullYear()
               + " · " + two(date.getHours()) + ":" + two(date.getMinutes()) + ":" + two(date.getSeconds())
    }
    function sessionEnd(session) {
        if (session && session.current) return "En curso"
        return session && typeof session.endTs === "number" && isFinite(session.endTs)
            ? sessionTime(session.endTs) : "N/A"
    }

    FastFlickable {
        id: pageScroll
        anchors.fill: parent
        clip: true
        contentWidth: width
        contentHeight: content.implicitHeight + 12
        flickableDirection: Flickable.VerticalFlick
        boundsBehavior: Flickable.StopAtBounds
        ColumnLayout {
            id: content
            width: Math.max(0, pageScroll.width - 12)
            height: page.section === "trends" ? implicitHeight : pageScroll.height
            spacing: 12
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Glyph { Layout.preferredWidth: 36; Layout.preferredHeight: 36; kind: page.section === "trends" ? "trend_up" : page.section === "alert_history" ? "history" : "bell_alert"; ink: page.theme.accent }
                ColumnLayout { Layout.fillWidth: true; spacing: 3
                    Text { text: page.title; color: page.theme.ink; font.pixelSize: 22; font.bold: true }
                    Text { text: page.section === "trends" ? "Inicio, cierre e historial de uso del computador." : "Cambios de estado derivados de los indicadores verificables del Centro de salud."; color: page.theme.muted; font.pixelSize: 11; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                }
                HeaderAction { label: "Actualizar"; onActivated: monitoringInsights.refresh() }
                HeaderAction { label: "Volver"; onActivated: page.goBack() }
                Rectangle {
                    visible: page.section === "alert_history"
                    Layout.preferredWidth: 128; Layout.preferredHeight: 36; radius: 11
                    color: clearMouse.containsMouse ? "#39272D" : page.theme.panelRaised
                    border.width: 1; border.color: clearMouse.containsMouse ? "#A85864" : page.theme.panelBorder
                    Text { anchors.centerIn: parent; text: "Limpiar alertas"; color: "#F0A2A8"; font.pixelSize: 10; font.bold: true }
                    MouseArea { id: clearMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.confirmClear = true }
                }
            }
            Text { visible: page.section !== "trends"; Layout.fillWidth: true; text: "Estado: " + info.status + " · Última muestra guardada: " + info.lastUpdate; color: page.theme.muted; font.pixelSize: 10; elide: Text.ElideRight }
            RowLayout {
                visible: page.section === "trends"
                Layout.fillWidth: true; spacing: 10
                Repeater {
                    model: [{label: "Inicio de Windows", value: page.sessionTime(page.selectedSession.bootTs)},
                            {label: "Cierre de Windows", value: page.sessionEnd(page.selectedSession)}]
                    delegate: GlassPanel {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredHeight: 76; radius: 13
                        color: page.theme.panel; border.width: 1; border.color: page.theme.panelBorder
                        ColumnLayout { anchors.fill: parent; anchors.margins: 12; spacing: 5
                            Text { text: modelData.label; color: page.theme.muted; font.pixelSize: 11 }
                            Text { text: modelData.value; color: page.theme.ink; font.pixelSize: 16; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                        }
                    }
                }
            }
            Text { visible: page.section === "alert_history" && Boolean(info.alertHistoryStatus); Layout.fillWidth: true; text: info.alertHistoryStatus || ""; color: page.theme.accent; font.pixelSize: 10 }

            GlassPanel {
                visible: page.section === "trends"
                Layout.fillWidth: true
                Layout.preferredHeight: Math.max(255, Math.min(330, page.height * 0.46))
                radius: 15
                color: page.theme.panel; border.width: 1; border.color: page.theme.panelBorder
                Canvas {
                    id: trendCanvas
                    anchors.fill: parent
                    anchors.margins: 12
                    renderTarget: Canvas.Image
                    onWidthChanged: requestPaint()
                    onHeightChanged: requestPaint()
                    onPaint: {
                        const ctx = getContext("2d")
                        ctx.reset()
                        ctx.clearRect(0, 0, width, height)
                        const w = width, h = height
                        if (w < 120 || h < 110) return
                        // Reservar márgenes para ejes; las líneas nunca invaden etiquetas.
                        const left = 46, right = 16, top = 12, bottom = 35
                        const pw = Math.max(1, w - left - right)
                        const ph = Math.max(1, h - top - bottom)
                        ctx.font = '10px "Segoe UI"'
                        ctx.textAlign = 'right'
                        ctx.textBaseline = 'middle'
                        for (let i = 0; i <= 4; ++i) {
                            const percent = 100 - 25 * i
                            const y = top + ph * i / 4
                            ctx.strokeStyle = page.theme.panelBorder
                            ctx.globalAlpha = 0.65
                            ctx.lineWidth = 1
                            ctx.beginPath()
                            ctx.moveTo(left, y)
                            ctx.lineTo(left + pw, y)
                            ctx.stroke()
                            ctx.globalAlpha = 1
                            ctx.fillStyle = page.theme.muted
                            ctx.fillText(percent + '%', left - 8, y)
                        }
                        function tick(ts) {
                            if (typeof ts !== 'number' || !isFinite(ts) || ts <= 0) return 'N/A'
                            const d = new Date(ts * 1000)
                            const two = function(v) {return (v < 10 ? '0' : '') + v}
                            return two(d.getDate()) + '/' + two(d.getMonth()+1) + ' ' + two(d.getHours()) + ':' + two(d.getMinutes())
                        }
                        function positionRows(rows) {
                            if (!rows || !rows.length) return {points: [], gap: 95}
                            const gaps = []
                            for (let i = 1; i < rows.length; ++i) {
                                const gap = Number(rows[i].ts)-Number(rows[i-1].ts)
                                if (isFinite(gap) && gap > 0) gaps.push(gap)
                            }
                            gaps.sort(function(a,b) {return a-b})
                            const typical = gaps.length ? gaps[Math.floor(gaps.length/2)] : 30
                            // 30 s es el periodo normal; nunca comprimir tramos válidos
                            // hasta una línea vertical ni unir grandes intervalos vacíos.
                            const gapLimit = Math.max(90, Math.min(180, typical * 2.5))
                            const blankSpace = Math.max(24, Math.min(54, typical))
                            const distance = [0]
                            for (let i = 1; i < rows.length; ++i) {
                                const gap = Number(rows[i].ts)-Number(rows[i-1].ts)
                                distance.push(distance[i-1] + (isFinite(gap) && gap > 0 ? (gap > gapLimit ? blankSpace : gap) : 0))
                            }
                            const span = Math.max(1, distance[distance.length-1])
                            const usableW = pw-12
                            return {
                                points: distance.map(function(v) {return left + 6 + (rows.length === 1 ? usableW/2 : usableW*v/span)}),
                                gap: gapLimit
                            }
                        }
                        // REBUILD 220: una sola línea continua por métrica, sin cortes ni puntos
                        // sueltos. La curva pasa exactamente por cada lectura real (Hermite
                        // monótona: nunca se sale de 0-100 % ni inventa picos). Donde faltan
                        // lecturas o hubo una pausa, el tramo se dibuja tenue para que se note.
                        function draw(rows, metric, comparison) {
                            if (!rows || !rows.length) return
                            const map = positionRows(rows)
                            const pts = []
                            let lastIndex = -1
                            for (let i = 0; i < rows.length; ++i) {
                                const value = rows[i] && rows[i][metric.key]
                                if (!(typeof value === 'number' && isFinite(value) && value >= 0 && value <= 100)) continue
                                const hole = lastIndex >= 0 && (i - lastIndex > 1 ||
                                             Number(rows[i].ts) - Number(rows[lastIndex].ts) > map.gap)
                                pts.push({x: map.points[i], y: top + ph * (1 - value / 100), hole: hole})
                                lastIndex = i
                            }
                            if (!pts.length) return
                            const focus = page.focusedTrend === 'all' || page.focusedTrend === metric.key
                            const selected = !comparison && page.focusedTrend === metric.key
                            const alpha = (comparison ? 0.42 : 1) * (focus ? 1 : 0.25)
                            // Pendientes monótonas (Fritsch-Carlson).
                            const n = pts.length
                            const slope = [], tangent = []
                            for (let i = 0; i < n - 1; ++i) {
                                const dx = pts[i + 1].x - pts[i].x
                                slope.push(dx > 0 ? (pts[i + 1].y - pts[i].y) / dx : 0)
                            }
                            for (let i = 0; i < n; ++i) {
                                if (i === 0) tangent.push(n > 1 ? slope[0] : 0)
                                else if (i === n - 1) tangent.push(slope[n - 2])
                                else tangent.push(slope[i - 1] * slope[i] <= 0 ? 0 : (slope[i - 1] + slope[i]) / 2)
                            }
                            for (let i = 0; i < n - 1; ++i) {
                                if (slope[i] === 0) { tangent[i] = 0; tangent[i + 1] = 0; continue }
                                const p = tangent[i] / slope[i], q = tangent[i + 1] / slope[i]
                                const r = p * p + q * q
                                if (r > 9) { const t = 3 / Math.sqrt(r); tangent[i] = t * p * slope[i]; tangent[i + 1] = t * q * slope[i] }
                            }
                            function segment(i) {
                                const dx = (pts[i + 1].x - pts[i].x) / 3
                                ctx.bezierCurveTo(pts[i].x + dx, pts[i].y + tangent[i] * dx,
                                                  pts[i + 1].x - dx, pts[i + 1].y - tangent[i + 1] * dx,
                                                  pts[i + 1].x, pts[i + 1].y)
                            }
                            ctx.save()
                            ctx.beginPath(); ctx.rect(left, top, pw, ph); ctx.clip()
                            ctx.lineJoin = 'round'; ctx.lineCap = 'round'
                            // Relleno degradado solo para la métrica elegida en la leyenda.
                            if (selected && n > 1) {
                                const fill = ctx.createLinearGradient(0, top, 0, top + ph)
                                fill.addColorStop(0, Qt.alpha(metric.color, 0.30))
                                fill.addColorStop(1, Qt.alpha(metric.color, 0.0))
                                ctx.beginPath()
                                ctx.moveTo(pts[0].x, top + ph)
                                ctx.lineTo(pts[0].x, pts[0].y)
                                for (let i = 0; i < n - 1; ++i) segment(i)
                                ctx.lineTo(pts[n - 1].x, top + ph)
                                ctx.closePath()
                                ctx.fillStyle = fill
                                ctx.fill()
                            }
                            ctx.strokeStyle = metric.color
                            ctx.fillStyle = metric.color
                            ctx.setLineDash(comparison ? [5, 4] : [])
                            ctx.lineWidth = comparison ? 1.3 : (focus ? 2.3 : 1.15)
                            if (n === 1) {
                                // Una única lectura en toda la sesión: marca corta, no un punto aislado.
                                ctx.globalAlpha = alpha
                                ctx.beginPath(); ctx.moveTo(pts[0].x - 6, pts[0].y); ctx.lineTo(pts[0].x + 6, pts[0].y); ctx.stroke()
                                ctx.restore()
                                return
                            }
                            // Tramos medidos (opacos) y huecos (tenues), agrupados para pocos trazos.
                            let i = 0
                            while (i < n - 1) {
                                const hole = pts[i + 1].hole
                                ctx.globalAlpha = alpha * (hole ? 0.28 : 1)
                                ctx.beginPath()
                                ctx.moveTo(pts[i].x, pts[i].y)
                                while (i < n - 1 && pts[i + 1].hole === hole) { segment(i); ++i }
                                ctx.stroke()
                            }
                            ctx.restore()
                        }
                        // Las cuatro métricas usan 0-100%; una comparación es tenue y punteada.
                        for (let i = 0; i < page.trendOptions.length; ++i) {
                            const m=page.trendOptions[i]
                            if (page.comparisonSession.id) draw(page.comparisonSamples, m, true)
                            draw(page.samples, m, false)
                        }
                        const rows = page.samples
                        if (rows.length) {
                            ctx.globalAlpha=1
                            ctx.fillStyle=page.theme.muted
                            ctx.font='10px "Segoe UI"'
                            ctx.textBaseline='alphabetic'
                            ctx.textAlign='left'
                            ctx.fillText(tick(Number(rows[0].ts)), left, h-8)
                            ctx.textAlign='right'
                            ctx.fillText(tick(Number(rows[rows.length-1].ts)), left+pw, h-8)
                        }
                    }
                    Connections {
                        target: monitoringInsights
                        function onChanged() { if (page.section === 'trends') trendCanvas.requestPaint() }
                    }
                    Component.onCompleted: requestPaint()
                }
                Text {
                    anchors.centerIn: parent
                    width: Math.max(120, parent.width - 100)
                    text: 'Sin valores verificables para esta sesión'
                    color: page.theme.muted; font.pixelSize: 12
                    wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter
                    visible: page.samples.length > 0 && !page.hasTrendValue(page.samples)
                }
            }
            RowLayout {
                visible: page.section === 'trends'
                Layout.fillWidth: true; spacing: 7
                Repeater {
                    model: page.trendOptions
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool focused: page.focusedTrend === 'all' || page.focusedTrend === modelData.key
                        Layout.fillWidth: true
                        Layout.preferredHeight: 35
                        radius: 8
                        color: focused ? Qt.alpha(modelData.color, 0.08) : 'transparent'
                        border.width: 1; border.color: focused ? Qt.alpha(modelData.color,0.32) : page.theme.panelBorder
                        RowLayout {
                            anchors.fill:parent; anchors.leftMargin:6; anchors.rightMargin:6; spacing:5
                            Rectangle { Layout.preferredWidth: 13; Layout.preferredHeight: 3; color: modelData.color }
                            Text { text:modelData.label; color:page.theme.ink; font.pixelSize:10; font.bold: true }
                            Item { Layout.fillWidth:true }
                            Text { text:page.latestTrendValue(modelData.key); color: modelData.color; font.pixelSize:10; font.bold:true }
                        }
                        MouseArea { anchors.fill:parent; cursorShape:Qt.PointingHandCursor
                            onClicked: page.focusedTrend=page.focusedTrend===modelData.key?'all':modelData.key }
                    }
                }
            }
            RowLayout {
                visible: page.section === 'trends'
                Layout.fillWidth:true
                Text { Layout.fillWidth:true; text: 'CPU/GPU: actividad · RAM: uso · Disco: espacio ocupado · Tramo tenue: sin lecturas · Toca una métrica para resaltarla'; color:page.theme.muted; font.pixelSize:10; elide: Text.ElideRight }
                Text { visible:Boolean(page.comparisonSession.id); text:'Línea punteada: sesión comparada'; color:page.theme.muted; font.pixelSize:10 }
            }
            Text { visible: page.section === "trends" && page.samples.length === 0; Layout.fillWidth: true; text: "Aún no hay muestras verificadas para esta sesión. CorePulse registra lecturas locales cada 30 segundos mientras está abierto."; color: page.theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap }
            RowLayout {
                visible: page.section === "trends" && Boolean(page.comparisonSession.id)
                Layout.fillWidth: true
                Text { Layout.fillWidth: true; text: "Comparando sesiones"; color: page.theme.muted; font.pixelSize: 10 }
                Rectangle {
                    Layout.preferredWidth: 125; Layout.preferredHeight: 30; radius: 9
                    color: page.theme.panelRaised
                    Text { anchors.centerIn: parent; text: "Quitar comparación"; color: page.theme.ink; font.pixelSize: 10 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: monitoringInsights.clearComparison() }
                }
            }
            GlassPanel {
                visible: page.section === "trends" && Boolean(page.selectedSession.id)
                Layout.fillWidth: true
                Layout.preferredHeight: sessionAssessment.implicitHeight + 26
                radius: 13
                color: page.theme.panel
                border.width: 1; border.color: page.theme.panelBorder
                ColumnLayout {
                    id: sessionAssessment
                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                    anchors.margins: 13; spacing: 7
                    RowLayout {
                        Layout.fillWidth: true
                        Text { Layout.fillWidth: true; text: "Estado de esta sesión"; color: page.theme.ink; font.pixelSize: 13; font.bold: true }
                        Text {
                            text: page.selectedSession.healthLabel || "Datos insuficientes"
                            color: page.selectedSession.healthLevel === "attention" ? "#E9B86B" :
                                   page.selectedSession.healthLevel === "ok" ? "#4EDDC8" : page.theme.muted
                            font.bold: true; font.pixelSize: 12
                        }
                    }
                    Repeater {
                        model: page.selectedSession.findings || []
                        delegate: Text {
                            required property var modelData
                            Layout.fillWidth: true
                            text: "• " + modelData
                            color: page.theme.ink; font.pixelSize: 11; wrapMode: Text.WordWrap
                        }
                    }
                    Text {
                        visible: !(page.selectedSession.findings || []).length
                        Layout.fillWidth: true
                        text: "Sin alertas registradas en las lecturas disponibles. Los datos no medidos no se evalúan."
                        color: page.theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap
                    }
                }
            }
            Text {
                visible: page.section === "trends"
                text: "HISTORIAL DE SESIONES"
                color: page.theme.ink; font.pixelSize: 15; font.bold: true; Layout.topMargin: 14
            }
            Repeater {
                model: page.section === "trends" ? page.sessions : []
                delegate: GlassPanel {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: sessionCard.implicitHeight + 24
                    radius: 13
                    color: page.theme.panel; border.width: 1
                    border.color: modelData.id === page.info.selectedSessionId ? page.theme.cyan : page.theme.panelBorder
                    RowLayout {
                        id: sessionCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12; spacing: 11
                        ColumnLayout { Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 5
                            Text {
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: "Inicio:  " + page.sessionTime(modelData.bootTs)
                                color: page.theme.ink; font.pixelSize: 12; font.bold: true
                            }
                            Text {
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: "Cierre:  " + page.sessionEnd(modelData)
                                color: page.theme.muted; font.pixelSize: 11
                            }
                            Text {
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: "Estado: " + (modelData.healthLabel || "Datos insuficientes")
                                color: modelData.healthLevel === "attention" ? "#E9B86B" : page.theme.muted
                                font.pixelSize: 11
                            }
                        }
                        Rectangle {
                            readonly property bool chosen: modelData.id === page.info.selectedSessionId
                            Layout.preferredWidth: 76; Layout.preferredHeight: 33; radius: 9
                            color: chosen ? Qt.alpha(page.theme.cyan, 0.16) : sessionSelect.containsMouse ? page.theme.panelRaised : page.theme.panel
                            border.width: 1; border.color: chosen ? page.theme.cyan : page.theme.panelBorder
                            Text { anchors.centerIn: parent; text: parent.chosen ? "Viendo" : "Ver"; color: parent.chosen ? page.theme.cyan : page.theme.ink; font.pixelSize: 10 }
                            MouseArea { id: sessionSelect; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: monitoringInsights.selectSession(modelData.id) }
                        }
                        Rectangle {
                            readonly property bool chosen: modelData.id === page.info.comparisonSessionId
                            Layout.preferredWidth: 87; Layout.preferredHeight: 33; radius: 9
                            color: chosen ? Qt.alpha(page.theme.cyan, 0.16) : comparisonMouse.containsMouse ? page.theme.panelRaised : page.theme.panel
                            border.width: 1; border.color: chosen ? page.theme.cyan : page.theme.panelBorder
                            opacity: modelData.id === page.info.selectedSessionId ? 0.45 : 1
                            Text { anchors.centerIn: parent; text: parent.chosen ? "Comparando" : "Comparar"; color: parent.chosen ? page.theme.cyan : page.theme.ink; font.pixelSize: 10 }
                            MouseArea { id: comparisonMouse; anchors.fill: parent; hoverEnabled: true; enabled: modelData.id !== page.info.selectedSessionId; cursorShape: Qt.PointingHandCursor; onClicked: monitoringInsights.compareSession(modelData.id) }
                        }
                    }
                }
            }
            Text {
                visible: page.section === "trends" && page.sessions.length === 0
                Layout.fillWidth: true
                text: "Aún no hay sesiones para mostrar."
                color: page.theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap
            }
            Text { visible: page.section === "alerts"; Layout.fillWidth: true; text: "ACTIVAS · " + page.active.length; color: page.theme.ink; font.pixelSize: 13; font.bold: true }
            Text { visible: page.section === "alert_history"; Layout.fillWidth: true; text: "TRANSICIONES RECIENTES · " + page.events.length; color: page.theme.ink; font.pixelSize: 13; font.bold: true }
            Item {
                visible: page.section !== "trends"; Layout.fillWidth: true; Layout.fillHeight: true
                // REBUILD 220: barra igual a la del Benchmark.
                FastFlickable {
                    id: alertRowsScroll
                    anchors.fill: parent; contentWidth: width; boundsBehavior: Flickable.StopAtBounds
                    contentHeight: rows.implicitHeight; clip: true
                    ColumnLayout {
                        id: rows; width: Math.max(0, parent.width - 12); spacing: 8
                        Repeater {
                            model: page.section === "alerts" ? page.active : page.events
                            delegate: GlassPanel {
                                required property var modelData
                                Layout.fillWidth: true; implicitHeight: rowContents.implicitHeight + 24; radius: 13
                                color: page.theme.panel; border.width: 1; border.color: modelData.state === "critical" ? "#A85864" : modelData.state === "attention" ? "#9B7845" : page.theme.panelBorder
                                ColumnLayout { id: rowContents; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 5
                                    RowLayout { Layout.fillWidth: true
                                        Text { text: modelData.title || modelData.key || "Indicador"; color: page.theme.ink; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                                        Text { text: page.stateLabel(modelData.state); color: modelData.state === "critical" ? "#ED8A92" : modelData.state === "attention" ? "#EBC277" : page.theme.muted; font.pixelSize: 9; font.bold: true }
                                    }
                                    Text { text: (modelData.value || "N/A") + " · " + (modelData.detail || ""); color: page.theme.muted; font.pixelSize: 10; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                                    Text { visible: page.section === "alert_history"; text: (modelData.source || "N/A") + " · " + new Date((modelData.ts || 0) * 1000).toLocaleString(); color: page.theme.muted; font.pixelSize: 9; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                                }
                            }
                        }
                        Text {
                            visible: page.section === "alerts" ? page.active.length === 0 : page.events.length === 0
                            text: page.section === "alerts" ? "No hay alertas activas en los indicadores consultados." : "No hay transiciones guardadas todavía."
                            color: page.theme.muted; font.pixelSize: 11; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        }
                    }
                }
                ThinScroll {
                    target: alertRowsScroll
                    z: 2
                    anchors.top: parent.top; anchors.bottom: parent.bottom
                    anchors.right: parent.right
                }
            }
        }
    }
    ThinScroll {
        target: pageScroll
        anchors.top: parent.top; anchors.bottom: parent.bottom
        anchors.right: parent.right
    }
    Popup {
        id: clearDialog
        parent: Overlay.overlay
        modal: true; focus: true; padding: 22
        closePolicy: Popup.CloseOnEscape
        Overlay.modal: Rectangle { color: "#B20C0C16" }
        width: Math.max(1, Math.min(parent.width - 32, 470))
        height: Math.max(1, Math.min(parent.height - 32, clearDialogColumn.implicitHeight + 44))
        x: Math.round((parent.width - width) / 2)
        y: Math.round((parent.height - height) / 2)
        background: ModalSurface {}
        onClosed: page.confirmClear = false
        contentItem: ColumnLayout {
            id: clearDialogColumn
            spacing: 18
            Text { Layout.fillWidth: true; text: "Limpiar historial de alertas"; color: page.theme.ink; font.pixelSize: 18; font.bold: true; wrapMode: Text.WordWrap }
            Text { Layout.fillWidth: true; text: "Se borrarán las transiciones guardadas en este equipo. Las alertas que sigan activas continuarán visibles en Alertas técnicas."; color: page.theme.muted; font.pixelSize: 13; wrapMode: Text.WordWrap }
            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.alpha(page.theme.ink, 0.10) }
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Item { Layout.fillWidth: true }
                Rectangle {
                    Layout.preferredWidth: 98; Layout.preferredHeight: 38; radius: 10
                    color: page.theme.panelRaised; border.color: page.theme.panelBorder
                    Text { anchors.centerIn: parent; text: "Cancelar"; color: page.theme.ink; font.pixelSize: 12 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: clearDialog.close() }
                }
                Rectangle {
                    Layout.preferredWidth: 110; Layout.preferredHeight: 38; radius: 10
                    color: page.theme.panelRaised; border.color: "#A85864"
                    Text { anchors.centerIn: parent; text: "Limpiar"; color: "#F0A2A8"; font.pixelSize: 12; font.bold: true }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { monitoringInsights.clearAlertHistory(); page.confirmClear = false } }
                }
            }
        }
    }
}
