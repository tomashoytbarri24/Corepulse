import QtQuick

// Acción de encabezado con el mismo material del resto de botones.
CorePulseButton {
    property string label: ""
    signal activated()
    text: label
    implicitHeight: 35
    font.pixelSize: 11
    onClicked: activated()
}
