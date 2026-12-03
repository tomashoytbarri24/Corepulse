import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

ApplicationWindow {
    id: window
    visible:telemetry.startupReady
    title:"CorePulse"
    LaunchSplash { visible:!telemetry.startupReady }
    width:initialWindowWidth
    height:initialWindowHeight
    minimumWidth:Math.min(820,initialWindowWidth)
    minimumHeight:Math.min(480,initialWindowHeight)
    x:initialWindowX
    y:initialWindowY
    flags:Qt.Window | Qt.FramelessWindowHint
    // REBUILD 197: tooltips con colores del tema, no el amarillo de Windows.
    palette.toolTipBase:themeManager.palette.panelOpaque
    palette.toolTipText:themeManager.palette.ink
    readonly property color shellBgStart:themeManager.palette.bgStart
    readonly property color shellBgMid:themeManager.palette.bgMid
    readonly property color shellBgEnd:themeManager.palette.bgEnd
    color:window.shellBgStart

    property bool sidebarCollapsed:false
    readonly property bool effectiveSidebarCollapsed:sidebarCollapsed || width < 1080
    property bool moreOpen:false
    // REBUILD 213: el botón «Más módulos» queda oculto. Los módulos siguen disponibles
    // desde sus tarjetas, el Resumen y el buscador (Ctrl+F).
    readonly property bool showMoreModules:false
    property string selectedPage:"summary"
    property string componentBackTarget:"summary"
    // REBUILD 197: historial de módulos para los botones laterales del mouse
    // (atrás/adelante) y Alt+Izquierda / Alt+Derecha.
    property var pageBackStack:[]
    property var pageForwardStack:[]
    property string previousPage:"summary"
    property bool historyMoving:false
    onSelectedPageChanged: {
        if (!historyMoving && previousPage !== selectedPage) {
            pageBackStack = pageBackStack.concat([previousPage]).slice(-50)
            pageForwardStack = []
        }
        previousPage = selectedPage
    }
    function navigateHistory(back) {
        const source = back ? pageBackStack : pageForwardStack
        if (!source.length) return false
        const target = source[source.length - 1]
        historyMoving = true
        if (back) {
            pageBackStack = source.slice(0, -1)
            pageForwardStack = pageForwardStack.concat([selectedPage]).slice(-50)
        } else {
            pageForwardStack = source.slice(0, -1)
            pageBackStack = pageBackStack.concat([selectedPage]).slice(-50)
        }
        selectedPage = target
        historyMoving = false
        return true
    }
    // Solicitud puntual de la búsqueda para enfocar un ajuste o categoría.
    property var tweakFocus:null
    property bool restartConfirmOpen:false
    onRestartConfirmOpenChanged: syncRestartDialog()
    onRestartResultOpenChanged: syncRestartDialog()
    function syncRestartDialog() {
        if (restartConfirmOpen || restartResultOpen) restartDialog.open()
        else restartDialog.close()
    }
    // Una sola alerta por episodio de desconexión; se rearma al reconectar.
    property bool offlineNoticeDismissed:false
    readonly property bool internetOffline: connectivity.state.offline === true
    Connections {
        target: connectivity
        function onOnlineChanged(online) {
            if (online) window.offlineNoticeDismissed = false
        }
    }
    property bool restartResultOpen:false
    // Speedtest integrado: los resultados quedan en Red avanzada.
    // Cuenta: el inicio de sesión ocurre en la web y vuelve a la app (core/cuenta.py).
    readonly property string accountName: cuenta.nombre !== "" ? cuenta.nombre : cuenta.email
    readonly property var accountOptions: cuenta.conectado ? [
        {label:"Ajustes de cuenta",icon:"settings",action:"web",path:"/cuenta"},
        {label:"Ver planes",icon:"spark_ai",action:"web",path:"/precios"},
        {label:"Cerrar sesión",icon:"logout",action:"salir"}
    ] : cuenta.ocupado ? [
        {label:"Cancelar inicio de sesión",icon:"logout",action:"cancelar"}
    ] : [
        {label:"Iniciar sesión",icon:"login",action:"entrar"},
        {label:"Registrarse",icon:"user_plus",action:"web",path:"/registro"}
    ]
    function runAccountOption(option) {
        if (option.action === "entrar") cuenta.iniciarSesion()
        else if (option.action === "cancelar") cuenta.cancelar()
        else if (option.action === "salir") cuenta.cerrarSesion()
        else cuenta.abrirWeb(option.path)
        // Al iniciar sesión el menú queda abierto mostrando el estado.
        if (option.action !== "entrar") accountMenu.close()
    }
    readonly property string selectedThemeId: themeManager.themeId
    readonly property var themeCatalog: themeManager.themes
    readonly property var activeTheme: themeManager.palette
    readonly property color cyan: activeTheme.cyan
    readonly property color purple: "#BB57EF"
    readonly property color brandBlue: "#259BEF"
    readonly property color muted: activeTheme.muted
    readonly property color ink: activeTheme.ink
    // REBUILD 131: la navegación comparte directamente el lienzo de la ventana.
    // Un fondo transparente permite ver el MISMO degradado detrás del sidebar,
    // perfectamente alineado en todas las alturas y todas las paletas.
    // Los realces son translúcidos y no generan un segundo panel.
    readonly property color navHover: Qt.alpha(activeTheme.cyan, 0.055)
    readonly property color navSelected: Qt.alpha(activeTheme.cyan, 0.12)
    readonly property color navOutline: Qt.alpha(activeTheme.cyan, 0.18)

    onClosing: function(close) {
        if (trayController.available && !trayController.quitRequested) {
            close.accepted = false
            window.hide()
            trayController.notifyHidden()
        }
    }
    readonly property var primaryGroups:[
        {title:"MONITOREO",items:[{id:"summary",label:"Resumen",icon:"dashboard"},{id:"benchmark",label:"Benchmark",icon:"gauge"},{id:"game_sessions",label:"Sesiones de juego",icon:"game_history"},{id:"overlay",label:"Overlay",icon:"layers"}]},
        {title:"DIAGNÓSTICO",items:[{id:"diagnostic",label:"Iniciar diagnóstico",icon:"scan"},{id:"health",label:"Centro de salud",icon:"health_shield"}]},
        {title:"MANTENIMIENTO",items:[{id:"cleanup",label:"Limpieza de sistema",icon:"broom"},{id:"tweaks",label:"Tweaks Windows 11",icon:"sliders"},{id:"advanced_network",label:"Red avanzada",icon:"network"}]},
        {title:"HISTORIAL",items:[{id:"alerts",label:"Alertas técnicas",icon:"bell_alert"},{id:"trends",label:"Tendencias",icon:"trend_up"},{id:"alert_history",label:"Historial de alertas",icon:"history"}]},
        {title:"PERSONALIZACIÓN",items:[{id:"themes",label:"Temas",icon:"palette"},{id:"ai",label:"CorePulse AI",icon:"spark_ai"}]}
    ]
    readonly property var additionalModules:[
        {id:"cpu",label:"Procesador",icon:"cpu"},
        {id:"gpu",label:"Tarjeta gráfica",icon:"gpu"},
        {id:"ram",label:"Memoria RAM",icon:"ram"},
        {id:"storage",label:"Almacenamiento",icon:"storage"},
        {id:"battery",label:"Batería",icon:"battery"},
        {id:"network",label:"Red",icon:"wifi"},
        {id:"audio",label:"Audio",icon:"headphones"},
        {id:"startup",label:"Inicio",icon:"power"},
        {id:"restore",label:"Recuperación",icon:"restore"},
        {id:"repair",label:"Reparación",icon:"wrench"},
        {id:"telemetry",label:"Telemetría",icon:"activity"},
        {id:"evidence",label:"Evidencias",icon:"clipboard"}
    ]
    readonly property int primaryEntryCount: primaryGroups.reduce((count, group) => count + group.items.length, 0)
    function pageTitle(pageId) {
        for (const group of primaryGroups) for (const p of group.items) if(p.id===pageId)return p.label
        for (const p of additionalModules) if(p.id===pageId)return p.label
        if (pageId === "readings") return "Lecturas disponibles"
        return pageId
    }
    function openComponent(kind) {
        if (kind !== "cpu" && kind !== "gpu" && kind !== "ram" && kind !== "storage") return
        window.moreOpen = true
        window.componentBackTarget = "summary"
        window.selectedPage = kind
    }
    function openSearchResult(entry) {
        if (!entry) return
        if (additionalModules.some(function(item) { return item.id === entry.p })) window.moreOpen = true
        if (entry.kind === "tweak" || entry.kind === "tweakGroup")
            window.tweakFocus = {id: entry.tweakId || "", category: entry.category || "", stamp: Date.now()}
        window.selectedPage = entry.p
    }
    function toggleMaximize() {
        window.visibility = window.visibility === Window.Maximized ? Window.Windowed : Window.Maximized
    }

    // Una sola zona de arrastre reutilizable: cabecera y marca lateral.
    // Windows se encarga del movimiento nativo; se conserva fallback manual
    // para entornos en los que startSystemMove() devuelva false.
    component WindowDragArea: MouseArea {
        acceptedButtons:Qt.LeftButton
        cursorShape:Qt.OpenHandCursor
        property bool manualMove:false
        property point startPointer:Qt.point(0,0)
        property point startWindow:Qt.point(0,0)
        onPressed:function(mouse) {
            manualMove=false
            if(window.visibility===Window.FullScreen) return
            if(window.startSystemMove()) return
            if(window.visibility===Window.Maximized) window.showNormal()
            startPointer=mapToGlobal(mouse.x,mouse.y)
            startWindow=Qt.point(window.x,window.y)
            manualMove=true
        }
        onPositionChanged:function(mouse) {
            if(!manualMove) return
            const pointer=mapToGlobal(mouse.x,mouse.y)
            window.x=startWindow.x + pointer.x - startPointer.x
            window.y=startWindow.y + pointer.y - startPointer.y
        }
        onReleased:manualMove=false
        onCanceled:manualMove=false
        onDoubleClicked:window.toggleMaximize()
    }
    Shortcut {
        sequences:["Ctrl+F"]  // REBUILD 214: solo Ctrl+F
        onActivated:globalSearch.activate()
    }
    // REBUILD 202: overlay dibujado con Qt (línea, panel avanzado y panel rápido).
    OverlayWindow {}
    Shortcut { sequence:"Alt+Left"; onActivated:window.navigateHistory(true) }
    Shortcut { sequence:"Alt+Right"; onActivated:window.navigateHistory(false) }
    Shortcut {
        sequence:"F11"
        onActivated:window.visibility=window.visibility===Window.FullScreen ? Window.Windowed:Window.FullScreen
    }
    Shortcut {
        sequence:"Escape"
        enabled:window.visibility===Window.FullScreen
        onActivated:if (window.visibility===Window.FullScreen)window.visibility=Window.Windowed
    }

    Rectangle {
        id: background
        anchors.fill:parent
        radius:0 // Ventana exterior rectangular en modo normal y maximizado
        border.width:1
        border.color:window.activeTheme.panelBorder
        gradient:Gradient {
            GradientStop { position:0; color:window.shellBgStart }
            GradientStop { position:0.76; color:window.shellBgMid }
            GradientStop { position:1; color:window.shellBgEnd }
        }
        clip:true

        Rectangle {
            id: sidebar
            width:window.effectiveSidebarCollapsed ? 74 : 270
            height:parent.height
            color:"transparent" // Mostrar el degradado del fondo común, sin placa ni corte lateral
            Behavior on width { NumberAnimation { duration:160; easing.type:Easing.OutCubic } }
            // El fondo permanece transparente: el divisor es una superposición ligera, no una placa.

            // Barra lateral sin bloque de marca: la navegación comienza más arriba.
            // La franja libre de la izquierda sigue permitiendo mover la ventana.
            Item {
                id: sideTop
                width:parent.width
                height:window.effectiveSidebarCollapsed ? 88 : 52
                WindowDragArea {
                    anchors.left:parent.left
                    anchors.right:sidebarToggle.left
                    anchors.top:parent.top
                    anchors.bottom:parent.bottom
                }
                GlobalSearch {
                    id: globalSearch
                    compact:window.effectiveSidebarCollapsed
                    x:compact ? (parent.width-width)/2 : 14
                    y:compact ? 50 : 11
                    width:compact ? 30 : sidebarToggle.x-14-8
                    height:compact ? 30 : 32
                    onOpenEntry:function(entry) { window.openSearchResult(entry) }
                }
                Rectangle {
                    id: sidebarToggle
                    x:window.effectiveSidebarCollapsed ? (parent.width-width)/2 : parent.width-width-19
                    y:12
                    width:30;height:30;radius:15
                    color:toggleArea.containsMouse?window.navHover:"transparent"
                    Glyph{anchors.centerIn:parent;width:23;height:23;kind:"menu";ink:toggleArea.containsMouse?window.cyan:window.muted}
                    MouseArea {
                        id:toggleArea;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                        onClicked:window.sidebarCollapsed=!window.sidebarCollapsed
                    }
                }
            }
            FastFlickable {
                id:navScroll
                anchors.top:sideTop.bottom;anchors.bottom:parent.bottom
                anchors.left:parent.left;anchors.right:parent.right
                anchors.bottomMargin:14
                contentWidth:width
                readonly property int groupHeadingHeight: window.effectiveSidebarCollapsed ? 6 : Math.min(26, Math.max(16, height / 30))
                readonly property int groupGap: 4
                readonly property int entryGap: 1
                readonly property real extraRowHeight: (height - 14
                    - window.primaryGroups.length * groupHeadingHeight
                    - (window.primaryGroups.length - 1) * groupGap
                    - window.primaryEntryCount * (41 + entryGap)) / window.primaryEntryCount
                readonly property real entryHeight: Math.max(26, 41 + Math.min(0, extraRowHeight) + 0.6 * Math.max(0, extraRowHeight))
                readonly property real entrySpacing: entryGap + 0.4 * Math.max(0, extraRowHeight)
                contentHeight:navColumn.implicitHeight+12
                flickableDirection:Flickable.VerticalFlick
                boundsBehavior:Flickable.StopAtBounds
                clip:true

                Column {
                    id:navColumn
                    width:navScroll.width
                    spacing:navScroll.groupGap
                    Repeater {
                        model: window.primaryGroups
                        delegate:Column {
                            id:groupColumn
                            required property var modelData
                            width:navColumn.width
                            spacing:navScroll.entrySpacing
                            Item {
                                width:parent.width;height:navScroll.groupHeadingHeight
                                Text {
                                    visible:!window.effectiveSidebarCollapsed
                                    x:23;anchors.verticalCenter:parent.verticalCenter
                                    text:groupColumn.modelData.title
                                    color:window.muted;opacity:0.78;font.pixelSize:10;font.bold:true
                                }
                            }
                            Repeater {
                                model:groupColumn.modelData.items
                                delegate:Rectangle {
                                    id: entry
                                    required property var modelData
                                    readonly property bool active:modelData.id==="health" ? (["health","battery","repair","restore","change_history","audio","reports"].indexOf(window.selectedPage) >= 0) : window.selectedPage===modelData.id
                                    width:groupColumn.width-28;height:navScroll.entryHeight;x:10;radius:11
                                    color:active?window.navSelected:entryMouse.containsMouse?window.navHover:"transparent"
                                    border.width:active?1:0
                                    border.color:window.navOutline
                                    Behavior on color { ColorAnimation { duration: 130 } }
                                    Rectangle {
                                        visible:entry.active
                                        anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter
                                        width:3;height:parent.height-11;radius:2;color:window.cyan
                                    }
                                    Rectangle {
                                        x:window.effectiveSidebarCollapsed?(parent.width-width)/2:12
                                        anchors.verticalCenter:parent.verticalCenter
                                        width:30;height:30;radius:15
                                        scale:entryMouse.containsMouse ? 1.12 : 1.0
                                        z:entryMouse.containsMouse ? 2 : 0
                                        Behavior on scale { NumberAnimation { duration:145; easing.type:Easing.OutCubic } }
                                        color:"transparent"
                                        Glyph {
                                            anchors.centerIn:parent
                                            width:25;height:25;kind:entry.modelData.icon
                                            ink:entry.active?window.cyan:(entryMouse.containsMouse?window.ink:window.muted)
                                        }
                                    }
                                    Text {
                                        visible:!window.effectiveSidebarCollapsed
                                        x:49;anchors.verticalCenter:parent.verticalCenter
                                        width:parent.width-56;text:entry.modelData.label
                                        font.pixelSize:12;font.bold:entry.active
                                        color:entry.active?window.ink:window.muted
                                        elide:Text.ElideRight
                                    }
                                    ToolTip.visible:window.effectiveSidebarCollapsed && entryMouse.containsMouse
                                    ToolTip.delay:400
                                    ToolTip.text:entry.modelData.label
                                    MouseArea {
                                        id:entryMouse;anchors.fill:parent;hoverEnabled:true
                                        cursorShape:Qt.PointingHandCursor
                                        onClicked:window.selectedPage=entry.modelData.id
                                    }
                                }
                            }
                        }
                    }
                    Rectangle {
                        visible:window.showMoreModules
                        width:parent.width-28;x:10;height:39;radius:10
                        color:moreMouse.containsMouse?window.navHover:"transparent"
                        Behavior on color { ColorAnimation { duration: 130 } }
                        Rectangle {
                            x:window.effectiveSidebarCollapsed?(parent.width-width)/2:12
                            anchors.verticalCenter:parent.verticalCenter
                            width:30;height:30;radius:15
                            scale:moreMouse.containsMouse ? 1.12 : 1.0
                            Behavior on scale { NumberAnimation { duration:145; easing.type:Easing.OutCubic } }
                            color:"transparent"
                            Glyph {
                                anchors.centerIn:parent
                                width:22;height:22;kind:"menu";ink:window.cyan
                            }
                        }
                        Text {
                            visible:!window.effectiveSidebarCollapsed
                            x:49;anchors.verticalCenter:parent.verticalCenter
                            text:window.moreOpen?"Menos módulos":"Más módulos"
                            color:window.muted;font.bold:true;font.pixelSize:12
                        }
                        Text {
                            visible:!window.effectiveSidebarCollapsed
                            anchors.right:parent.right;anchors.rightMargin:14
                            anchors.verticalCenter:parent.verticalCenter
                            text:window.moreOpen?"⌃":"⌄";color:window.cyan;font.pixelSize:16
                        }
                        ToolTip.visible:window.effectiveSidebarCollapsed && moreMouse.containsMouse
                        ToolTip.delay:400
                        ToolTip.text:window.moreOpen?"Menos módulos":"Más módulos"
                        MouseArea {
                            id:moreMouse;anchors.fill:parent;hoverEnabled:true
                            cursorShape:Qt.PointingHandCursor
                            onClicked:window.moreOpen=!window.moreOpen
                        }
                    }
                    Repeater {
                        model:window.showMoreModules && window.moreOpen?window.additionalModules.filter(function(item) { return item.id !== "battery" || (batteryHealth && batteryHealth.data && batteryHealth.data.hasBattery) }):[]
                        delegate:Rectangle {
                            id:extraEntry
                            required property var modelData
                            readonly property bool active:window.selectedPage===modelData.id
                            width:navColumn.width-28;x:10;height:39;radius:10
                            color:active?window.navSelected:extraMouse.containsMouse?window.navHover:"transparent"
                            border.width:active?1:0
                            border.color:window.navOutline
                            Behavior on color { ColorAnimation { duration: 130 } }
                            Rectangle {
                                x:window.effectiveSidebarCollapsed?(parent.width-width)/2:12
                                anchors.verticalCenter:parent.verticalCenter
                                width:30;height:30;radius:15
                                scale:extraMouse.containsMouse ? 1.12 : 1.0
                                z:extraMouse.containsMouse ? 2 : 0
                                Behavior on scale { NumberAnimation { duration:145; easing.type:Easing.OutCubic } }
                                color:"transparent"
                                Glyph {
                                    anchors.centerIn:parent
                                    width:25;height:25;kind:extraEntry.modelData.icon
                                    ink:extraEntry.active?window.cyan:(extraMouse.containsMouse?window.ink:window.muted)
                                }
                            }
                            Text{
                                visible:!window.effectiveSidebarCollapsed
                                x:49;anchors.verticalCenter:parent.verticalCenter
                                text:extraEntry.modelData.label
                                font.pixelSize:12;color:extraEntry.active?window.ink:window.muted
                            }
                            ToolTip.visible:window.effectiveSidebarCollapsed && extraMouse.containsMouse
                            ToolTip.delay:400
                            ToolTip.text:extraEntry.modelData.label
                            MouseArea {
                                id:extraMouse;anchors.fill:parent;hoverEnabled:true
                                cursorShape:Qt.PointingHandCursor
                                onClicked:window.selectedPage=extraEntry.modelData.id
                            }
                        }
                    }
                }
            }

            // REBUILD 134: separador dinámico, con área de respiro entre botones y aura.
            // El ancho y opacidad del divisor son los de V133; solo se separan los clicables.
            // Sigue existiendo UN SOLO degradado de ventana bajo ambos lados.
            // Esta capa es decorativa, sin MouseArea: no intercepta navegación,
            // arrastre, tooltips ni clics. Se desplaza con el sidebar al colapsar.
            Item {
                id: navSeam
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: 8
                z: 2

                // Aura de 8 px, tintada con la paleta activa y con extremos transparentes.
                Rectangle {
                    id: navSeamGlow
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.bottom: parent.bottom
                    width: 8
                    gradient: Gradient {
                        GradientStop { position: 0.00; color: "transparent" }
                        GradientStop { position: 0.09; color: Qt.alpha(window.activeTheme.accent, 0.075) }
                        GradientStop { position: 0.32; color: Qt.alpha(window.activeTheme.accent, 0.055) }
                        GradientStop { position: 0.76; color: Qt.alpha(window.activeTheme.accent, 0.028) }
                        GradientStop { position: 1.00; color: "transparent" }
                    }
                }
                // Línea fina y algo más visible, sin cerrar el sidebar como tarjeta.
                Rectangle {
                    id: navSeamHairline
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.bottom: parent.bottom
                    width: 1
                    gradient: Gradient {
                        GradientStop { position: 0.00; color: "transparent" }
                        GradientStop { position: 0.10; color: Qt.alpha(window.activeTheme.accent, 0.27) }
                        GradientStop { position: 0.38; color: Qt.alpha(window.activeTheme.accent, 0.19) }
                        GradientStop { position: 0.74; color: Qt.alpha(window.activeTheme.accent, 0.11) }
                        GradientStop { position: 1.00; color: "transparent" }
                    }
                }
            }
        }

        Item {
            id:workspace
            anchors.left:sidebar.right;anchors.right:parent.right
            anchors.top:parent.top;anchors.bottom:parent.bottom

            Item {
                id:toolbar
                anchors.top:parent.top;anchors.left:parent.left;anchors.right:parent.right
                height:Math.max(76,Math.min(96,parent.height*0.15))
                // Se puede arrastrar desde toda la cabecera, no solo 16 px.
                // Queda por debajo de los controles de ventana.
                WindowDragArea {
                    anchors.left:parent.left
                    anchors.right:windowActions.left
                    anchors.top:parent.top
                    anchors.bottom:parent.bottom
                }
                RowLayout {
                    anchors.left:parent.left;anchors.leftMargin:window.width<1080?20:34
                    anchors.top:parent.top;anchors.topMargin:Math.max(10,(parent.height-48)/2)
                    width:Math.max(0,parent.width-windowActions.width-(window.width<1080?36:64))
                    spacing:window.width<1080?10:18
                    Text {text:"Core";font.bold:true;font.pixelSize:window.width<1080?22:26;color:window.ink}
                    Text {text:"Pulse";font.bold:true;font.pixelSize:window.width<1080?22:26;color:window.brandBlue;Layout.leftMargin:-18}
                    Rectangle {visible:window.width>=1080;Layout.preferredWidth:1;Layout.preferredHeight:38;color:"#333644"}
                    Glyph {visible:window.width>=1080;kind:"laptop";ink:"#259BEF";Layout.preferredWidth:33;Layout.preferredHeight:33}
                    ColumnLayout {
                        Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
                        Text {
                            text:telemetry && telemetry.metrics ? telemetry.metrics.computer : "N/A"
                            color:window.ink;font.bold:true;font.pixelSize:16
                            elide:Text.ElideRight;Layout.fillWidth:true
                        }
                        Text {
                            text:"Monitoreo real del equipo"
                            color:window.muted;font.pixelSize:11
                        }
                    }
                }
                Row {
                    id:windowActions
                    anchors.top:parent.top;anchors.topMargin:Math.max(10,(parent.height-44)/2)
                    anchors.right:parent.right;anchors.rightMargin:window.width<1080?10:19
                    height:44;spacing:7
                    // Botón de cuenta: abre la lista de opciones justo debajo.
                    Rectangle {
                        id:accountButton
                        width:accountLabel.x+accountLabel.width+34;height:43;radius:22
                        color:accountMenu.opened ? window.activeTheme.panelRaised : accountMouse.containsMouse ? window.activeTheme.panel : "transparent"
                        border.width:accountMenu.opened ? 1 : 0
                        border.color:window.activeTheme.panelBorder
                        // Sin sesión: icono de persona e invitación a entrar. Con sesión: inicial y nombre.
                        Rectangle {
                            width:43;height:43;radius:22;color:window.activeTheme.sidebarActive
                            border.width:cuenta.conectado && cuenta.plan === "pro" ? 2 : 0
                            border.color:window.cyan
                            Glyph {visible:!cuenta.conectado;anchors.centerIn:parent;width:22;height:22;kind:"user";ink:"#F5F8FD"}
                            Text {
                                visible:cuenta.conectado;anchors.centerIn:parent
                                text:window.accountName.length > 0 ? window.accountName.charAt(0).toUpperCase() : "?"
                                color:"#F5F8FD";font.bold:true;font.pixelSize:16
                            }
                        }
                        Text {
                            id:accountLabel;x:53;anchors.verticalCenter:parent.verticalCenter
                            width:Math.min(implicitWidth,150);elide:Text.ElideRight
                            text:cuenta.conectado ? window.accountName : cuenta.ocupado ? "Esperando navegador…" : "Iniciar sesión"
                            color:"#EDF0F8";font.pixelSize:12
                        }
                        Text {
                            anchors.right:parent.right;anchors.rightMargin:12
                            anchors.verticalCenter:parent.verticalCenter
                            text:accountMenu.opened ? "⌃" : "⌄";color:window.cyan;font.pixelSize:14
                        }
                        MouseArea {
                            id:accountMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                            onClicked:{
                                if (accountMenu.opened) accountMenu.close()
                                else { accountMenu.open(); cuenta.actualizar() }
                            }
                        }
                        Popup {
                            id:accountMenu
                            y:accountButton.height+8
                            x:accountButton.width-width
                            width:250
                            padding:6
                            closePolicy:Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                            background:Rectangle {
                                radius:14;color:window.activeTheme.panelOpaque
                                border.width:1;border.color:window.activeTheme.panelBorder
                            }
                            contentItem:Column {
                                spacing:2
                                // REBUILD 220: iniciar sesión y la web de la cuenta necesitan Internet.
                                OfflineState {
                                    width:accountMenu.availableWidth
                                    height:visible ? implicitHeight : 0
                                    compact:true; blocking:false
                                    title:"Cuenta sin conexión"
                                    message:"Iniciar sesión, registrarse y la web de la cuenta necesitan Internet."
                                }
                                // Cabecera con la cuenta conectada y su plan.
                                Item {
                                    visible:cuenta.conectado
                                    width:accountMenu.availableWidth;height:visible ? 58 : 0
                                    Column {
                                        x:10;anchors.verticalCenter:parent.verticalCenter;spacing:3
                                        width:parent.width-70
                                        Text {text:cuenta.nombre !== "" ? cuenta.nombre : "Tu cuenta";color:window.ink;font.bold:true;font.pixelSize:13;elide:Text.ElideRight;width:parent.width}
                                        Text {text:cuenta.email;color:window.muted;font.pixelSize:11;elide:Text.ElideRight;width:parent.width}
                                    }
                                    Rectangle {
                                        anchors.right:parent.right;anchors.rightMargin:10;anchors.verticalCenter:parent.verticalCenter
                                        width:planText.implicitWidth+16;height:22;radius:11
                                        color:cuenta.plan === "pro" ? window.cyan : window.activeTheme.panelRaised
                                        Text {id:planText;anchors.centerIn:parent;text:cuenta.plan === "pro" ? "PRO" : "FREE";font.bold:true;font.pixelSize:10;color:cuenta.plan === "pro" ? "#0B0E14" : window.muted}
                                    }
                                }
                                Rectangle {visible:cuenta.conectado;width:accountMenu.availableWidth-12;x:6;height:1;color:window.activeTheme.panelBorder}
                                Repeater {
                                    model:window.accountOptions
                                    delegate:Column {
                                        id:accountEntry
                                        required property var modelData
                                        required property int index
                                        width:accountMenu.availableWidth
                                        Rectangle {
                                            visible:window.accountOptions.length > 2 && accountEntry.index === window.accountOptions.length-1
                                            width:parent.width-12;x:6;height:1;color:window.activeTheme.panelBorder
                                        }
                                        Rectangle {
                                            readonly property bool needsInternet:accountEntry.modelData.action === "entrar" || accountEntry.modelData.action === "web"
                                            width:parent.width;height:38;radius:9
                                            opacity:needsInternet && window.internetOffline ? 0.38 : 1
                                            color:optionMouse.containsMouse ? window.activeTheme.panelRaised : "transparent"
                                            Glyph {
                                                x:10;anchors.verticalCenter:parent.verticalCenter
                                                width:18;height:18;kind:accountEntry.modelData.icon
                                                ink:optionMouse.containsMouse ? window.cyan : "#AEB8CB"
                                            }
                                            Text {
                                                x:38;anchors.verticalCenter:parent.verticalCenter
                                                text:accountEntry.modelData.label
                                                color:window.ink;font.pixelSize:12
                                            }
                                            MouseArea {
                                                id:optionMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                                                enabled:!(parent.needsInternet && window.internetOffline)
                                                onClicked:window.runAccountOption(accountEntry.modelData)
                                            }
                                        }
                                    }
                                }
                                Text {
                                    visible:cuenta.mensaje !== ""
                                    width:accountMenu.availableWidth;leftPadding:10;rightPadding:10;topPadding:4;bottomPadding:4
                                    text:cuenta.mensaje;wrapMode:Text.WordWrap
                                    color:window.muted;font.pixelSize:11
                                }
                            }
                        }
                    }
                    Repeater {
                        model:[{symbol:"−",action:"min"},{symbol:"□",action:"max"},{symbol:"×",action:"close"}]
                        delegate:Rectangle {
                            required property var modelData
                            width:35;height:43;radius:9;color:controlMouse.containsMouse?"#252C38":"transparent"
                            Text {anchors.centerIn:parent;text:modelData.symbol;color:"#B2C0D2";font.pixelSize:20}
                            MouseArea {
                                id:controlMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                                onClicked:{
                                    if(modelData.action==="min")window.showMinimized()
                                    else if(modelData.action==="max")window.toggleMaximize()
                                    else window.close()  // la X minimiza a la bandeja si está disponible
                                }
                            }
                        }
                    }
                }
            }

            Loader {
                id:pageLoader
                anchors.left:parent.left;anchors.leftMargin:window.width<1080?18:34
                anchors.right:parent.right;anchors.rightMargin:window.width<1080?18:28
                anchors.top:toolbar.bottom
                anchors.bottom:parent.bottom;anchors.bottomMargin:window.height<620?16:29
                sourceComponent:window.selectedPage==="summary"?overviewComponent:
                                window.selectedPage==="benchmark"?benchmarkComponent:
                                window.selectedPage==="game_sessions"?gameSessionsComponent:
                                window.selectedPage==="diagnostic"?diagnosticComponent:
                                (window.selectedPage==="alerts" || window.selectedPage==="trends" || window.selectedPage==="alert_history")?insightsComponent:
                                window.selectedPage==="reports"?reportsComponent:
                                window.selectedPage==="startup"?startupComponent:
                                (window.selectedPage==="telemetry" || window.selectedPage==="evidence")?readingsComponent:
                                window.selectedPage==="readings"?readingsComponent:
                                window.selectedPage==="themes"?themesComponent:
                                window.selectedPage==="tweaks"?tweaksComponent:
                                window.selectedPage==="ai"?aiComponent:
                                window.selectedPage==="cleanup"?cleanupComponent:
                                window.selectedPage==="overlay"?overlayComponent:
                                (window.selectedPage==="advanced_network" || window.selectedPage==="network")?networkComponent:
                                (window.selectedPage==="health" || window.selectedPage==="battery" || window.selectedPage==="repair" || window.selectedPage==="storage" || window.selectedPage==="restore" || window.selectedPage==="change_history" || window.selectedPage==="audio" || window.selectedPage==="health_performance")?healthComponent:
                                (window.selectedPage==="cpu" || window.selectedPage==="gpu" || window.selectedPage==="ram")
                                    ?componentDetail:placeholderComponent
            }
            Component {
                id:benchmarkComponent
                BenchmarkPage { onGoBack: window.selectedPage = "summary" }
            }
            Component {
                id:gameSessionsComponent
                GameSessionsPage { onGoBack: window.selectedPage = "summary" }
            }
            Component {
                id:aiComponent
                AIPage { onGoBack:window.selectedPage="summary" }
            }
            Component {
                id:insightsComponent
                InsightsPage { section: window.selectedPage; onGoBack:window.selectedPage="summary" }
            }
            Component {
                id:reportsComponent
                ReportsPage { onGoBack:window.selectedPage="health" }
            }
            Component {
                id:startupComponent
                StartupPage { onGoBack:window.selectedPage="summary" }
            }
            Component {id:overviewComponent; Overview {
                onOpenReadings: window.selectedPage="readings"
                onOpenComponent: function(componentKind) { window.openComponent(componentKind) }
                onOpenHealth: window.selectedPage="health"
                onOpenAlerts: window.selectedPage="alerts"
                onRestartRequested: {
                    if (systemActions.pending) window.restartResultOpen = true
                    else window.restartConfirmOpen = true
                }
            }}
            Component {
                id:diagnosticComponent
                Item {
                    id: diagnosticPage
                    property bool detailsExpanded: false
                    property bool findingsExpanded: false
                    property bool tutorialsExpanded: false
                    property int lastAutoScrollRun: -1
                    readonly property var diagnostic: diagnosticSuite && diagnosticSuite.data ? diagnosticSuite.data : ({status:"idle",progress:0,stage:"Aún no se ha ejecutado.",summary:{},runId:0})
                    readonly property var result: diagnostic.summary || ({})
                    readonly property var aiDiagnostic: corepulseAI && corepulseAI.state ? (corepulseAI.state.diagnostic || ({})) : ({})
                    readonly property bool aiMatches: (diagnostic.status === "complete" || diagnostic.status === "partial") && Number(aiDiagnostic.runId || 0) === Number(systemHealth.diagnostic.runId || 0)
                    readonly property color resultTone: result.state === "critical" ? "#F36B75" : result.state === "attention" ? "#E9B86B" : result.state === "ok" ? "#36D6A0" : window.activeTheme.cyan
                    readonly property color tone: diagnostic.status !== "running" ? resultTone :
                        diagnostic.phase === "gpu" ? "#5DCF9E" :
                        diagnostic.icon === "ram" ? "#A98DF3" :
                        diagnostic.icon === "storage" ? "#E9B86B" :
                        diagnostic.phase.indexOf("audio") === 0 || diagnostic.phase.indexOf("microphone") === 0 ? "#FF82CF" :
                        diagnostic.phase === "trends" ? "#65C9D5" : window.activeTheme.cyan
                    readonly property var issueChecks: (result.checks || []).filter(function(check) { return check.state === "critical" || check.state === "attention" }).sort(function(a,b) {
                        return (a.state === "critical" ? 0 : 1) - (b.state === "critical" ? 0 : 1)
                    })
                    readonly property var okChecks: (result.checks || []).filter(function(check) { return check.state === "ok" })
                    readonly property var unknownChecks: (result.checks || []).filter(function(check) { return check.state === "na" })
                    function cleanSentence(value, fallback) {
                        const raw = String(value || "").trim().replace(/\s+/g, " ")
                        if (!raw) return fallback || ""
                        return /[.!?…]$/.test(raw) ? raw : raw + "."
                    }
                    function explanationForHealthyCheck(check) {
                        if (!check || check.state !== 'ok') return 'No se pudo confirmar un resultado correcto.'
                        const value = String(check.value || '').trim()
                        const measured = value && value.toUpperCase() !== 'N/A'
                        return measured
                            ? 'La comprobación registró ' + value + ' sin activar alertas en esa prueba. Esto no descarta problemas intermitentes.'
                            : 'La comprobación no activó alertas, pero no entregó un valor utilizable. Esto no descarta problemas intermitentes.'
                    }
                    function solutionForCheck(check) {
                        if (!check) return "Revísalo dentro de CorePulse antes de hacer cambios."
                        const key = String(check.key || "")
                        const model = String(check.model || "").trim()
                        const prefix = model ? model + ": " : ""
                        if (key === 'cpu' || key === 'bench_cpu' || key === 'bench_cpu_history')
                            return prefix + 'revísalo en CPU o Benchmark dentro de CorePulse y confirma temperatura, carga y si la caída de rendimiento se repite.'
                        if (key === 'gpu' || key === 'bench_gpu' || key === 'bench_gpu_history')
                            return prefix + 'revísalo en GPU o Benchmark dentro de CorePulse y repite la prueba enchufado para confirmar temperaturas y rendimiento.'
                        if (key === 'ram' || key === 'bench_ram')
                            return prefix + 'revísalo en RAM y Tendencias dentro de CorePulse para comprobar si el uso alto se mantiene y qué proceso lo provoca.'
                        if (key === 'smart_disk' || key === 'disks' || key === 'space' || key === 'bench_ssd')
                            return prefix + 'revísalo en Almacenamiento dentro de CorePulse y confirma salud SMART, espacio libre y alertas reales antes de tocar el disco.'
                        if (key === 'audio_output' || key === 'microphone' || key === 'audio_devices')
                            return prefix + 'revísalo en Audio dentro de CorePulse y confirma canales, dispositivo predeterminado y micrófono antes de cambiar drivers.'
                        if (key === 'driver_device' || key === 'drivers' || key === 'recovery')
                            return prefix + 'revísalo en Windows o Centro de salud dentro de CorePulse y confirma el error antes de actualizar o reinstalar controladores.'
                        if (key === 'battery')
                            return prefix + 'revísalo en Batería dentro de CorePulse y confirma capacidad de diseño, capacidad de carga completa y comportamiento con el cargador.'
                        if (key === 'trends')
                            return 'abre Tendencias dentro de CorePulse para revisar qué sesiones repiten el patrón y comparar temperaturas, RAM, FPS o alertas.'
                        return prefix + 'ábrelo en el módulo correspondiente de CorePulse y confirma si el comportamiento se repite antes de aplicar cambios.'
                    }
                    function sessionObservation() {
                        const sessionChecks = (result.checks || []).filter(function(check) {
                            const key = String(check.key || '')
                            return key === 'trends' || key === 'bench_cpu_history' || key === 'bench_gpu_history'
                        })
                        if (!sessionChecks.length) return 'No hubo suficientes sesiones registradas para sacar una conclusión clara.'
                        const parts = []
                        for (let i = 0; i < sessionChecks.length && parts.length < 2; i++) {
                            const check = sessionChecks[i]
                            const detail = cleanSentence(check.detail || check.value, '')
                            if (detail) parts.push(detail)
                        }
                        if (!parts.length) return 'Se compararon sesiones anteriores, pero no hubo suficiente detalle para resumir un patrón claro.'
                        return 'Comparación de registros disponibles (sin atribuir el problema a un juego o fecha no verificados): ' + parts.join(' ')
                    }
                    function tutorialCardTitle(entry) {
                        const key = String(entry && entry.key || '')
                        const model = String(entry && entry.model || '').trim()
                        if (key === 'cpu') return 'Tutorial para CPU' + (model ? ' · ' + model : '')
                        if (key === 'gpu') return 'Tutorial para GPU' + (model ? ' · ' + model : '')
                        if (key === 'ram') return 'Tutorial para RAM'
                        if (key === 'storage' || key.indexOf('storage_') === 0) return 'Tutorial para discos y SMART' + (model ? ' · ' + model : '')
                        if (key === 'audio') return 'Tutorial para audio'
                        if (key === 'windows') return 'Tutorial para Windows y drivers'
                        if (key === 'battery') return 'Tutorial para batería'
                        return 'Tutorial recomendado'
                    }
                    // REBUILD 212: la IA puede aportar UNA recomendación breve, nunca un segundo informe.
                    // Las referencias y fuentes técnicas se muestran exclusivamente al final.
                    function aiQuickSummary(value) {
                        const raw = String(value || '').replace(/\r/g, '').trim()
                        if (!raw) return ''
                        const lines = raw.split(/\n+/).map(function(line) {
                            return line.replace(/[*#`]/g, '').trim().replace(/^[-•]\s*/, '')
                        }).filter(function(line) {
                            return line && !/^(?:fuentes?|referencias?|sources?|references?|documentación)\s*[:：]/i.test(line)
                        })
                        if (!lines.length) return ''
                        let chosen = ''
                        for (const pattern of [/^qu[eé] hacer\s*[:：]/i, /^recomendaci[oó]n\s*[:：]/i, /^hallazgo\s*[:：]/i]) {
                            const found = lines.find(function(line) { return pattern.test(line) })
                            if (found) { chosen = found; break }
                        }
                        if (!chosen) chosen = lines[0]
                        chosen = chosen.replace(/^(?:qu[eé] hacer|recomendaci[oó]n|hallazgo|estado)\s*[:：]\s*/i, '')
                                       .replace(/(?:\s|^)(?:fuentes?|referencias?|sources?|references?)\s*[:：].*$/i, '')
                                       .replace(/https?:\/\/\S+/gi, '').trim()
                        if (!chosen || /(?:fuentes?|referencias?|sources?|references?)\s*[:：]/i.test(chosen)) return ''
                        // El texto del modelo nunca sustituye los hallazgos locales verificados.
                        if (chosen.length > 185) chosen = chosen.slice(0, 182).replace(/\s+\S*$/, '') + '…'
                        return chosen
                    }
                    function scrollToSection(target) {
                        if (!target) return
                        const position = target.mapToItem(diagnosticContent, 0, 0).y
                        diagnosticScroller.contentY = Math.max(0, Math.min(
                            diagnosticScroller.contentHeight - diagnosticScroller.height,
                            position - 12))
                    }
                    readonly property bool finished: diagnostic.status === "complete" || diagnostic.status === "partial"
                    function tutorialCatalog() {
                        const checks = result.checks || []
                        function finding(keys) {
                            for (let i = 0; i < keys.length; i++) {
                                const matches = checks.filter(function(x) { return x.key === keys[i] })
                                const trouble = matches.filter(function(x) { return x.state === 'critical' || x.state === 'attention' })
                                if (trouble.length) return trouble[0]
                            }
                            for (let i = 0; i < keys.length; i++) {
                                const item = checks.filter(function(x) { return x.key === keys[i] })[0]
                                if (item) return item
                            }
                            return null
                        }
                        const physical = ((storageHealth.data || {}).physical || []).filter(function(x) { return x && x.name })
                        const diskModel = physical.length === 1 ? String(physical[0].name) : ''
                        const categories = [
                            {key:'cpu', title:'Procesador · CPU', icon:'cpu', accent:'#27B5E8', keys:['cpu','bench_cpu_history','bench_cpu'], model:String(telemetry.metrics.cpuName || ''), normal:'temperaturas rendimiento y mantenimiento de procesador'},
                            {key:'gpu', title:'Tarjeta gráfica · GPU', icon:'gpu', accent:'#54CDA4', keys:['gpu','bench_gpu_history','bench_gpu'], model:String(telemetry.metrics.gpuName || ''), normal:'rendimiento y temperaturas de tarjeta gráfica'},
                            {key:'ram', title:'Memoria RAM', icon:'ram', accent:'#AF91FF', keys:['ram','bench_ram'], model:String(telemetry.metrics.ramName || ''), normal:'comprobar memoria RAM y uso elevado'},
                            {key:'storage', title:'Discos y salud SMART', icon:'storage_nvme', accent:'#E8B96A', keys:['smart_disk','disks','bench_ssd','space'], model:diskModel, normal:'consultar SMART NVMe SSD HDD sin perder datos'},
                            {key:'audio', title:'Audio y micrófono', icon:'headphones', accent:'#FC85C9', keys:['audio_output','microphone','audio_devices'], model:String((audioTest.data || {}).outputDevice || ''), normal:'comprobar canales izquierdo derecho y micrófono en Windows'},
                            {key:'windows', title:'Windows y controladores', icon:'settings', accent:'#78B5EF', keys:['driver_device','drivers','recovery'], model:'', normal:'diagnóstico de controladores y recuperación Windows'},
                            {key:'battery', title:'Batería y energía', icon:'battery', accent:'#D4A0E8', keys:['battery'], model:'', normal:'comprobar desgaste de batería y energía Windows'}
                        ]
                        const out = []
                        for (let i = 0; i < categories.length; i++) {
                            const category = categories[i]
                            if (category.key === 'battery' && !checks.some(function(x) { return x.key === 'battery' })) continue
                            const issue = finding(category.keys)
                            const concerning = issue && (issue.state === 'attention' || issue.state === 'critical')
                            const model = issue && issue.model ? String(issue.model) : category.model
                            const issueHint = concerning ? (issue.key === 'smart_disk' ? 'alerta SMART disco diagnosticar y hacer respaldo' :
                                issue.key === 'bench_gpu' ? 'GPU rendimiento benchmark bajo' :
                                issue.key === 'bench_cpu_history' ? 'CPU pérdida de rendimiento' :
                                issue.key === 'audio_output' ? 'audio canal izquierdo derecho no suena' :
                                issue.key === 'battery' ? 'batería capacidad degradada' :
                                issue.title) : category.normal
                            const computer = String((telemetry.metrics || {}).computer || '').trim()
                            const machine = computer && computer.toUpperCase() !== 'N/A' ? computer : ''
                            const query = [machine, model, category.key === 'battery' ? 'batería de notebook laptop Windows' : '',
                                           issueHint, 'tutorial solución español'].filter(function(x) { return String(x || '').trim() !== '' }).join(' ')
                            out.push({key:category.key,title:category.title,icon:category.icon,accent:category.accent,
                                      model:model, state: concerning ? issue.state : issue && issue.state === 'na' ? 'na' : 'ok',
                                      description:concerning ? 'Revisión relacionada: ' + issue.title : issue && issue.state === 'na' ?
                                      'No hay suficientes datos para confirmar este apartado.' : 'Guías de comprobación y mantenimiento preventivo.',
                                      query:query})
                        }
                        // Si hay varias unidades, cada disco genera su propia búsqueda por modelo.
                        if (physical.length > 1) {
                            for (let i = 0; i < physical.length; i++) {
                                const d = physical[i]
                                const issue = checks.filter(function(x) { return x.key === 'smart_disk' && x.model === d.name })[0]
                                out.push({key:'storage_'+i,title:'SMART · '+d.name,icon:'storage',accent:'#E8B96A',
                                    model:d.name,state:issue ? issue.state : 'na',
                                    description:issue && (issue.state === 'critical' || issue.state === 'attention') ?
                                        'Revisión SMART particular de esta unidad.' : 'Consulta de salud SMART de esta unidad.',
                                    query:[d.name, issue && (issue.state === 'critical' || issue.state === 'attention') ?
                                         'alerta SMART SSD HDD solución y copia de seguridad' : 'leer atributos SMART estado salud',
                                         'tutorial español'].join(' ')})
                            }
                        }
                        // Los problemas reales aparecen primero, no el orden fijo de componentes.
                        const priority = {critical:0, attention:1, na:2, ok:3}
                        return out.sort(function(a, b) { return priority[a.state] - priority[b.state] })
                    }
                    // Prioridad: diagnóstico y mantenimiento dentro de CorePulse.
                    function openCategory(key) {
                        const name = String(key || '')
                        if (name === 'cpu' || name === 'gpu' || name === 'ram' || name === 'storage' || name.indexOf('storage_') === 0) {
                            window.openComponent(name.indexOf('storage_') === 0 ? 'storage' : name)
                        } else if (name === 'windows') {
                            // REBUILD 213: Análisis de Windows ya no existe (retirado en la 209); se abre Centro de salud.
                            window.selectedPage = 'health'
                        } else if (name === 'audio') {
                            window.moreOpen = true
                            window.selectedPage = 'audio'
                        } else if (name === 'battery') {
                            window.moreOpen = true
                            window.selectedPage = 'battery'
                        } else {
                            window.selectedPage = 'health'
                        }
                    }
                    function tutorialSearchUrl(entry) {
                        // Se muestran resultados de búsqueda, no vídeos supuestamente verificados.
                        return 'https://www.youtube.com/results?search_query=' + encodeURIComponent(entry.query || 'diagnóstico hardware tutorial español')
                    }
                    function stateLabel(state) {
                        return state === "critical" ? "PRIORIDAD" : state === "attention" ? "REVISAR" : state === "ok" ? "CORRECTO" : "SIN CONFIRMAR"
                    }
                    Connections {
                        target: diagnosticSuite
                        function onChanged() {
                            if (diagnosticPage.diagnostic.awaitingAudio === true) {
                                Qt.callLater(function() {
                                    diagnosticScroller.contentY = Math.max(0, Math.min(
                                        diagnosticScroller.contentHeight - diagnosticScroller.height,
                                        audioQuestionPanel.mapToItem(diagnosticContent, 0, 0).y - 12))
                                })
                            } else if (diagnosticPage.finished &&
                                       diagnosticPage.lastAutoScrollRun !== Number(diagnosticPage.diagnostic.runId || 0)) {
                                // Mostrar el resumen una vez al finalizar; no interrumpir
                                // al usuario mientras lee o despliega secciones.
                                diagnosticPage.lastAutoScrollRun = Number(diagnosticPage.diagnostic.runId || 0)
                                Qt.callLater(function() { diagnosticScroller.contentY = 0 })
                            }
                        }
                    }
                    Connections {
                        target: corepulseAI
                        function onChanged() {
                            const aiState = corepulseAI.state
                            if ((diagnosticPage.diagnostic.status === "complete" || diagnosticPage.diagnostic.status === "partial") &&
                                diagnosticPage.aiMatches && diagnosticPage.aiDiagnostic.status === "unavailable" &&
                                aiState.enabled && aiState.consent && aiState.hardware && aiState.ready && !aiState.busy)
                                corepulseAI.diagnose()
                        }
                    }
                    // REBUILD 220: barra igual a la del Benchmark.
                    ThinScroll {
                        target: diagnosticScroller
                        z: 2
                        anchors.top: parent.top; anchors.bottom: parent.bottom
                        anchors.right: parent.right
                    }
                    FastFlickable {
                        id: diagnosticScroller
                        anchors.fill: parent
                        contentWidth: width
                        contentHeight: Math.max(diagnosticContent.implicitHeight, diagnosticContent.height) + 16
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        ColumnLayout {
                            id: diagnosticContent
                            width: Math.max(0, diagnosticScroller.width - 14)
                            // El contenido ocupa toda el área visible cuando aún no hay resultados.
                            // Si aparecen resultados, crece y conserva el desplazamiento vertical.
                            height: Math.max(implicitHeight, diagnosticScroller.height - 16)
                            x: 0
                            y: 0
                            spacing: 15
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 12
                                Glyph { Layout.preferredWidth: 34; Layout.preferredHeight: 34; kind: "scan"; ink: diagnosticPage.tone }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 3
                                    Text { text: "Diagnóstico integral"; color: window.ink; font.pixelSize: 21; font.bold: true }
                                    Text { text: "CPU · GPU · RAM · disco · tendencias · audio · CorePulse AI"; color: window.muted; font.pixelSize: 11 }
                                }
                                Rectangle {
                                    visible: diagnostic.status === "complete" || diagnostic.status === "partial"
                                    Layout.preferredWidth: 112
                                    Layout.preferredHeight: 36
                                    radius: 11
                                    color: pdfMouse.containsMouse?Qt.lighter(themeManager.palette.panelRaised,1.22):themeManager.palette.panelRaised
                                    border.width: 1
                                    border.color: pdfMouse.containsMouse?themeManager.palette.action:themeManager.palette.panelBorder
                                    Text { anchors.centerIn: parent; text: reportExporter.data.busy ? "Creando PDF…" : "Crear PDF"; color: (reportExporter.data.busy)?"#8993A5":themeManager.palette.action; font.pixelSize: 11; font.bold: true }
                                    MouseArea {
                                        id: pdfMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        enabled: !reportExporter.data.busy
                                        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                                        onClicked: reportExporter.generate()
                                    }
                                }
                            }
                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: diagnosticPage.finished ? 210 : 430
                                // La zona del círculo llena el espacio libre solo antes de mostrar resultados.
                                Layout.fillHeight: diagnostic.status !== "complete" && diagnostic.status !== "partial"
                                Item {
                                    id: diagnosticCircle
                                    width: diagnosticPage.finished ? 184 : 320
                                    height: width
                                    anchors.centerIn: parent
                                    scale: circleMouse.containsMouse && diagnostic.status !== "running" ? 1.035 : 1
                                    Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                                    // REBUILD 083 «Latido»: el anillo late (más rápido mientras
                                    // analiza) y queda quieto al terminar.
                                    readonly property bool idle: diagnostic.status !== "running" && diagnostic.status !== "complete" && diagnostic.status !== "partial"
                                    readonly property bool running: diagnostic.status === "running"
                                    readonly property int beatPeriod: running ? 900 : 1600
                                    Item {
                                        id: beatLayer
                                        anchors.fill: parent
                                        transformOrigin: Item.Center
                                        SequentialAnimation on scale {
                                            running: diagnosticCircle.idle
                                            loops: Animation.Infinite
                                            alwaysRunToEnd: true
                                            NumberAnimation { to: 1.06; duration: diagnosticCircle.beatPeriod * 0.12; easing.type: Easing.OutQuad }
                                            NumberAnimation { to: 0.99; duration: diagnosticCircle.beatPeriod * 0.12; easing.type: Easing.InOutQuad }
                                            NumberAnimation { to: 1.03; duration: diagnosticCircle.beatPeriod * 0.12; easing.type: Easing.OutQuad }
                                            NumberAnimation { to: 1.0; duration: diagnosticCircle.beatPeriod * 0.20; easing.type: Easing.InOutQuad }
                                            PauseAnimation { duration: diagnosticCircle.beatPeriod * 0.44 }
                                        }
                                    // REBUILD 083: sin disco de fondo, borde ni pista gris; sólo la
                                    // barra de carga queda «en el aire».
                                    Canvas {
                                        id: diagnosticRing
                                        anchors.fill: parent
                                        antialiasing: true
                                        // En reposo es un botón circular completo; al iniciarlo
                                        // vuelve de inmediato a 0 y usa únicamente el avance real.
                                        property real drawnProgress: {
                                            const state = diagnosticPage.diagnostic.status
                                            if (state === "idle" || state === "complete" || state === "partial") return 1
                                            const value = Number(diagnosticPage.diagnostic.progress)
                                            return isFinite(value) ? Math.max(0, Math.min(1, value / 100)) : 0
                                        }
                                        Behavior on drawnProgress {
                                            // La animación suaviza solo aumentos; nunca anima el reinicio 100 -> 0.
                                            enabled: diagnosticPage.diagnostic.status === "running" &&
                                                     Number(diagnosticPage.diagnostic.progress) > 0
                                            NumberAnimation { duration: 300; easing.type: Easing.OutCubic }
                                        }
                                        onDrawnProgressChanged: requestPaint()
                                        onWidthChanged: requestPaint()
                                        onPaint: {
                                            const ctx = getContext("2d")
                                            ctx.reset()
                                            ctx.clearRect(0, 0, width, height)
                                            if (drawnProgress <= 0) return
                                            const center = width / 2
                                            const radius = center - 11
                                            ctx.beginPath()
                                            ctx.strokeStyle = diagnosticPage.tone
                                            ctx.lineWidth = 9
                                            ctx.lineCap = "round"
                                            ctx.arc(center, center, radius, -Math.PI / 2,
                                                    -Math.PI / 2 + Math.PI * 2 * drawnProgress, false)
                                            ctx.stroke()
                                        }
                                        Connections {
                                            target: diagnosticPage
                                            function onToneChanged() { diagnosticRing.requestPaint() }
                                        }
                                    }
                                    }
                                    ColumnLayout {
                                        anchors.centerIn: parent
                                        width: diagnosticPage.finished ? 160 : 250
                                        spacing: diagnosticPage.finished ? 6 : 11
                                        Item {
                                            Layout.alignment: Qt.AlignHCenter
                                            Layout.preferredWidth: diagnosticPage.finished ? 47 : 92
                                            Layout.preferredHeight: diagnosticPage.finished ? 47 : 92
                                            Glyph {
                                                anchors.fill: parent
                                                visible: !diagnosticCircle.idle
                                                kind: diagnostic.status === "running" ? (diagnostic.icon || "scan") : (diagnostic.status === "complete" || diagnostic.status === "partial") ? "health_shield" : "scan"
                                                ink: diagnosticPage.tone
                                            }
                                            // Línea de pulso (ECG): traza tenue fija y un tramo brillante que la recorre.
                                            Shape {
                                                anchors.fill: parent
                                                visible: diagnosticCircle.idle
                                                preferredRendererType: typeof Shape.CurveRenderer === "number" ? Shape.CurveRenderer : Shape.GeometryRenderer
                                                ShapePath {
                                                    strokeColor: Qt.alpha(diagnosticPage.tone, 0.22)
                                                    strokeWidth: 3.4
                                                    fillColor: "transparent"
                                                    capStyle: ShapePath.RoundCap
                                                    joinStyle: ShapePath.RoundJoin
                                                    PathSvg { path: "M 2 40 H 22 L 30 22 L 40 58 L 50 30 L 56 40 H 72" }
                                                }
                                                ShapePath {
                                                    strokeColor: diagnosticPage.tone
                                                    strokeWidth: 3.4
                                                    fillColor: "transparent"
                                                    capStyle: ShapePath.RoundCap
                                                    joinStyle: ShapePath.RoundJoin
                                                    strokeStyle: ShapePath.DashLine
                                                    // Largo del trazo de unos 134 px = 39,6 anchos de línea.
                                                    dashPattern: [39.6, 39.6]
                                                    PathSvg { path: "M 2 40 H 22 L 30 22 L 40 58 L 50 30 L 56 40 H 72" }
                                                    NumberAnimation on dashOffset {
                                                        from: 39.6; to: -39.6
                                                        duration: diagnosticCircle.beatPeriod
                                                        loops: Animation.Infinite
                                                        running: diagnosticCircle.idle
                                                    }
                                                }
                                            }
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: diagnostic.status === "running" ? (
                                                diagnostic.phase === "health" ? "Salud del equipo" :
                                                diagnostic.phase === "cpu_ram_disk" ? (diagnostic.icon === "ram" ? "Prueba de RAM" : diagnostic.icon === "storage" ? "Prueba de disco" : "Prueba de CPU") :
                                                diagnostic.phase === "gpu" ? "Prueba de GPU" :
                                                diagnostic.phase === "trends" ? "Historial de sesiones" :
                                                "Prueba de audio") :
                                                diagnostic.status === "complete" || diagnostic.status === "partial" ? "Diagnóstico listo" : "Iniciar diagnóstico"
                                            color: window.ink
                                            font.pixelSize: diagnosticPage.finished ? 16 : 21
                                            font.bold: true
                                            horizontalAlignment: Text.AlignHCenter
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: diagnostic.status === "running" ? diagnostic.stage : diagnostic.status === "complete" || diagnostic.status === "partial" ? (result.coverage || "N/A") + " lecturas verificadas" : "Pulsa el círculo para revisar tu equipo"
                                            color: window.muted
                                            font.pixelSize: diagnosticPage.finished ? 10 : 12
                                            horizontalAlignment: Text.AlignHCenter
                                            wrapMode: Text.WordWrap
                                        }
                                    }
                                    MouseArea {
                                        id: circleMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        enabled: diagnostic.status !== "running"
                                        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                                        onClicked: { diagnosticPage.detailsExpanded = false;  diagnosticPage.findingsExpanded=false; diagnosticPage.tutorialsExpanded=false; diagnosticScroller.contentY=0; diagnosticSuite.start() }
                                    }
                                    Connections {
                                        target: diagnosticSuite
                                        function onChanged() { diagnosticRing.requestPaint() }
                                    }
                                }
                                Text {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: diagnosticCircle.bottom
                                    anchors.topMargin: diagnosticPage.finished ? 6 : 20
                                    width: Math.min(parent.width, 620)
                                    horizontalAlignment: Text.AlignHCenter
                                    // REBUILD 083: sin texto en reposo; sólo progreso y etapa cuando corresponde.
                                    // Al completar, el propio círculo ya informa el resultado.
                                    // No duplicar otra línea debajo de él.
                                    visible: diagnostic.status === "running"
                                    text: diagnostic.status === "running" ? diagnostic.progress + "% · " + diagnostic.stage : ""
                                    color: window.muted
                                    font.pixelSize: 12
                                    wrapMode: Text.WordWrap
                                }
                            }
                            // REBUILD 146: identidad AMD y almacenamiento según medio/interfaz
                            // ni contorno amarillo sólido alrededor del resultado.
                            GlassPanel {
                                id: audioQuestionPanel
                                visible: diagnostic.status === "running" && diagnostic.awaitingAudio === true
                                Layout.fillWidth: true
                                implicitHeight: audioConfirmation.implicitHeight + 26
                                radius: 14
                                ColumnLayout {
                                    id: audioConfirmation
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 13
                                    spacing: 11
                                    Text { Layout.fillWidth: true; text: diagnostic.audioPrompt || "Confirmar sonido"; color: window.ink; font.pixelSize: 14; font.bold: true; wrapMode: Text.WordWrap }
                                    Text { Layout.fillWidth: true; text: "Se necesita tu respuesta para verificar lo escuchado. No se considera éxito una reproducción sin confirmación."; color: window.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 9
                                        Repeater {
                                            model: diagnostic.phase === "microphone-offer" ? ["Probar micrófono", "Omitir"] : ["Sí", "No", "No estoy seguro"]
                                            delegate: Rectangle {
                                                required property string modelData
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 38
                                                radius: 10
                                                color: answerMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                                border.width: 1
                                                border.color: window.activeTheme.panelBorder
                                                Text { anchors.centerIn: parent; text: modelData; color: window.ink; font.pixelSize: 11; font.bold: true }
                                                MouseArea {
                                                    id: answerMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: {
                                                        if (diagnostic.phase === "microphone-offer") {
                                                            if (modelData === "Omitir") diagnosticSuite.skipMicrophone()
                                                            else diagnosticSuite.recordMicrophone()
                                                        } else diagnosticSuite.answerAudio(modelData)
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            // REBUILD 212: informe único, sin texto duplicado, fuentes solo en el pie.
                            // una pantalla completa antes de poder leer la interpretación.
                            GlassPanel {
                                id: aiSummaryPanel
                                visible: diagnosticPage.finished
                                Layout.fillWidth: true
                                implicitHeight: aiColumn.implicitHeight + 28
                                radius: 16
                                border.color: Qt.alpha(window.brandBlue, 0.28)
                                ColumnLayout {
                                    id: aiColumn
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 14
                                    spacing: 10
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8
                                        Glyph { kind:'spark_ai'; ink:window.brandBlue; Layout.preferredWidth:28; Layout.preferredHeight:28 }
                                        RowLayout {
                                            spacing:0
                                            Text { text:'Core'; color:'#FFFFFF'; font.bold:true; font.pixelSize:21 }
                                            Text { text:'Pulse'; color:window.brandBlue; font.bold:true; font.pixelSize:21 }
                                            Text { text:' A'; color:'#FFFFFF'; font.bold:true; font.pixelSize:21 }
                                            Text { text:'I'; color:window.brandBlue; font.bold:true; font.pixelSize:21 }
                                        }
                                        Item { Layout.fillWidth:true }
                                        Text {
                                            text: aiMatches && aiDiagnostic.status === 'ready' ? 'ANÁLISIS LISTO' :
                                                  aiMatches && aiDiagnostic.status === 'running' ? 'ANALIZANDO…' : 'RESUMEN LOCAL'
                                            color:window.muted; font.pixelSize:10; font.bold:true
                                        }
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: 'En este diagnóstico podemos observar los siguientes puntos:'
                                        color: window.ink
                                        font.pixelSize: 13
                                        font.bold: true
                                        wrapMode: Text.WordWrap
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 7
                                        Text { text:'Lo que está bien:'; color:'#36D6A0'; font.pixelSize:15; font.bold:true }
                                        Text {
                                            Layout.fillWidth: true
                                            visible: diagnosticPage.okChecks.length === 0
                                            text: 'No hubo comprobaciones en estado correcto con la información disponible.'
                                            color: window.muted
                                            font.pixelSize: 11
                                            wrapMode: Text.WordWrap
                                        }
                                        Repeater {
                                            model: diagnosticPage.okChecks.slice(0, 3)
                                            delegate: ColumnLayout {
                                                required property int index
                                                required property var modelData
                                                Layout.fillWidth: true
                                                spacing: 2
                                                Text { Layout.fillWidth: true; text: (index + 1) + '- ' + (modelData.title || 'Punto correcto'); color: window.ink; font.pixelSize: 12; font.bold: true; wrapMode: Text.WordWrap }
                                                Text { Layout.fillWidth: true; text: 'Está bien porque ' + diagnosticPage.explanationForHealthyCheck(modelData); color: window.muted; font.pixelSize: 11; wrapMode: Text.WordWrap }
                                            }
                                        }
                                    }
                                    Rectangle { Layout.fillWidth:true; height:1; color:Qt.alpha(window.brandBlue,0.18) }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 7
                                        Text { text:'Lo que requiere atención:'; color:diagnosticPage.issueChecks.length > 0 ? '#E9B86B' : '#36D6A0'; font.pixelSize:15; font.bold:true }
                                        Text {
                                            Layout.fillWidth: true
                                            visible: diagnosticPage.issueChecks.length === 0
                                            text: diagnosticPage.unknownChecks.length > 0 ? 'No se confirmaron fallos; hay lecturas sin verificar que impiden descartar por completo problemas intermitentes.' : 'No se detectaron fallos en las pruebas verificadas.'
                                            color: window.muted
                                            font.pixelSize: 11
                                            wrapMode: Text.WordWrap
                                        }
                                        Repeater {
                                            model: diagnosticPage.findingsExpanded ? diagnosticPage.issueChecks : diagnosticPage.issueChecks.slice(0, 3)
                                            delegate: ColumnLayout {
                                                required property int index
                                                required property var modelData
                                                Layout.fillWidth: true
                                                spacing: 2
                                                Text { Layout.fillWidth: true; text: (index + 1) + '- ' + (modelData.title || 'Punto a revisar') + (modelData.value ? ' · ' + modelData.value : ''); color: window.ink; font.pixelSize: 12; font.bold: true; wrapMode: Text.WordWrap }
                                                Text { Layout.fillWidth: true; text: 'Qué hacer: ' + diagnosticPage.solutionForCheck(modelData); color: window.muted; font.pixelSize: 11; wrapMode: Text.WordWrap }
                                            }
                                        }
                                        Rectangle {
                                            visible: diagnosticPage.issueChecks.length > 3
                                            Layout.fillWidth:true; Layout.preferredHeight:29; radius:8
                                            color:moreFindingsMouseLegacy.containsMouse?Qt.alpha(diagnosticPage.tone,0.10):'transparent'
                                            Text { anchors.centerIn:parent; text:diagnosticPage.findingsExpanded?'Mostrar menos  ⌃':'Ver más puntos a revisar  ⌄'; color:diagnosticPage.tone; font.pixelSize:11; font.bold:true }
                                            MouseArea { id:moreFindingsMouseLegacy; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:diagnosticPage.findingsExpanded=!diagnosticPage.findingsExpanded }
                                        }
                                    }
                                    Rectangle { Layout.fillWidth:true; height:1; color:Qt.alpha(window.brandBlue,0.18) }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Text { text:'Lo que pude identificar en tus sesiones registradas:'; color:window.ink; font.pixelSize:15; font.bold:true }
                                        Text { Layout.fillWidth: true; text: diagnosticPage.sessionObservation(); color: window.muted; font.pixelSize: 11; wrapMode: Text.WordWrap }
                                    }
                                    // Solo una conclusión adicional de la nube, si está disponible.
                                    // Nada de transcripción completa ni fuentes en el cuerpo del informe.
                                    Text {
                                        Layout.fillWidth:true
                                        visible: !window.internetOffline && aiMatches && aiDiagnostic.status === 'ready' &&
                                                 diagnosticPage.aiQuickSummary(aiDiagnostic.text).length > 0
                                        text: 'Sugerencia breve de IA: ' + diagnosticPage.aiQuickSummary(aiDiagnostic.text)
                                        textFormat: Text.PlainText
                                        color:window.ink; font.pixelSize:11
                                        wrapMode:Text.WordWrap
                                        lineHeight:1.25; lineHeightMode:Text.ProportionalHeight
                                    }
                                    Rectangle {
                                        // REBUILD 220: sin Internet no se ofrece consultar a la IA.
                                        visible:!window.internetOffline && (!aiMatches || aiDiagnostic.status==='unavailable' || aiDiagnostic.status==='error')
                                        Layout.preferredWidth:190; Layout.preferredHeight:30; radius:8
                                        color:aiConnectMouse.containsMouse?window.activeTheme.panel:Qt.alpha(window.brandBlue,0.12)
                                        border.width:1; border.color:Qt.alpha(window.brandBlue,0.30)
                                        Text { anchors.centerIn:parent; text:aiMatches && aiDiagnostic.status==='unavailable'?'Configurar CorePulse AI':'Consultar CorePulse AI'; color:window.ink; font.pixelSize:10; font.bold:true }
                                        MouseArea { id:aiConnectMouse; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                                            onClicked:{ if(aiMatches && aiDiagnostic.status==='unavailable') window.selectedPage='ai'; else corepulseAI.diagnose() } }
                                    }
                                }
                            }
                            // REBUILD 207: tutoriales por componente, no enlaces simulados a vídeos.
                            GlassPanel {
                                id: tutorialSummaryPanel
                                // REBUILD 220: recomendaciones con búsquedas en YouTube; sin Internet no se muestran.
                                visible:diagnosticPage.finished && !window.internetOffline
                                Layout.fillWidth:true
                                implicitHeight:tutorialColumn.implicitHeight + 26
                                radius:16
                                border.color:Qt.alpha(window.brandBlue,0.24)
                                ColumnLayout {
                                    id:tutorialColumn
                                    anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top
                                    anchors.margins:16; spacing:10
                                    RowLayout {
                                        Layout.fillWidth:true; spacing:9
                                        Glyph { kind:'spark_ai'; ink:window.brandBlue; Layout.preferredWidth:26; Layout.preferredHeight:26 }
                                        ColumnLayout {
                                            Layout.fillWidth:true; spacing:2
                                            Text { text:'Te recomendaría ver estos tutoriales para solucionar tus fallos concretos'; color:window.ink; font.pixelSize:16; font.bold:true; wrapMode: Text.WordWrap }
                                            Text { text:'Primero los problemas detectados; después, guías preventivas del resto de componentes.'; color:window.muted; font.pixelSize:11; wrapMode: Text.WordWrap }
                                        }
                                    }
                                    Text {
                                        Layout.fillWidth:true; wrapMode:Text.WordWrap
                                        visible:diagnosticPage.tutorialsExpanded
                                        text:'Primero usa el módulo de CorePulse. YouTube ofrece búsquedas opcionales, no vídeos verificados.'
                                        color:window.muted; font.pixelSize:11
                                    }
                                    Text {
                                        Layout.fillWidth:true
                                        visible: !diagnosticPage.tutorialsExpanded &&
                                                 diagnosticPage.tutorialCatalog().filter(function(x) { return x.state === 'critical' || x.state === 'attention' }).length === 0
                                        text: 'No hay un tutorial correctivo prioritario: no se confirmó un fallo concreto en estas categorías. Puedes ver guías de mantenimiento preventivo al desplegar el catálogo.'
                                        color:window.muted; font.pixelSize:11; wrapMode:Text.WordWrap
                                    }
                                    GridLayout {
                                        Layout.fillWidth:true
                                        columns: diagnosticScroller.width > 740 ? 2 : 1
                                        rowSpacing:10; columnSpacing:10
                                        Repeater {
                                            model:diagnosticPage.tutorialsExpanded ? diagnosticPage.tutorialCatalog() :
                                                  diagnosticPage.tutorialCatalog().filter(function(x) { return x.state === 'critical' || x.state === 'attention' }).slice(0,2)
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth:true
                                                Layout.preferredWidth:(tutorialColumn.width - (diagnosticScroller.width > 740 ? 10 : 0))/(diagnosticScroller.width > 740 ? 2 : 1)
                                                implicitHeight:tutorialCardColumn.implicitHeight + 22
                                                radius:13
                                                color:Qt.alpha(window.activeTheme.bgMid,0.28)
                                                border.width:1
                                                border.color:Qt.alpha(modelData.accent,0.26)
                                                ColumnLayout {
                                                    id:tutorialCardColumn
                                                    anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top
                                                    anchors.margins:11; spacing:8
                                                    RowLayout {
                                                        Layout.fillWidth:true; spacing:8
                                                        Rectangle {
                                                            Layout.preferredHeight:35; Layout.preferredWidth:35; radius:10
                                                            color:Qt.alpha(modelData.accent,0.12)
                                                            Glyph { anchors.centerIn:parent; width:22; height:22; kind:modelData.icon; ink:modelData.accent }
                                                        }
                                                        Text { Layout.fillWidth:true; text:diagnosticPage.tutorialCardTitle(modelData); color:window.ink; font.pixelSize:13; font.bold:true; wrapMode:Text.WordWrap }
                                                        Text { text:modelData.state==='critical'?'URGENTE':modelData.state==='attention'?'REVISAR':modelData.state==='na'?'N/A':'GUÍA'; color:modelData.state==='critical'?'#F36B75':modelData.state==='attention'?'#E9B86B':modelData.accent; font.pixelSize:9; font.bold:true }
                                                    }
                                                    Text { Layout.fillWidth:true; text:'Relacionado con: ' + modelData.description; color:window.muted; font.pixelSize:11; wrapMode:Text.WordWrap }
                                                    Text { Layout.fillWidth:true; visible:diagnosticPage.tutorialsExpanded; text:modelData.model ? 'Modelo: '+modelData.model : 'Modelo no confirmado · búsqueda general'; color:window.muted; font.pixelSize:10; wrapMode:Text.WordWrap; elide:Text.ElideRight }
                                                    RowLayout {
                                                        Layout.fillWidth:true; spacing:8
                                                        Rectangle {
                                                            Layout.fillWidth:true; Layout.preferredHeight:35; radius:9
                                                            color:openCoreMouse.containsMouse ? Qt.alpha(modelData.accent,0.20) : Qt.alpha(modelData.accent,0.09)
                                                            border.width:1; border.color:Qt.alpha(modelData.accent,0.38)
                                                            Text { anchors.centerIn:parent; text:'Abrir en CorePulse'; color:window.ink; font.pixelSize:11; font.bold:true }
                                                            MouseArea {
                                                                id:openCoreMouse; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                                                                onClicked:diagnosticPage.openCategory(modelData.key)
                                                            }
                                                        }
                                                        Rectangle {
                                                            Layout.fillWidth:true; Layout.preferredHeight:35; radius:9
                                                            color:tutorialLinkMouse.containsMouse ? Qt.alpha(modelData.accent,0.16) : 'transparent'
                                                            border.width:1; border.color:Qt.alpha(window.activeTheme.panelBorder,0.60)
                                                            Text { anchors.centerIn:parent; text:'Tutorial en YouTube ↗'; color:window.muted; font.pixelSize:11; font.bold:true }
                                                            MouseArea {
                                                                id:tutorialLinkMouse; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                                                                onClicked:Qt.openUrlExternally(diagnosticPage.tutorialSearchUrl(modelData))
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                    Rectangle {
                                        visible:diagnosticPage.tutorialCatalog().length > 0
                                        Layout.fillWidth:true; Layout.preferredHeight:30; radius:8
                                        color:moreTutorialMouse.containsMouse?Qt.alpha(window.brandBlue,0.12):'transparent'
                                        Text { anchors.centerIn:parent; text:diagnosticPage.tutorialsExpanded?'Mostrar solo los principales  ⌃':'Ver todos los tutoriales  ('+diagnosticPage.tutorialCatalog().length+')  ⌄'; color:window.brandBlue; font.pixelSize:11; font.bold:true }
                                        MouseArea { id:moreTutorialMouse; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:diagnosticPage.tutorialsExpanded=!diagnosticPage.tutorialsExpanded }
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                Rectangle {
                                    visible: diagnostic.status === "complete" || diagnostic.status === "partial"
                                    Layout.preferredWidth: 142
                                    Layout.preferredHeight: 36
                                    radius: 10
                                    color: generateDiagnosticMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                    border.width: 1
                                    border.color: window.activeTheme.panelBorder
                                    opacity: reportExporter.data.busy ? 0.55 : 1
                                    Text { anchors.centerIn: parent; text: "PDF de salud"; color: window.ink; font.pixelSize: 10; font.bold: true }
                                    MouseArea { id: generateDiagnosticMouse; anchors.fill: parent; hoverEnabled: true; enabled: !reportExporter.data.busy; cursorShape: Qt.PointingHandCursor; onClicked: reportExporter.generateDiagnostic() }
                                }
                                Rectangle {
                                    visible: String(reportExporter.data.diagnosticPath || "").length > 0
                                    Layout.preferredWidth: 96
                                    Layout.preferredHeight: 36
                                    radius: 10
                                    color: openDiagnosticPdfMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                    border.width: 1
                                    border.color: window.activeTheme.panelBorder
                                    Text { anchors.centerIn: parent; text: "Abrir PDF"; color: window.ink; font.pixelSize: 10; font.bold: true }
                                    MouseArea { id: openDiagnosticPdfMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: reportExporter.openDiagnostic() }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 139
                                    Layout.preferredHeight: 36
                                    radius: 10
                                    color: openReportsFolderMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                    border.width: 1
                                    border.color: window.activeTheme.panelBorder
                                    Text { anchors.centerIn: parent; text: "Carpeta de reportes"; color: window.ink; font.pixelSize: 10; font.bold: true }
                                    MouseArea { id: openReportsFolderMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: reportExporter.openReportsFolder() }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 160
                                    Layout.preferredHeight: 36
                                    radius: 10
                                    color: diagnostic.status === "running" ? window.activeTheme.panel : repeatMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                    border.width: 1
                                    border.color: window.activeTheme.panelBorder
                                    Text { anchors.centerIn: parent; text: diagnostic.status === "complete" || diagnostic.status === "partial" ? "Repetir diagnóstico" : "Iniciar diagnóstico"; color: window.ink; font.pixelSize: 10; font.bold: true }
                                    MouseArea { id: repeatMouse; anchors.fill: parent; hoverEnabled: true; enabled: diagnostic.status !== "running"; cursorShape: Qt.PointingHandCursor; onClicked: { diagnosticPage.detailsExpanded = false;  diagnosticPage.findingsExpanded=false; diagnosticPage.tutorialsExpanded=false; diagnosticScroller.contentY=0; diagnosticSuite.start() } }
                                }
                                Rectangle {
                                    visible: diagnostic.status === "running"
                                    Layout.preferredWidth: 100
                                    Layout.preferredHeight: 36
                                    radius: 10
                                    color: cancelDiagnosticMouse.containsMouse ? window.activeTheme.panel : window.activeTheme.panelRaised
                                    border.width: 1
                                    border.color: window.activeTheme.panelBorder
                                    Text { anchors.centerIn: parent; text: "Cancelar"; color: window.ink; font.pixelSize: 10; font.bold: true }
                                    MouseArea { id: cancelDiagnosticMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: diagnosticSuite.cancel() }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: reportExporter.data.diagnosticStatus || ""
                                    color: window.muted
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }
                            }
                            GlassPanel {
                                id: parameterSummaryPanel
                                visible: diagnosticPage.finished
                                Layout.fillWidth: true
                                implicitHeight: parameterColumn.implicitHeight + 28
                                radius: 15
                                ColumnLayout {
                                    id: parameterColumn
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 14
                                    spacing: 9
                                    Rectangle {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 39
                                        radius: 10
                                        color: parameterMouse.containsMouse ? window.activeTheme.panelRaised : "transparent"
                                        RowLayout {
                                            anchors.fill: parent
                                            anchors.leftMargin: 8
                                            anchors.rightMargin: 8
                                            spacing: 12
                                            Text { Layout.fillWidth: true; text: "Parámetros y fuentes utilizadas · " + (diagnostic.parameters || []).length + " comprobaciones"; color: window.ink; font.pixelSize: 12; font.bold: true }
                                            Text { text: diagnosticPage.detailsExpanded ? "⌃" : "⌄"; color: window.activeTheme.cyan; font.pixelSize: 21; font.bold: true }
                                        }
                                        MouseArea { id: parameterMouse; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; hoverEnabled: true; onClicked: diagnosticPage.detailsExpanded = !diagnosticPage.detailsExpanded }
                                    }
                                    Text { Layout.fillWidth: true; visible: diagnosticPage.detailsExpanded; text: "Detalle técnico: valor real, modelo, fuente, fecha y motivo. N/A significa que no se pudo verificar, no que sea cero."; color: window.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                    Repeater {
                                        model: diagnosticPage.detailsExpanded ? (diagnostic.parameters || []) : []
                                        delegate: ColumnLayout {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            spacing: 3
                                            Text { Layout.fillWidth: true; text: (modelData.title || "Parámetro") + " · " + diagnosticPage.stateLabel(modelData.state); color: window.ink; font.pixelSize: 11; font.bold: true; wrapMode: Text.WordWrap }
                                            Text { Layout.fillWidth: true; text: "Valor: " + (modelData.value || "N/A") + (modelData.model ? "  ·  Modelo: " + modelData.model : ""); color: window.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                            Text { Layout.fillWidth: true; text: "Fuente: " + (modelData.source || "N/A") + " · Consolidado: " + (modelData.consolidatedAt || "N/A"); color: window.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                            Text { Layout.fillWidth: true; text: modelData.detail || "Sin detalle adicional."; color: window.muted; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                            Rectangle { Layout.fillWidth: true; height: 1; color: window.activeTheme.panelBorder; opacity: 0.45 }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Component {
                id:componentDetail
                ComponentDetail {
                    componentKind:window.selectedPage
                    onGoBack:window.selectedPage=window.componentBackTarget
                }
            }
            Component {
                id:networkComponent
                NetworkPage { onGoBack: window.selectedPage = "summary" }
            }
            Component {
                id:overlayComponent
                OverlayPage { onGoBack: window.selectedPage = "summary" }
            }
            Component {
                id:cleanupComponent
                CleanupPage { onGoBack:window.selectedPage="summary" }
            }
            Component {
                id:healthComponent
                HealthPage {
                    objectName: "healthPage"
                    requestedModule: window.selectedPage === "storage" ? "storage" :
                        
                        window.selectedPage === "startup" ? "auto" :
                        window.selectedPage === "repair" ? "repair" :
                        window.selectedPage === "restore" ? "recovery" :
                        window.selectedPage === "change_history" ? "history" :
                        window.selectedPage === "audio" ? "audio" :
                        window.selectedPage === "health_performance" ? "performance" :
                        window.selectedPage === "battery" ? "battery" : "auto"
                    onGoBack: window.selectedPage="summary"
                    onNavigateTo: function(target) { if (["cpu","gpu","ram"].indexOf(target) >= 0) window.componentBackTarget = "health"; window.selectedPage = target }
                }
            }
            Component {
                id:themesComponent
                ThemesPage {
                    themeCatalog: window.themeCatalog
                    selectedThemeId: window.selectedThemeId
                    onApplyTheme: function(themeId) { themeManager.applyTheme(themeId) }
                    onGoBack: window.selectedPage = "summary"
                }
            }
            Component {
                id:tweaksComponent
                TweaksPage {
                    focusRequest:window.tweakFocus
                    onGoBack:window.selectedPage="summary"
                }
            }
            Component {
                id:readingsComponent
                Item {
                    id: readingsPage
                    readonly property var readingRows:telemetry && telemetry.metrics ? (telemetry.metrics.readings || []) : []
                    readonly property string count:telemetry && telemetry.metrics ? (telemetry.metrics.coverage || "N/A") : "N/A"
                    ColumnLayout {
                        anchors.fill:parent;anchors.margins:0
                        spacing:14
                        RowLayout {
                            Layout.fillWidth:true;spacing:12
                            Glyph { Layout.preferredWidth:36; Layout.preferredHeight:36; kind:"trace"; ink:window.purple }
                            ColumnLayout {
                                Layout.fillWidth:true;Layout.minimumWidth:0;spacing:3
                                Text {text:"Lecturas disponibles";color:window.ink;font.pixelSize:18;font.bold:true}
                                Text {text:"Verificación de las siete métricas del equipo";color:window.muted;font.pixelSize:11}
                            }
                            Item { Layout.fillWidth: true }  // REBUILD 214: contador y «Volver» al borde derecho
                            Rectangle {
                                Layout.preferredWidth:62;Layout.preferredHeight:34
                                radius:10;color:window.activeTheme.panelRaised
                                Text {anchors.centerIn:parent;text:readingsPage.count;color:window.purple;font.bold:true;font.pixelSize:17}
                            }
                            HeaderAction { label:"Volver"; onActivated:window.selectedPage="summary" }
                        }
                        Text {
                            Layout.fillWidth:true
                            text:"Las lecturas sin sensor confirmado se muestran como N/A. Las estimaciones se identifican expresamente."
                            wrapMode:Text.WordWrap;color:window.muted;font.pixelSize:11
                        }
                        // Mantener la barra fuera del contentItem: un Flickable reubica a sus hijos visuales.
                        Item {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            FastFlickable {
                                id:readingsScroll
                                anchors.fill: parent
                                contentWidth:width
                                contentHeight:readingsList.implicitHeight
                                clip:true;boundsBehavior:Flickable.StopAtBounds
                                // Dejar un canal de 16 px evita que la barra tape los valores.
                                Column {
                                    id:readingsList
                                    width:Math.max(0,readingsScroll.width-16)
                                    spacing:8
                                    Repeater {
                                        model:readingsPage.readingRows
                                        delegate:GlassPanel {
                                            id:readingEntry
                                            required property var modelData
                                            width:readingsList.width
                                            height:Math.max(73,infoColumn.implicitHeight+19)
                                            radius:13;color:window.activeTheme.panel;border.width:1;border.color:window.activeTheme.panelBorder
                                            readonly property color stateTone:modelData.status==="Disponible"?"#43D6B3":
                                                                                 modelData.status==="Evaluando"?"#E8B75A":"#929DAF"
                                            RowLayout {
                                                anchors.fill:parent;anchors.margins:13;spacing:11
                                                Rectangle {
                                                    Layout.preferredWidth:8;Layout.preferredHeight:8;radius:4
                                                    color:readingEntry.stateTone
                                                }
                                                ColumnLayout {
                                                    id:infoColumn
                                                    Layout.fillWidth:true;Layout.minimumWidth:0;spacing:3
                                                    Text {
                                                        Layout.fillWidth:true;text:readingEntry.modelData.name
                                                        color:window.ink;font.pixelSize:13;font.bold:true;elide:Text.ElideRight
                                                    }
                                                    Text {
                                                        Layout.fillWidth:true
                                                        text:"Fuente: "+readingEntry.modelData.source
                                                        color:window.muted;font.pixelSize:10;elide:Text.ElideRight
                                                        ToolTip.visible:sourceHover.containsMouse && truncated
                                                        ToolTip.text:"Fuente: "+readingEntry.modelData.source
                                                        MouseArea {
                                                            id:sourceHover;anchors.fill:parent
                                                            hoverEnabled:true;acceptedButtons:Qt.NoButton
                                                        }
                                                    }
                                                }
                                                ColumnLayout {
                                                    Layout.alignment:Qt.AlignVCenter|Qt.AlignRight
                                                    Layout.preferredWidth:Math.min(164,readingsList.width*0.32)
                                                    spacing:4
                                                    Text {
                                                        Layout.fillWidth:true
                                                        text:readingEntry.modelData.value
                                                        horizontalAlignment:Text.AlignRight
                                                        color:window.ink;font.bold:true;font.pixelSize:13
                                                        elide:Text.ElideRight
                                                    }
                                                    Text {
                                                        Layout.fillWidth:true;text:readingEntry.modelData.status
                                                        horizontalAlignment:Text.AlignRight
                                                        color:readingEntry.stateTone;font.pixelSize:10
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            ThinScroll {
                                target: readingsScroll
                                anchors.top: parent.top
                                anchors.bottom: parent.bottom
                                anchors.right: parent.right
                                anchors.rightMargin: 2
                            }
                        }
                    }
                }
            }
            Component {
                id:placeholderComponent
                GlassPanel {
                    radius:22;color:window.activeTheme.panel;border.width:1;border.color:window.activeTheme.panelBorder
                    Column {
                        anchors.centerIn:parent;spacing:17;width:Math.min(parent.width-40,510)
                        Glyph {anchors.horizontalCenter:parent.horizontalCenter;width:45;height:45;kind:"tools";ink:window.cyan}
                        Text {
                            anchors.horizontalCenter:parent.horizontalCenter
                            text:window.pageTitle(window.selectedPage)
                            font.pixelSize:22;font.bold:true;color:window.ink
                        }
                        Text {
                            width:parent.width
                            text:"Módulo pendiente de reconstrucción. Esta versión es una base nueva y no incluye todavía las funciones del proyecto anterior."
                            wrapMode:Text.WordWrap;horizontalAlignment:Text.AlignHCenter
                            font.pixelSize:14;lineHeight:1.3;color:window.muted
                        }
                        Rectangle {
                            anchors.horizontalCenter:parent.horizontalCenter
                            width:190;height:43;radius:12;color:"#1B425E"
                            Text {anchors.centerIn:parent;text:"Volver al Resumen";font.bold:true;color:"#EFF6FF";font.pixelSize:13}
                            MouseArea {anchors.fill:parent;cursorShape:Qt.PointingHandCursor;onClicked:window.selectedPage="summary"}
                        }
                    }
                }
            }
        }
        MouseArea {
            anchors.left:parent.left;anchors.top:parent.top;anchors.bottom:parent.bottom
            anchors.topMargin:8;anchors.bottomMargin:8
            width:6;cursorShape:Qt.SizeHorCursor
            onPressed:if(window.visibility===Window.Windowed)window.startSystemResize(Qt.LeftEdge)
        }
        MouseArea {
            anchors.top:parent.top;anchors.left:parent.left;anchors.right:parent.right
            anchors.leftMargin:8;anchors.rightMargin:8
            height:6;cursorShape:Qt.SizeVerCursor
            onPressed:if(window.visibility===Window.Windowed)window.startSystemResize(Qt.TopEdge)
        }
        MouseArea {
            anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom
            width:6;cursorShape:Qt.SizeHorCursor
            onPressed:if(window.visibility===Window.Windowed)window.startSystemResize(Qt.RightEdge)
        }
        MouseArea {
            anchors.bottom:parent.bottom;anchors.left:parent.left;anchors.right:parent.right
            height:6;cursorShape:Qt.SizeVerCursor
            onPressed:if(window.visibility===Window.Windowed)window.startSystemResize(Qt.BottomEdge)
        }

        // Confirmación explícita: la alerta de 10 h nunca reinicia el equipo automáticamente.
        Popup {
            id: restartDialog
            parent: Overlay.overlay
            modal: true; focus: true; padding: 22
            closePolicy: Popup.CloseOnEscape
            Overlay.modal: Rectangle { color: "#B20C0C16" }
            width: Math.max(1, Math.min(parent.width - 32, 470))
            height: Math.max(1, Math.min(parent.height - 32, restartColumn.implicitHeight + 44))
            x: Math.round((parent.width - width) / 2)
            y: Math.round((parent.height - height) / 2)
            background: ModalSurface {}
            onClosed: { window.restartConfirmOpen = false; window.restartResultOpen = false }
            contentItem: ColumnLayout {
                id: restartColumn
                spacing: 18
                Text { Layout.fillWidth: true; text: window.restartConfirmOpen ? "Confirmar reinicio" : "Estado del reinicio"; color: window.ink; font.pixelSize: 18; font.bold: true; wrapMode: Text.WordWrap }
                Text { Layout.fillWidth: true; text: window.restartConfirmOpen ? "CorePulse detectó más de 10 horas de actividad del sistema. Guarda tu trabajo: Windows cerrará las aplicaciones y reiniciará el PC 60 segundos después de confirmar." : systemActions.status; color: window.muted; font.pixelSize: 13; wrapMode: Text.WordWrap }
                Rectangle { Layout.fillWidth: true; height: 1; color: Qt.alpha(window.ink, 0.10) }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Item { Layout.fillWidth: true }
                    Rectangle {
                        Layout.preferredWidth: 98; Layout.preferredHeight: 38; radius: 10
                        color: cancelRestartMouse.containsMouse ? "#323441" : themeManager.palette.panelRaised
                        border.width: 1; border.color: themeManager.palette.panelBorder
                        Text { anchors.centerIn: parent; text: window.restartConfirmOpen ? "Cancelar" : "Cerrar"; color: window.ink; font.pixelSize: 12 }
                        MouseArea { id: cancelRestartMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { window.restartConfirmOpen = false; window.restartResultOpen = false } }
                    }
                    Rectangle {
                        Layout.preferredWidth: window.restartConfirmOpen ? 145 : 155
                        Layout.preferredHeight: 38; radius: 10
                        visible: window.restartConfirmOpen || systemActions.pending
                        color: confirmRestartMouse.containsMouse ? "#642F39" : "#432730"
                        border.width: 1; border.color: "#F36B75"
                        Text { anchors.centerIn: parent; text: window.restartConfirmOpen ? "Reiniciar en 60 s" : "Cancelar reinicio"; color: "#FFB3B8"; font.bold: true; font.pixelSize: 12 }
                        MouseArea {
                            id: confirmRestartMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (window.restartConfirmOpen) {
                                    window.restartResultOpen = true
                                    window.restartConfirmOpen = false
                                    systemActions.scheduleRestart()
                                } else systemActions.cancelRestart()
                            }
                        }
                    }
                }
            }
        }
    }

    // REBUILD 214: al terminar una partida se ofrece la limpieza (nunca durante el juego).
    property string cleanupOfferGame: ""
    Connections {
        target: gameSessions
        function onGameFinished(name, minutes) { window.cleanupOfferGame = name }
    }
    GlassPanel {
        id: cleanupOffer
        visible: window.cleanupOfferGame !== ""
        z: 1400
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 22
        width: 360; height: cleanupColumn.implicitHeight + 30; radius: 16
        color: "transparent"
        gradient: Gradient {
            GradientStop { position: 0.0; color: Qt.alpha(window.activeTheme.bgStart, 0.96) }
            GradientStop { position: 1.0; color: Qt.alpha(window.activeTheme.bgMid, 0.94) }
        }
        border.width: 1; border.color: Qt.alpha(window.activeTheme.cyan, 0.45)
        ColumnLayout {
            id: cleanupColumn
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 15
            spacing: 8
            Text { Layout.fillWidth: true; text: "Partida terminada · " + window.cleanupOfferGame; color: window.ink; font.pixelSize: 14; font.bold: true; elide: Text.ElideRight }
            Text { Layout.fillWidth: true; text: "Ahora que terminaste, ¿quieres limpiar archivos temporales? Durante el juego no se limpia para no causar tirones."; color: window.muted; font.pixelSize: 12; wrapMode: Text.WordWrap }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Rectangle {
                    Layout.preferredWidth: 130; Layout.preferredHeight: 32; radius: 9
                    color: Qt.alpha(window.activeTheme.cyan, cleanNowMouse.containsMouse ? 0.30 : 0.18)
                    border.width: 1; border.color: window.activeTheme.cyan
                    Text { anchors.centerIn: parent; text: "Limpiar ahora"; color: window.ink; font.pixelSize: 12; font.bold: true }
                    MouseArea { id: cleanNowMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { window.cleanupOfferGame = ""; window.selectedPage = "cleanup" } }
                }
                Rectangle {
                    Layout.preferredWidth: 100; Layout.preferredHeight: 32; radius: 9
                    color: laterMouse.containsMouse ? Qt.alpha(window.ink, 0.08) : "transparent"
                    border.width: 1; border.color: Qt.alpha(window.ink, 0.16)
                    Text { anchors.centerIn: parent; text: "Ahora no"; color: window.muted; font.pixelSize: 12 }
                    MouseArea { id: laterMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: window.cleanupOfferGame = "" }
                }
                Item { Layout.fillWidth: true }
            }
        }
    }

    // REBUILD 157: aviso rápido ajustado visualmente al estilo CorePulse
    // Resumen. La pantalla sigue visible; no se crean placas gris plomo.
    Item {
        id: offlineOverlay
        anchors.fill: parent
        z: 1500
        visible: window.internetOffline && !window.offlineNoticeDismissed
        Rectangle {
            anchors.fill: parent
            color: Qt.alpha(window.shellBgStart, 0.42)
        }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        GlassPanel {
            id: offlineCard
            anchors.centerIn: parent
            width: Math.min(402, Math.max(278, parent.width - 36))
            height: offlineColumn.implicitHeight + 42
            radius: 21
            clip: true
            // Cristal cromático del tema activo, no panelOpaque gris fijo.
            // Conserva contraste sin ocultar completamente el fondo real.
            color: "transparent"
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.alpha(window.activeTheme.bgStart, 0.94) }
                GradientStop { position: 0.55; color: Qt.alpha(window.activeTheme.bgMid, 0.91) }
                GradientStop { position: 1.0; color: Qt.alpha(window.activeTheme.bgEnd, 0.91) }
            }
            border.width: 1
            border.color: Qt.alpha(window.ink, 0.10)
            ColumnLayout {
                id: offlineColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 21
                spacing: 10
                Glyph {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 52
                    Layout.preferredHeight: 52
                    width: 52; height: 52
                    kind: "power_unplug"
                    ink: window.activeTheme.cyan
                    stroke: 2.1
                }
                Text {
                    Layout.fillWidth: true
                    Layout.topMargin: 3
                    text: "Sin conexión"
                    color: window.ink
                    font.pixelSize: 21
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                }
                Text {
                    Layout.fillWidth: true
                    text: "IA deshabilitada"
                    color: window.activeTheme.cyan
                    font.pixelSize: 14
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                }
                Text {
                    Layout.fillWidth: true
                    Layout.topMargin: 3
                    text: "CorePulse AI se reconectará cuando vuelva Internet. El monitoreo y las herramientas locales siguen disponibles."
                    color: window.muted
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                }
                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    spacing: 10
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 37
                        radius: 10
                        color: retryInternetMouse.containsMouse ? Qt.alpha(window.activeTheme.cyan, 0.13) : Qt.alpha(window.ink, 0.055)
                        border.width: 1
                        border.color: Qt.alpha(window.ink, 0.095)
                        Text {
                            anchors.centerIn: parent
                            text: connectivity.state.checking ? "Comprobando…" : "Reintentar"
                            color: window.ink
                            font.pixelSize: 11
                            font.bold: true
                        }
                        MouseArea {
                            id: retryInternetMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            enabled: !connectivity.state.checking
                            cursorShape: Qt.PointingHandCursor
                            onClicked: connectivity.checkNow()
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 37
                        radius: 10
                        color: continueOfflineMouse.containsMouse ? Qt.alpha(window.activeTheme.cyan, 0.13) : Qt.alpha(window.ink, 0.055)
                        border.width: 1
                        border.color: Qt.alpha(window.ink, 0.095)
                        Text {
                            anchors.centerIn: parent
                            text: "Continuar sin IA"
                            color: window.ink
                            font.pixelSize: 11
                            font.bold: true
                        }
                        MouseArea {
                            id: continueOfflineMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: window.offlineNoticeDismissed = true
                        }
                    }
                }
            }
        }
    }

}
