#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of Calamares - <https://calamares.io> ===
#
#   SPDX-FileCopyrightText: 2014 Aurélien Gâteau <agateau@kde.org>
#   SPDX-FileCopyrightText: 2014 Anke Boersma <demm@kaosx.us>
#   SPDX-FileCopyrightText: 2014 Daniel Hillenbrand <codeworkx@bbqlinux.org>
#   SPDX-FileCopyrightText: 2014 Benjamin Vaudour <benjamin.vaudour@yahoo.fr>
#   SPDX-FileCopyrightText: 2014-2019 Kevin Kofler <kevin.kofler@chello.at>
#   SPDX-FileCopyrightText: 2015-2018 Philip Mueller <philm@manjaro.org>
#   SPDX-FileCopyrightText: 2016-2017 Teo Mrnjavac <teo@kde.org>
#   SPDX-FileCopyrightText: 2017 Alf Gaida <agaida@siduction.org>
#   SPDX-FileCopyrightText: 2017-2019 Adriaan de Groot <groot@kde.org>
#   SPDX-FileCopyrightText: 2017 Gabriel Craciunescu <crazy@frugalware.org>
#   SPDX-FileCopyrightText: 2017 Ben Green <Bezzy1999@hotmail.com>
#   SPDX-FileCopyrightText: 2021 Neal Gompa <ngompa13@gmail.com>
#   SPDX-License-Identifier: GPL-3.0-or-later
#
#   Calamares is Free Software: see the License-Identifier above.
#

import fileinput
import functools
import os
import re
import shutil
import subprocess

import libcalamares

from libcalamares.utils import check_target_env_call, check_target_env_output

import gettext

_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

# This is the sanitizer used all over to tidy up filenames
# to make identifiers (or to clean up names to make filenames).
file_name_sanitizer = str.maketrans(" /()", "_-__")


def pretty_name():
    return _("Install bootloader.")


def get_uuid():
    """
    Checks and passes 'uuid' to other routine.

    :return:
    """
    partitions = libcalamares.globalstorage.value("partitions")

    for partition in partitions:
        if partition["mountPoint"] == "/":
            libcalamares.utils.debug("Root partition uuid: \"{!s}\"".format(partition["uuid"]))
            return partition["uuid"]

    return ""


def get_kernel_line(kernel_type):
    """
    Passes 'kernel_line' to other routine based on configuration file.

    :param kernel_type:
    :return:
    """
    if kernel_type == "fallback":
        if "fallbackKernelLine" in libcalamares.job.configuration:
            return libcalamares.job.configuration["fallbackKernelLine"]
        else:
            return " (fallback)"
    else:
        if "kernelLine" in libcalamares.job.configuration:
            return libcalamares.job.configuration["kernelLine"]
        else:
            return ""


def get_zfs_root():
    """
    Looks in global storage to find the zfs root

    :return: A string containing the path to the zfs root or None if it is not found
    """

    zfs = libcalamares.globalstorage.value("zfsDatasets")

    if not zfs:
        libcalamares.utils.warning("Failed to locate zfs dataset list")
        return None

    # Find the root dataset
    for dataset in zfs:
        try:
            if dataset["mountpoint"] == "/":
                return dataset["zpool"] + "/" + dataset["dsName"]
        except KeyError:
            # This should be impossible
            libcalamares.utils.warning("Internal error handling zfs dataset")
            raise

    return None


def is_btrfs_root(partition):
    """ Returns True if the partition object refers to a btrfs root filesystem

    :param partition: A partition map from global storage
    :return: True if btrfs and root, False otherwise
    """
    # An encrypted root is fs "Btrfs" in GlobalStorage (KPMcore's name inside LUKS), a plain one "btrfs".
    return partition["mountPoint"] == "/" and partition["fs"].lower() == "btrfs"


def is_zfs_root(partition):
    """ Returns True if the partition object refers to a zfs root filesystem

    :param partition: A partition map from global storage
    :return: True if zfs and root, False otherwise
    """
    return partition["mountPoint"] == "/" and partition["fs"].lower() == "zfs"


def have_program_in_target(program : str):
    """Returns @c True if @p program is in path in the target"""
    return libcalamares.utils.target_env_call(["/usr/bin/which", program]) == 0


def get_kernel_params(uuid):
    # Configured kernel parameters (default "quiet"), if plymouth installed, add splash
    # screen parameter and then "rw".
    #
    # The list() wrapper is a defensive copy — libcalamares.job.configuration.get()
    # returns a reference to the config-stored list, so subsequent .append()/.extend()
    # calls would mutate the shared config-backed list. When get_kernel_params() is
    # called more than once per install (e.g. one create_systemd_boot_conf per kernel
    # on a multi-kernel install), every call after the first would start from an
    # already-mutated list and re-append, producing duplicate `rw root=UUID=…` entries
    # in /etc/kernel/cmdline. Observed 2026-05-28 on a cachyos+zen install: cachyos
    # boot entry clean (first call), zen entry duplicated (second call).
    kernel_params = list(libcalamares.job.configuration.get("kernelParams", ["quiet"]))
    if have_program_in_target("plymouth"):
        kernel_params.append("splash")
    kernel_params.append("rw")

    use_systemd_naming = have_program_in_target("dracut") or (libcalamares.utils.target_env_call(["/usr/bin/grep", "-q", "^HOOKS.*systemd", "/etc/mkinitcpio.conf"]) == 0)

    partitions = libcalamares.globalstorage.value("partitions")

    cryptdevice_params = []
    swap_uuid = ""
    swap_outer_mappername = None
    swap_outer_uuid = None

    # Take over swap settings:
    #  - unencrypted swap partition sets swap_uuid
    #  - encrypted root sets cryptdevice_params
    for partition in partitions:
        if partition["fs"] == "linuxswap" and not partition.get("claimed", None):
            # Skip foreign swap
            continue
        has_luks = "luksMapperName" in partition
        if partition["fs"] == "linuxswap" and not has_luks:
            swap_uuid = partition["uuid"]

        if partition["fs"] == "linuxswap" and has_luks:
            swap_outer_mappername = partition["luksMapperName"]
            swap_outer_uuid = partition["luksUuid"]

        if partition["mountPoint"] == "/" and has_luks:
            if use_systemd_naming:
                cryptdevice_params = [f"rd.luks.uuid={partition['luksUuid']}"]
            else:
                cryptdevice_params = [f"cryptdevice=UUID={partition['luksUuid']}:{partition['luksMapperName']}"]
            cryptdevice_params.append(f"root=/dev/mapper/{partition['luksMapperName']}")

    # btrfs and zfs handling
    for partition in partitions:
        # If a btrfs root subvolume wasn't set, it means the root is directly on the partition
        # and this option isn't needed
        if is_btrfs_root(partition):
            btrfs_root_subvolume = libcalamares.globalstorage.value("btrfsRootSubvolume")
            if btrfs_root_subvolume:
                kernel_params.append("rootflags=subvol=" + btrfs_root_subvolume)

        # zfs needs to be told the location of the root dataset
        if is_zfs_root(partition):
            zfs_root_path = get_zfs_root()
            if zfs_root_path is not None:
                kernel_params.append("root=ZFS=" + zfs_root_path)
            else:
                # Something is really broken if we get to this point
                libcalamares.utils.warning("Internal error handling zfs dataset")
                raise Exception("Internal zfs data missing, please contact your distribution")

    if cryptdevice_params:
        kernel_params.extend(cryptdevice_params)
    else:
        kernel_params.append("root=UUID={!s}".format(uuid))

    want_resume = _want_resume()

    if swap_uuid and want_resume:
        kernel_params.append("resume=UUID={!s}".format(swap_uuid))

    # The encrypted swap is still unlocked at boot (one passphrase); only resume= depends on the choice.
    if use_systemd_naming and swap_outer_uuid:
        kernel_params.append(f"rd.luks.uuid={swap_outer_uuid}")

    if swap_outer_mappername and want_resume:
        kernel_params.append(f"resume=/dev/mapper/{swap_outer_mappername}")

    kernel_params.extend(_swapfile_resume_params())

    return kernel_params


