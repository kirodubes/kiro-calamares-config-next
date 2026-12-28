#!/usr/bin/env python3
"""Which firmware boot entries a reinstall may remove. Run by hand: python3 test-firmware-entries.py"""
import re
import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8")
SPACE = {"re": re}
exec(SOURCE[SOURCE.index("FIRMWARE_ENTRY = "):SOURCE.index("def _esp_partition(")], SPACE)  # needs no Calamares

OLD, OURS, OTHER = (f"{c * 8}-1111-2222-3333-444444444444" for c in "abc")
LOADER = "\\EFI\\KiroTux\\grubx64.efi"
PLACE = (1, 0x1000, 0x3E8000)


def entry(num, label, partuuid, path=LOADER, place="1,GPT,{},0x1000,0x3e8000"):
    """One efibootmgr line."""
    return f"Boot{num}* {label}\tHD({place.format(partuuid)})/{path}"


class DeadEntries(unittest.TestCase):
    """Only our own entry of an erased installation goes."""

    def dead(self, *lines, present=(OURS, OTHER), label="KiroTux", loader=LOADER):
        return SPACE["dead_firmware_entries"]("BootOrder: 0001,0002\n" + "\n".join(lines), label, loader, present, PLACE)

    def test_our_entry_of_the_erased_partition_goes(self):
        self.assertEqual(self.dead(entry("0001", "KiroTux", OLD), entry("0002", "KiroTux", OURS)), ["0001"])

    def test_everything_else_stays(self):
        for line in (entry("0001", "KiroTux", OTHER),  # a second KiroTux on a partition that exists
                     entry("0001", "KiroTux", OLD, place="1,GPT,{},0x800,0x3e8000"),  # an unplugged disk, laid out differently
                     entry("0001", "KiroTux", OLD, place="2,GPT,{},0x1000,0x3e8000"),
                     entry("0001", "debian", OLD),
                     entry("0001", "KiroTux", OLD, path="\\EFI\\limine\\BOOTX64.EFI"),
                     entry("0001", "Windows Boot Manager", OLD, path="\\EFI\\Microsoft\\Boot\\bootmgfw.efi"),
                     "Boot0001* UEFI:CD/DVD Drive\tBBS(129,,0x0)"):
            self.assertEqual(self.dead(line), [], line)

    def test_systemd_boot(self):
        path = "\\EFI\\systemd\\systemd-bootx64.efi"
        self.assertEqual(self.dead(entry("00A1", "Linux Boot Manager", OLD, path=path), label="Linux Boot Manager",
                                   loader="\\EFI\\systemd\\systemd-boot"), ["00A1"])


if __name__ == "__main__":
    unittest.main()
