#!/usr/bin/env python3
"""
Calamares module for the NVIDIA driver install via kiro-hwd (the module keeps its old name chwd).

Runs `kiro-hwd install` inside the chroot: Kiro's own NVIDIA driver picker, which
replaced CachyOS chwd on 2026-11-03 (only chwd's PCI ID lists are mirrored).
It installs nvidia-open (Turing+), 580xx (Maxwell/Pascal/Volta) or nothing (older
cards stay on nouveau), plus PRIME offload packages on laptops with an iGPU.

Honours the boot-menu `driver=` kernel cmdline (three modes):
  - driver=free        -> skip chwd; kiro_remove_nvidia removed the baked NVIDIA
                          packages, system runs on mesa / the open stack.
  - driver=nonfree     -> keep the baked NVIDIA driver (the proven express lane for modern
                          Turing+ GPUs); only `kiro-hwd drm-wait` runs, offline, so the login
                          screen waits for the driver.
  - driver=nonfreechwd -> run chwd; once kiro-hwd is in the target this module
                          keeps the baked NVIDIA driver when kiro-hwd picks those
                          same packages, else removes it and the leftover
                          libxnvctrl, so kiro-hwd installs exactly the profile it
                          detects (any card) with nothing to conflict.

driver=nonfreechwd is the only install path that fetches packages online (the
driver comes mainly from [cachyos], some from [chaotic-aur]). Before running chwd
we therefore make that fetch reliable: lead both repos with a trusted geo-CDN
mirror (the same ones build-scripts/host-prep.sh uses) and run a full `pacman -Syu`.
A bare `-Sy` (which chwd itself also runs) pulls linux-headers newer than the ISO's
kernel, so DKMS builds no driver; upgrading the kernel first keeps the pair in step.
If the upgrade fails, chwd is skipped rather than risk that partial upgrade.

If chwd cannot complete (e.g. a detected profile needs a package that is not
in the configured repos), the failure is treated as non-fatal: pacman's
transaction is atomic so nothing is installed, chwd's own pre_remove hook
removes any mkinitcpio drop-ins it wrote, and the install continues on the
open driver (nouveau/mesa). A breadcrumb is left at
/var/log/kiro-chwd-skipped.log so post-install audits can flag the skip.
"""

import os
import subprocess
import time

import libcalamares


status_update_time = 0

# Trusted geo-routed CDN mirrors — the same servers the build host relies on in
# build-scripts/host-prep.sh (KIRO_CURATED_*). driver=nonfreechwd is the only
# install path that fetches packages online, so before chwd pulls a driver we make
# sure its repos lead with a reliable CDN and sync fresh DBs. Keep these in step
# with host-prep.sh. NOTE: the two repos use different $repo/$arch path orders —
# do not "normalise" them.
_TRUSTED_MIRRORS = {
    "cachyos-mirrorlist": "Server = https://cdn77.cachyos.org/repo/$arch/$repo",
    "chaotic-mirrorlist": "Server = https://geo-mirror.chaotic.cx/$repo/$arch",
}


PRETTY = {
    "en": "Installing the NVIDIA driver",
    "nl": "Het NVIDIA-stuurprogramma installeren",
    "de": "NVIDIA-Treiber wird installiert",
    "es": "Instalando el controlador de NVIDIA",
    "fr": "Installation du pilote NVIDIA",
    "pt_BR": "Instalando o driver da NVIDIA",
    "ru": "Установка драйвера NVIDIA",
    "hu": "NVIDIA-illesztőprogram telepítése",
    "it": "Installazione del driver NVIDIA",
    "tr": "NVIDIA sürücüsü kuruluyor",
    "pl": "Instalowanie sterownika NVIDIA",
    "ja": "NVIDIA ドライバーをインストールしています",
    "zh_CN": "正在安装 NVIDIA 驱动程序",
    "ro": "Se instalează driverul NVIDIA",
}


def pretty_name():
    for lang in libcalamares.utils.gettext_languages():
        for key in (lang.split(".")[0], lang.split("_")[0]):
            if key in PRETTY:
                return PRETTY[key]
    return PRETTY["en"]