def create_systemd_boot_conf(installation_root_path, efi_dir, uuid, kernel, kernel_version):
    """
    Creates systemd-boot configuration files based on given parameters.

    :param installation_root_path: A string containing the absolute path to the root of the installation
    :param efi_dir: A string containing the path to the efi dir relative to the root of the installation
    :param uuid: A string containing the UUID of the root volume
    :param kernel: A string containing the path to the kernel relative to the root of the installation
    :param kernel_version: The kernel version string
    """

    # Get the kernel params and write them to /etc/kernel/cmdline
    # This file is used by kernel-install
    kernel_params = " ".join(get_kernel_params(uuid))
    kernel_cmdline_path = os.path.join(installation_root_path, "etc", "kernel")
    os.makedirs(kernel_cmdline_path, exist_ok=True)
    with open(os.path.join(kernel_cmdline_path, "cmdline"), "w") as cmdline_file:
        cmdline_file.write(kernel_params)

    libcalamares.utils.debug(f"Configuring kernel version {kernel_version}")

    # get the machine-id
    with open(os.path.join(installation_root_path, "etc", "machine-id"), 'r') as machineid_file:
        machine_id = machineid_file.read().rstrip('\n')

    # Ensure the directory exists
    machine_dir = os.path.join(installation_root_path + efi_dir, machine_id)
    os.makedirs(machine_dir, exist_ok=True)

    # Call kernel-install for each kernel
    libcalamares.utils.target_env_process_output(["kernel-install",
                                                  "add",
                                                  kernel_version,
                                                  os.path.join("/", kernel)])


def create_loader(loader_path, installation_root_path):
    """
    Writes configuration for loader.

    :param loader_path: The absolute path to the loader.conf file
    :param installation_root_path: The path to the root of the target installation
    """

    # get the machine-id
    with open(os.path.join(installation_root_path, "etc", "machine-id"), 'r') as machineid_file:
        machine_id = machineid_file.read().rstrip('\n')

    try:
        loader_entries = libcalamares.job.configuration["loaderEntries"]
    except KeyError:
        libcalamares.utils.debug("No additional loader entries found in config")
        loader_entries = []
        pass

    lines = [f"default {machine_id}*"]

    lines.extend(loader_entries)

    os.makedirs(os.path.dirname(loader_path), exist_ok=True)

    with open(loader_path, 'w') as loader_file:
        for line in lines:
            loader_file.write(line + "\n")


class SuffixIterator(object):
    """
    Wrapper for one of the "generator" classes below to behave like
    a proper Python iterator. The iterator is initialized with a
    maximum number of attempts to generate a new suffix.
    """

    def __init__(self, attempts, generator):
        self.generator = generator
        self.attempts = attempts
        self.counter = 0

    def __iter__(self):
        return self

    def __next__(self):
        self.counter += 1
        if self.counter <= self.attempts:
            return self.generator.next()
        raise StopIteration


class serialEfi(object):
    """
    EFI Id generator that appends a serial number to the given name.
    """

    def __init__(self, name):
        self.name = name
        # So the first call to next() will bump it to 0
        self.counter = -1

    def next(self):
        self.counter += 1
        if self.counter > 0:
            return "{!s}{!s}".format(self.name, self.counter)
        else:
            return self.name


def render_in_base(value, base_values, length=-1):
    """
    Renders @p value in base-N, where N is the number of
    items in @p base_values. When rendering, use the items
    of @p base_values (e.g. use "0123456789" to get regular decimal
    rendering, or "ABCDEFGHIJ" for letters-as-numbers 'encoding').

    If length is positive, pads out to at least that long with
    leading "zeroes", whatever base_values[0] is.
    """
    if value < 0:
        raise ValueError("Cannot render negative values")
    if len(base_values) < 2:
        raise ValueError("Insufficient items for base-N rendering")
    if length < 1:
        length = 1
    digits = []
    base = len(base_values)
    while value > 0:
        place = value % base
        value = value // base
        digits.append(base_values[place])
    while len(digits) < length:
        digits.append(base_values[0])
    return "".join(reversed(digits))


class randomEfi(object):
    """
    EFI Id generator that appends a random 4-digit hex number to the given name.
    """

    def __init__(self, name):
        self.name = name
        # So the first call to next() will bump it to 0
        self.counter = -1

    def next(self):
        self.counter += 1
        if self.counter > 0:
            import random
            v = random.randint(0, 65535)  # 16 bits
            return "{!s}{!s}".format(self.name, render_in_base(v, "0123456789ABCDEF", 4))
        else:
            return self.name


class phraseEfi(object):
    """
    EFI Id generator that appends a random phrase to the given name.
    """
    words = ("Sun", "Moon", "Mars", "Soyuz", "Falcon", "Kuaizhou", "Gaganyaan")

    def __init__(self, name):
        self.name = name
        # So the first call to next() will bump it to 0
        self.counter = -1

    def next(self):
        self.counter += 1
        if self.counter > 0:
            import random
            desired_length = 1 + self.counter // 5
            v = random.randint(0, len(self.words) ** desired_length)
            return "{!s}{!s}".format(self.name, render_in_base(v, self.words))
        else:
            return self.name


