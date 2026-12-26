/* The slideshow in its own window, opened by the Discover button in the side menu.
   SPDX-License-Identifier: GPL-3.0-or-later
*/

import QtQuick
import QtQuick.Window

Window {
    id: discoverWindow

    width: Math.min(1180, Screen.desktopAvailableWidth * 0.92)
    height: Math.min(680, Screen.desktopAvailableHeight * 0.88)
    title: "Kiro"
    color: "#020617"
    // Tiling window managers let a dialog float.
    flags: Qt.Dialog

    function open() {
        show();
        raise();
        requestActivate();
    }

    // Loaded only while the window is open: the pictures take memory, and each opening starts at the first slide.
    Loader {
        id: tourLoader
        anchors.fill: parent
        active: discoverWindow.visible
        source: "show.qml"
        onLoaded: {
            item.tour = true;
            item.activatedInCalamares = true;
        }
    }

    Shortcut {
        sequence: "Escape"
        // With a desktop open, Escape goes back to the overview first (show.qml).
        enabled: !(tourLoader.item && tourLoader.item.opened)
        onActivated: discoverWindow.close()
    }
}
