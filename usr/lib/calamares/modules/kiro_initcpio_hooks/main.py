#!/usr/bin/env python3
"""Calamares job: last repairs before the initramfs is built: a working keyboard, and hooks that work.

Upstream initcpiocfg adds `openswap` (encrypted swap) and `resume` to HOOKS whenever there is a swap partition, also
when it builds a systemd initramfs. There both are busybox-only: sd-encrypt opens the encrypted swap from the
rd.luks.uuid on the kernel line (kiro_bootloader) and systemd-hibernate-resume resumes from resume=, so mkinitcpio
only warns about them. On an XFS root `fsck` goes too: fsck.xfs is a shell script, there is no shell in the initramfs,
and every boot logged "fsck failed with exit status 8". XFS repairs itself when it is mounted.
The keyboard module writes the name of the layout as KEYMAP when it knows no console keymap for it, also when there is
none: "au" gave "Failed to start Virtual Console Setup" at every boot and US keys. 54 of the 99 layouts have that.
Non-Latin keyboards get US as a second layout with Alt+Shift as the switch. That switch takes Shift or Alt away from
every shortcut that has both, so it becomes Alt+Caps Lock, as in ArchLinux Tweak Tool.
Runs between initcpiocfg and initcpio, so the initramfs is built once, from the cleaned files.
A busybox initramfs (no `systemd` hook) is left as it is: there the hooks do the work. Never fatal.
"""

import os
import re

import libcalamares

BUSYBOX_ONLY = ("resume", "openswap")
KEYMAP_LINE = re.compile(r"^KEYMAP=(?P<keymap>.*)$", re.MULTILINE)
# The console keymap with the same letters, for layouts without one of their own; every other layout gets "us".
# Worked out by comparing all keys with libxkbcommon (2027-01-01). None = the layout itself, without a variant.
KEYMAPS = {
    "al": {None: "slovene", "plisi": "us", "veqilharxhi": "us"},
    "ba": {None: "croat", "us": "us", "unicodeus": "us"},
    "cd": {None: "fr"},
    "cm": {"french": "fr", "azerty": "fr", "dvorak": "dvorak"},
    "dz": {None: "fr", "ber": "us", "ar": "us", "qwerty-gb-deadkeys": "uk", "qwerty-us-deadkeys": "us"},
    "fo": {None: "dk-latin1"},  # codespell:ignore fo
    "iq": {"ku": "trq", "ku_f": "trf"},
    "ir": {"ku": "trq", "ku_f": "trf"},
    "ma": {"french": "fr"},
    "md": {None: "ro", "gag": "us"},
    "me": {None: "croat", "cyrillic": "us", "cyrillicyz": "us", "cyrillicalternatequotes": "us", "latinyz": "us",
           "latinunicodeyz": "us"},
    "ml": {None: "fr", "us-mac": "us", "us-intl": "us"},
    "mt": {None: "uk", "us": "us", "alt-us": "us"},
    "sn": {None: "fr"},
    "sy": {"ku": "trq", "ku_f": "trf"},
    "tg": {None: "fr"},
    "vn": {"fr": "fr"},
}
LAYOUT_SWITCH_FILES = ("etc/X11/xorg.conf.d/00-keyboard.conf", "etc/vconsole.conf", "etc/default/keyboard")
# The saved options replace the ones of kiro-system-files' 00-a-killX.conf, so Ctrl+Alt+Backspace goes along.
LAYOUT_SWITCH = ("grp:alt_shift_toggle", "terminate:ctrl_alt_bksp,grp:alt_caps_toggle")
HOOKS_LINE = re.compile(r"^HOOKS=\((?P<hooks>[^)]*)\)", re.MULTILINE)


PRETTY = {
    "en": "Cleaning up initramfs hooks",
    "nl": "Initramfs-hooks opschonen",
    "de": "Initramfs-Hooks werden bereinigt",
    "es": "Limpiando los hooks del initramfs",
    "fr": "Nettoyage des hooks de l'initramfs",
    "pt_BR": "Limpando os hooks do initramfs",
    "ru": "Очистка хуков initramfs",
    "hu": "Initramfs-hookok rendbetétele",
    "it": "Pulizia degli hook dell'initramfs",
    "tr": "Initramfs kancaları temizleniyor",
    "pl": "Porządkowanie hooków initramfs",
    "ja": "initramfs のフックを整理しています",
    "zh_CN": "正在清理 initramfs 钩子",
    "ro": "Se curăță hook-urile initramfs",
}