def get_efi_suffix_generator(name):
    """
    Handle EFI bootloader Ids with ${<something>} for suffix-processing.
    """
    if "${" not in name:
        raise ValueError("Misplaced call to get_efi_suffix_generator, no ${}")
    if not name.endswith("}"):
        raise ValueError("Misplaced call to get_efi_suffix_generator, no trailing ${}")
    if name.count("${") > 1:
        raise ValueError("EFI ID {!r} contains multiple generators".format(name))
    import re
    prefix, generator_name = re.match(r"(.*)\${([^}]*)}$", name).groups()
    if generator_name not in ("SERIAL", "RANDOM", "PHRASE"):
        raise ValueError("EFI suffix {!r} is unknown".format(generator_name))

    generator = None
    if generator_name == "SERIAL":
        generator = serialEfi(prefix)
    elif generator_name == "RANDOM":
        generator = randomEfi(prefix)
    elif generator_name == "PHRASE":
        generator = phraseEfi(prefix)
    if generator is None:
        raise ValueError("EFI suffix {!r} is unsupported".format(generator_name))

    return generator


def change_efi_suffix(efi_directory, bootloader_id):
    """
    Returns a label based on @p bootloader_id that is usable within
    @p efi_directory. If there is a ${<something>} suffix marker
    in the given id, tries to generate a unique label.
    """
    if bootloader_id.endswith("}") and "${" in bootloader_id:
        # Do 10 attempts with any suffix generator
        g = SuffixIterator(10, get_efi_suffix_generator(bootloader_id))
    else:
        # Just one attempt
        g = [bootloader_id]

    for candidate_name in g:
        if not os.path.exists(os.path.join(efi_directory, candidate_name)):
            return candidate_name
    return bootloader_id


def efi_label(efi_directory):
    """
    Returns a sanitized label, possibly unique, that can be
    used within @p efi_directory.
    """
    if "efiBootloaderId" in libcalamares.job.configuration:
        efi_bootloader_id = change_efi_suffix(efi_directory, libcalamares.job.configuration["efiBootloaderId"])
    else:
        branding = libcalamares.globalstorage.value("branding")
        efi_bootloader_id = branding["bootloaderEntryName"]

    return efi_bootloader_id.translate(file_name_sanitizer)


def efi_word_size():
    # get bitness of the underlying UEFI
    try:
        sysfile = open("/sys/firmware/efi/fw_platform_size", "r")
        efi_bitness = sysfile.read(2)
    except Exception:
        # if the kernel is older than 4.0, the UEFI bitness likely isn't
        # exposed to the userspace so we assume a 64 bit UEFI here
        efi_bitness = "64"
    return efi_bitness


def efi_boot_next():
    """
    Tell EFI to definitely boot into the just-installed
    system next time.
    """
    boot_mgr = libcalamares.job.configuration["efiBootMgr"]
    boot_entry = None
    efi_bootvars = subprocess.check_output([boot_mgr], universal_newlines=True)
    for line in efi_bootvars.split('\n'):
        if not line:
            continue
        words = line.split()
        if len(words) >= 2 and words[0] == "BootOrder:":
            boot_entry = words[1].split(',')[0]
            break
    if boot_entry:
        subprocess.call([boot_mgr, "-n", boot_entry])


def get_kernels(installation_root_path):
    """
    Gets a list of kernels and associated values for each kernel.  This will work as is for many distros.
    If not, it should be safe to modify it to better support your distro

    :param installation_root_path: A string with the absolute path to the root of the installation

    Returns a list of 3-tuples

    Each 3-tuple contains the kernel, kernel_type and kernel_version
    """
    try:
        kernel_search_path = libcalamares.job.configuration["kernelSearchPath"]
    except KeyError:
        libcalamares.utils.warning("No kernel pattern found in configuration, using '/usr/lib/modules'")
        kernel_search_path = "/usr/lib/modules"
        pass

    kernel_list = []

    try:
        kernel_pattern = libcalamares.job.configuration["kernelPattern"]
    except KeyError:
        libcalamares.utils.warning("No kernel pattern found in configuration, using 'vmlinuz'")
        kernel_pattern = "vmlinuz"
        pass

    # find all the installed kernels
    for root, dirs, files in os.walk(os.path.join(installation_root_path, kernel_search_path.lstrip('/'))):
        for file in files:
            if re.search(kernel_pattern, file):
                rel_root = os.path.relpath(root, installation_root_path)
                kernel_list.append((os.path.join(rel_root, file), "default", os.path.basename(root)))

    return kernel_list


def install_clr_boot_manager():
    """
    Installs clr-boot-manager as the bootloader for EFI systems
    """
    libcalamares.utils.debug("Bootloader: clr-boot-manager")

    installation_root_path = libcalamares.globalstorage.value("rootMountPoint")
    kernel_config_path = os.path.join(installation_root_path, "etc", "kernel")
    os.makedirs(kernel_config_path, exist_ok=True)
    cmdline_path = os.path.join(kernel_config_path, "cmdline")

    # Get the kernel params
    uuid = get_uuid()
    kernel_params = " ".join(get_kernel_params(uuid))

    # Write out the cmdline file for clr-boot-manager
    with open(cmdline_path, "w") as cmdline_file:
        cmdline_file.write(kernel_params)

    check_target_env_call(["clr-boot-manager", "update"])


def systemd_boot_is_installed(install_efi_directory):
    """Check whether bootctl left a usable systemd-boot layout on the ESP."""
    if not os.path.isdir(os.path.join(install_efi_directory, "loader")):
        return False

    efi_systemd_directory = os.path.join(vfat_correct_case(install_efi_directory, "EFI"), "systemd")
    if not os.path.isdir(efi_systemd_directory):
        return False

    return any(name.lower().endswith(".efi") for name in os.listdir(efi_systemd_directory))


