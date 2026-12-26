/* === This file is part of Calamares - <https://calamares.io> ===
 *
 *   SPDX-FileCopyrightText: 2015 Teo Mrnjavac <teo@kde.org>
 *   SPDX-FileCopyrightText: 2018 Adriaan de Groot <groot@kde.org>
 *   SPDX-License-Identifier: GPL-3.0-or-later
 *
 *   Kiro install-time slideshow: real pictures (slides/), a few text slides, QR code to the Ko-fi shop.
 *   No QtQuick.Effects here: it draws nothing on a live system without 3D (virtual machines).
 *   All copy is sourced from the Kiro website feature list.
 */

import QtQuick
import calamares.slideshow 1.0

Presentation
{
    id: presentation

    fontFamily: "Noto Sans"
    titleColor: "#F1F5F9"
    textColor: "#CBD5E1"

    // Kiro brand backdrop behind every slide: near-black slate gradient.
    Rectangle {
        anchors.fill: parent
        z: -1
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#020617" }
            GradientStop { position: 1.0; color: "#0F172A" }
        }
    }

    function nextSlide() {
        presentation.goToNextSlide();
    }

    Timer {
        id: advanceTimer
        interval: 10000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    readonly property var editions: [
        { id: "awesome", name: "Awesome", pkg: "kiro-awesome" },
        { id: "bspwm", name: "Bspwm", pkg: "kiro-bspwm" },
        { id: "chadwm", name: "Chadwm", pkg: "kiro-chadwm" },
        { id: "cinnamon", name: "Cinnamon", pkg: "kiro-cinnamon" },
        { id: "dusk", name: "Dusk", pkg: "kiro-dusk" },
        { id: "gnome", name: "GNOME", pkg: "kirotux-gnome" },
        { id: "herbstluftwm", name: "Herbstluftwm", pkg: "kiro-hlwm" },
        { id: "hyprland-caelestia", name: "Hyprland Caelestia", pkg: "kiro-hyprland-caelestia" },
        { id: "hyprland-dms", name: "Hyprland DMS", pkg: "kiro-hyprland-dms" },
        { id: "hyprland-impasto", name: "Hyprland Impasto", pkg: "kiro-hyprland-impasto" },
        { id: "hyprland-noctalia", name: "Hyprland Noctalia", pkg: "kiro-hyprland-noctalia" },
        { id: "i3", name: "i3", pkg: "kiro-i3" },
        { id: "leftwm", name: "Leftwm", pkg: "kiro-leftwm" },
        { id: "mate", name: "MATE", pkg: "kirotux-mate" },
        { id: "niri-dms", name: "Niri DMS", pkg: "kiro-niri-dms" },
        { id: "niri-noctalia", name: "Niri Noctalia", pkg: "kiro-niri-noctalia" },
        { id: "ohmychadwm", name: "Ohmychadwm", pkg: "ohmychadwm" },
        { id: "plasma", name: "Plasma", pkg: "kirotux-plasma-premium" },
        { id: "qtile", name: "Qtile", pkg: "kiro-qtile" },
        { id: "wayfire", name: "Wayfire", pkg: "kiro-wayfire" },
        { id: "xfce", name: "XFCE", pkg: "kirotux-xfce-premium" },
        { id: "xmonad", name: "Xmonad", pkg: "kiro-xmonad" }
    ]

    readonly property color accentStart: "#0EA5E9"
    readonly property color accentEnd: "#34D399"
    // Sizes follow the slide: 1 unit = 1/640 of its height, less on a narrow window.
    readonly property real unit: Math.min(height / 640, width / 1100)

    // ── Building blocks of the picture slides ──────────────────────────────
    component Accent: Rectangle {
        width: 64 * presentation.unit; height: 4 * presentation.unit; radius: height / 2
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: presentation.accentStart }
            GradientStop { position: 1.0; color: presentation.accentEnd }
        }
    }

    component Kicker: Text {
        color: "#38BDF8"
        font.family: "Noto Sans"; font.bold: true
        font.pixelSize: 17 * presentation.unit
        font.letterSpacing: 2
        wrapMode: Text.WordWrap
        visible: text.length > 0
    }

    component Headline: Text {
        color: "#F8FAFC"
        font.family: "Noto Sans"; font.bold: true
        font.pixelSize: 38 * presentation.unit
        wrapMode: Text.WordWrap
    }

    component Body: Text {
        color: "#CBD5E1"
        font.family: "Noto Sans"
        font.pixelSize: 21 * presentation.unit
        lineHeight: 1.15
        wrapMode: Text.WordWrap
    }

    component Picture: Image {
        fillMode: Image.PreserveAspectCrop
        verticalAlignment: Image.AlignTop
        asynchronous: true
        smooth: true; mipmap: true
        clip: true
    }

    // The shop as a QR code: a phone is at hand during an install, a browser is not.
    component ShopCode: Row {
        id: shopCode
        property real size: 96 * presentation.unit
        spacing: 14 * presentation.unit
        Rectangle {
            width: shopCode.size; height: width; radius: width * 0.06
            color: "white"
            Image {
                anchors.fill: parent; anchors.margins: parent.width * 0.03
                source: "slides/qr-kofi.png"
                smooth: false
            }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4 * presentation.unit
            Text {
                text: qsTr("Scan with your phone")
                color: "#F1F5F9"
                font.family: "Noto Sans"; font.bold: true
                font.pixelSize: 17 * presentation.unit
            }
            Text {
                text: "ko-fi.com/erikdubois/shop"
                color: "#38BDF8"
                font.family: "Noto Sans"
                font.pixelSize: 16 * presentation.unit
            }
        }
    }

    component FullSlide: Slide {
        property string pkg: ""
        x: 0; y: 0
        width: presentation.width; height: presentation.height
    }

    // ── Full picture with the text over its darkened lower part ────────────
    component PictureSlide: FullSlide {
        id: pictureSlide
        property string picture: ""
        property string kicker: ""
        property string headline: ""
        property string body: ""
        property bool shop: false

        Picture { anchors.fill: parent; horizontalAlignment: Image.AlignLeft; source: pictureSlide.picture }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: parent.height * 0.62
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#00020617" }
                GradientStop { position: 0.45; color: "#D9020617" }
                GradientStop { position: 1.0; color: "#FA020617" }
            }
        }
        Column {
            anchors.left: parent.left; anchors.leftMargin: 52 * presentation.unit
            anchors.right: shopCode.visible ? shopCode.left : parent.right
            anchors.rightMargin: 40 * presentation.unit
            anchors.bottom: parent.bottom; anchors.bottomMargin: 36 * presentation.unit
            spacing: 11 * presentation.unit
            Accent {}
            Kicker { text: pictureSlide.kicker; width: parent.width }
            Headline { text: pictureSlide.headline; width: parent.width }
            Body { text: pictureSlide.body; width: parent.width }
        }
        ShopCode {
            id: shopCode
            visible: pictureSlide.shop
            anchors.right: parent.right; anchors.rightMargin: 40 * presentation.unit
            anchors.bottom: parent.bottom; anchors.bottomMargin: 40 * presentation.unit
        }
    }

    // ── Text on the left, a window of the app on the right ─────────────────
    component AppSlide: FullSlide {
        id: appSlide
        property string picture: ""
        property string kicker: ""
        property string headline: ""
        property var lines: []

        Column {
            anchors.left: parent.left; anchors.leftMargin: 52 * presentation.unit
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * 0.36
            spacing: 18 * presentation.unit
            Accent {}
            Kicker { text: appSlide.kicker; width: parent.width }
            Headline { text: appSlide.headline; width: parent.width; font.pixelSize: 34 * presentation.unit }
            Repeater {
                model: appSlide.lines
                Body { text: modelData; width: parent.width }
            }
        }
        Rectangle {
            anchors.right: parent.right; anchors.rightMargin: 40 * presentation.unit
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * 0.52; height: Math.min(parent.height * 0.78, width * 0.75)
            color: "#40FFFFFF"
            Picture {
                anchors.fill: parent; anchors.margins: 1
                horizontalAlignment: Image.AlignLeft
                source: appSlide.picture
            }
        }
    }

    // ── Feature slide: kicker + headline + divider + verified lines ────────
    component KiroSlide: Slide {
        property string kicker: ""
        property string headline: ""
        property var lines: []
        // Optional row of app logos under the divider: [{ name, image }]
        property var logos: []

        x: 0; y: 0
        width: masterWidth; height: masterHeight

        Column {
            anchors.centerIn: parent
            width: parent.width * 0.86
            spacing: masterHeight * 0.03
            opacity: parent.visible ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: kicker.length > 0
                text: kicker
                color: "#38BDF8"
                font.family: "Noto Sans"; font.bold: true
                font.pixelSize: masterHeight * 0.022
                font.letterSpacing: 3
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                text: headline
                color: "#F1F5F9"
                font.family: "Noto Sans"; font.bold: true
                font.pixelSize: masterHeight * 0.055
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: masterHeight * 0.09; height: 3; radius: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#0EA5E9" }
                    GradientStop { position: 1.0; color: "#34D399" }
                }
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: logos.length > 0
                spacing: masterHeight * 0.07
                Repeater {
                    model: logos
                    Column {
                        spacing: masterHeight * 0.012
                        Image {
                            anchors.horizontalCenter: parent.horizontalCenter
                            source: modelData.image
                            width: masterHeight * 0.12; height: width
                            sourceSize.width: 256; sourceSize.height: 256
                            fillMode: Image.PreserveAspectFit
                            smooth: true; mipmap: true
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            visible: modelData.name.length > 0
                            text: modelData.name
                            color: "#94A3B8"
                            font.family: "Noto Sans"
                            font.pixelSize: masterHeight * 0.022
                        }
                    }
                }
            }
            Column {
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width * 0.82
                spacing: masterHeight * 0.018
                Repeater {
                    model: lines
                    Text {
                        width: parent.width
                        text: modelData
                        color: "#CBD5E1"
                        font.family: "Noto Sans"
                        font.pixelSize: masterHeight * 0.027
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }

    PictureSlide {
        picture: "slides/desktop-xfce.jpg"
        kicker: "Xfce"
        headline: qsTr("This is your new desktop.")
        body: qsTr("Everything is set up, ready at your first login.")
    }

    PictureSlide {
        picture: "slides/desktop-ohmychadwm.jpg"
        kicker: "Ohmychadwm"
        headline: qsTr("Prefer the keyboard?")
        body: qsTr("Pick Ohmychadwm on the login screen: windows arrange themselves.")
    }

    AppSlide {
        picture: "slides/games.jpg"
        kicker: "Gaming Tweak Tool"
        headline: qsTr("Ready to play.")
        lines: [
            qsTr("Sets up Steam and the right drivers for your graphics card."),
            qsTr("57 games, emulators and game engines, one click each."),
            qsTr("The app is already on your system, in the menu.")
        ]
    }

    PictureSlide {
        picture: "slides/monitor.jpg"
        kicker: "Gaming Tweak Tool Premium"
        headline: qsTr("You play. The app does the rest.")
        body: qsTr("Live monitor, game modes, clips of your best moments and safe save games.")
        shop: true
    }

    FullSlide {
        Grid {
            anchors.fill: parent
            columns: 2; spacing: 4
            Repeater {
                model: 4
                Picture {
                    width: (presentation.width - 4) / 2; height: (presentation.height - 4) / 2
                    source: "slides/look" + (index + 1) + ".jpg"
                }
            }
        }
        Rectangle {
            anchors.centerIn: parent
            width: parent.width * 0.62; height: themesText.height + 48 * presentation.unit
            radius: 16 * presentation.unit
            color: "#F2020617"; border.color: "#40FFFFFF"
            Column {
                id: themesText
                anchors.centerIn: parent
                width: parent.width - 48 * presentation.unit
                spacing: 11 * presentation.unit
                Accent { anchors.horizontalCenter: parent.horizontalCenter }
                Kicker {
                    text: "KiroTux Premium: XFCE, Cinnamon, GNOME, MATE, Plasma, X11"
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                    font.pixelSize: 15 * presentation.unit; font.letterSpacing: 1
                }
                Headline {
                    text: qsTr("230 themes, one click each.")
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
                Body {
                    text: qsTr("Theme, panel, dock, terminal colours and login screen change together.")
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
            }
        }
    }

    AppSlide {
        picture: "slides/att.jpg"
        kicker: "ArchLinux Tweak Tool"
        headline: qsTr("Your Arch, one click at a time.")
        lines: [
            qsTr("Kernels, services, fixes and settings — point and click."),
            qsTr("Swap between 29 desktops on demand.")
        ]
    }

    AppSlide {
        picture: "slides/terminal.jpg"
        kicker: "Alacritty Tweak Tool"
        headline: qsTr("Point, click, done. Your terminal, dialed in.")
        lines: [
            qsTr("Fonts, colours, opacity and themes — set in a window, not a TOML file.")
        ]
    }

    FullSlide {
        id: gridSlide
        Headline {
            x: 40 * presentation.unit; y: 18 * presentation.unit
            width: parent.width - gridShop.width - 100 * presentation.unit
            text: "KiroTux: " + qsTr("22 desktops. Which one is next?")
            font.pixelSize: 30 * presentation.unit
            height: 66 * presentation.unit; verticalAlignment: Text.AlignVCenter
            fontSizeMode: Text.Fit; minimumPixelSize: 12
        }
        ShopCode {
            id: gridShop
            size: 76 * presentation.unit
            anchors.right: parent.right; anchors.rightMargin: 40 * presentation.unit
            y: 12 * presentation.unit
        }
        Grid {
            id: miniGrid
            readonly property real cell: Math.min((parent.width - 80 * presentation.unit - 5 * columnSpacing) / 6,
                                                  ((parent.height - 116 * presentation.unit) / 4 - 24 * presentation.unit) * 16 / 9)
            anchors.horizontalCenter: parent.horizontalCenter
            y: 104 * presentation.unit
            columns: 6
            columnSpacing: 12 * presentation.unit; rowSpacing: 4 * presentation.unit
            Repeater {
                model: presentation.editions
                Column {
                    spacing: 2 * presentation.unit
                    Picture {
                        width: miniGrid.cell; height: width * 9 / 16
                        source: "slides/mini-" + modelData.id + ".jpg"
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: modelData.name
                        color: "#CBD5E1"
                        font.family: "Noto Sans"
                        font.pixelSize: 13 * presentation.unit
                    }
                }
            }
        }
    }

    KiroSlide {
        kicker: qsTr("Office")
        headline: qsTr("Office apps, one click away.")
        logos: [
            { name: "LibreOffice", image: "office-libreoffice.png" },
            { name: "OnlyOffice", image: "office-onlyoffice.png" },
            { name: "WPS Office", image: "office-wps.png" }
        ]
        lines: [
            qsTr("Pick LibreOffice, OnlyOffice or WPS Office in ATT → Office."),
            qsTr("Mail, text editors and PDF tools are there too."),
            qsTr("Nothing on the ISO you don't need: install only what you use.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Hardware")
        headline: qsTr("Detects your hardware. Sorts the rest.")
        logos: [
            { name: "", image: "logo-hardware.png" }
        ]
        lines: [
            qsTr("The right CPU microcode, installed automatically."),
            qsTr("NVIDIA drivers if you need them."),
            qsTr("Running in a VM? The guest tools sort themselves out.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Rollback")
        headline: qsTr("Break something? Roll back in minutes.")
        logos: [
            { name: "Timeshift", image: "logo-timeshift.png" },
            { name: "Btrfs Assistant", image: "logo-btrfs-assistant.png" }
        ]
        lines: [
            qsTr("Timeshift snapshots, ready from day one."),
            qsTr("A bad update or a wrong move — just undo it."),
            qsTr("Experiment freely. You can always go back."),
            qsTr("On btrfs? ATT → Btrfs sets up Snapper with Btrfs Assistant.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Open & teachable")
        headline: qsTr("Arch Linux, with a teacher in the box")
        logos: [
            { name: "", image: "logo-learning.png" }
        ]
        lines: [
            qsTr("The distro you can watch being made — every step, on YouTube."),
            qsTr("Fork it, rebuild it, ship your own ISO."),
            qsTr("Kiro: free and open, always. KiroTux: made possible by donations. No telemetry, no agenda.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Learn as you go")
        headline: qsTr("Stuck? There's already a video for that.")
        logos: [
            { name: "", image: "logo-learning.png" }
        ]
        lines: [
            qsTr("Step-by-step video tutorials for nearly every task."),
            qsTr("Install, customize, troubleshoot — all on screen."),
            qsTr("The manual is a playlist.")
        ]
    }

    PictureSlide {
        picture: "slides/painting.jpg"
        kicker: "Kiro Atelier"
        headline: qsTr("Paintings for your desktop.")
        body: qsTr("Find the wallpaper packs on Ko-fi.")
        shop: true
    }

    FullSlide {
        Picture { anchors.fill: parent; source: "slides/closing.jpg"; opacity: 0.22 }
        Row {
            anchors.centerIn: parent
            spacing: 56 * presentation.unit
            Rectangle {
                width: 320 * presentation.unit; height: width; radius: 18 * presentation.unit
                color: "white"
                Image {
                    anchors.fill: parent; anchors.margins: 10 * presentation.unit
                    source: "slides/qr-kofi.png"
                    smooth: false
                }
            }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                width: 540 * presentation.unit
                spacing: 18 * presentation.unit
                Accent {}
                Headline { text: qsTr("Like what you see?"); width: parent.width; font.pixelSize: 44 * presentation.unit }
                Body {
                    text: qsTr("KiroTux ISOs, Premium apps and wallpaper packs. Your donation keeps Kiro going.")
                    width: parent.width
                }
                Text {
                    text: "ko-fi.com/erikdubois/shop"
                    color: "#38BDF8"
                    font.family: "Noto Sans"; font.bold: true
                    font.pixelSize: 25 * presentation.unit
                }
            }
        }
    }

    function onActivate() {
        presentation.currentSlide = 0;
    }

    function onLeave() {
    }
}
