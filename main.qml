import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    width: 780
    height: 460
    minimumWidth: 680
    minimumHeight: 400
    title: "Kalah"
    visible: true

    // ── palette ────────────────────────────────────────────────────────
    readonly property color cBoard  : "#7B4A2D"
    readonly property color cPit    : "#3E2010"
    readonly property color cSeed   : "#F0D080"
    readonly property color cActive : "#C8902A"
    readonly property color cHL     : "#FFD700"
    readonly property color cText   : "#FFF0C8"
    readonly property color cDim    : "#888868"

    Rectangle {
        anchors.fill: parent
        color: cBoard

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 16

            // ── status ────────────────────────────────────────────────
            ColumnLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 4

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: {
                        if (backend.animating) return "…"
                        if (backend.result !== -2) {
                            if (backend.result === -1) return "Draw!"
                            return backend.result === backend.humanPlayer
                                   ? "You win!" : "AI wins!"
                        }
                        return backend.currentPlayer === backend.humanPlayer
                               ? "Your turn" : "AI thinking…"
                    }
                    color: cHL
                    font.pixelSize: 20
                    font.bold: true
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: {
                        var y = backend.humanPlayer === 0 ? 6 : 13
                        var a = backend.humanPlayer === 0 ? 13 : 6
                        return "You: " + backend.board[y] + "     AI: " + backend.board[a]
                    }
                    color: cText
                    font.pixelSize: 14
                }
            }

            // ── board ─────────────────────────────────────────────────
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 14

                StoreBox { storeIndex: 13; label: backend.humanPlayer === 1 ? "Your\nstore" : "AI\nstore" }

                ColumnLayout {
                    spacing: 10
                    RowLayout {
                        spacing: 10
                        Repeater {
                            model: [12, 11, 10, 9, 8, 7]
                            PitButton { pitIndex: modelData; owner: 1 }
                        }
                    }
                    RowLayout {
                        spacing: 10
                        Repeater {
                            model: [0, 1, 2, 3, 4, 5]
                            PitButton { pitIndex: modelData; owner: 0 }
                        }
                    }
                }

                StoreBox { storeIndex: 6; label: backend.humanPlayer === 0 ? "Your\nstore" : "AI\nstore" }
            }

            // ── controls ──────────────────────────────────────────────
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 24

                Button { text: "New Game"; onClicked: backend.newGame() }

                Text { text: "Play as:"; color: cText; font.pixelSize: 14; verticalAlignment: Text.AlignVCenter }

                ButtonGroup { id: sideGroup }

                Button {
                    text: "First (P1)"; checkable: true
                    checked: backend.humanPlayer === 0
                    ButtonGroup.group: sideGroup
                    onClicked: if (checked) backend.setHumanPlayer(0)
                }
                Button {
                    text: "Second (P2)"; checkable: true
                    checked: backend.humanPlayer === 1
                    ButtonGroup.group: sideGroup
                    onClicked: if (checked) backend.setHumanPlayer(1)
                }
            }

            // ── AI strength ───────────────────────────────────────────
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 10

                Text {
                    text: "AI strength:"
                    color: cText
                    font.pixelSize: 13
                    verticalAlignment: Text.AlignVCenter
                }
                Text {
                    text: "Easy"
                    color: cDim
                    font.pixelSize: 12
                    verticalAlignment: Text.AlignVCenter
                }
                Slider {
                    id: strengthSlider
                    from: 1; to: 5; stepSize: 1
                    value: backend.strength
                    implicitWidth: 160
                    onMoved: backend.setStrength(Math.round(value))
                }
                Text {
                    text: "Hard"
                    color: cDim
                    font.pixelSize: 12
                    verticalAlignment: Text.AlignVCenter
                }
                Text {
                    text: Math.round(strengthSlider.value)
                    color: cHL
                    font.pixelSize: 14
                    font.bold: true
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 4
                }
            }
        }
    }

    // ── PitButton ──────────────────────────────────────────────────────
    component PitButton: Rectangle {
        id: pitRoot
        property int pitIndex
        property int owner

        readonly property bool isActive:
            !backend.animating &&
            !backend.done &&
            backend.currentPlayer === owner &&
            backend.currentPlayer === backend.humanPlayer &&
            backend.board[pitIndex] > 0

        // animation bookkeeping — initialised in Component.onCompleted
        property int  seeds:      backend.board[pitIndex]
        property int  prevSeeds:  0
        property int  seenGameId: -1
        property bool ready:      false

        Component.onCompleted: {
            prevSeeds  = seeds
            seenGameId = backend.gameId
            ready      = true
        }

        onSeedsChanged: {
            if (!ready) return
            // new game reset — sync without animating
            if (seenGameId !== backend.gameId) {
                seenGameId = backend.gameId
                prevSeeds  = seeds
                return
            }
            if (seeds > prevSeeds)               receiveAnim.restart()
            else if (seeds === 0 && prevSeeds > 0) sowAnim.restart()
            prevSeeds = seeds
        }

        width: 72; height: 72
        radius: width / 2
        scale: 1.0
        transformOrigin: Item.Center

        color: isActive
               ? (ma.containsMouse ? Qt.lighter(cActive, 1.3) : cActive)
               : cPit
        border.color: backend.currentPlayer === owner && !backend.done ? cHL : "transparent"
        border.width: 2

        Behavior on color { ColorAnimation { duration: 120 } }

        // gold flash overlay — shown when seeds arrive
        Rectangle {
            id: flashRect
            anchors.fill: parent
            anchors.margins: 2
            radius: parent.radius
            color: cHL
            opacity: 0
            z: 1
        }

        Text {
            anchors.centerIn: parent
            text: seeds
            color: isActive ? cSeed : cDim
            font.pixelSize: 22
            font.bold: true
            z: 2
        }

        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: isActive ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: if (isActive) backend.makeMove(pitIndex)
            z: 3
        }

        // seeds arrive: gold flash
        SequentialAnimation {
            id: receiveAnim
            NumberAnimation { target: flashRect; property: "opacity"; to: 0.55; duration: 100 }
            NumberAnimation { target: flashRect; property: "opacity"; to: 0;    duration: 380; easing.type: Easing.OutCubic }
        }

        // pit sown: shrink then pop back
        SequentialAnimation {
            id: sowAnim
            NumberAnimation { target: pitRoot; property: "scale"; to: 0.78; duration: 110; easing.type: Easing.InCubic }
            NumberAnimation { target: pitRoot; property: "scale"; to: 1.06; duration: 180; easing.type: Easing.OutCubic }
            NumberAnimation { target: pitRoot; property: "scale"; to: 1.0;  duration: 100 }
        }
    }

    // ── StoreBox ───────────────────────────────────────────────────────
    component StoreBox: Rectangle {
        id: storeRoot
        property int    storeIndex
        property string label

        property int  seeds:      backend.board[storeIndex]
        property int  prevSeeds:  0
        property int  seenGameId: -1
        property bool ready:      false

        Component.onCompleted: {
            prevSeeds  = seeds
            seenGameId = backend.gameId
            ready      = true
        }

        onSeedsChanged: {
            if (!ready) return
            if (seenGameId !== backend.gameId) {
                seenGameId = backend.gameId
                prevSeeds  = seeds
                return
            }
            if (seeds > prevSeeds) storeFlash.restart()
            prevSeeds = seeds
        }

        width: 72; height: 164
        radius: 16
        color: cPit
        border.color: cHL
        border.width: 1

        Rectangle {
            id: storeFlashRect
            anchors.fill: parent
            anchors.margins: 2
            radius: parent.radius
            color: cHL
            opacity: 0
            z: 1
        }

        ColumnLayout {
            anchors.centerIn: parent
            spacing: 6
            z: 2

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: seeds
                color: cSeed
                font.pixelSize: 28
                font.bold: true
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: label
                color: cText
                font.pixelSize: 11
                horizontalAlignment: Text.AlignHCenter
            }
        }

        SequentialAnimation {
            id: storeFlash
            NumberAnimation { target: storeFlashRect; property: "opacity"; to: 0.4;  duration: 130 }
            NumberAnimation { target: storeFlashRect; property: "opacity"; to: 0;    duration: 500; easing.type: Easing.OutCubic }
        }
    }
}