def kernel_cmdline(param_name, default=None):
    """Parse /proc/cmdline for a parameter value."""
    try:
        with open("/proc/cmdline", "r") as f:
            params = f.read().strip().split()
        for param in params:
            if param.startswith(param_name + "="):
                return param.split("=", 1)[1]
            elif param == param_name:
                return ""
    except Exception as e:
        libcalamares.utils.debug(f"Error reading /proc/cmdline: {e}")
    return default


def line_cb(line):
    """Pipe chwd output into the Calamares debug log + tick progress."""
    global status_update_time
    libcalamares.utils.debug("chwd: " + line.strip())
    if (time.time() - status_update_time) > 0.5:
        libcalamares.job.setprogress(0)
        status_update_time = time.time()


def run_in_host(command, line_func):
    proc = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1,
    )
    for line in proc.stdout:
        if line.strip():
            line_func(line)
    proc.wait()
    if proc.returncode != 0:
        return ("chwd-failed", f"kiro-hwd exited with code {proc.returncode}")
    return None


def _record_skip(root_mount_point, detail):
    marker = os.path.join(root_mount_point, "var/log/kiro-chwd-skipped.log")
    try:
        with open(marker, "w") as f:
            f.write(
                "kiro-hwd was skipped during installation because it could not complete.\n"
                f"Reason: {detail}\n"
                "The system booted on the open driver (nouveau/mesa). To retry:\n"
                "  sudo kiro-hwd install   (it upgrades the system first, then installs the driver;\n"
                "                           packages only in [cachyos] are found even with it off)\n"
                "  kiro-hwd install --dry-run   shows what it would install, from which repo\n"
            )
    except OSError as e:
        libcalamares.utils.warning(f"Could not write chwd skip marker: {e}")


def _ensure_cdn_first(mirrorlist_path, server_line):
    """Prepend the trusted CDN server unless it is already present in the file."""
    try:
        with open(mirrorlist_path, "r") as f:
            content = f.read()
    except OSError:
        return False
    url = server_line.split("=", 1)[1].strip()
    if url in content:
        return False
    header = (
        "# Prepended by Kiro chwd module — trusted CDN first so the driver install\n"
        "# pulls from a reliable mirror. See build-scripts/host-prep.sh.\n"
    )
    with open(mirrorlist_path, "w") as f:
        f.write(header + server_line + "\n\n" + content)
    return True


def _mirror_host(server_line):
    """Host part of a 'Server = https://host/path' line, for concise logging."""
    url = server_line.split("=", 1)[1].strip()
    return url.split("//", 1)[-1].split("/", 1)[0]