def install_systemd_boot(efi_directory):
    """
    Installs systemd-boot as bootloader for EFI setups.

    :param efi_directory:
    """
    libcalamares.utils.debug("Bootloader: systemd-boot")
    installation_root_path = libcalamares.globalstorage.value("rootMountPoint")
    install_efi_directory = installation_root_path + efi_directory
    uuid = get_uuid()
    loader_path = os.path.join(install_efi_directory,
                               "loader",
                               "loader.conf")
    # bootctl creates the ESP layout (EFI/systemd, EFI/BOOT, loader/entries)
    # that create_loader() and create_systemd_boot_conf() write into. Its exit
    # code used to be discarded and its output went to Calamares' stdout rather
    # than the log, so a failure here only surfaced later as an unrelated
    # FileNotFoundError on loader.conf.
    bootctl_command = ["bootctl",
                       "--path={!s}".format(install_efi_directory),
                       "install"]
    # bootctl makes two entries, the second is a fallback
    for label in ("Linux Boot Manager", "Fallback Linux Boot Manager"):
        clean_dead_firmware_entries(install_efi_directory, label, "\\EFI\\systemd\\systemd-boot")
    bootctl_result = subprocess.run(bootctl_command, check=False, capture_output=True, text=True)

    if bootctl_result.stdout:
        libcalamares.utils.debug("bootctl install stdout: " + bootctl_result.stdout)

    if bootctl_result.returncode != 0:
        # A non-zero exit is not on its own fatal: bootctl can fail on the
        # EFI-variable step having already written a perfectly bootable ESP
        # layout (read-only efivarfs, quirky firmware, VMs). Aborting those
        # installs would be a regression, so judge on what it left behind.
        libcalamares.utils.warning(
            f"bootctl install returned {bootctl_result.returncode}: {bootctl_result.stderr}")
        if not systemd_boot_is_installed(install_efi_directory):
            raise subprocess.CalledProcessError(bootctl_result.returncode,
                                                bootctl_command,
                                                output=bootctl_result.stdout,
                                                stderr=bootctl_result.stderr)
        libcalamares.utils.debug("ESP layout is present regardless; continuing.")

    remove_replaced_entries(install_efi_directory, installation_root_path)
    for (kernel, kernel_type, kernel_version) in get_kernels(installation_root_path):
        create_systemd_boot_conf(installation_root_path,
                                 efi_directory,
                                 uuid,
                                 kernel,
                                 kernel_version)

    create_loader(loader_path, installation_root_path)
    forget_windows_default()


ENTRY_DISK = re.compile(r"(?:^|\s)(?:root=UUID=|rd\.luks\.(?:uuid|name)=(?:luks-)?|cryptdevice=UUID=)([0-9A-Fa-f-]{36})")
MACHINE_ID = re.compile(r"[0-9a-f]{32}")


def replaced_entries(entries, before, present):
    """Return the names of the systemd-boot entries whose system this installation replaced.

    :param entries: dict of file name to content
    :param before: UUIDs from before partitioning
    :param present: UUIDs now
    An entry goes only when every disk it names that was there before is gone. A disk that was not there (unplugged,
    or inside a locked LUKS container) proves nothing, so on its own it never removes an entry.
    """
    dead = []
    for name, content in entries.items():
        options = " ".join(line.split(None, 1)[1] for line in content.splitlines() if re.match(r"options\s+\S", line))
        known = {uuid.lower() for uuid in ENTRY_DISK.findall(options)} & set(before)
        if known and not known & set(present):
            dead.append(name)
    return dead


def remove_replaced_entries(esp, installation_root_path):
    """Remove the boot entries and kernels of the system that "Replace a partition" replaced. Never fails the install.

    The EFI partition is kept then, so they stayed in the menu and no longer started (2026-12-31).
    """
    folder = os.path.join(esp, "loader", "entries")
    before = libcalamares.globalstorage.value("kiroFilesystemsBefore")
    if not before or not os.path.isdir(folder):
        return
    try:
        # Two sources: a filesystem that either of them still sees is not gone.
        present = set()
        for command in (["lsblk", "-rno", "UUID"], ["blkid", "-c", "/dev/null", "-o", "value", "-s", "UUID"]):
            out = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60).stdout
            present.update(out.lower().split())
        entries = {}
        for name in sorted(os.listdir(folder)):
            if name.endswith(".conf"):
                with open(os.path.join(folder, name), errors="replace") as f:
                    entries[name] = f.read()
        dead = replaced_entries(entries, before, present)
        for name in dead:
            os.remove(os.path.join(folder, name))
            libcalamares.utils.debug(f"Removed the boot entry of the replaced system: {name}")

        # The kernels are in a folder named after the machine id; it goes when no entry that stays mentions it.
        with open(os.path.join(installation_root_path, "etc", "machine-id")) as f:
            keep = f.read() + "".join(name + content for name, content in entries.items() if name not in dead)
        for machine_id in {found for name in dead for found in MACHINE_ID.findall(name[:32])}:
            if machine_id not in keep and os.path.isdir(os.path.join(esp, machine_id)):
                shutil.rmtree(os.path.join(esp, machine_id))
                libcalamares.utils.debug(f"Removed the kernels of the replaced system: {machine_id}")
    except (OSError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"The boot entries of the replaced system were not cleaned: {e}")


SYSTEMD_BOOT_DEFAULT = "/sys/firmware/efi/efivars/LoaderEntryDefault-4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"


def is_windows_default(data):
    """Tell whether the raw efivarfs content (4 bytes of attributes, then UTF-16) names a Windows entry."""
    return data[4:].decode("utf-16-le", "ignore").rstrip("\0") in ("windows.conf", "auto-windows")


def forget_windows_default():
    """Let the new system start first when Windows was the default before. Never fails the install.

    systemd-boot keeps that choice in the computer, not on the disk, so it outlives a reinstall (picard, 2026-12-30).
    A Linux entry somebody chose stays, as in kiro-windows-menu --linux-first.
    """
    try:
        with open(SYSTEMD_BOOT_DEFAULT, "rb") as f:
            if not is_windows_default(f.read()):
                return
        # efivarfs protects this variable with the immutable flag; bootctl refuses when the live system started with GRUB
        subprocess.run(["chattr", "-i", SYSTEMD_BOOT_DEFAULT], capture_output=True, text=True, check=True)
        os.remove(SYSTEMD_BOOT_DEFAULT)
        libcalamares.utils.debug("Removed Windows as the stored default of systemd-boot")
    except FileNotFoundError:
        return
    except (OSError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"The stored default of systemd-boot could not be cleared: {e}")


# ── Firmware boot entries of GRUB and systemd-boot (the same block in kiro- and kirotux-calamares-config) ──────────
FIRMWARE_ENTRY = re.compile(r"^Boot(?P<num>[0-9A-Fa-f]{4})\*?\s+(?P<label>[^\t]*)\t(?P<path>.*)$")
FIRMWARE_GPT_PART = re.compile(r"HD\((?P<num>\d+),GPT,(?P<partuuid>[0-9A-Fa-f-]{36}),(?P<start>0x[0-9A-Fa-f]+),"
                               r"(?P<size>0x[0-9A-Fa-f]+)\)")


