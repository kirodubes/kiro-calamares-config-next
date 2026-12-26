pragma Singleton

import QtQuick

// Stand-in for the installer's GlobalStorage: outside Calamares nothing was unticked.
QtObject {
    function value(_key) {
        return undefined;
    }
}
