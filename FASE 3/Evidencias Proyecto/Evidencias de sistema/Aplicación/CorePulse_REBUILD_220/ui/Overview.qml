import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Resumen independiente, sin módulos históricos. Solo telemetría de telemetry.py.
Item {
    id: page
    readonly property var m: telemetry && telemetry.metrics ? telemetry.metrics : ({
        cpuPercent: null, gpuPercent: null, ramPercent: null, diskPercent: null,
        cpuName: "N/A", gpuName: "N/A", diskName: "N/A", diskLabel: "N/A",
        health: "N/A", alerts: "N/A", uptime: "N/A", coverage: "N/A"
    })
    signal openReadings()
    signal openComponent(string componentKind)
    signal openHealth()
    signal openAlerts()
    signal restartRequested()
    readonly property bool cpuTempBlocked: !page.validNumber(page.m.cpuTemp) && telemetry.startupReady
    readonly property bool pawnioMissing: pawnioSetup.status === "missing" || pawnioSetup.status === "error" || pawnioSetup.status === "installing"
    readonly property color alertRed: "#F36B75"
    readonly property color ramAccent: "#28B8C7"
    readonly property color storageAccent: "#A66BD6"
    readonly property color cpuBrandColor: page.brandAccent(page.m.cpuName, "cpu")
    readonly property color gpuBrandColor: page.brandAccent(page.m.gpuName, "gpu")
    readonly property bool longSession: page.validNumber(page.m.uptimeSeconds) && page.m.uptimeSeconds >= 10 * 3600
    readonly property bool ramCritical: page.validNumber(page.m.ramPercent) && page.m.ramPercent >= 90
    function validNumber(v) { return typeof v === "number" && isFinite(v) }
    function isAmd(name) {
        const brand = String(name || "").toLowerCase()
        return brand.indexOf("amd") >= 0 || brand.indexOf("ryzen") >= 0 || brand.indexOf("radeon") >= 0
    }
    function cpuVendor(name, manufacturer) {
        const brand = (String(manufacturer || "") + " " + String(name || "")).toLowerCase()
        if (brand.indexOf("intel") >= 0 || brand.indexOf("xeon") >= 0 || brand.indexOf("core(tm)") >= 0 || brand.indexOf("pentium") >= 0 || brand.indexOf("celeron") >= 0) return "intel"
        if (brand.indexOf("amd") >= 0 || brand.indexOf("ryzen") >= 0 || brand.indexOf("threadripper") >= 0 || brand.indexOf("epyc") >= 0 || brand.indexOf("athlon") >= 0) return "amd"
        return "unknown"
    }
    function gpuVendor(name) {
        const brand = String(name || "").toLowerCase()
        if (/nvidia|geforce|quadro|tesla|\brtx\b|\bgtx\b/.test(brand)) return "nvidia"
        if (/amd|radeon|\bati\b|firepro/.test(brand)) return "amd"
        if (/intel|iris|uhd graphics|\barc\b/.test(brand)) return "intel"
        return "unknown"
    }
    function brandAccent(name, kind) {
        const brand = String(name || "").toLowerCase()
        if (brand.indexOf("intel") >= 0 || brand.indexOf("arc") >= 0) return "#1688F3"
        if (brand.indexOf("nvidia") >= 0 || brand.indexOf("geforce") >= 0) return "#76B900"
        if (isAmd(name)) return kind === "gpu" && isAmd(page.m.cpuName) ? "#F28C28" : "#E34245"
        return kind === "gpu" ? "#BB57EF" : "#1AB9F7"
    }
    function storageGlyphKind(disk) {
        return "storage_nvme"
    }
    function storageTitle(disk) {
        const media = String((disk && disk.media) || "").toLowerCase()
        const bus = String((disk && disk.bus) || "").trim().toLowerCase()
        if (media.indexOf("hdd") >= 0 || media.indexOf("hard") >= 0 || media.indexOf("magnetic") >= 0) return "HDD"
        if (bus.indexOf("nvme") >= 0 || bus === "17") return "NVMe"
        if (media.indexOf("ssd") >= 0 && (bus.indexOf("sata") >= 0 || bus === "11")) return "SATA"
        if (media.indexOf("ssd") >= 0) return "SSD"
        return "Disco"
    }
    function chooseVolume(mount, openDetails) {
        if (storageHealth) storageHealth.selectVolume(mount)
        page.storageSelectorOpen = false
        if (openDetails) page.openComponent("storage")
    }
    readonly property bool horizontal: width >= 810
    readonly property bool compactCards: width < 500
    readonly property var healthSummary: systemHealth && systemHealth.data ? systemHealth.data : ({headline:"Información insuficiente", state:"partial", coverage:"N/A", critical:0, attention:0, unknown:0})
    readonly property var storageData: storageHealth && storageHealth.data ? storageHealth.data : ({volumes:[],physical:[],selectedVolume:{},selectedPhysical:{},busy:false,physicalBusy:false})
    readonly property var selectedVolume: storageData.selectedVolume || ({})
    readonly property var selectedPhysical: storageData.selectedPhysical || ({})
    readonly property bool canSelectStorage: (storageData.physical || []).length > 1
        && (storageData.volumes || []).length > 1
    onCanSelectStorageChanged: {
        if (!canSelectStorage) storageSelectorOpen = false
    }
    function openStorage() {
        if (canSelectStorage) {
            storageSelectorOpen = true
        } else {
            openComponent("storage")
        }
    }
    property bool storageSelectorOpen: false
    onStorageSelectorOpenChanged: {
        if (storageHealth) storageHealth.setPickerOpen(storageSelectorOpen)
        if (storageSelectorOpen) storagePopup.open(); else storagePopup.close()
    }
    readonly property string healthTileContent: healthSummary.state === "critical" ? "Crítico" : healthSummary.state === "attention" ? "Revisar" : healthSummary.state === "ok" ? "OK" : "Parcial"
    readonly property string alertsTileContent: String((healthSummary.critical || 0) + (healthSummary.attention || 0))
    readonly property string alertsTileDetail: (healthSummary.critical || 0) + " críticas · " + (healthSummary.attention || 0) + " por revisar"
    readonly property int tilesHeight: 152
    readonly property int panelsHeight: horizontal
        ? Math.max(335, height - tilesHeight - 18)
        : 690

    // Todas las pestañas comparten ahora el MISMO vidrio de Resumen.
    component GlassCard: GlassPanel {
        radius: 22
        clip: true
    }

    // REBUILD 220: barra igual a la del Benchmark.
    ThinScroll {
        target: scroll
        z: 2
        anchors.top: parent.top; anchors.bottom: parent.bottom
        anchors.right: parent.right
    }
    FastFlickable {
        id: scroll
        anchors.fill:parent
        contentWidth:width
        contentHeight: dashboard.implicitHeight
        boundsBehavior:Flickable.StopAtBounds
        clip:true

        ColumnLayout {
            id: dashboard
            width: Math.max(0, scroll.width - 12)
            spacing:16

            Rectangle {
                Layout.fillWidth:true;Layout.preferredHeight:sensorRow.implicitHeight + 20
                visible:page.cpuTempBlocked && (page.pawnioMissing || !overlayController.data.elevated)
                radius:12;color:Qt.rgba(0.9,0.71,0.41,0.1);border.width:1;border.color:Qt.rgba(0.9,0.71,0.41,0.45)
                RowLayout {
                    id:sensorRow
                    anchors.fill:parent;anchors.margins:10;spacing:12
                    Text {
                        Layout.fillWidth:true;wrapMode:Text.WordWrap;color:"#E6B669";font.pixelSize:12
                        text:page.pawnioMissing
                            ? (pawnioSetup.status === "missing"
                               ? "Temperatura de CPU no disponible. Necesita PawnIO, un controlador de sistema que se instala solo si lo aceptas."
                               : pawnioSetup.message)
                            : "Temperatura de CPU no disponible. Puede requerir reiniciar CorePulse con permisos completos."
                    }
                    Rectangle {
                        Layout.preferredWidth:sensorAction.implicitWidth + 24;Layout.preferredHeight:32
                        visible:pawnioSetup.status !== "installing"
                        radius:9;color:sensorMouse.containsMouse ? Qt.rgba(0.9,0.71,0.41,0.28) : Qt.rgba(0.9,0.71,0.41,0.14);border.width:1;border.color:Qt.rgba(0.9,0.71,0.41,0.6)
                        Text { id:sensorAction;anchors.centerIn:parent;text:page.pawnioMissing ? "Instalar PawnIO" : "Reiniciar con permisos";color:"#E6B669";font.pixelSize:11;font.bold:true }
                        MouseArea {
                            id:sensorMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                            onClicked:page.pawnioMissing ? pawnioSetup.install() : overlayController.restartElevated()
                        }
                    }
                }
            }

            GridLayout {
                id: primary
                Layout.fillWidth:true
                columns: page.horizontal ? 2 : 1
                columnSpacing:14
                rowSpacing:14

                GlassCard {
                    Layout.fillWidth:true;Layout.minimumWidth:0
                    Layout.preferredWidth: page.horizontal ? Math.max(1, (page.width - 14) * .70) : Math.max(1, page.width)
                    Layout.preferredHeight: page.horizontal ? page.panelsHeight : 385
                    Layout.row:0;Layout.column:0
                    ColumnLayout {
                        anchors.fill:parent;anchors.margins:19;spacing:15
                        RowLayout {
                            Layout.fillWidth:true;spacing:12
                            Glyph { Layout.preferredWidth:36; Layout.preferredHeight:36; kind:"chart"; ink:"#1AB9F7" }
                            ColumnLayout {
                                Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
                                Text {
                                    text:"Rendimiento en tiempo real";color:themeManager.palette.ink;font.bold:true
                                    font.pixelSize:17;elide:Text.ElideRight;Layout.fillWidth:true
                                }
                                Text {
                                    text:"Muestras reales de CPU y GPU";color:themeManager.palette.muted;font.pixelSize:11
                                    elide:Text.ElideRight;Layout.fillWidth:true
                                }
                            }
                            RowLayout {
                                spacing: 5
                                Rectangle {
                                    Layout.preferredWidth: 10
                                    Layout.preferredHeight: 10
                                    radius: 5
                                    color: page.cpuBrandColor
                                }
                                Text { text:"CPU"; color:themeManager.palette.muted; font.pixelSize:11 }
                            }
                            RowLayout {
                                spacing: 5
                                Rectangle {
                                    Layout.preferredWidth: 10
                                    Layout.preferredHeight: 10
                                    radius: 5
                                    color: page.gpuBrandColor
                                }
                                Text { text:"GPU"; color:themeManager.palette.muted; font.pixelSize:11 }
                            }
                            Rectangle {
                                Layout.preferredWidth:94;Layout.preferredHeight:34
                                radius:12;color:Qt.alpha(themeManager.palette.ink, 0.055)
                                Text { anchors.centerIn:parent;text:"Últimas 60";font.pixelSize:11;color:themeManager.palette.muted }
                            }
                        }
                        HistoryChart {
                            Layout.fillWidth:true
                            Layout.fillHeight:true
                            cpuValues:telemetry ? telemetry.cpuHistory : []
                            gpuValues:telemetry ? telemetry.gpuHistory : []
                            cpuColor:page.cpuBrandColor
                            gpuColor:page.gpuBrandColor
                        }
                    }
                }

                GlassCard {
                    Layout.fillWidth:true;Layout.minimumWidth:0
                    Layout.preferredWidth:page.horizontal ? Math.max(1,(page.width - 14) * .30) :Math.max(1,page.width)
                    Layout.preferredHeight:page.horizontal ? page.panelsHeight : page.compactCards ? 440 : 300
                    Layout.row:page.horizontal?0:1;Layout.column:page.horizontal?1:0
                    ColumnLayout {
                        anchors.fill:parent;anchors.margins:18;spacing:10
                        uniformCellSizes: true
                        MetricLine {
                            Layout.fillWidth:true;Layout.fillHeight:true
                            title:"CPU";kind:"cpu";interactive:true
                            onActivated:page.openComponent("cpu")
                            value:page.m.cpuPercent;accent:page.brandAccent(page.m.cpuName, "cpu")
                            brandVendor: page.cpuVendor(page.m.cpuName, page.m.cpuManufacturer)
                            hardwareName:page.m.cpuName
                            sourceHint:"Frecuencia: " + (page.m.cpuClockSource || "N/A")
                                + "\nTemperatura: " + (page.m.cpuTempSource || "N/A")
                            showTemperature: true
                            secondary:page.validNumber(page.m.cpuGHz)
                                ? page.m.cpuGHz.toFixed(2)+" GHz"
                                    + (page.m.cpuClockSource && page.m.cpuClockSource.indexOf("Estimación")===0 ? " (est.)" : "")
                                : "Frecuencia N/A"
                            temperature: page.m.cpuTemp
                            hotThreshold: 90
                        }
                        MetricLine {
                            Layout.fillWidth:true;Layout.fillHeight:true
                            title:"GPU";kind:"gpu";interactive:true
                            onActivated:page.openComponent("gpu")
                            value:page.m.gpuPercent;accent:page.gpuBrandColor
                            brandVendor: page.gpuVendor(page.m.gpuName)
                            hardwareName:page.m.gpuName
                            sourceHint:(page.m.gpuUtilSource !== "N/A" ? page.m.gpuUtilSource
                                : "Porcentaje de GPU no disponible")
                                + (page.m.gpuTempShared ? " · Temperatura del chip de la CPU (gráfica integrada)" : "")
                            temperature: page.m.gpuTemp
                            hotThreshold: 85
                            showTemperature: true
                            secondary: (page.validNumber(page.m.gpuClockMHz) ? Math.round(page.m.gpuClockMHz) + " MHz" : "MHz N/A")
                                + " · " + (page.validNumber(page.m.gpuPowerW) ? page.m.gpuPowerW.toFixed(1) + " W" : "Potencia N/A")
                        }
                        MetricLine {
                            Layout.fillWidth:true;Layout.fillHeight:true
                            title:"RAM";kind:"ram";interactive:true
                            onActivated:page.openComponent("ram")
                            value:page.m.ramPercent;accent:page.ramCritical ? page.alertRed : page.ramAccent
                            critical:page.ramCritical
                            secondary:page.validNumber(page.m.ramUsed)&&page.validNumber(page.m.ramTotal)
                                ? page.m.ramUsed.toFixed(1)+" GB / "+page.m.ramTotal.toFixed(1)+" GB" : "N/A"
                        }
                        MetricLine {
                            Layout.fillWidth:true;Layout.fillHeight:true
                            title:page.storageTitle(page.selectedPhysical);kind:page.storageGlyphKind(page.selectedPhysical);interactive:true
                            onActivated: page.openStorage()
                            activationHint: page.canSelectStorage ? "Seleccionar unidad de almacenamiento" : "Abrir detalles del almacenamiento"
                            showTemperature: true
                            temperature: page.selectedPhysical.temperatureC
                            value:page.validNumber(page.selectedVolume.usedPct) ? page.selectedVolume.usedPct : page.m.diskPercent
                            accent:page.storageAccent
                            hardwareName:page.selectedVolume.mount ? (page.selectedPhysical.name || (String(page.selectedVolume.mount).toUpperCase() === String(page.m.diskLabel || "").toUpperCase() && page.m.diskName && page.m.diskName!=="N/A" ? page.m.diskName : "Modelo físico N/A") + " · " + page.selectedVolume.mount) : (page.m.diskName && page.m.diskName!=="N/A" ? page.m.diskName : "Modelo físico N/A")
                            secondary:(page.selectedVolume.used && page.selectedVolume.total
                                ? page.selectedVolume.used+" / "+page.selectedVolume.total
                                : page.validNumber(page.m.diskUsed)&&page.validNumber(page.m.diskTotal) ? page.m.diskUsed.toFixed(1)+" GB / "+page.m.diskTotal.toFixed(1)+" GB" : "N/A")
                        }
                    }
                }
            }

            GridLayout {
                Layout.fillWidth:true
                columns:page.width >= 810 ? 4 : 2
                columnSpacing:14;rowSpacing:14
                StatTile {
                    Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredHeight:page.tilesHeight
                    title:"Salud del sistema";content:page.healthTileContent;detail:page.healthSummary.headline
                    kind:"health";interactive:true;accent:page.healthSummary.state === "attention" ? "#E9B768" : page.healthSummary.state === "critical" ? "#F36B75" : page.healthSummary.state === "ok" ? "#36D6A0" : "#8592A6"
                    onActivated:page.openHealth()
                }
                StatTile {
                    Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredHeight:page.tilesHeight
                    title:"Alertas";content:page.alertsTileContent;detail:page.alertsTileDetail
                    kind:"alerts";accent:"#BB57EF";interactive:true
                    onActivated:page.openAlerts()
                }
                StatTile {
                    Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredHeight:page.tilesHeight
                    title:"Tiempo de sesión";content:page.m.uptime;detail:"Tiempo activo del sistema"
                    kind:"clock";accent:page.longSession ? page.alertRed : "#1AB9F7"
                    restartVisible:page.longSession
                    onRestartRequested:page.restartRequested()
                }
                StatTile {
                    Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredHeight:page.tilesHeight
                    title:"Lecturas disponibles";content:page.m.coverage;detail:page.m.coverageDetail || "Ver las 7 lecturas"
                    kind:"trace";accent:"#BB57EF";interactive:true
                    onActivated:page.openReadings()
                }
            }
        }
    }

    // Misma superficie opaca y degradado que el monitor de limpieza de RAM.
    Popup {
        id: storagePopup
        objectName: "overviewStoragePicker"
        readonly property color selectionColor: themeManager.palette.cyan
        parent: Overlay.overlay
        modal: true
        focus: true
        padding: 24
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        Overlay.modal: Rectangle { color: "#B20C0C16" }
        width: Math.max(1, Math.min(parent.width - 36, 680))
        height: Math.max(1, Math.min(parent.height - 24, 220 + (page.storageData.volumes || []).length * 110))
        x: Math.round((parent.width - width) / 2)
        y: Math.round((parent.height - height) / 2)
        background: ModalSurface {}
        onClosed: page.storageSelectorOpen = false
        contentItem: ColumnLayout {
                spacing: 14
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Rectangle {
                        Layout.preferredWidth: 42; Layout.preferredHeight: 42; radius: 12
                        color: Qt.alpha("#4EDDC8", 0.11)
                        border.width: 1; border.color: Qt.alpha("#4EDDC8", 0.17)
                        Glyph { anchors.centerIn: parent; width: 26; height: 26; kind: "storage"; ink: "#4EDDC8" }
                    }
                    Text { Layout.fillWidth: true; text: "Seleccionar unidad de almacenamiento"; color: themeManager.palette.ink; font.pixelSize: 18; font.bold: true; wrapMode: Text.WordWrap }
                    Rectangle {
                        Layout.preferredWidth: 34; Layout.preferredHeight: 34; radius: 10
                        color: closeStorageMouse.containsMouse ? themeManager.palette.panel : "transparent"
                        Text { anchors.centerIn: parent; text: "×"; color: themeManager.palette.muted; font.pixelSize: 21 }
                        MouseArea { id: closeStorageMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.storageSelectorOpen = false }
                    }
                }
                Text {
                    Layout.fillWidth: true
                    text: page.storageData.busy ? "Buscando unidades…" : page.storageData.physicalBusy ? "Consultando detalles físicos…" : "Selecciona una unidad."
                    color: themeManager.palette.muted; font.pixelSize: 13; lineHeight: 1.35; wrapMode: Text.WordWrap
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: Qt.alpha(themeManager.palette.ink, 0.08) }
                Item {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    // REBUILD 220: barra igual a la del Benchmark.
                    FastFlickable {
                        id: driveScroll
                        anchors.fill: parent
                        contentWidth: width; contentHeight: driveList.implicitHeight
                        clip: true; boundsBehavior: Flickable.StopAtBounds
                        ColumnLayout {
                            id: driveList
                            width: Math.max(0, parent.width - 12)
                            spacing: 8
                            Repeater {
                                model: page.storageData.volumes || []
                                delegate: Rectangle {
                                    id: volumeRow
                                    required property var modelData
                                    readonly property bool selected: page.storageData.selectedMount === modelData.mount
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 98
                                    radius: 13
                                    color: themeManager.palette.panel
                                    border.width: 1
                                    border.color: volumeRow.selected ? storagePopup.selectionColor : themeManager.palette.panelBorder
                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.margins: 10
                                        spacing: 12
                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            Layout.minimumWidth: 0
                                            spacing: 4
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Text { text: "Unidad " + (modelData.mount || "N/A"); color: themeManager.palette.ink; font.pixelSize: 12; font.bold: true }
                                                Text { Layout.fillWidth: true; text: modelData.volumeLabel && modelData.volumeLabel !== "Sin etiqueta" ? modelData.volumeLabel : (modelData.physicalName || "Sin etiqueta"); color: themeManager.palette.muted; font.pixelSize: 10; elide: Text.ElideRight }
                                            }
                                            Rectangle {
                                                Layout.fillWidth: true; Layout.preferredHeight: 6; radius: 3
                                                color: themeManager.palette.panelBorder; clip: true
                                                Rectangle { width: typeof modelData.usedPct === "number" ? parent.width * Math.max(0, Math.min(100, modelData.usedPct)) / 100 : 0; height: parent.height; radius: 3; color: typeof modelData.usedPct === "number" && modelData.usedPct >= 90 ? "#E9B86B" : "#BB57EF" }
                                            }
                                            Text { Layout.fillWidth: true; text: (modelData.used || "N/A") + " usados · " + (modelData.free || "N/A") + " libres · " + (modelData.total || "N/A") + " total"; color: themeManager.palette.muted; font.pixelSize: 9; elide: Text.ElideRight }
                                            Text { Layout.fillWidth: true; text: (modelData.deviceType || "Unidad local") + " · " + (modelData.filesystem || "Sistema de archivos N/A") + (modelData.physicalName ? " · " + modelData.physicalName : ""); color: themeManager.palette.muted; font.pixelSize: 8; elide: Text.ElideRight }
                                        }
                                        ColumnLayout {
                                            Layout.minimumWidth: 112
                                            Layout.preferredWidth: 112
                                            Layout.maximumWidth: 112
                                            spacing: 5
                                            Repeater {
                                                model: [volumeRow.selected ? "Seleccionada" : "Seleccionar", "Ver detalles"]
                                                delegate: AbstractButton {
                                                    id: volumeAction
                                                    required property string modelData
                                                    required property int index
                                                    objectName: (index === 0 ? "selectVolume_" : "viewVolume_") + volumeRow.modelData.mount
                                                    Layout.fillWidth: true
                                                    Layout.minimumWidth: 0
                                                    Layout.preferredHeight: 30
                                                    hoverEnabled: true
                                                    text: modelData
                                                    onClicked: page.chooseVolume(volumeRow.modelData.mount, index === 1)
                                                    background: Rectangle {
                                                        radius: 9
                                                        color: volumeAction.index === 0 && volumeRow.selected
                                                            ? Qt.alpha(storagePopup.selectionColor, 0.16)
                                                            : volumeAction.hovered || volumeAction.activeFocus ? themeManager.palette.panelHover : themeManager.palette.panel
                                                        border.width: 1
                                                        border.color: volumeAction.activeFocus ? storagePopup.selectionColor : themeManager.palette.panelBorder
                                                    }
                                                    contentItem: Text {
                                                        text: volumeAction.text
                                                        color: volumeAction.index === 0 && volumeRow.selected ? storagePopup.selectionColor : themeManager.palette.ink
                                                        font.pixelSize: 11
                                                        font.weight: Font.DemiBold
                                                        horizontalAlignment: Text.AlignHCenter
                                                        verticalAlignment: Text.AlignVCenter
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            Text {
                                visible: !page.storageData.busy && (!page.storageData.volumes || page.storageData.volumes.length === 0)
                                Layout.fillWidth: true
                                text: "No se encontraron volúmenes locales o USB listos para mostrar. Conecta una unidad con volumen montado para agregarla aquí."
                                color: themeManager.palette.muted; font.pixelSize: 11; wrapMode: Text.WordWrap
                            }
                        }
                    }
                    ThinScroll {
                        target: driveScroll
                        z: 2
                        anchors.top: parent.top; anchors.bottom: parent.bottom
                        anchors.right: parent.right
                    }
                }
                Text { Layout.fillWidth: true; text: "La lista se actualiza automáticamente al conectar o retirar una unidad."; color: themeManager.palette.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
        }
    }
}

