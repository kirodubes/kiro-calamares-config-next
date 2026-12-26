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
// By folder, not as "calamares.slideshow": the side menu (DiscoverWindow.qml) opens this file too, and its QML engine does not know that name.
import "file:///usr/share/calamares/qml/calamares/slideshow"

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

    function kept(_pkg) {
        return true;
    }

    // Two shows from the same slides. The Discover window sets `tour`: every slide, in the order of this file. During the
    // install: only the slides with a `start` number, in that order: getting to know the new system.
    property bool tour: false
    readonly property var playlist: {
        const shown = slides.filter(slide => kept(slide.pkg) && (tour ? !slide.installOnly : slide.start > 0));
        return tour ? shown : shown.sort((a, b) => a.start - b.start);
    }
    property int expected: 0
    // A desktop opened large from the overview: X, Escape or a click on it goes back.
    property bool opened: false

    function go(index) {
        expected = index;
        currentSlide = index;
    }

    function step(direction, byTimer) {
        if (opened) {
            // The arrows walk along the desktops, the timer goes back to the overview.
            const neighbour = slides[currentSlide + direction];
            if (!byTimer && neighbour && neighbour.desktopId)
                go(currentSlide + direction);
            else
                closeDesktop();
            return;
        }
        const position = playlist.indexOf(slides[currentSlide]);
        go(slides.indexOf(playlist[(position + direction + playlist.length) % playlist.length]));
    }

    function nextSlide() {
        step(1, false);
    }

    function previousSlide() {
        step(-1, false);
    }

    function closeDesktop() {
        opened = false;
        go(slides.indexOf(gridSlide));
    }

    function showDesktop(id) {
        opened = true;
        for (let i = 0; i < presentation.slides.length; i++)
            if (presentation.slides[i].desktopId === id)
                go(i);
    }

    // Paused with the button or the space bar; the arrows keep working.
    property bool paused: false
    keyShortcutsEnabled: false
    arrowNavigation: false

    Timer {
        id: advanceTimer
        interval: presentation.opened ? 30000 : 10000
        running: presentation.activatedInCalamares && !presentation.paused
        repeat: true
        onTriggered: presentation.step(1, true)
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
        property string code: "slides/qr-kofi.png"
        property string address: "ko-fi.com/erikdubois/shop"
        spacing: 14 * presentation.unit
        Rectangle {
            width: shopCode.size; height: width; radius: width * 0.06
            color: "white"
            Image {
                anchors.fill: parent; anchors.margins: parent.width * 0.03
                source: shopCode.code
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
                text: shopCode.address
                color: "#38BDF8"
                font.family: "Noto Sans"
                font.pixelSize: 16 * presentation.unit
            }
        }
    }

    component FullSlide: Slide {
        // Not in the Discover tour.
        property bool installOnly: false
        property int start: 0
        property string tier: ""
        property string product: ""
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
        property string code: "slides/qr-kofi.png"
        property string address: "ko-fi.com/erikdubois/shop"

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
            code: pictureSlide.code
            address: pictureSlide.address
            anchors.right: parent.right; anchors.rightMargin: 40 * presentation.unit
            anchors.bottom: parent.bottom; anchors.bottomMargin: 40 * presentation.unit
        }
    }

    // ── One desktop, whole and as large as fits, with a caption below it ───
    component DesktopSlide: FullSlide {
        id: desktopSlide
        tier: "paid"
        property string desktopId: ""
        property string name: ""
        property string kicker: ""
        property string body: ""

        Image {
            anchors.top: parent.top; anchors.topMargin: 32 * presentation.unit
            anchors.bottom: caption.top; anchors.bottomMargin: 8 * presentation.unit
            anchors.left: parent.left; anchors.right: parent.right
            source: "slides/desktop-" + desktopSlide.desktopId + ".jpg"
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            smooth: true; mipmap: true
        }
        Item {
            id: caption
            anchors.left: parent.left; anchors.leftMargin: 44 * presentation.unit
            anchors.right: parent.right; anchors.rightMargin: 44 * presentation.unit
            anchors.bottom: parent.bottom; anchors.bottomMargin: 22 * presentation.unit
            height: 72 * presentation.unit
            Column {
                anchors.left: parent.left
                anchors.right: captionShop.left; anchors.rightMargin: 24 * presentation.unit
                anchors.verticalCenter: parent.verticalCenter
                spacing: 1 * presentation.unit
                Headline {
                    width: parent.width
                    text: "KiroTux " + desktopSlide.name + "<font color='#38BDF8' size='2'> &nbsp; " + desktopSlide.kicker + "</font>"
                    textFormat: Text.StyledText
                    font.pixelSize: 25 * presentation.unit
                    maximumLineCount: 1; elide: Text.ElideRight
                }
                Body {
                    width: parent.width
                    text: desktopSlide.body
                    font.pixelSize: 16 * presentation.unit; lineHeight: 1.05
                    maximumLineCount: 2; elide: Text.ElideRight
                }
            }
            ShopCode {
                id: captionShop
                size: 70 * presentation.unit
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    // ── Kiro or KiroTux: one card of the two side by side ──────────────────
    component EditionCard: Rectangle {
        id: editionCard
        property string name: ""
        property string price: ""
        property string promise: ""
        property color accent: "#38BDF8"
        property var points: []
        property bool mine: false
        property string address: ""
        property string code: ""

        width: 490 * presentation.unit; height: 474 * presentation.unit
        radius: 16 * presentation.unit
        color: "#14FFFFFF"
        border.color: mine ? accent : "#33FFFFFF"; border.width: mine ? 3 : 1

        Column {
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 24 * presentation.unit
            spacing: 8 * presentation.unit
            Headline { text: editionCard.name; width: parent.width; font.pixelSize: 34 * presentation.unit }
            Text {
                width: parent.width
                text: editionCard.price
                color: editionCard.accent
                font.family: "Noto Sans"; font.bold: true
                font.pixelSize: 22 * presentation.unit
                wrapMode: Text.WordWrap
            }
            Headline { text: editionCard.promise; width: parent.width; font.pixelSize: 21 * presentation.unit }
            Repeater {
                model: editionCard.points
                Body { text: "\u2022  " + modelData.replace(/[.\u3002]$/, ""); width: parent.width; font.pixelSize: 17 * presentation.unit; lineHeight: 1.05 }
            }
        }
        ShopCode {
            anchors.left: parent.left; anchors.leftMargin: 28 * presentation.unit
            anchors.bottom: parent.bottom; anchors.bottomMargin: 18 * presentation.unit
            size: 76 * presentation.unit
            code: editionCard.code
            address: editionCard.address
        }
        Rectangle {
            visible: editionCard.mine
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.top
            width: mineText.implicitWidth + 28 * presentation.unit; height: 28 * presentation.unit; radius: height / 2
            color: editionCard.accent
            Text {
                id: mineText
                anchors.centerIn: parent
                text: qsTr("This is the one you have now")
                color: "#020617"
                font.family: "Noto Sans"; font.bold: true
                font.pixelSize: 14 * presentation.unit
            }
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
        property int start: 0
        property string tier: "free"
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

    // Below the slides: a click that no slide uses goes forward, a right click back.
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: mouse => {
            if (presentation.opened)
                presentation.closeDesktop();
            else if (mouse.button === Qt.RightButton)
                presentation.previousSlide();
            else
                presentation.nextSlide();
        }
    }

    PictureSlide {
        start: 1
        tier: "free"
        picture: "slides/kiro-xfce.jpg"
        kicker: "Kiro · Xfce"
        headline: qsTr("This is your new desktop.")
        body: qsTr("Everything is set up, ready at your first login.")
    }

    PictureSlide {
        start: 2
        tier: "free"
        picture: "slides/kiro-ohmychadwm.jpg"
        kicker: "Kiro · Ohmychadwm"
        headline: qsTr("Prefer the keyboard?")
        body: qsTr("Pick Ohmychadwm on the login screen: windows arrange themselves.")
    }

    AppSlide {
        start: 8
        tier: "free"
        picture: "slides/games.jpg"
        kicker: "Gaming Tweak Tool"
        headline: qsTr("Ready to play.")
        lines: [
            qsTr("Sets up Steam and the right drivers for your graphics card."),
            qsTr("57 games, emulators and game engines, one click each."),
            qsTr("The app is already on your system, in the menu.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/att.jpg"
        kicker: "ArchLinux Tweak Tool"
        headline: qsTr("Your Arch, one click at a time.")
        lines: [
            qsTr("Kernels, services, fixes and settings — point and click."),
            qsTr("Swap between 29 desktops on demand.")
        ]
    }

    FullSlide {
        start: 4
        tier: "free"
        Column {
            anchors.centerIn: parent
            width: parent.width * 0.84
            spacing: 14 * presentation.unit
            Accent { anchors.horizontalCenter: parent.horizontalCenter }
            Kicker { text: "ArchLinux Tweak Tool"; width: parent.width; horizontalAlignment: Text.AlignHCenter }
            Headline { text: qsTr("One app for your whole system."); width: parent.width; horizontalAlignment: Text.AlignHCenter }
            Flow {
                id: pagesFlow
                // Centred by hand: Flow itself only fills from the left.
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                spacing: 9 * presentation.unit
                Repeater {
                    model: [qsTr("Desktop"), qsTr("Desktop - Wayland"), qsTr("Kernels"), qsTr("Software"), qsTr("Office"), qsTr("Packages"), "Streamline", "Pacman", qsTr("Maintenance"), qsTr("Backup"), "Btrfs", qsTr("Services"), qsTr("Autostart"), qsTr("Performance"), qsTr("Privacy"), qsTr("Network"), qsTr("Hybrid graphics"), "Sddm", "Plymouth", qsTr("Shells"), "Fastfetch", qsTr("Wallpaper"), qsTr("Arc themes"), qsTr("Celestial themes"), "Icons Surfn", "Icons Neo Candy", qsTr("Locale"), qsTr("User"), qsTr("Accessibility"), qsTr("AI Tools"), qsTr("Logging"), qsTr("System")]
                    Rectangle {
                        width: pageName.implicitWidth + 26 * presentation.unit; height: 34 * presentation.unit; radius: height / 2
                        color: "#1E293B"; border.color: "#0EA5E9"; border.width: 1
                        Text {
                            id: pageName
                            anchors.centerIn: parent
                            text: modelData
                            color: "#E2E8F0"
                            font.family: "Noto Sans"; font.pixelSize: 16 * presentation.unit
                        }
                    }
                }
            }
        }
    }

    AppSlide {
        start: 5
        tier: "free"
        picture: "slides/streamline.jpg"
        kicker: "ATT · Streamline"
        headline: qsTr("Too much on board? Make it leaner.")
        lines: [
            qsTr("Streamline in ATT shows the apps by group: tick what can go."),
            qsTr("Save your choice and use it again on the next computer.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/themes.jpg"
        kicker: "Celestial + Arc"
        headline: qsTr("Our own themes, in every colour.")
        lines: [
            qsTr("65 Celestial themes and 57 Arc themes, made by Kiro."),
            qsTr("Pick your colour in ATT and install it there.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/icons.jpg"
        kicker: "Surfn + Neo-Candy"
        headline: qsTr("Icons with a character of their own.")
        lines: [
            qsTr("Surfn: flat and calm, more than 1,000 app icons in one style."),
            qsTr("Neo-Candy: bright and full of colour."),
            qsTr("For every desktop and window manager, in many colours.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Desktop")
        headline: qsTr("Your desktop, your way")
        logos: [
            { name: "", image: "logo-desktop.png" }
        ]
        lines: [
            qsTr("Xfce and Ohmychadwm ready at first login."),
            qsTr("Want Plasma, GNOME, Cinnamon or a tiling WM? Pick any of 29 desktops in ATT after install.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/terminal.jpg"
        kicker: "Alacritty Tweak Tool"
        headline: qsTr("Point, click, done. Your terminal, dialed in.")
        lines: [
            qsTr("Fonts, colours, opacity and themes — set in a window, not a TOML file.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/fish.jpg"
        kicker: "Fish Tweak Tool"
        headline: qsTr("A smarter shell, set up for you.")
        lines: [
            qsTr("Install a modern prompt: Tide, Starship, Hydro or Pure."),
            qsTr("Toggle plugins, pick a colour theme, manage your abbreviations.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/fastfetch.jpg"
        kicker: "Fastfetch Tweak Tool"
        headline: qsTr("Your system info, your way.")
        lines: [
            qsTr("Pick modules, reorder them, choose from 500+ logos."),
            qsTr("See the result live as you tweak.")
        ]
    }

    AppSlide {
        tier: "free"
        picture: "slides/ohmychadwm-tool.jpg"
        kicker: "Ohmychadwm Tweak Tool"
        headline: qsTr("Eighteen themes, one click each.")
        lines: [
            qsTr("The bar, the wallpaper and your displays, set up in one window.")
        ]
    }

    PictureSlide {
        tier: "free"
        picture: "slides/logout.jpg"
        kicker: "ArchLinux Logout"
        headline: qsTr("Go out in style.")
        body: qsTr("Log out, lock, reboot, suspend or shut down — one clean screen.")
    }

    PictureSlide {
        start: 3
        tier: "free"
        picture: "slides/keybindings.jpg"
        kicker: "Kiro Keybindings"
        headline: qsTr("Forgot a key?")
        body: qsTr("One window shows every key of your desktop. Type to search.")
    }

    AppSlide {
        tier: "free"
        picture: "slides/iso-builder.jpg"
        kicker: "Kiro ISO Builder"
        headline: qsTr("Build your own ISO.")
        lines: [
            qsTr("Pick the desktops, the kernel and the apps. Kiro ISO Builder does the rest.")
        ]
    }

    AppSlide {
        start: 9
        tier: "free"
        picture: "slides/assistant.jpg"
        kicker: "Kiro Assistant"
        headline: qsTr("Ask Kiro anything.")
        lines: [
            qsTr("An AI helper that answers from Kiro's own guides and settings."),
            qsTr("Claude needed: you use your own account."),
            qsTr("Rather no AI? It is optional and easy to remove.")
        ]
    }

    PictureSlide {
        tier: "free"
        picture: "slides/paintings.jpg"
        kicker: "Kiro Atelier"
        headline: qsTr("22 paintings for your desktop.")
        body: qsTr("Painted with Kiro Atelier, in 4K, already on board.") + " " + qsTr("Variety changes the wallpaper for you.")
    }

    AppSlide {
        tier: "free"
        picture: "slides/news.jpg"
        kicker: "Kiro News"
        headline: qsTr("Good to know, right on time.")
        lines: [
            qsTr("News about Arch and Kiro appears on your desktop by itself.")
        ]
    }

    FullSlide {
        tier: "free"
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.17
            width: parent.width * 0.8
            spacing: 13 * presentation.unit
            Accent { anchors.horizontalCenter: parent.horizontalCenter }
            Headline { text: qsTr("The small things are done too."); width: parent.width; horizontalAlignment: Text.AlignHCenter }
            Repeater {
                model: [qsTr("200 dock themes and ready-made Rofi themes."), qsTr("Bash, Zsh and Fish, all three set up for you."), qsTr("A matching boot menu and login screen.")]
                Body { text: modelData; width: parent.width; horizontalAlignment: Text.AlignHCenter }
            }
        }
        Image {
            // A real Plank dock with one of our themes, where a dock belongs.
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom; anchors.bottomMargin: 38 * presentation.unit
            width: Math.min(parent.width * 0.78, 860 * presentation.unit)
            source: "slides/dock.png"
            fillMode: Image.PreserveAspectFit
            smooth: true; mipmap: true
        }
    }

    AppSlide {
        start: 6
        tier: "free"
        picture: "slides/pamac.jpg"
        kicker: qsTr("Software")
        headline: qsTr("Everything ready to install")
        lines: [
            qsTr("Chaotic-aur enabled by default — thousands of AUR packages as pre-built binaries."),
            qsTr("Yay, paru and the pamac-aur GUI built in."),
            qsTr("Erik's nemesis_repo enabled out of the box.")
        ]
    }

    AppSlide {
        start: 7
        tier: "free"
        picture: "slides/aur-check.jpg"
        kicker: qsTr("AUR check")
        headline: qsTr("The AUR, with a second pair of eyes.")
        lines: [
            qsTr("paru and yay check every AUR package before it is built."),
            qsTr("Something dangerous found? You are asked first."),
            qsTr("A reading aid, not a guarantee: you decide.")
        ]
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
        kicker: qsTr("Performance")
        headline: qsTr("Tuned for speed")
        logos: [
            { name: "", image: "logo-performance.png" }
        ]
        lines: [
            qsTr("Faster boot, snappier apps, smoother under heavy load."),
            qsTr("The speed tuning is done before you ever log in."),
            qsTr("Prefer a different kernel later? Swap it anytime.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Security")
        headline: qsTr("Secure and resilient")
        logos: [
            { name: "firewalld", image: "logo-firewalld.png" }
        ]
        lines: [
            qsTr("Firewalld enabled by default."),
            qsTr("A sysctl hardening layer, already applied."),
            qsTr("No telemetry — your data stays on your machine.")
        ]
    }

    KiroSlide {
        start: 10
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
        kicker: qsTr("Pure Arch")
        headline: qsTr("Arch underneath, curated above")
        logos: [
            { name: "Arch Linux", image: "logo-arch.png" }
        ]
        lines: [
            qsTr("Full pacman, rolling release, complete AUR access."),
            qsTr("No fork, no surprises — just Arch, made approachable."),
            qsTr("We catch bugs before they reach you, whenever we can.")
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
            qsTr("Kiro: free and open, always. KiroTux: made possible by donations. No telemetry, no agenda.")
        ]
    }

    KiroSlide {
        kicker: qsTr("Learn & grow")
        headline: qsTr("Use Kiro today, master Linux for life.")
        logos: [
            { name: "", image: "logo-learning.png" }
        ]
        lines: [
            qsTr("Real Arch underneath — what you learn here, you keep."),
            qsTr("Hundreds of video tutorials to level up at your own pace."),
            qsTr("From your first install to building your own ISO.")
        ]
    }

    KiroSlide {
        start: 11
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

    FullSlide {
        start: 12
        tier: "paid"
        Headline {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 34 * presentation.unit
            text: qsTr("Kiro or KiroTux?")
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 104 * presentation.unit
            spacing: 36 * presentation.unit
            EditionCard {
                name: "Kiro"
                price: qsTr("Free, always.")
                mine: true
                promise: qsTr("Everything on board. Explore it all.")
                points: [
                    "Xfce + Ohmychadwm",
                    qsTr("The best Linux apps, ready to try"),
                    qsTr("29 desktops to pick from in ATT"),
                    qsTr("Our own tweak tools")
                ]
                code: "slides/qr-kiro.png"
                address: "kiroproject.be"
            }
            EditionCard {
                name: "KiroTux"
                price: qsTr("With a donation.")
                accent: "#34D399"
                mine: false
                promise: qsTr("Leaner. One desktop, made yours.")
                points: [
                    qsTr("230 themes, one click each."),
                    qsTr("Quick access to the most used settings"),
                    qsTr("22 desktops, each its own ISO"),
                    qsTr("Untick the apps you don't need in the installer")
                ]
                code: "slides/qr-kofi.png"
                address: "ko-fi.com/erikdubois/shop"
            }
        }
    }

    // The comparison table of kiroproject.be/kirotux.html: change both together.
    FullSlide {
        tier: "paid"
        id: tableSlide
        Headline {
            x: 48 * presentation.unit; y: 32 * presentation.unit
            width: parent.width - tableShop.width - 120 * presentation.unit; height: 62 * presentation.unit
            verticalAlignment: Text.AlignVCenter
            text: qsTr("Every donation to KiroTux helps keep Kiro free.")
            font.pixelSize: 25 * presentation.unit
            fontSizeMode: Text.Fit; minimumPixelSize: 12
        }
        ShopCode {
            id: tableShop
            size: 66 * presentation.unit
            anchors.right: parent.right; anchors.rightMargin: 48 * presentation.unit
            y: 32 * presentation.unit
        }
        Rectangle {
            id: tableBox
            readonly property real room: parent.height - 136 * presentation.unit
            anchors.horizontalCenter: parent.horizontalCenter
            y: 104 * presentation.unit
            width: parent.width - 96 * presentation.unit; height: tableColumn.height
            // Long translations: the whole table shrinks a little instead of running off the slide.
            scale: Math.min(1, room / height); transformOrigin: Item.Top
            color: "#0B1220"
            border.color: "#1E293B"; border.width: 1
            Rectangle {
                anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                width: parent.width * 0.45
                color: "#0B2239"
            }
            Column {
                id: tableColumn
                width: parent.width
                Repeater {
                    model: [
                        ["", "Kiro", "KiroTux"],
                        [qsTr("Desktop"), qsTr("Xfce and Ohmychadwm, with 29 desktops to pick from in ATT"), qsTr("The one you choose out of 22, on its own ISO")],
                        [qsTr("ISO size"), "6.8 GB", qsTr("4.8 to 5.4 GB on 17 editions, 6.6 to 7.4 GB on XFCE, MATE, Cinnamon, Plasma and GNOME")],
                        [qsTr("Looks"), qsTr("18 one-click themes on Ohmychadwm, 65 Celestial themes in ATT"), qsTr("One click each: 230 looks on 15 editions, 242 on Hyprland, Niri and Wayfire")],
                        [qsTr("Settings app"), "Ohmychadwm Tweak Tool", qsTr("A premium app made for your desktop, on every edition")],
                        [qsTr("Apps"), qsTr("A showcase of the best Linux apps: what you see is what you get"), qsTr("Just the basics on 17 editions, and the installer removes even more: untick what you don't need")],
                        [qsTr("Installer"), qsTr("Calamares, and it picks the boot loader for you"), qsTr("Its own Calamares: you pick GRUB, systemd-boot or Limine")],
                        [qsTr("Encryption"), qsTr("Turn it on first with the Calamares Tweak Tool"), qsTr("Right there in the installer: tick the box")],
                        [qsTr("Cost"), qsTr("Free"), qsTr("A donation, from €10: the ISO, the premium tool, all updates and all new ISOs of that edition")]
                    ]
                    Item {
                        id: tableRow
                        readonly property bool head: index === 0
                        readonly property var cells: modelData
                        width: tableColumn.width
                        height: Math.max(cellName.implicitHeight, cellKiro.implicitHeight, cellTux.implicitHeight) + 15 * presentation.unit
                        Rectangle {
                            visible: !tableRow.head
                            width: parent.width; height: 1; color: "#1E293B"
                        }
                        component Cell: Text {
                            anchors.verticalCenter: parent.verticalCenter
                            color: "#CBD5E1"
                            font.family: "Noto Sans"
                            font.pixelSize: (tableRow.head ? 21 : 17) * presentation.unit
                            wrapMode: Text.WordWrap
                        }
                        Cell { id: cellName; x: 16 * presentation.unit; width: parent.width * 0.16; text: tableRow.cells[0]; font.bold: true }
                        Cell { id: cellKiro; x: parent.width * 0.19; width: parent.width * 0.34; text: tableRow.cells[1]; font.bold: tableRow.head }
                        Cell {
                            id: cellTux
                            x: parent.width * 0.565; width: parent.width * 0.42
                            text: tableRow.cells[2]; font.bold: tableRow.head
                            color: tableRow.head ? "#7DD3FC" : "#F1F5F9"
                        }
                    }
                }
            }
        }
    }

    FullSlide {
        start: 13
        tier: "paid"
        id: gridSlide
        // Discover shows every desktop large anyway; during the install this is the way to them.
        installOnly: true
        Headline {
            x: 40 * presentation.unit; y: 34 * presentation.unit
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
            y: 32 * presentation.unit
        }
        Grid {
            id: miniGrid
            readonly property real cell: Math.min((parent.width - 80 * presentation.unit - 5 * columnSpacing) / 6,
                                                  ((parent.height - 134 * presentation.unit) / 4 - 24 * presentation.unit) * 16 / 9)
            anchors.horizontalCenter: parent.horizontalCenter
            y: 116 * presentation.unit
            columns: 6
            columnSpacing: 12 * presentation.unit; rowSpacing: 4 * presentation.unit
            Repeater {
                model: presentation.editions
                Column {
                    spacing: 2 * presentation.unit
                    Picture {
                        width: miniGrid.cell; height: width * 9 / 16
                        source: "slides/mini-" + modelData.id + ".jpg"
                        Rectangle {
                            anchors.fill: parent
                            color: "transparent"
                            border.color: "#38BDF8"; border.width: miniArea.containsMouse ? 3 : 0
                        }
                        MouseArea {
                            id: miniArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: presentation.showDesktop(modelData.id)
                        }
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
        Body {
            anchors.right: miniGrid.right
            anchors.bottom: miniGrid.bottom; anchors.bottomMargin: 34 * presentation.unit
            width: miniGrid.cell * 2 - 10 * presentation.unit
            text: qsTr("Click a desktop to see it full size.")
            font.pixelSize: 16 * presentation.unit
            horizontalAlignment: Text.AlignHCenter
        }
    }

    DesktopSlide {
        desktopId: "xfce"
        name: "XFCE"
        kicker: qsTr("230 themes, one click each.")
        body: qsTr("The full XFCE desktop, with its own KiroTux Premium settings app.")
    }

    DesktopSlide {
        desktopId: "cinnamon"
        name: "Cinnamon"
        kicker: qsTr("Pure Cinnamon, on Arch.")
        body: qsTr("Cinnamon with its own apps: Nemo, Xed, Xreader, Xviewer, Pix, Warpinator, Hypnotix and more.")
    }

    DesktopSlide {
        desktopId: "gnome"
        name: "GNOME"
        kicker: qsTr("GNOME, the way you like it.")
        body: qsTr("Six desktop layouts: a dock below or at the side, a taskbar with a start menu, or pure GNOME.")
    }

    DesktopSlide {
        desktopId: "mate"
        name: "MATE"
        kicker: qsTr("MATE, classic or modern.")
        body: qsTr("Nine desktop layouts: one bar with a searchable menu and a dock, a bar at the side, or MATE's own two bars.")
    }

    DesktopSlide {
        desktopId: "plasma"
        name: "Plasma"
        kicker: qsTr("230 themes, one click each.")
        body: qsTr("Theme, panel, dock, terminal colours and login screen change together.")
    }

    DesktopSlide {
        desktopId: "hyprland-caelestia"
        name: "Hyprland Caelestia"
        kicker: qsTr("Tiling with style.")
        body: qsTr("Rounded corners, blur and smooth animations, ready from the first login.")
    }

    DesktopSlide {
        desktopId: "hyprland-dms"
        name: "Hyprland DMS"
        kicker: qsTr("Tiling with style.")
        body: qsTr("Rounded corners, blur and smooth animations, ready from the first login.")
    }

    DesktopSlide {
        desktopId: "hyprland-impasto"
        name: "Hyprland Impasto"
        kicker: qsTr("Tiling with style.")
        body: qsTr("Rounded corners, blur and smooth animations, ready from the first login.")
    }

    DesktopSlide {
        desktopId: "hyprland-noctalia"
        name: "Hyprland Noctalia"
        kicker: qsTr("Tiling with style.")
        body: qsTr("Rounded corners, blur and smooth animations, ready from the first login.")
    }

    DesktopSlide {
        desktopId: "niri-dms"
        name: "Niri DMS"
        kicker: qsTr("Scroll through your windows.")
        body: qsTr("Windows open side by side on an endless strip; a new one never squeezes the others.")
    }

    DesktopSlide {
        desktopId: "niri-noctalia"
        name: "Niri Noctalia"
        kicker: qsTr("Scroll through your windows.")
        body: qsTr("Windows open side by side on an endless strip; a new one never squeezes the others.")
    }

    DesktopSlide {
        desktopId: "wayfire"
        name: "Wayfire"
        kicker: qsTr("Desktop effects that wow.")
        body: qsTr("A 3D cube, wobbly windows and blur, all built in.")
    }

    DesktopSlide {
        desktopId: "awesome"
        name: "Awesome"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "bspwm"
        name: "Bspwm"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "chadwm"
        name: "Chadwm"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "dusk"
        name: "Dusk"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "herbstluftwm"
        name: "Herbstluftwm"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "i3"
        name: "i3"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "leftwm"
        name: "Leftwm"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "ohmychadwm"
        name: "Ohmychadwm"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "qtile"
        name: "Qtile"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    DesktopSlide {
        desktopId: "xmonad"
        name: "Xmonad"
        kicker: qsTr("Classic tiling, ten ways.")
        body: qsTr("230 themes, one click each.")
    }

    FullSlide {
        tier: "paid"
        product: "KiroTux Premium"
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
                    text: "KiroTux Premium"
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
                Headline {
                    text: qsTr("230 themes, one click each.")
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
                Body {
                    text: qsTr("Theme, panel, dock, terminal colours and login screen change together.")
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
                Body {
                    text: "XFCE · Cinnamon · GNOME · MATE · Plasma · Awesome · Bspwm · Chadwm · Dusk · Herbstluftwm · i3 · Leftwm · Ohmychadwm · Qtile · Xmonad"
                    color: "#94A3B8"; font.pixelSize: 16 * presentation.unit
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                }
            }
        }
    }

    PictureSlide {
        tier: "paid"
        product: "Gaming Tweak Tool Premium"
        picture: "slides/monitor.jpg"
        kicker: "Gaming Tweak Tool Premium"
        headline: qsTr("You play. The app does the rest.")
        body: qsTr("Live monitor, game modes, clips of your best moments and safe save games.")
        shop: true
    }

    PictureSlide {
        tier: "paid"
        product: "Kiro Atelier"
        picture: "slides/painting.jpg"
        kicker: "Kiro Atelier"
        headline: qsTr("Paintings for your desktop.")
        body: qsTr("Find the wallpaper packs on Ko-fi.")
        shop: true
    }

    PictureSlide {
        tier: "paid"
        picture: "slides/nixos.jpg"
        kicker: "Kiro-NixOS"
        headline: qsTr("Curious about NixOS?")
        body: qsTr("The Kiro look on NixOS, with earlier versions of your system in the boot menu. An experiment next to Kiro on Arch.")
        shop: true
        code: "slides/qr-nixos.png"
        address: "ko-fi.com/s/5b3d7b0d3e"
    }

    FullSlide {
        start: 14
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

    // ── Two halves: free, and with a donation. The tabs jump to them ───────
    // `tier` of a slide: "free", "paid", "mine" (the edition being installed) or "" (both, or none).
    readonly property string tier: slides.length > 0 ? (slides[currentSlide].tier || "") : ""

    function showTier(tier) {
        opened = false;
        for (let i = 0; i < slides.length; i++) {
            if (slides[i].tier === tier && kept(slides[i].pkg)) {
                go(i);
                return;
            }
        }
    }

    Row {
        visible: presentation.tour
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        spacing: 4 * presentation.unit
        Repeater {
            model: [
                { tier: "free", name: "Kiro", price: qsTr("Free, always."), accent: "#38BDF8" },
                { tier: "paid", name: "KiroTux + Premium", price: qsTr("With a donation."), accent: "#34D399" }
            ]
            Rectangle {
                readonly property bool active: presentation.tier === modelData.tier
                width: tabText.implicitWidth + 30 * presentation.unit; height: 26 * presentation.unit
                color: active ? modelData.accent : tabArea.containsMouse ? "#334155" : "#E61E293B"
                border.color: modelData.accent; border.width: active ? 0 : 1
                Text {
                    id: tabText
                    anchors.centerIn: parent
                    text: modelData.name + "  \u00B7  " + modelData.price.replace(/[.\u3002]$/, "")
                    color: parent.active ? "#020617" : modelData.accent
                    font.family: "Noto Sans"; font.bold: true
                    font.pixelSize: 14 * presentation.unit
                }
                MouseArea {
                    id: tabArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: presentation.showTier(modelData.tier)
                }
            }
        }
    }

    // During the install: the short show, and where to find the rest.
    Rectangle {
        visible: !presentation.tour
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        width: Math.min(hintText.implicitWidth + 36 * presentation.unit, parent.width); height: 28 * presentation.unit
        color: "#E61E293B"
        Text {
            id: hintText
            anchors.centerIn: parent
            text: qsTr("More to see? Click %1.").arg(qsTr("Discover %1").arg("Kiro"))
            color: "#34D399"
            font.family: "Noto Sans"; font.bold: true
            font.pixelSize: 15 * presentation.unit
        }
    }

    // ── Forward and back: arrows and a counter ─────────────────────────────
    // Calamares only knows left click = forward and right click = back, which nobody finds.
    component Arrow: Rectangle {
        id: arrow
        property string sign: ""
        signal pressed()
        anchors.verticalCenter: parent.verticalCenter
        width: 30 * presentation.unit; height: 64 * presentation.unit; radius: 8 * presentation.unit
        color: arrowArea.containsMouse ? "#CC0EA5E9" : "#66020617"
        Text {
            anchors.centerIn: parent
            text: arrow.sign
            color: "#F8FAFC"
            font.family: "Noto Sans"; font.bold: true
            font.pixelSize: 30 * presentation.unit
        }
        MouseArea {
            id: arrowArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: arrow.pressed()
        }
    }

    Arrow {
        anchors.left: parent.left; anchors.leftMargin: 5 * presentation.unit
        sign: "\u2039"
        onPressed: presentation.previousSlide()
    }
    Arrow {
        anchors.right: parent.right; anchors.rightMargin: 5 * presentation.unit
        sign: "\u203A"
        onPressed: presentation.nextSlide()
    }
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom; anchors.bottomMargin: 3 * presentation.unit
        spacing: 8 * presentation.unit
        Rectangle {
            width: 34 * presentation.unit; height: 20 * presentation.unit; radius: height / 2
            color: pauseArea.containsMouse || presentation.paused ? "#0EA5E9" : "#66334155"
            // Pause sign: two bars. Play sign: a triangle. Drawn, so no font has to have them.
            Row {
                anchors.centerIn: parent
                visible: !presentation.paused
                spacing: 3 * presentation.unit
                Rectangle { width: 3 * presentation.unit; height: 10 * presentation.unit; color: "#F8FAFC" }
                Rectangle { width: 3 * presentation.unit; height: 10 * presentation.unit; color: "#F8FAFC" }
            }
            Canvas {
                anchors.centerIn: parent
                visible: presentation.paused
                width: 10 * presentation.unit; height: 12 * presentation.unit
                onWidthChanged: requestPaint()
                onPaint: {
                    const c = getContext("2d");
                    c.reset();
                    c.fillStyle = "#F8FAFC";
                    c.moveTo(0, 0); c.lineTo(width, height / 2); c.lineTo(0, height);
                    c.fill();
                }
            }
            MouseArea {
                id: pauseArea
                anchors.fill: parent
                anchors.margins: -6 * presentation.unit
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                // The second click of a double click does not undo the first.
                onClicked: mouse => { if (!mouse.wasHeld && !again.running) presentation.paused = !presentation.paused; again.restart(); }
                Timer { id: again; interval: 350 }
            }
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            // Skipped slides do not count.
            readonly property int position: presentation.playlist.indexOf(presentation.slides[presentation.currentSlide]) + 1
            text: position > 0 ? position + " / " + presentation.playlist.length : ""
            color: "#94A3B8"
            font.family: "Noto Sans"
            font.pixelSize: 13 * presentation.unit
        }
    }

    Shortcut {
        sequence: "Space"
        autoRepeat: false
        enabled: presentation.activatedInCalamares
        onActivated: presentation.paused = !presentation.paused
    }

    // A click gives the new slide its full time.
    Rectangle {
        visible: presentation.opened
        anchors.right: parent.right; anchors.rightMargin: 14 * presentation.unit
        anchors.top: parent.top; anchors.topMargin: 14 * presentation.unit
        width: 40 * presentation.unit; height: width; radius: width / 2
        color: closeArea.containsMouse ? "#EF4444" : "#E61E293B"
        border.color: "#F8FAFC"; border.width: 2
        Repeater {
            model: [45, -45]
            Rectangle {
                anchors.centerIn: parent
                width: 20 * presentation.unit; height: 3 * presentation.unit; radius: height / 2
                rotation: modelData
                color: "#F8FAFC"
            }
        }
        MouseArea {
            id: closeArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: presentation.closeDesktop()
        }
    }
    Shortcut {
        sequence: "Escape"
        enabled: presentation.opened
        onActivated: presentation.closeDesktop()
    }

    // Page Up and Page Down are Calamares' own and do not know the two shows: put right here.
    onCurrentSlideChanged: {
        if (currentSlide !== expected) {
            const direction = currentSlide > expected ? 1 : -1;
            currentSlide = expected;
            step(direction, false);
        } else if (advanceTimer.running) {
            advanceTimer.restart();
        }
    }
    Shortcut {
        sequences: ["Right", "Down"]
        enabled: presentation.activatedInCalamares
        onActivated: presentation.nextSlide()
    }
    Shortcut {
        sequences: ["Left", "Up"]
        enabled: presentation.activatedInCalamares
        onActivated: presentation.previousSlide()
    }

    function onActivate() {
        opened = false;
        go(0);
    }

    function onLeave() {
    }
}