def pretty_name():
    return _pick(PRETTY)


def _pick(table):
    for lang in libcalamares.utils.gettext_languages():
        for key in (lang.split(".")[0], lang.split("_")[0]):
            if key in table:
                return table[key]
    return table["en"]


def root_is_xfs():
    partitions = libcalamares.globalstorage.value("partitions") or []
    return any(p.get("mountPoint") == "/" and p.get("fs", "").lower() == "xfs" for p in partitions)


def clean_hooks(text, unwanted=BUSYBOX_ONLY):
    """Return text with the unwanted hooks removed when HOOKS holds systemd, plus the names removed."""
    match = HOOKS_LINE.search(text)
    if not match:
        return text, []
    hooks = match.group("hooks").split()
    if "systemd" not in hooks:
        return text, []
    removed = [h for h in hooks if h in unwanted]
    if not removed:
        return text, []
    kept = [h for h in hooks if h not in unwanted]
    return text[:match.start()] + f"HOOKS=({' '.join(kept)})" + text[match.end():], removed


def console_keymap(keymap, layout, variant, exists):
    """Return keymap when it exists, otherwise the console keymap that is closest to the chosen layout."""
    table = KEYMAPS.get(layout, {})
    # ro-std: the keyboard module's list still has the old spelling of ro_std
    for name in (keymap, keymap.replace("-", "_"), table.get(variant or None, table.get(None))):
        if name and exists(name):
            return name
    return "us"


def fix_keymap(root):
    """Replace a KEYMAP in vconsole.conf that has no keymap file."""
    path = os.path.join(root, "etc/vconsole.conf")
    with open(path) as f:
        text = f.read()
    match = KEYMAP_LINE.search(text)
    if not match:
        return
    files = {name for _dir, _dirs, names in os.walk(os.path.join(root, "usr/share/kbd/keymaps")) for name in names}
    if not files:  # no keymaps found at all: nothing to compare with
        return
    old = match.group("keymap").strip().strip("\"'")
    value = libcalamares.globalstorage.value
    new = console_keymap(old, value("keyboardLayout") or "", value("keyboardVariant") or "",
                         lambda name: f"{name}.map.gz" in files or f"{name}.map" in files)
    if new == old:
        return
    with open(path, "w") as f:
        f.write(text[:match.start()] + f"KEYMAP={new}" + text[match.end():])
    libcalamares.utils.debug(f"kiro_initcpio_hooks: console keymap '{old}' does not exist, using '{new}'")


def fix_layout_switch(root):
    """Switch between two keyboard layouts with Alt+Caps Lock in every file the keyboard module wrote."""
    for name in LAYOUT_SWITCH_FILES:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        with open(path) as f:
            text = f.read()
        if LAYOUT_SWITCH[0] in text:
            with open(path, "w") as f:
                f.write(text.replace(*LAYOUT_SWITCH))
            libcalamares.utils.debug(f"kiro_initcpio_hooks: layout switch is Alt+Caps Lock in /{name}")


def run():
    root = libcalamares.globalstorage.value("rootMountPoint")
    for repair in (fix_keymap, fix_layout_switch):
        try:
            repair(root)
        except OSError as e:
            libcalamares.utils.warning(f"kiro_initcpio_hooks: {repair.__name__}: {e}")
    path = os.path.join(root, "etc/mkinitcpio.conf")
    unwanted = BUSYBOX_ONLY + (("fsck",) if root_is_xfs() else ())
    try:
        with open(path) as f:
            text = f.read()
        new, removed = clean_hooks(text, unwanted)
        if not removed:
            libcalamares.utils.debug("kiro_initcpio_hooks: nothing to remove")
            return None
        with open(path, "w") as f:
            f.write(new)
    except OSError as e:
        libcalamares.utils.warning(f"kiro_initcpio_hooks: {path}: {e}")
        return None
    libcalamares.utils.debug(f"kiro_initcpio_hooks: removed {', '.join(removed)} (systemd initramfs)")
    return None
