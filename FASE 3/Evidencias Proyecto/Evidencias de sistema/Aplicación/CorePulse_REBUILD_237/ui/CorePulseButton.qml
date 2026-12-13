import QtQuick
import QtQuick.Controls

// REBUILD 224: única apariencia para acciones convencionales de las pantallas.
// Los controles especializados (OSD, indicadores, selectores) no usan este estilo.
AbstractButton {
    id: control
    property bool available: true
    property bool emphasized: false
    property bool selected: false
    property bool secondary: false
    property bool destructive: false
    property bool actionStyle: false
    property bool solidStyle: false
    property bool compact: false
    property bool showToggle: false
    property color accentColor: themeManager.palette.accent

    enabled: available
    implicitWidth: Math.max(compact ? 38 : 90,
                            buttonLabel.implicitWidth + (showToggle ? 82 : compact ? 18 : 28))
    implicitHeight: 36
    font.pixelSize: 12
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0

    background: Rectangle {
        radius: 10
        border.width: 1
        border.color: control.emphasized || control.solidStyle
            ? (control.enabled ? themeManager.palette.action : themeManager.palette.actionMuted)
            : themeManager.palette.panelBorder
        color: (control.emphasized || control.solidStyle)
            ? (control.enabled ? (control.down ? Qt.darker(themeManager.palette.action, 1.10)
                : control.hovered ? Qt.lighter(themeManager.palette.action, 1.07)
                : themeManager.palette.action) : themeManager.palette.actionMuted)
            : control.down ? Qt.tint(themeManager.palette.panel, Qt.alpha(control.accentColor, 0.15))
            : control.hovered ? Qt.tint(themeManager.palette.panel, Qt.alpha(control.accentColor, 0.10))
            : control.selected || control.checked ? Qt.tint(themeManager.palette.panel, Qt.alpha(control.accentColor, 0.07))
            : themeManager.palette.panel
        opacity: control.enabled ? 1 : 0.57
        Behavior on color { ColorAnimation { duration: 100 } }
    }
    contentItem: Item {
        Row {
            anchors.centerIn: parent
            spacing: 10
            Text {
                id: buttonLabel
                text: control.text
                width: Math.min(implicitWidth, Math.max(0, control.width - (control.showToggle ? 84 : 26)))
                horizontalAlignment: Text.AlignHCenter
                color: !control.enabled ? themeManager.palette.muted
                     : control.emphasized || control.solidStyle ? themeManager.palette.actionText
                     : control.destructive ? "#F0A5AE" : control.inkButtonText
                font.pixelSize: control.font.pixelSize
                font.weight: Font.DemiBold
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }
            Rectangle {
                visible: control.showToggle
                width: control.showToggle ? 38 : 0
                height: 20
                radius: 10
                anchors.verticalCenter: buttonLabel.verticalCenter
                color: control.selected || control.checked ? themeManager.palette.cyan : Qt.alpha(themeManager.palette.muted, 0.40)
                Rectangle {
                    width: 14; height: 14; radius: 7; y: 3
                    x: control.selected || control.checked ? parent.width - width - 3 : 3
                    color: "#FFFFFF"
                    Behavior on x { NumberAnimation { duration: 130 } }
                }
            }
        }
    }
    readonly property color inkButtonText: actionStyle ? themeManager.palette.action : themeManager.palette.ink
}
