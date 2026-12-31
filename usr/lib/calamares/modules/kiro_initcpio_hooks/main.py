#!/usr/bin/env python3
"""Calamares job: drop the hooks that do not work in a systemd initramfs.

Upstream initcpiocfg adds `openswap` (encrypted swap) and `resume` to HOOKS whenever there is a swap partition, also
when it builds a systemd initramfs. There both are busybox-only: sd-encrypt opens the encrypted swap from the
rd.luks.uuid on the kernel line (kiro_bootloader) and systemd-hibernate-resume resumes from resume=, so mkinitcpio
only warns about them. On an XFS root `fsck` goes too: fsck.xfs is a shell script, there is no shell in the initramfs,
and every boot logged "fsck failed with exit status 8". XFS repairs itself when it is mounted.
Runs between initcpiocfg and initcpio, so the initramfs is built once, from the cleaned line.
A busybox initramfs (no `systemd` hook) is left as it is: there the hooks do the work. Never fatal.
"""

import os
import re

import libcalamares

BUSYBOX_ONLY = ("resume", "openswap")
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


def run():
    root = libcalamares.globalstorage.value("rootMountPoint")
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
