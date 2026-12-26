/* The side menu of the Kiro installer: looks like Calamares' own widget menu, plus a Discover button.

   Based on the Calamares QML sidebar sample.
   SPDX-FileCopyrightText: 2020 Adriaan de Groot <groot@kde.org>
   SPDX-FileCopyrightText: 2021 Anke Boersma <demm@kaosx.us>
   SPDX-License-Identifier: GPL-3.0-or-later
*/

import io.calamares.ui 1.0
import io.calamares.core 1.0

import QtQuick
import QtQuick.Layouts

Rectangle {
    id: sideBar
    color: Branding.styleString(Branding.SidebarBackground)

    component MetaButton: Rectangle {
        id: metaButton
        property string label: ""
        signal clicked()
        Layout.fillWidth: true
        implicitHeight: 28
        color: metaArea.containsMouse ? Qt.lighter(sideBar.color, 1.6) : "transparent"
        Text {
            anchors.fill: parent
            anchors.leftMargin: 4; anchors.rightMargin: 4
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: metaButton.label
            color: Branding.styleString(Branding.SidebarText)
            font.pointSize: 8
            fontSizeMode: Text.HorizontalFit
            minimumPointSize: 6
            elide: Text.ElideRight
        }
        MouseArea {
            id: metaArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: metaButton.clicked()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Image {
            Layout.topMargin: 10
            Layout.bottomMargin: 8
            Layout.preferredWidth: 80
            Layout.preferredHeight: 80
            Layout.alignment: Qt.AlignHCenter
            source: "file:/" + Branding.imagePath(Branding.ProductLogo)
            fillMode: Image.PreserveAspectFit
            sourceSize.width: 160
            sourceSize.height: 160
            mipmap: true
        }

        Repeater {
            model: ViewManager
            Rectangle {
                readonly property bool current: index === ViewManager.currentStepIndex
                Layout.fillWidth: true
                Layout.leftMargin: 3
                Layout.rightMargin: 3
                implicitHeight: 39
                color: Branding.styleString(current ? Branding.SidebarBackgroundCurrent : Branding.SidebarBackground)
                Text {
                    anchors.fill: parent
                    anchors.leftMargin: 6; anchors.rightMargin: 6
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: Branding.styleString(parent.current ? Branding.SidebarTextCurrent : Branding.SidebarText)
                    text: display
                    font.pointSize: 11
                    fontSizeMode: Text.HorizontalFit
                    minimumPointSize: 7
                    elide: Text.ElideRight
                }
            }
        }

        Item { Layout.fillHeight: true }

        Text {
            Layout.fillWidth: true
            Layout.leftMargin: 8; Layout.rightMargin: 8
            Layout.bottomMargin: 9
            horizontalAlignment: Text.AlignHCenter
            text: qsTr("New here? Take a look.")
            color: "#6EE7B7"
            font.pointSize: 9
            wrapMode: Text.WordWrap
        }

        // Opens the slideshow at any moment, also before the install.
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 12
            Layout.rightMargin: 12
            Layout.bottomMargin: 14
            implicitHeight: 40
            radius: 20
            // A soft glow until the first click: here is something to see.
            Rectangle {
                id: discoverGlow
                property bool seen: false
                anchors.fill: parent; anchors.margins: -4
                radius: height / 2
                color: "transparent"
                border.color: "#6EE7B7"; border.width: 2
                opacity: 0
                SequentialAnimation on opacity {
                    running: !discoverGlow.seen
                    loops: Animation.Infinite
                    alwaysRunToEnd: true
                    NumberAnimation { from: 0; to: 0.9; duration: 900; easing.type: Easing.InOutSine }
                    NumberAnimation { from: 0.9; to: 0; duration: 900; easing.type: Easing.InOutSine }
                    PauseAnimation { duration: 1400 }
                }
            }
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: discoverArea.containsMouse ? "#38BDF8" : "#0EA5E9" }
                GradientStop { position: 1.0; color: discoverArea.containsMouse ? "#6EE7B7" : "#34D399" }
            }
            Text {
                id: discoverLabel
                anchors.fill: parent
                anchors.leftMargin: 6; anchors.rightMargin: 6
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: qsTr("Discover %1").arg("Kiro")
                color: "#020617"
                font.weight: Font.Bold
                font.pointSize: 11
                fontSizeMode: Text.HorizontalFit
                minimumPointSize: 7
                elide: Text.ElideRight
            }
            MouseArea {
                id: discoverArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    discoverGlow.seen = true;
                    discoverWindow.open();
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.bottomMargin: 4
            spacing: 0
            MetaButton {
                label: qsTranslate("calamares-sidebar", "About", "@button")
                onClicked: debug.about()
            }
            MetaButton {
                visible: debug.enabled
                label: qsTranslate("calamares-sidebar", "Debug", "@button")
                onClicked: debug.toggle()
            }
        }
    }

    DiscoverWindow {
        id: discoverWindow
    }
}
