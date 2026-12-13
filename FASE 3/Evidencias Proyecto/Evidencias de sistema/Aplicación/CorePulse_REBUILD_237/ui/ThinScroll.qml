import QtQuick

// Barra vertical reutilizable. Las páginas se desplazan con rueda o touchpad;
// el contenido no se arrastra con el botón izquierdo.
Item {
    id: rail
    required property Flickable target
    width: 9
    visible: target && target.contentHeight > target.height + 1
    readonly property real scrollRange: Math.max(0, target.contentHeight - target.height)
    readonly property real travel: Math.max(0, height - thumb.height)

    Rectangle {
        anchors.fill: parent
        radius: 4
        color: dragger.containsMouse ? "#263244" : "transparent"
    }

    Rectangle {
        id: thumb
        x: 1
        width: 7
        height: Math.min(rail.height, Math.max(32, rail.height * Math.min(1, rail.target.height / Math.max(1, rail.target.contentHeight))))
        y: rail.scrollRange > 0 ? Math.max(0, Math.min(rail.travel, rail.target.contentY / rail.scrollRange * rail.travel)) : 0
        radius: 3
        color: dragger.pressed ? "#74829B" : dragger.containsMouse ? "#596A83" : "#3A465B"
    }
    // MouseArea fija al rail: al mover el thumb, las coordenadas del ratón
    // no se recalculan contra un elemento que también se está moviendo.
    MouseArea {
        id: dragger
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        property real originY: 0
        property real originScroll: 0
        onPressed: function(mouse) {
            if (rail.scrollRange <= 0) return
            const onThumb = mouse.y >= thumb.y && mouse.y <= thumb.y + thumb.height
            if (!onThumb) {
                rail.target.contentY = Math.max(0, Math.min(rail.scrollRange,
                    (mouse.y - thumb.height / 2) / Math.max(1, rail.travel) * rail.scrollRange))
            }
            originY = mouse.y
            originScroll = rail.target.contentY
        }
        onPositionChanged: function(mouse) {
            if (!pressed || rail.travel <= 0) return
            rail.target.contentY = Math.max(0, Math.min(rail.scrollRange,
                originScroll + (mouse.y - originY) * rail.scrollRange / rail.travel))
        }
    }
}