def firmware_entries(efibootmgr_output, loader):
    """Return (number, label, PARTUUID, (partition number, start, size)) of every entry that starts loader."""
    found = []
    for line in efibootmgr_output.splitlines():
        entry = FIRMWARE_ENTRY.match(line)
        part = entry and FIRMWARE_GPT_PART.search(entry["path"])
        if part and loader.lower() in entry["path"].lower().replace("/", "\\"):
            found.append((entry["num"].upper(), entry["label"].strip(), part["partuuid"].lower(),
                          (int(part["num"]), int(part["start"], 16), int(part["size"], 16))))
    return found


def dead_firmware_entries(efibootmgr_output, label, loader, present_partuuids, geometry):
    """Return the numbers of our own entries from before a reinstall.

    Only with our label and loader, on a partition no disk has any more, at the very place and size of our ESP. The entry
    of an unplugged disk, of Windows or of another system never matches all of that.
    """
    present = {p.lower() for p in present_partuuids if p}
    return [num for num, name, partuuid, place in firmware_entries(efibootmgr_output, loader)
            if name == label and partuuid not in present and place == tuple(geometry)]


def _esp_partition(esp):
    """Return (disk, PARTUUID, (partition number, start, size in sectors of the disk)) of the mounted ESP."""
    source = subprocess.run(["findmnt", "-n", "-o", "SOURCE", esp], capture_output=True, text=True, check=True).stdout.strip()
    values = subprocess.run(["lsblk", "-n", "-r", "-b", "-o", "PKNAME,PARTUUID,PARTN,START,SIZE,LOG-SEC", source],
                            capture_output=True, text=True, check=True).stdout.split()
    disk, partuuid, number, start, size, sector = values
    # START counts sectors of 512 bytes, the firmware counts the disk's own sectors
    return f"/dev/{disk}", partuuid.lower(), (int(number), int(start) * 512 // int(sector), int(size) // int(sector))


def _firmware_listing():
    boot_mgr = libcalamares.job.configuration.get("efiBootMgr", "efibootmgr")
    return boot_mgr, subprocess.run([boot_mgr], capture_output=True, text=True, check=True).stdout


def clean_dead_firmware_entries(esp, label, loader):
    """Remove our own entries of an erased installation before a boot loader is installed. Never fails the install.

    GRUB finds such an entry, says "already registered with EFI" and makes none for the new system (picard, 2026-12-25).
    """
    try:
        _disk, _partuuid, geometry = _esp_partition(esp)
        present = subprocess.run(["lsblk", "-r", "-n", "-o", "PARTUUID"],
                                 capture_output=True, text=True, check=True).stdout.split()
        boot_mgr, listing = _firmware_listing()
        for num in dead_firmware_entries(listing, label, loader, present, geometry):
            subprocess.run([boot_mgr, "-b", num, "-B"], capture_output=True, text=True, check=True)
            libcalamares.utils.debug(f"Removed the dead firmware boot entry Boot{num} ({label})")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"Old firmware boot entries were not cleaned: {e}")


def ensure_firmware_entry(esp, label, loader):
    """Make a firmware boot entry for loader on our ESP when the boot loader left none. Never fails the install."""
    try:
        disk, partuuid, geometry = _esp_partition(esp)
        boot_mgr, listing = _firmware_listing()
        if any(entry[2] == partuuid for entry in firmware_entries(listing, loader)):
            return
        subprocess.run([boot_mgr, "-c", "-d", disk, "-p", str(geometry[0]), "-L", label, "-l", loader],
                       capture_output=True, text=True, check=True)
        libcalamares.utils.debug(f"Made the missing firmware boot entry for {label}")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"The firmware boot entry could not be checked: {e}")


def get_grub_efi_parameters():
    """
    Returns a 3-tuple of suitable parameters for GRUB EFI installation,
    depending on the host machine architecture. The return is
        - target name
        - grub.efi name
        - boot.efi name
    all three are strings. May return None if there is no suitable
    set for the current machine. May return unsuitable values if the
    host architecture is unknown (e.g. defaults to x86_64).
    """
    import platform
    efi_bitness = efi_word_size()
    cpu_type = platform.machine()

    if efi_bitness == "32":
        # Assume all 32-bitters are legacy x86
        return "i386-efi", "grubia32.efi", "bootia32.efi"
    elif efi_bitness == "64" and cpu_type == "aarch64":
        return "arm64-efi", "grubaa64.efi", "bootaa64.efi"
    elif efi_bitness == "64" and cpu_type == "loongarch64":
        return "loongarch64-efi", "grubloongarch64.efi", "bootloongarch64.efi"
    elif efi_bitness == "64" and cpu_type == "riscv64":
        return "riscv64-efi", "grubriscv64.efi", "bootriscv64.efi"
    elif efi_bitness == "64":
        # If it's not ARM, must by AMD64
        return "x86_64-efi", "grubx64.efi", "bootx64.efi"
    libcalamares.utils.warning(
        "Could not find GRUB parameters for bits {b} and cpu {c}".format(b=repr(efi_bitness), c=repr(cpu_type)))
    return None


def _swap_choice():
    """Return the swap choice of the partition page, or None when a swap partition made by hand decides."""
    # Calamares also stores one for manual partitioning: its default "none", or what was picked before under "Erase disk".
    # "file" stays: the fstab step makes that swap file in every case.
    choices = libcalamares.globalstorage.value("partitionChoices") or {}
    swap = choices.get("swap")
    return None if choices.get("install") == "manual" and swap != "file" else swap


def _want_resume():
    # "Swap (no Hibernate)" (small) gets no resume=: the user said no hibernation. A swap partition made by hand gets it.
    return _swap_choice() in (None, "suspend")


def _filefrag_first_page(lines):
    # filefrag counts in file-system blocks ("... blocks of 4096 bytes"); resume_offset is in pages.
    block = int(re.search(r"blocks of (\d+) bytes", "".join(lines)).group(1))
    for line in lines:
        m = re.match(r"\s*0:\s*\d+\.\.\s*\d+:\s*(\d+)\.\.", line)
        if m:
            return int(m.group(1)) * block // os.sysconf("SC_PAGE_SIZE")
    raise ValueError("no first extent in filefrag output")


