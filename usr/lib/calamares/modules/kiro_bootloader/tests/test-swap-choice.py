#!/usr/bin/env python3
"""When an installation gets resume= for hibernation. Run by hand: python3 test-swap-choice.py"""
import types
import unittest
from pathlib import Path

MODULES = Path(__file__).resolve().parent.parent.parent
BOOT = (MODULES / "kiro_bootloader/main.py").read_text(encoding="utf-8")
FINAL = (MODULES / "kiro_final/main.py").read_text(encoding="utf-8")
STORE = {}
SPACE = {"libcalamares": types.SimpleNamespace(globalstorage=types.SimpleNamespace(value=STORE.get))}
HELPER = BOOT[BOOT.index("def _swap_choice("):BOOT.index("def _want_resume(")]
exec(BOOT[BOOT.index("def _swap_choice("):BOOT.index("def _filefrag_first_page(")], SPACE)  # needs no Calamares


class SwapChoice(unittest.TestCase):
    def want(self, install, swap):
        STORE["partitionChoices"] = {"install": install, "swap": swap}
        return SPACE["_want_resume"]()

    def test_erase_follows_the_choice(self):
        self.assertTrue(self.want("erase", "suspend"))
        for swap in ("none", "small", "file"):
            self.assertFalse(self.want("erase", swap), swap)

    def test_manual_partitioning_keeps_resume(self):
        for swap in ("none", "small", "suspend"):
            self.assertTrue(self.want("manual", swap), swap)
            self.assertIsNone(SPACE["_swap_choice"](), swap)

    def test_manual_with_a_swap_file(self):
        self.assertFalse(self.want("manual", "file"))  # _swapfile_resume_params() adds the right one
        self.assertEqual(SPACE["_swap_choice"](), "file")

    def test_no_choices_stored(self):
        STORE.clear()
        self.assertTrue(SPACE["_want_resume"]())

    def test_both_modules_use_the_same_rule(self):
        self.assertIn(HELPER, FINAL)


if __name__ == "__main__":
    unittest.main()
