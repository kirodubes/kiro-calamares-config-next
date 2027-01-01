#!/usr/bin/env python3
"""Every keyboard of the installer ends with a console keymap that exists. Run by hand: python3 test-console-keymap.py

Needs kbd and xkeyboard-config on this computer.
"""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

STORE = {}
sys.modules["libcalamares"] = types.SimpleNamespace(
    globalstorage=types.SimpleNamespace(value=STORE.get),
    utils=types.SimpleNamespace(debug=lambda *_: None, warning=lambda *_: None))
SPACE = {"__name__": "kiro_initcpio_hooks"}
exec((Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8"), SPACE)
FILES = {path.name for path in Path("/usr/share/kbd/keymaps").rglob("*.map*")}


def exists(name):
    return f"{name}.map.gz" in FILES or f"{name}.map" in FILES


def keyboards():
    """Every layout, and every layout with each of its variants, from xkeyboard-config."""
    section = ""
    for line in Path("/usr/share/X11/xkb/rules/evdev.lst").read_text(encoding="utf-8").splitlines():
        if line.startswith("!"):
            section = line[1:].strip()
        elif line.strip() and section == "layout":
            yield line.split()[0], ""
        elif line.strip() and section == "variant":
            variant, layout = line.split()[:2]
            yield layout.rstrip(":"), variant


class ConsoleKeymap(unittest.TestCase):
    def pick(self, layout, variant="", keymap=None):
        return SPACE["console_keymap"](keymap or layout, layout, variant, exists)

    def test_every_keyboard_gets_an_existing_keymap(self):
        found = list(keyboards())
        self.assertGreater(len(found), 500)
        for layout, variant in found:
            self.assertTrue(exists(self.pick(layout, variant)), (layout, variant))

    def test_every_name_in_the_table_exists(self):
        known = set(keyboards())
        for layout, variants in SPACE["KEYMAPS"].items():
            for variant, keymap in variants.items():
                self.assertTrue(exists(keymap), keymap)
                self.assertIn((layout, variant or ""), known)

    def test_the_letters_are_right(self):
        for args, keymap in ((("au",), "us"), (("sn",), "fr"), (("ba",), "croat"), (("ba", "us"), "us"),
                             (("cm",), "us"), (("cm", "azerty"), "fr"), (("th",), "us"), (("dz", "ar"), "us")):
            self.assertEqual(self.pick(*args), keymap, args)

    def test_a_good_keymap_stays(self):
        self.assertEqual(self.pick("be", "", "be-latin1"), "be-latin1")
        self.assertEqual(self.pick("ro", "std", "ro-std"), "ro_std")

    def test_the_file(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f"{root}/etc")
            os.makedirs(f"{root}/usr/share/kbd")
            conf = Path(root, "etc/vconsole.conf")
            STORE.update(keyboardLayout="au", keyboardVariant="")
            conf.write_text("KEYMAP=au\nFONT=ter-116n\n", encoding="utf-8")
            SPACE["fix_keymap"](root)
            self.assertIn("KEYMAP=au\n", conf.read_text(encoding="utf-8"))  # no keymaps found: nothing changed
            os.makedirs(f"{root}/usr/share/kbd/keymaps/i386/qwerty")
            Path(root, "usr/share/kbd/keymaps/i386/qwerty/us.map.gz").touch()
            SPACE["fix_keymap"](root)
            self.assertEqual(conf.read_text(encoding="utf-8"), "KEYMAP=us\nFONT=ter-116n\n")

    def test_layout_switch(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f"{root}/etc/X11/xorg.conf.d")
            conf = Path(root, "etc/X11/xorg.conf.d/00-keyboard.conf")
            conf.write_text('Option "XkbLayout" "us,gr"\nOption "XkbOptions" "grp:alt_shift_toggle"\n', encoding="utf-8")
            SPACE["fix_layout_switch"](root)
            self.assertEqual(conf.read_text(encoding="utf-8"), 'Option "XkbLayout" "us,gr"\nOption "XkbOptions" '
                             '"terminate:ctrl_alt_bksp,grp:alt_caps_toggle"\n')
            conf.write_text('Option "XkbLayout" "be"\n', encoding="utf-8")
            SPACE["fix_layout_switch"](root)
            self.assertEqual(conf.read_text(encoding="utf-8"), 'Option "XkbLayout" "be"\n')


if __name__ == "__main__":
    unittest.main()