@functools.lru_cache(maxsize=None)
def _swapfile_resume_params():
    # "Swap to file": the fstab step created /swapfile (ext4/xfs/f2fs) or /swap/swapfile (btrfs, @swap subvolume). Without
    # resume= + resume_offset= BIOS refuses hibernation and UEFI depends on systemd's HibernateLocation variable.
    # Never fatal: without an offset the install goes on without hibernation.
    if _swap_choice() != "file":
        return ()
    root = next((p for p in libcalamares.globalstorage.value("partitions") if p["mountPoint"] == "/"), {})
    fs = root.get("fs", "").lower()
    # f2fs only since calamares-next pins the file (patch 0022): an unpinned one moves at its first swapon.
    if fs not in ("ext4", "xfs", "btrfs", "f2fs"):
        libcalamares.utils.warning(f"Swap file on '{fs}': no resume offset, hibernation not set up")
        return ()
    swapfile = "/swap/swapfile" if fs == "btrfs" else "/swapfile"
    lines = []
    try:
        if fs == "btrfs":
            libcalamares.utils.target_env_process_output(
                ["btrfs", "inspect-internal", "map-swapfile", "-r", swapfile], lines)
            offset = int("".join(lines).strip())
        else:
            libcalamares.utils.target_env_process_output(["filefrag", "-s", "-v", swapfile], lines)
            offset = _filefrag_first_page(lines)
        if offset <= 0:  # unallocated extent: resume would read the wrong place and lose the session
            raise ValueError(f"offset {offset}")
    except Exception as e:  # a missing offset must not fail the install
        libcalamares.utils.warning(f"Swap file {swapfile}: no resume offset ({e}), hibernation not set up")
        return ()
    # systemd-hibernate-resume needs the opened LUKS device, not the file system UUID inside it.
    device = f"/dev/mapper/{root['luksMapperName']}" if "luksMapperName" in root else f"UUID={root['uuid']}"
    libcalamares.utils.debug(f"Swap file {swapfile}: resume={device} resume_offset={offset}")
    return (f"resume={device}", f"resume_offset={offset}")


def set_grub_swapfile_resume(installation_root_path):
    """Add the swap file's resume= and resume_offset= to GRUB's kernel line (upstream grubcfg knows only partitions)."""
    params = _swapfile_resume_params()
    path = os.path.join(installation_root_path, "etc/default/grub")
    if not params or not os.path.exists(path):
        return
    with open(path) as f:
        text = f.read()
    new, n = re.subn(r"^(GRUB_CMDLINE_LINUX_DEFAULT=([\"']?))(.*?)\2$",
                     lambda m: f"{m.group(1)}{(m.group(3) + ' ' + ' '.join(params)).strip()}{m.group(2)}",
                     text, count=1, flags=re.MULTILINE)
    if not n:
        new = text.rstrip("\n") + f'\nGRUB_CMDLINE_LINUX_DEFAULT="{" ".join(params)}"\n'
    libcalamares.utils.debug(f"Swap file: adding {' '.join(params)} to /etc/default/grub")
    with open(path, "w") as f:
        f.write(new)


def strip_grub_resume(installation_root_path):
    """Drop the resume= that upstream grubcfg adds when the user chose swap without hibernation."""
    if _want_resume():
        return
    path = os.path.join(installation_root_path, "etc/default/grub")
    if not os.path.exists(path):
        return
    with open(path) as f:
        text = f.read()
    new = re.sub(r"\s*resume=\S+?(?=[\s\"'])", "", text)
    if new != text:
        libcalamares.utils.debug("Swap without hibernation: removing resume= from /etc/default/grub")
        with open(path, "w") as f:
            f.write(new)


