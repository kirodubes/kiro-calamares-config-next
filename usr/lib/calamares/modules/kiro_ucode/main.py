#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Calamares module for CPU microcode package installation.
Detects CPU vendor and installs appropriate microcode package from /etc/calamares/packages.
"""

import libcalamares
import subprocess
import os
import glob
from libcalamares.utils import target_env_call, check_target_env_call, check_target_env_output


PRETTY = {
    "en": "Setting up the processor microcode",
    "nl": "Processormicrocode instellen",
    "de": "Prozessor-Microcode wird eingerichtet",
    "es": "Configurando el microcódigo del procesador",
    "fr": "Configuration du microcode du processeur",
    "pt_BR": "Configurando o microcódigo do processador",
    "ru": "Настройка микрокода процессора",
    "hu": "A processzor mikrokódjának beállítása",
    "it": "Configurazione del microcodice del processore",
    "tr": "İşlemci mikro kodu ayarlanıyor",
    "pl": "Konfigurowanie mikrokodu procesora",
    "ja": "プロセッサのマイクロコードを設定しています",
    "zh_CN": "正在设置处理器微码",
    "ro": "Se configurează microcodul procesorului",
}


def pretty_name():
    """Name shown in the Calamares progress view."""
    for lang in libcalamares.utils.gettext_languages():
        for key in (lang.split(".")[0], lang.split("_")[0]):
            if key in PRETTY:
                return PRETTY[key]
    return PRETTY["en"]


class ConfigController:
    """Controller for CPU microcode configuration."""

    def __init__(self):
        """Initialize with target root mount point."""
        self.__root = libcalamares.globalstorage.value("rootMountPoint")

    @property
    def root(self):
        """Get the target root mount point."""
        return self.__root

    def detect_cpu_vendor(self):
        """Detect CPU vendor (AuthenticAMD or GenuineIntel)."""
        try:
            # Bounded: a wedged hwinfo probe must never freeze the install.
            result = subprocess.run(
                "hwinfo --cpu | grep Vendor: -m1 | cut -d'\"' -f2",
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60,
            )
            vendor = result.stdout.strip()
            libcalamares.utils.debug(f"Detected CPU vendor: {vendor}")
            return vendor
        except subprocess.TimeoutExpired:
            libcalamares.utils.warning("hwinfo --cpu timed out after 60s; skipping microcode.")
            return None
        except Exception as e:
            libcalamares.utils.warning(f"Failed to detect CPU vendor: {e}")
            return None

    def find_package_file(self, package_name):
        """Find package file in /etc/calamares/packages directory on live DVD."""
        packages_dir = "/etc/calamares/packages"
        pattern = os.path.join(packages_dir, f"{package_name}-*.pkg.tar.zst")

        files = glob.glob(pattern)
        if files:
            # Microcode versions are date-stamped (20260812-1), so lexical order
            # is version order. Taking the max keeps the pick deterministic if
            # several versions ever sit in the directory together.
            return max(files)
        return None

    def installed_version_in_target(self, package_name):
        """Return the version of package_name installed in the target, or None."""
        try:
            output = check_target_env_output(["pacman", "-Q", package_name])
            return output.split()[1]
        except (subprocess.CalledProcessError, IndexError):
            return None

    def target_has_newer_or_equal(self, package_name, package_file):
        """Return True if the target already has package_name at >= the bundled version."""
        installed = self.installed_version_in_target(package_name)
        if installed is None:
            return False

        # intel-ucode-20260512-1-any.pkg.tar.zst -> 20260512-1
        # Trailing field is the arch, which is "any" today but need not stay so.
        stem = os.path.basename(package_file)[:-len(".pkg.tar.zst")]
        bundled = stem[len(package_name) + 1:].rsplit("-", 1)[0]
        try:
            comparison = int(check_target_env_output(["vercmp", installed, bundled]).strip())
        except (subprocess.CalledProcessError, ValueError):
            return False

        if comparison >= 0:
            libcalamares.utils.debug(
                f"Target already has {package_name} {installed} (bundled: {bundled}) — not downgrading."
            )
            return True
        return False

    def install_ucode_package(self, package_name):
        """Install microcode package from /etc/calamares/packages on live DVD."""
        package_file = self.find_package_file(package_name)

        if not package_file:
            libcalamares.utils.warning(f"Package file not found for {package_name}")
            return False

        # The ISO airootfs already ships both microcode packages, so an ageing
        # bundled copy would otherwise downgrade a freshly unpacked target.
        if self.target_has_newer_or_equal(package_name, package_file):
            return True

        libcalamares.utils.debug(f"Installing {package_name} from {package_file}")
        try:
            target_env_call(["pacman", "-U", package_file, "--noconfirm"])
            libcalamares.utils.debug(f"Successfully installed {package_name}")
            return True
        except Exception as e:
            libcalamares.utils.warning(f"Failed to install {package_name}: {e}")
            return False

    def is_installed_in_target(self, package_name):
        """Return True if package_name is installed in the target chroot."""
        try:
            check_target_env_call(["pacman", "-Q", package_name])
            return True
        except subprocess.CalledProcessError:
            return False

    def remove_ucode_package(self, package_name):
        """Remove wrong microcode package from the installed target if present."""
        if not self.is_installed_in_target(package_name):
            libcalamares.utils.debug(f"{package_name} not installed in target; skipping removal.")
            return
        libcalamares.utils.debug(f"Removing {package_name} from target...")
        try:
            target_env_call(["pacman", "-R", "--noconfirm", package_name])
            libcalamares.utils.debug(f"Successfully removed {package_name}")
        except Exception as e:
            # Non-fatal — guarded above, but keep the catch for races.
            libcalamares.utils.warning(f"Could not remove {package_name}: {e}")

    def handle_ucode(self):
        """Install correct microcode and remove the non-matching one."""
        vendor = self.detect_cpu_vendor()

        if vendor == "AuthenticAMD":
            libcalamares.utils.debug("Installing amd-ucode for AMD CPU.")
            self.install_ucode_package("amd-ucode")
            self.remove_ucode_package("intel-ucode")
        elif vendor == "GenuineIntel":
            libcalamares.utils.debug("Installing intel-ucode for Intel CPU.")
            self.install_ucode_package("intel-ucode")
            self.remove_ucode_package("amd-ucode")
        else:
            libcalamares.utils.debug("Unknown CPU vendor or detection failed. Skipping microcode installation.")

    def run(self):
        """Execute microcode configuration."""
        self.handle_ucode()
        return None


def _detect_target_virt(target_root):
    """Return systemd-detect-virt's verdict for the target chroot, or 'none' on failure."""
    try:
        # Bounded: a wedged chroot/detect call must never freeze the install.
        result = subprocess.run(
            ["chroot", target_root, "systemd-detect-virt"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )
        return result.stdout.strip() or "none"
    except subprocess.TimeoutExpired:
        libcalamares.utils.warning("systemd-detect-virt timed out after 30s — assuming bare metal.")
        return "none"
    except Exception as e:
        libcalamares.utils.warning(f"systemd-detect-virt failed (assuming bare metal): {e}")
        return "none"


def run():
    """Execute CPU microcode configuration."""
    libcalamares.utils.debug("##############################################")
    libcalamares.utils.debug("Start kiro_ucode")
    libcalamares.utils.debug("##############################################\n")

    libcalamares.utils.debug("This module will perform the following operations:")
    libcalamares.utils.debug("  1. Skip cleanly on VM installs (hypervisor handles guest microcode)")
    libcalamares.utils.debug("  2. Detect CPU vendor (AuthenticAMD or GenuineIntel)")
    libcalamares.utils.debug("  3. Install appropriate microcode package from /etc/calamares/packages")
    libcalamares.utils.debug("     (skipped when the target already has an equal or newer version)\n")

    # Skip on VMs — guest microcode is the hypervisor's job; running pacman -U
    # for ucode and pacman -R for the wrong-vendor ucode is pure waste inside
    # a VM (~5s/install). Both ucodes stay installed in their live-ISO state;
    # kernel ignores them on a guest CPU. Bare metal continues to get the
    # vendor-matched ucode and removal of the wrong one.
    target_root = libcalamares.globalstorage.value("rootMountPoint")
    virt = _detect_target_virt(target_root)
    if virt != "none":
        libcalamares.utils.debug(
            f"Detected virtualization '{virt}' in target — skipping microcode setup."
        )
        libcalamares.utils.debug("##############################################")
        libcalamares.utils.debug("End kiro_ucode (skipped — VM detected)")
        libcalamares.utils.debug("##############################################\n")
        return None

    results = {}
    config = ConfigController()
    result = config.run()

    results["Handle microcode"] = "SUCCESS" if result is None else "FAILED"

    libcalamares.utils.debug("##############################################")
    libcalamares.utils.debug("End kiro_ucode - Function Results:")
    for func_name, status in results.items():
        libcalamares.utils.debug(f"  {func_name}: {status}")
    libcalamares.utils.debug("##############################################\n")

    return result
