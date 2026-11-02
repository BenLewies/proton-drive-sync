// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Ben Lewies
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui

BarWidget {
    id: root
    moduleName: "bjl.proton-drive"
    property var status: ({text: "Proton …", detail: "Reading sync status"})
    property bool menuOpen: false
    function close() { menuOpen = false }
    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight
    IpcHandler {
        target: "bjl.proton-drive"
        function statusText(): string { return JSON.stringify(root.status) }
    }
    Process {
        id: poll
        command: ["python3", Qt.resolvedUrl("status.py").toString().replace("file://", "")]
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.status = JSON.parse(text) }
                catch (e) { root.status = {text: "Proton ?", detail: "Cannot read sync status", error: true} }
            }
        }
    }
    Timer {
        interval: 5000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: if (!poll.running) poll.running = true
    }
    WidgetButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        text: root.status.text
        labelVisible: false
        fixedWidth: vertical ? barSize : content.implicitWidth + scaledHorizontalMargin * 2
        fixedHeight: vertical ? barSize : -1
        Row {
            id: content
            anchors.centerIn: parent
            spacing: Style.space(7)
            Image {
                width: Style.space(20)
                height: width
                anchors.verticalCenter: parent.verticalCenter
                source: Qt.resolvedUrl(root.status.error ? "assets/bar-error.svg"
                        : root.status.busy ? "assets/bar-syncing.svg"
                        : root.status.synced ? "assets/bar-synced.svg" : "assets/bar-idle.svg")
                sourceSize: Qt.size(40, 40)
            }
            Text {
                visible: !button.vertical
                text: root.status.text
                color: button.foreground
                font.family: button.fontFamily
                font.pixelSize: button.fontSize
                textFormat: Text.PlainText
            }
        }
        foreground: root.status.error === true ? "#ef4444"
                    : root.status.busy === true ? "#a855f7"
                    : root.status.synced === true ? "#22c55e"
                    : (bar ? bar.barForeground : Color.foreground)
        active: false
        tooltipText: "Proton Drive\n" + root.status.detail
        // The bar API is supplied dynamically by Omarchy.
        // qmllint disable missing-property
        onTooltipTextChanged: if (tooltipHovered && root.bar) root.bar.showTooltip(button, tooltipText)
        // qmllint enable missing-property
        onPressed: function(mouseButton) {
            if (mouseButton === Qt.RightButton) root.menuOpen = !root.menuOpen
            else if (mouseButton === Qt.LeftButton)
                Quickshell.execDetached(["xdg-open", (root.status.localFolder || Quickshell.env("HOME") + "/ProtonDrive")])
        }
    }
    KeyboardPanel {
        anchorItem: button
        bar: root.bar
        owner: root
        open: root.menuOpen
        contentWidth: Style.space(220)
        contentHeight: actions.implicitHeight
        focusTarget: actions
        Column {
            id: actions
            width: parent.width
            Keys.onEscapePressed: root.close()
            Repeater {
                model: [
                    {label: "Open Proton Drive", destination: "https://drive.proton.me"},
                    {label: "Open local folder", destination: (root.status.localFolder || Quickshell.env("HOME") + "/ProtonDrive")}
                ]
                delegate: Button {
                    required property var modelData
                    width: actions.width
                    text: modelData.label
                    onClicked: {
                        root.close()
                        Quickshell.execDetached(["xdg-open", modelData.destination])
                    }
                }
            }
        }
    }
}