def set_grub_top_level(installation_root_path):
    """Make the primary kernel GRUB's first menu entry."""
    primary = libcalamares.globalstorage.value("kiroKernel")
    if not primary:
        libcalamares.utils.debug("No kiroKernel in global storage - leaving GRUB_TOP_LEVEL unset")
        return

    # grub-mkconfig's 10_linux moves this kernel to the front of the list.
    # Kiro ships GRUB_DEFAULT=saved, which falls back to entry 0 until the user
    # picks something, so being first is what makes it the default.
    value = f'GRUB_TOP_LEVEL="/boot/vmlinuz-{primary}"'
    path = os.path.join(installation_root_path, "etc/default/grub")

    lines = []
    if os.path.exists(path):
        with open(path) as f:
            lines = [line for line in f.read().splitlines() if not line.startswith("GRUB_TOP_LEVEL=")]
    lines.append(value)

    libcalamares.utils.debug(f"Setting {value} in {path}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def run_grub_mkconfig(partitions, output_file):
    """
    Runs grub-mkconfig in the target environment

    :param partitions: The partitions list from global storage
    :param output_file: A string containing the path to the generating grub config file
    :return:
    """

    # zfs needs an environment variable set for grub-mkconfig
    if any([is_zfs_root(partition) for partition in partitions]):
        check_target_env_call(["sh", "-c", "ZPOOL_VDEV_NAME_PATH=1 " +
                               libcalamares.job.configuration["grubMkconfig"] + " -o " + output_file])
    else:
        # The input file /etc/default/grub should already be filled out by the
        # grubcfg job module.
        check_target_env_call([libcalamares.job.configuration["grubMkconfig"], "-o", output_file])


def run_grub_install(fw_type, partitions, efi_directory, install_hybrid_grub):
    """
    Runs grub-install in the target environment

    :param fw_type: A string which is "efi" for UEFI installs.  Any other value results in a BIOS install
    :param partitions: The partitions list from global storage
    :param efi_directory: The path of the efi directory relative to the root of the install
    :return:
    """

    is_zfs = any([is_zfs_root(partition) for partition in partitions])
    # zfs needs an environment variable set for grub
    if is_zfs:
        check_target_env_call(["sh", "-c", "echo ZPOOL_VDEV_NAME_PATH=1 >> /etc/environment"])

    if fw_type == "efi":
        assert efi_directory is not None
        efi_bootloader_id = efi_label(efi_directory)
        efi_target, efi_grub_file, efi_boot_file = get_grub_efi_parameters()

        grubinstall_command = [
            libcalamares.job.configuration["grubInstall"],
            "--target=" + efi_target,
            "--efi-directory=" + efi_directory,
            "--bootloader-id=" + efi_bootloader_id,
            "--force"]

        if is_zfs:
            # Needs environment to be set for GRUB, so go via the shell
            check_target_env_call(["sh", "-c", "ZPOOL_VDEV_NAME_PATH=1 " + " ".join(grubinstall_command)])
        else:
            check_target_env_call(grubinstall_command)

    else:
        if libcalamares.globalstorage.value("bootLoader") is None and install_hybrid_grub:
            efi_install_path = libcalamares.globalstorage.value("efiSystemPartition")
            if efi_install_path is None or efi_install_path == "":
                efi_install_path = "/boot/efi"
            find_esp_disk_command = f"lsblk -o PKNAME \"$(df --output=source '{efi_install_path}' | tail -n1)\""
            boot_loader_install_path = check_target_env_output(["sh", "-c", find_esp_disk_command]).strip()
            if "\n" not in boot_loader_install_path:
                libcalamares.utils.warning(_("Cannot find the drive containing the EFI system partition!"))
                return
            boot_loader_install_path = "/dev/" + boot_loader_install_path.split("\n")[1]
        else:
            boot_loader = libcalamares.globalstorage.value("bootLoader")
            boot_loader_install_path = boot_loader["installPath"]
            if boot_loader_install_path is None:
                return
            
        # boot_loader_install_path points to the physical disk to install GRUB
        # to. It should start with "/dev/", and be at least as long as the
        # string "/dev/sda".
        if not boot_loader_install_path.startswith("/dev/") or len(boot_loader_install_path) < 8:
            raise ValueError(f"boot_loader_install_path contains unexpected value '{boot_loader_install_path}'")

        if is_zfs:
            check_target_env_call(["sh", "-c", "ZPOOL_VDEV_NAME_PATH=1 "
                                   + libcalamares.job.configuration["grubInstall"]
                                   + " --target=i386-pc --recheck --force "
                                   + boot_loader_install_path])
        else:
            check_target_env_call([libcalamares.job.configuration["grubInstall"],
                                   "--target=i386-pc",
                                   "--recheck",
                                   "--force",
                                   boot_loader_install_path])


def install_grub(efi_directory, fw_type, install_hybrid_grub):
    """
    Installs grub as bootloader, either in pc or efi mode.

    :param efi_directory:
    :param fw_type:
    :param install_hybrid_grub:
    """
    # get the partition from global storage
    partitions = libcalamares.globalstorage.value("partitions")
    if not partitions:
        libcalamares.utils.warning(_("Failed to install grub, no partitions defined in global storage"))
        return

    if fw_type != "bios" and fw_type != "efi":
        raise ValueError("fw_type must be 'bios' or 'efi'")

    if fw_type == "efi" or install_hybrid_grub:
        libcalamares.utils.debug("Bootloader: grub (efi)")
        libcalamares.utils.debug(f"install_hybrid_grub: {install_hybrid_grub}")
        installation_root_path = libcalamares.globalstorage.value("rootMountPoint")
        install_efi_directory = installation_root_path + efi_directory

        if not os.path.isdir(install_efi_directory):
            os.makedirs(install_efi_directory)

        efi_bootloader_id = efi_label(efi_directory)

        efi_target, efi_grub_file, efi_boot_file = get_grub_efi_parameters()

        # hybrid installs may go to a removable disk: its entry would point other computers' firmware at nothing
        grub_loader = f"\\EFI\\{efi_bootloader_id}\\{efi_grub_file}"
        clean_dead_firmware_entries(install_efi_directory, efi_bootloader_id, grub_loader)
        run_grub_install("efi", partitions, efi_directory, install_hybrid_grub)
        if not install_hybrid_grub:
            ensure_firmware_entry(install_efi_directory, efi_bootloader_id, grub_loader)

        # VFAT is weird, see issue CAL-385
        install_efi_directory_firmware = (vfat_correct_case(
            install_efi_directory,
            "EFI"))
        if not os.path.exists(install_efi_directory_firmware):
            os.makedirs(install_efi_directory_firmware)

        # there might be several values for the boot directory
        # most usual they are boot, Boot, BOOT

        install_efi_boot_directory = (vfat_correct_case(
            install_efi_directory_firmware,
            "boot"))
        if not os.path.exists(install_efi_boot_directory):
            os.makedirs(install_efi_boot_directory)

        # Workaround for some UEFI firmwares
        fallback = "installEFIFallback"
        libcalamares.utils.debug("UEFI Fallback: " + str(libcalamares.job.configuration.get(fallback, "<unset>")))
        if libcalamares.job.configuration.get(fallback, True):
            libcalamares.utils.debug("  .. installing '{!s}' fallback firmware".format(efi_boot_file))
            efi_file_source = os.path.join(install_efi_directory_firmware,
                                           efi_bootloader_id,
                                           efi_grub_file)
            efi_file_target = os.path.join(install_efi_boot_directory, efi_boot_file)

            shutil.copy2(efi_file_source, efi_file_target)
    if fw_type == "bios" or install_hybrid_grub:
        libcalamares.utils.debug("Bootloader: grub (bios)")
        run_grub_install("bios", partitions, efi_directory, install_hybrid_grub)

    run_grub_mkconfig(partitions, libcalamares.job.configuration["grubCfg"])


def install_secureboot(efi_directory):
    """
    Installs the secureboot shim in the system by calling efibootmgr.
    """
    efi_bootloader_id = efi_label(efi_directory)

    installation_root_path = libcalamares.globalstorage.value("rootMountPoint")
    install_efi_directory = installation_root_path + efi_directory

    if efi_word_size() == "64":
        install_efi_bin = "shimx64.efi"
    elif efi_word_size() == "32":
        install_efi_bin = "shimia32.efi"
    else:
        libcalamares.utils.warning(f"Unknown efi word size of {efi_word_size()} found")
        return None

    # Copied, roughly, from openSUSE's install script,
    # and pythonified. *disk* is something like /dev/sda,
    # while *drive* may return "(disk/dev/sda,gpt1)" ..
    # we're interested in the numbers in the second part
    # of that tuple.
    efi_drive = subprocess.check_output([
        libcalamares.job.configuration["grubProbe"],
        "-t", "drive", "--device-map=", install_efi_directory]).decode("ascii")
    efi_disk = subprocess.check_output([
        libcalamares.job.configuration["grubProbe"],
        "-t", "disk", "--device-map=", install_efi_directory]).decode("ascii")

    efi_drive_partition = efi_drive.replace("(", "").replace(")", "").split(",")[1]
    # Get the first run of digits from the partition
    efi_partition_number = None
    c = 0
    start = None
    while c < len(efi_drive_partition):
        if efi_drive_partition[c].isdigit() and start is None:
            start = c
        if not efi_drive_partition[c].isdigit() and start is not None:
            efi_partition_number = efi_drive_partition[start:c]
            break
        c += 1
    if efi_partition_number is None:
        raise ValueError("No partition number found for %s" % install_efi_directory)

    subprocess.call([
        libcalamares.job.configuration["efiBootMgr"],
        "-c",
        "-w",
        "-L", efi_bootloader_id,
        "-d", efi_disk,
        "-p", efi_partition_number,
        "-l", install_efi_directory + "/" + install_efi_bin])

    efi_boot_next()

    # The input file /etc/default/grub should already be filled out by the
    # grubcfg job module.
    check_target_env_call([libcalamares.job.configuration["grubMkconfig"],
                           "-o", os.path.join(efi_directory, "EFI",
                                              efi_bootloader_id, "grub.cfg")])


def vfat_correct_case(parent, name):
    for candidate in os.listdir(parent):
        if name.lower() == candidate.lower():
            return os.path.join(parent, candidate)
    return os.path.join(parent, name)


def efi_partitions(efi_boot_path):
    """
    The (one) partition mounted on @p efi_boot_path, or an empty list.
    """
    return [p for p in libcalamares.globalstorage.value("partitions") if p["mountPoint"] == efi_boot_path]


def update_refind_config(efi_directory, installation_root_path):
    """
    :param efi_directory: The path to the efi directory relative to the root
    :param installation_root_path: The path to the root of the installation
    """
    try:
        kernel_list = libcalamares.job.configuration["refindKernelList"]
    except KeyError:
        libcalamares.utils.warning('refindKernelList not set.  Skipping updating refind.conf')
        return

    # Update the config in the file
    for line in fileinput.input(installation_root_path + efi_directory + "/EFI/refind/refind.conf", inplace=True):
        line = line.strip()
        if line.startswith("#extra_kernel_version_strings") or line.startswith("extra_kernel_version_strings"):
            line = line.lstrip("#")
            for kernel in kernel_list:
                if kernel not in line:
                    line += "," + kernel
        print(line)


def install_refind(efi_directory):
    try:
        installation_root_path = libcalamares.globalstorage.value("rootMountPoint")
    except KeyError:
        libcalamares.utils.warning('Global storage value "rootMountPoint" missing')

    uuid = get_uuid()
    kernel_params = " ".join(get_kernel_params(uuid))
    conf_path = os.path.join(installation_root_path, "boot/refind_linux.conf")

    check_target_env_call(["refind-install"])

    with open(conf_path, "r") as refind_file:
        filedata = [x.strip() for x in refind_file.readlines()]

    with open(conf_path, 'w') as refind_file:
        for line in filedata:
            if line.startswith('"Boot with standard options"'):
                line = f'"Boot with standard options"    "{kernel_params}"'
            elif line.startswith('"Boot to single-user mode"'):
                line = f'"Boot to single-user mode"    "{kernel_params}" single'
            refind_file.write(line + "\n")

    update_refind_config(efi_directory, installation_root_path)


def prepare_bootloader(fw_type, install_hybrid_grub):
    """
    Prepares bootloader.
    Based on value 'efi_boot_loader', it either calls systemd-boot
    or grub to be installed.

    :param fw_type:
    :return:
    """

    # Get the boot loader selection from global storage if it is set in the config file
    try:
        gs_name = libcalamares.job.configuration["efiBootLoaderVar"]
        if libcalamares.globalstorage.contains(gs_name):
            efi_boot_loader = libcalamares.globalstorage.value(gs_name)
        else:
            libcalamares.utils.warning(
                "Specified global storage value not found in global storage")
            return None
    except KeyError:
        # If the conf value for using global storage is not set, use the setting from the config file.
        try:
            efi_boot_loader = libcalamares.job.configuration["efiBootLoader"]
        except KeyError:
            if fw_type == "efi" or install_hybrid_grub:
                libcalamares.utils.warning("Configuration missing both efiBootLoader and efiBootLoaderVar on an EFI-enabled  "
                                           "system, bootloader not installed")
                return
            else:
                pass

    # If the user has selected not to install bootloader, bail out here
    if efi_boot_loader.casefold() == "none":
        libcalamares.utils.debug("Skipping bootloader installation since no bootloader was selected")
        return None

    efi_directory = libcalamares.globalstorage.value("efiSystemPartition")

    if efi_boot_loader == "clr-boot-manager":
        if fw_type != "efi":
            # Grub has to be installed first on non-EFI systems
            install_grub(efi_directory, fw_type)
        install_clr_boot_manager()
    elif efi_boot_loader == "systemd-boot" and fw_type == "efi":
        install_systemd_boot(efi_directory)
    elif efi_boot_loader == "sb-shim" and fw_type == "efi":
        install_secureboot(efi_directory)
    elif efi_boot_loader == "refind" and fw_type == "efi":
        install_refind(efi_directory)
    elif efi_boot_loader == "grub" or fw_type != "efi":
        install_grub(efi_directory, fw_type, install_hybrid_grub)
    else:
        libcalamares.utils.debug("WARNING: the combination of "
                                 "boot-loader '{!s}' and firmware '{!s}' "
                                 "is not supported.".format(efi_boot_loader, fw_type))


def run():
    """
    Starts procedure and passes 'fw_type' to other routine.

    :return:
    """

    fw_type = libcalamares.globalstorage.value("firmwareType")
    boot_loader = libcalamares.globalstorage.value("bootLoader")

    install_hybrid_grub = libcalamares.job.configuration.get("installHybridGRUB", False)
    efi_boot_loader = libcalamares.job.configuration.get("efiBootLoader", "")

    if install_hybrid_grub and efi_boot_loader != "grub":
        raise ValueError(f"efi_boot_loader '{efi_boot_loader}' is illegal when install_hybrid_grub is 'true'!")

    if boot_loader is None and fw_type != "efi":
        libcalamares.utils.warning("Non-EFI system, and no bootloader is set.")
        return None

    partitions = libcalamares.globalstorage.value("partitions")
    if fw_type == "efi":
        efi_system_partition = libcalamares.globalstorage.value("efiSystemPartition")
        esp_found = [p for p in partitions if p["mountPoint"] == efi_system_partition]
        if not esp_found:
            libcalamares.utils.warning("EFI system, but nothing mounted on {!s}".format(efi_system_partition))
            return None

    set_grub_top_level(libcalamares.globalstorage.value("rootMountPoint"))
    strip_grub_resume(libcalamares.globalstorage.value("rootMountPoint"))
    set_grub_swapfile_resume(libcalamares.globalstorage.value("rootMountPoint"))

    try:
        prepare_bootloader(fw_type, install_hybrid_grub)
    except subprocess.CalledProcessError as e:
        libcalamares.utils.warning(str(e))
        libcalamares.utils.debug("stdout:" + str(e.stdout))
        libcalamares.utils.debug("stderr:" + str(e.stderr))
        return (_("Bootloader installation error"),
                _("The bootloader could not be installed. The installation command <pre>{!s}</pre> returned error "
                  "code {!s}.")
                .format(e.cmd, e.returncode))

    return None