def _stream_in_chroot(root_mount_point, args):
    """Run pacman in the chroot, piping its output into the debug log; return the exit code."""
    proc = subprocess.Popen(
        ["arch-chroot", root_mount_point, "pacman", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1,
    )
    for line in proc.stdout:
        if line.strip():
            line_cb(line)
    return proc.wait()


def _refresh_driver_mirrors(root_mount_point):
    """Lead cachyos/chaotic with a trusted CDN, then fully upgrade the chroot; True if the upgrade succeeded.

    chwd runs `pacman -Sy ... linux-headers`. On an ISO older than the repos that installs
    headers newer than the kernel, DKMS finds no matching modules tree and builds no driver
    (seen on a test box 2026-10-05). A full -Syu first moves the kernel along with the headers.

    Logs a single greppable `chwd: ── mirror refresh ──` block so this step is easy to
    find in Calamares.log and is unmistakably distinct from kiro_before's own pacman -Sy.
    """
    libcalamares.utils.debug("chwd: ──────── mirror refresh ────────")
    for name, server_line in _TRUSTED_MIRRORS.items():
        path = os.path.join(root_mount_point, "etc/pacman.d", name)
        host = _mirror_host(server_line)
        try:
            if _ensure_cdn_first(path, server_line):
                libcalamares.utils.debug(f"chwd: led {name} → {host}")
            else:
                libcalamares.utils.debug(f"chwd: {name} unchanged (already CDN-led or absent)")
        except OSError as e:
            libcalamares.utils.warning(f"chwd: could not update {name}: {e}")

    upgraded = False
    try:
        # A stale keyring is the usual reason -Syu fails on an older ISO.
        # If this sync fails, -Su would "succeed" against stale DBs and chwd's own -Sy would
        # bring the partial upgrade back, so its failure counts too.
        code = _stream_in_chroot(root_mount_point, ["-Sy", "--needed", "--noconfirm", "archlinux-keyring"])
        if code == 0:
            code = _stream_in_chroot(root_mount_point, ["-Su", "--noconfirm"])
        if code == 0:
            libcalamares.utils.debug("chwd: pacman -Syu … OK")
            upgraded = True
        else:
            libcalamares.utils.warning(f"chwd: pacman -Syu exited {code}")
    except OSError as e:
        libcalamares.utils.warning(f"chwd: pacman -Syu failed: {e}")
    libcalamares.utils.debug("chwd: ─────────────────────────────────")
    return upgraded


def _chroot_pacman(root_mount_point, args):
    try:
        return subprocess.run(
            ["arch-chroot", root_mount_point, "pacman", *args],
            check=False,
            timeout=180,
        ).returncode
    except (subprocess.TimeoutExpired, OSError) as e:
        libcalamares.utils.warning(f"chwd: pacman {' '.join(args)} failed/timed out: {e}")
        return 1


def _baked_nvidia_stack(root_mount_point):
    """The NVIDIA driver packages installed in the target, by real name (any branch)."""
    try:
        out = subprocess.run(
            ["arch-chroot", root_mount_point, "pacman", "-Qq"],
            check=False, capture_output=True, text=True, timeout=60,
        ).stdout
    except (subprocess.TimeoutExpired, OSError) as e:
        libcalamares.utils.warning(f"chwd: pacman -Qq failed/timed out: {e}")
        return []
    return [n for n in out.split()
            if (n.startswith("nvidia-") and n.rsplit("-", 1)[-1] in ("dkms", "utils", "settings"))
            or n == "libva-nvidia-driver"]


def _hwd_planned_packages(root_mount_point):
    """Package names `kiro-hwd install --dry-run` would install; None if it can't tell."""
    try:
        out = subprocess.run(
            ["arch-chroot", root_mount_point, "kiro-hwd", "install", "--dry-run"],
            check=False, capture_output=True, text=True, timeout=120,
        )
    except (subprocess.TimeoutExpired, OSError) as e:
        libcalamares.utils.warning(f"chwd: kiro-hwd --dry-run failed/timed out: {e}")
        return None
    if out.returncode != 0:
        libcalamares.utils.debug(f"chwd: kiro-hwd --dry-run exited {out.returncode}")
        return None
    # Lines look like "Package  extra/nvidia-open-dkms".
    return {line.split()[1].rsplit("/", 1)[-1]
            for line in out.stdout.splitlines()
            if line.startswith("Package") and len(line.split()) > 1}


def _remove_baked_stack(root_mount_point, pkgs):
    """pacman -Rns the baked NVIDIA stack; True on success."""
    libcalamares.utils.debug(f"chwd: removing baked NVIDIA packages: {' '.join(pkgs)}")
    # dkms + utils + settings together, so there's no dependency-order failure.
    if _chroot_pacman(root_mount_point, ["-Rns", "--noconfirm", *pkgs]) != 0:
        libcalamares.utils.warning(f"chwd: could not remove {' '.join(pkgs)}")
        return False
    return True


def _drop_baked_libxnvctrl(root_mount_point):
    """Remove the ISO's libxnvctrl so a legacy chwd profile can install libxnvctrl-<branch>; True if removed."""
    # kiro_remove_nvidia's `pacman -Rns` leaves libxnvctrl behind because xfce4-sensors-plugin
    # depends on it. Legacy profiles (nvidia-dkms-580xx for Pascal) pull libxnvctrl-580xx, which
    # conflicts with it, and chwd's non-interactive pacman answers the removal prompt with "no",
    # so the whole driver install fails. -Rdd is safe: libxnvctrl-580xx provides libxnvctrl, and
    # after an nvidia-open pick run() installs libxnvctrl again (nvidia-settings 615+ no longer pulls it).
    # On a 470xx/390xx/580xx ISO the baked one is libxnvctrl-<branch>, which provides libxnvctrl:
    # `pacman -Q libxnvctrl` resolves that provide but `-Rdd libxnvctrl` does not, so remove it by
    # the real name -Qq prints.
    try:
        out = subprocess.run(
            ["arch-chroot", root_mount_point, "pacman", "-Qq", "libxnvctrl"],
            check=False, capture_output=True, text=True, timeout=60,
        )
    except (subprocess.TimeoutExpired, OSError) as e:
        libcalamares.utils.warning(f"chwd: pacman -Qq libxnvctrl failed/timed out: {e}")
        return False
    if out.returncode != 0 or not out.stdout.split():
        return False
    pkg = out.stdout.split()[0]
    if _chroot_pacman(root_mount_point, ["-Rdd", "--noconfirm", pkg]) != 0:
        libcalamares.utils.warning(f"chwd: could not remove {pkg}; a legacy profile may conflict")
        return False
    libcalamares.utils.debug(f"chwd: removed {pkg} (chwd installs the matching libxnvctrl-<branch>)")
    return True


def _drm_wait_for_baked_driver():
    """driver=nonfree keeps the ISO's NVIDIA driver; make the login screen wait for it.

    The driver loads ~12 s into boot, and SDDM's X server could start first and crash ("Failed to read display
    number from pipe", black screen; riker 2026-11-30). `kiro-hwd drm-wait` is offline: when an NVIDIA driver is
    installed and the GPU needs it, display-manager.service waits for nvidia_drm (60 s at most) and, on a desktop,
    the kms hook leaves the initramfs. The initcpio job right after this one builds the image. A failure never
    stops the install.
    """
    root_mount_point = libcalamares.globalstorage.value("rootMountPoint")
    if not root_mount_point or not os.path.exists(os.path.join(root_mount_point, "usr/bin/kiro-hwd")):
        libcalamares.utils.debug("chwd: driver=nonfree, no kiro-hwd in the target; the login screen does not wait")
        return
    libcalamares.utils.debug("chwd: driver=nonfree, keep the baked NVIDIA driver (kiro-hwd drm-wait)")
    result = run_in_host(["arch-chroot", root_mount_point, "kiro-hwd", "drm-wait", "--no-initramfs"], line_cb)
    if result:
        libcalamares.utils.warning(f"chwd: kiro-hwd drm-wait failed ({result[1]}); the login screen does not wait")


def run():
    libcalamares.utils.debug("##############################################")
    libcalamares.utils.debug("Start chwd")
    libcalamares.utils.debug("##############################################\n")

    selection = kernel_cmdline("driver", default="free")
    libcalamares.utils.debug(f"Kernel parameter 'driver' = {selection}")

    if selection == "nonfree":
        _drm_wait_for_baked_driver()
        return None
    if selection != "nonfreechwd":
        libcalamares.utils.debug(
            f"Skipping chwd because 'driver={selection}' — chwd runs only on "
            "'driver=nonfreechwd'. (free → kiro_remove_nvidia cleaned up.)"
        )
        return None

    root_mount_point = libcalamares.globalstorage.value("rootMountPoint")
    if not root_mount_point:
        return (
            "No mount point for root partition",
            "globalstorage does not contain a 'rootMountPoint' key.",
        )
    if not os.path.exists(root_mount_point):
        return (
            "Bad mount point for root partition",
            f"'{root_mount_point}' does not exist.",
        )

    # kiro_remove_nvidia leaves the baked driver alone on nonfreechwd: the keep-or-remove decision needs
    # kiro-hwd, which only exists in the target from here on. Every early exit below removes it, so a
    # failed run still ends on the open driver (a baked nvidia-open can't drive a Pascal or older card).
    baked = _baked_nvidia_stack(root_mount_point)

    if not _refresh_driver_mirrors(root_mount_point):
        libcalamares.utils.warning(
            "chwd: skipped because the system upgrade failed; running it now could leave "
            "linux-headers newer than the kernel. Continuing on the open driver (nouveau/mesa)."
        )
        if baked:
            _remove_baked_stack(root_mount_point, baked)
        _record_skip(root_mount_point, "pacman -Syu failed before chwd")
        libcalamares.job.setprogress(1.0)
        return None

    # The target is unpacked from the ISO's squashfs, so kiro-hwd is only there if the ISO ships it.
    # The upgrade above refreshed the databases, so fetch it from [nemesis_repo] when it is missing.
    # Check the binary, not the package name: kiro-iso-next ships kiro-hwd-nemesis (same /usr/bin/kiro-hwd), and
    # "-S kiro-hwd" would try to swap the production package in over it.
    has_hwd = os.path.exists(os.path.join(root_mount_point, "usr/bin/kiro-hwd"))
    if not has_hwd and _chroot_pacman(root_mount_point, ["-S", "--needed", "--noconfirm", "kiro-hwd"]) != 0:
        libcalamares.utils.warning("chwd: could not install kiro-hwd; continuing on the open driver (nouveau/mesa)")
        if baked:
            _remove_baked_stack(root_mount_point, baked)
        _record_skip(root_mount_point, "kiro-hwd could not be installed")
        libcalamares.job.setprogress(1.0)
        return None

    # When the baked stack is exactly what kiro-hwd picks (nvidia-open ISO, Turing+ card), keep it:
    # removing it only makes kiro-hwd reinstall the same packages and rebuild DKMS for every kernel
    # (about 4 minutes). kiro-hwd's --needed install then adds only what is missing.
    dropped_libxnvctrl = False
    if baked:
        planned = _hwd_planned_packages(root_mount_point)
        if planned and set(baked) <= planned:
            libcalamares.utils.debug(f"chwd: keeping baked NVIDIA packages, kiro-hwd picks them too: {' '.join(baked)}")
        else:
            _remove_baked_stack(root_mount_point, baked)
            dropped_libxnvctrl = _drop_baked_libxnvctrl(root_mount_point)
    else:
        dropped_libxnvctrl = _drop_baked_libxnvctrl(root_mount_point)

    chwd_command = ["arch-chroot", root_mount_point, "kiro-hwd", "install"]
    libcalamares.utils.debug(f"Running: {' '.join(chwd_command)}")

    error = run_in_host(chwd_command, line_cb)
    if error:
        _title, detail = error
        libcalamares.utils.warning(
            f"kiro-hwd did not complete ({detail}); continuing on the open "
            "driver (nouveau/mesa). The system is usable; proprietary "
            "drivers can be installed later with 'sudo kiro-hwd install'."
        )
        if dropped_libxnvctrl and _chroot_pacman(root_mount_point, ["-S", "--noconfirm", "libxnvctrl"]) != 0:
            libcalamares.utils.warning("chwd: could not reinstall libxnvctrl; xfce4-sensors-plugin lacks it")
        _record_skip(root_mount_point, detail)
        libcalamares.job.setprogress(1.0)
        return None

    # nvidia-settings no longer depends on libxnvctrl (615+), and kiro-hwd doesn't install it, so after an
    # nvidia-open pick nothing brings it back; xfce4-sensors-plugin needs it. A 580xx pick installs
    # libxnvctrl-580xx, which provides libxnvctrl, so -Q succeeds and nothing is added.
    if dropped_libxnvctrl and _chroot_pacman(root_mount_point, ["-Q", "libxnvctrl"]) != 0:
        if _chroot_pacman(root_mount_point, ["-S", "--noconfirm", "libxnvctrl"]) != 0:
            libcalamares.utils.warning("chwd: could not reinstall libxnvctrl; xfce4-sensors-plugin lacks it")

    libcalamares.job.setprogress(1.0)

    libcalamares.utils.debug("##############################################")
    libcalamares.utils.debug("End chwd")
    libcalamares.utils.debug("##############################################\n")

    return None
