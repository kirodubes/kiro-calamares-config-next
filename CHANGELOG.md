# CHANGELOG — kiro-calamares-config

> Calamares graphical installer configuration. Custom Python modules: `kiro_before`, `kiro_final`, `kiro_kernel`, `kiro_remove_nvidia`, `kiro_ucode`, `kiro_displaymanager`, `kiro_bootloader`, `kiro_packages`, `kiro_strip_secrets`, `kiro_ntfscheck`, `kiro_initcpio_hooks`.

---

## 2027.01.01

### The disk list names a Linux on btrfs

- **What Changed:** on the Partitions page a Kiro on btrfs showed as "sda2"; now it shows as "Arch Linux", like one on ext4, XFS or F2FS.
- **Technical Details:** `os-prober` looks only at the top of a partition, and the system is in the subvolume `@`. A small extra test, `91kiro-btrfs-subvolume`, reads `os-release` in there. Only on the live ISO. Tested in
  QEMU: btrfs with the file itself and with a link, ext4 next to it, an empty btrfs.
- **Files Modified:** `usr/lib/os-probes/mounted/91kiro-btrfs-subvolume`

### Manual partitioning next to a hibernated Windows that you delete

- **What Changed:** who deletes or formats a Windows that was not shut down completely can install now. Keeping or resizing it is still refused, and so is "Install alongside".
- **Technical Details:** `kiro_ntfscheck` skips the partitions in GlobalStorage `kiroReleasedWindows`, written by the Partitions page (calamares-next patch 0024). Without that key everything is checked as before.
- **Files Modified:** `usr/lib/calamares/modules/kiro_ntfscheck/main.py`

### Russian, Greek, Arabic and other non-Latin keyboards: Alt+Shift shortcuts work

- **What Changed:** these keyboards get US as a second layout. You now switch between the two with Alt+Caps Lock. Alt+Shift, the old switch, blocked every shortcut with Alt and Shift in it, and
  Ctrl+Alt+Backspace no longer worked.
- **Technical Details:** Calamares writes `grp:alt_shift_toggle` for the layouts in its `non-ascii-layouts`. `fix_layout_switch()` in `kiro_initcpio_hooks` turns it into
  `terminate:ctrl_alt_bksp,grp:alt_caps_toggle` in the files the keyboard module wrote. Needs kiro-system-files 27.01-01, where the saved options are no longer overruled.
- **Files Modified:** `usr/lib/calamares/modules/kiro_initcpio_hooks/main.py`, `usr/lib/calamares/modules/kiro_initcpio_hooks/tests/test-console-keymap.py`

### The text console gets a keyboard that exists

- **What Changed:** with 54 of the 99 keyboard layouts, such as English (Australia), Bosnian or Wolof, the text console got a keymap that does not exist: an error at every start and US keys.
  The installer now picks the console keymap with the same letters: AZERTY stays AZERTY, and QWERTZ stays QWERTZ. The desktop and the login screen were always right.
- **Technical Details:** Calamares writes the layout's own name as `KEYMAP` when it knows nothing better, without looking whether that file is there. `kiro_initcpio_hooks` repairs `vconsole.conf`
  before the initramfs is built. A keymap that exists is never changed. The `KEYMAPS` table comes from a comparison of all keys with libxkbcommon; what is not in it gets `us`. Also Romanian
  `ro-std`, an old spelling of `ro_std`. Unit test over every layout and variant of xkeyboard-config. Tested with a complete installation from kiro-next-v27.01.02 (English (Australia), BIOS).
- **Files Modified:** `usr/lib/calamares/modules/kiro_initcpio_hooks/main.py`, `usr/lib/calamares/modules/kiro_initcpio_hooks/tests/test-console-keymap.py`

### Hibernate works with a swap partition you make by hand

- **What Changed:** with manual partitioning and your own swap partition, the new system did not get the boot option it needs to come back from hibernation (`resume=`). It gets it now.
  Also, "Swap (no Hibernate)" picked under "Erase disk" no longer switches hibernation off when you then go to manual partitioning.
- **Technical Details:** Calamares always stores a swap choice, `none` by default, also for manual partitioning; the modules expected nothing there. `_swap_choice()` returns None when
  `partitionChoices["install"]` is `manual`, except for `file`, because the fstab step then makes that swap file. The same helper is in both modules, and a unit test keeps them equal.
  Tested with a complete installation in QEMU from Kiro-next v27.01.01 with the two changed files: BIOS, GRUB, ext4 and a 6 GB swap partition by hand. `resume=` is in GRUB's menu, and after
  hibernating the same session came back (same boot id, a file in memory and a running program were still there).
- **Files Modified:** `usr/lib/calamares/modules/kiro_bootloader/main.py`, `usr/lib/calamares/modules/kiro_final/main.py`, `usr/lib/calamares/modules/kiro_bootloader/tests/test-swap-choice.py`

## 2026.12.31

### No "fsck failed" message at boot on XFS

- **What Changed:** a new installation on XFS no longer logs `fsck failed with exit status 8` at every boot. It was harmless: the disk was never checked and nothing was wrong with it.
- **Technical Details:** the `fsck` hook puts `fsck.xfs` in the initramfs. That is a shell script and a systemd initramfs has no shell. `kiro_initcpio_hooks` now drops the hook when the root is XFS;
  XFS repairs itself when it is mounted. Upstream leaves the hook out for btrfs already. ext4 and F2FS keep it. Tested on riker (XFS) with a temporary image: no warning, no `fsck.xfs` in it.
  Complete installations in QEMU from Kiro-next v27.01.01: XFS has no message and no `fsck.xfs` in both kernels' images, ext4 still checks its disk. Copied to Kiro and KiroTux.
- **Files Modified:** `usr/lib/calamares/modules/kiro_initcpio_hooks/main.py`

### No dead lines in the boot menu after "Replace a partition" (systemd-boot)

- **What Changed:** "Replace a partition" keeps the EFI partition, so the boot lines and kernels (70 MB) of the replaced Kiro stayed there, and choosing one waited for a disk that no longer exists.
  The installer now removes them. Other systems keep their lines.
- **Technical Details:** `kiro_ntfscheck` runs before partitioning and notes the UUIDs of all filesystems. `remove_replaced_entries()` in `kiro_bootloader` removes an entry only when every disk it
  names that was there before is gone afterwards, according to both `lsblk` and `blkid`. A disk that was not connected proves nothing, so its entry stays; the same for a locked LUKS container.
  The kernel folder goes when no entry that stays mentions its machine id. It never fails the installation.
  Tested in QEMU: a complete "Replace a partition" over Kiro v27.01.01, with a second system, a disk that is not connected and Windows in the same menu. Only the two lines of the old Kiro
  and its kernels went; the new Kiro starts by itself, `kiro-audit` 146 / 0 / 0. 13 cases of the rule in a unit test, encrypted ones included.
  On a real computer (Yoga, 2026-12-31): Kiro over NixOS left the six NixOS entries alone, Kiro over that Kiro removed its two entries and its kernels. `kiro-audit` 146 / 0 / 0.
- **Files Modified:** `usr/lib/calamares/modules/kiro_bootloader/main.py`, `usr/lib/calamares/modules/kiro_ntfscheck/main.py`

### Two slides show the apps as they are now

- **What Changed:** the slides of the ArchLinux Tweak Tool and the Ohmychadwm Tweak Tool have new pictures. The old ones showed an ATT without search and
  language menu, and an Ohmychadwm Tweak Tool from before some pages moved to Premium.
- **Technical Details:** same file names, about 4:3 like the frame of the slide, so nothing important is cut off. ATT shows the page Desktop - Wayland.
- **Files Modified:** `etc/calamares/branding/kiro/slides/att.jpg`, `slides/ohmychadwm-tool.jpg`

## 2026.12.30

### GRUB is removed again when you choose systemd-boot

- **What Changed:** on the Kiro-next ISO of 2026-12-30 GRUB stayed on a systemd-boot installation, half removed: `kiro-audit` reported 95 missing files of `kiro-grub-theme`.
- **Technical Details:** the ISO went back from `kiro-bootloader-grub-nemesis` to `kiro-bootloader-grub` that day, `kiro_final` still named the old package, so `pacman -R` refused. Now the same line as the normal Kiro installer. Tried in the installed VM:
  refused with the old name, all four packages gone with the right one.
- **Files Modified:** `usr/lib/calamares/modules/kiro_final/main.py`

### Windows no longer starts first after a new installation (systemd-boot)

- **What Changed:** whoever once let Windows start by itself and then installed Kiro again, still got Windows first. The installer now forgets that choice. A Linux entry somebody chose stays.
- **Technical Details:** systemd-boot keeps the choice in the computer (EFI variable `LoaderEntryDefault`), so it outlives the disk. `forget_windows_default()` in `kiro_bootloader` removes it when it names Windows (`windows.conf`, `auto-windows`), after
  `chattr -i`; it never fails the installation. Tested on the EFI variables of a VM: both Windows values go, a Linux value stays.
  Complete test in two UEFI VMs (install, Windows first, erase, install again): with the change the choice is gone, without it it is still there.
- **Files Modified:** `usr/lib/calamares/modules/kiro_bootloader/main.py`

### What Changed
- **F2FS is back in the list of file systems**, after ext4 (default), btrfs and xfs. It left on 2026-10-11 because "Swap to file" could hold up the first start for 90 seconds; calamares-next now
  pins that file (patch 0022). **Needs calamares-next with patch 0022**: build and publish both together.
- **Hibernation with a swap file works on F2FS on BIOS computers too:** `kiro_bootloader` notes `resume=` and `resume_offset=` for f2fs as well.

### Technical Details
- `partition.conf`: f2fs in `availableFileSystemTypes` and allowed for `/` in `directoryFilesystemRestrictions`.
- The offset stays right only because the file is pinned; the kernel moves an unpinned one.
- Tested in QEMU, complete installations: UEFI, BIOS, UEFI encrypted, and F2FS picked by hand in the window. Same session after hibernate each time.

### Files Modified
- `etc/calamares/modules/partition.conf`, `usr/lib/calamares/modules/kiro_bootloader/main.py`

## 2026.12.28

### What Changed
- **After a reinstall the computer has a boot entry of its own again.** The entry of the erased installation stayed in the firmware, so GRUB said "already
  registered" and made none for the new one; the computer then started through its fallback "UEFI OS". systemd-boot left its two old entries behind.
- **Windows is in the boot menu straight after the installation.** New step in `kiro_final`: it runs `kiro-windows-menu --auto` in the new system, so a Windows with its own EFI partition gets
  its line in systemd-boot (and Limine) before the first start. Skipped when the ISO's kiro-system-files is older than 26.12-37; never stops an installation (60 s limit, no keyboard input).
  Tested from the live system on an installed Kiro with a pretend Windows; a full installation follows with the next ISO. File: `usr/lib/calamares/modules/kiro_final/main.py`.

### Technical Details

- `clean_dead_firmware_entries()` before `grub-install` and `bootctl install`: an entry goes only with our label and loader, on a partition no disk has any
  more, at the very number, start and size of our boot partition. Entries of Windows, other systems and unplugged disks stay.
- `ensure_firmware_entry()` after `grub-install`: makes the entry when GRUB made none (not on hybrid installs).
- Tested on real UEFI firmware in a VM: erase + reinstall with both boot loaders, another partition layout, and a kept boot partition. No full install yet.

### Files Modified

- `usr/lib/calamares/modules/kiro_bootloader/main.py`, `tests/test-firmware-entries.py`


## 2026.12.26

### What Changed
- **A new picture on the Welcome page:** the K in front of the Xfce and Ohmychadwm desktops.
- **A new install slideshow with real pictures** (60 slides, was 26). It opens with the desktop being installed; the free Gaming
  Tweak Tool, Gaming Tweak Tool Premium, the 230 themes, all 22 KiroTux desktops and the wallpaper packs follow. A QR code opens the Ko-fi shop on
  a phone. In the 13 languages.
- **Forward and back in the slideshow are visible now:** arrows at both sides and a counter. Before, only a right click went back. A click gives the
  new slide its full ten seconds.
- **Two shows from the same slides:** Discover shows everything; during the install 14 slides help people get to know their new system.
- **The Discover button draws attention:** a soft glow until the first click, and during the install the slides point to it.
- **Free or with a donation is clear on every slide:** tabs at the top show it and jump to the other half; first everything that is free, then what comes with a donation.
- **Our own work gets its place:** ATT with all its pages, Streamline, Celestial and Arc themes, Surfn and Neo-Candy icons, Kiro Keybindings, Kiro ISO Builder,
  Kiro Assistant (needs your own Claude account), the 22 paintings, Kiro News.
- **The slideshow can be paused**, with a button next to the counter or the space bar.
- **Kiro and KiroTux side by side** on one slide: Kiro is free with Xfce and Ohmychadwm, KiroTux comes with a donation, 22 desktops and Premium apps.
- **The comparison table of the website** (desktop, size, looks, apps, installer, encryption, cost) as a slide. Change both together.
- **All 22 KiroTux desktops in full size**, a slide each in Discover. During the install an overview shows them small; a click opens one large.
  X, Escape or a click on the large picture goes back.
- **A slide about the AUR check** (paru and yay look at every AUR package before it is built) with a real picture, one about Kiro-NixOS (with a donation), a real Plank dock and pamac.
- **A "Discover Kiro" button in the side menu** opens the slideshow in its own window, on every page, also before the install (Erik's idea).
  Escape closes it. In the 13 languages. The side menu is our own QML now (`sidebar: qml`), with the look of the old one.
- **Newer AMD microcode in the installer:** 20261224 instead of 20261124.
- **A "Discover Kiro" icon on the live desktop** and in the live menu shows the same slides without the installer (`/usr/bin/kiro-discover`, Erik's idea).
  Gone after the install, with this package.

### Technical Details
- `DiscoverWindow.qml` loads `show.qml` only while it is open. `show.qml` imports the slideshow parts by folder: the side menu's QML engine does not know
  `calamares.slideshow`. Tested in a VM: button, arrows, keys, Escape, change of language.
- Pictures in `branding/kiro/slides/`, sizes follow the window. No `QtQuick.Effects`: it draws nothing on a live system without 3D (virtual machines).
- A new KiroTux edition needs a line in `editions` in `show.qml` and a `mini-<id>.jpg`.

### Files Modified
- `etc/calamares/branding/kiro/show.qml`, `slides/` (new), `lang/`, `CLAUDE.md`
- `etc/calamares/packages/` (`amd-ucode`, by `up.sh`)

## 2026.12.23

### What Changed
- **Manual partitioning refuses a wrong file system right away.** `/` has to be ext4, btrfs or xfs, and the EFI partition
  FAT32. Another choice now stops on the partition page instead of failing halfway through the install.

### Technical Details
- `directoryFilesystemRestrictions` in `partition.conf`, the same block the KiroTux installer already uses. The code reads
  `directory:` for every entry, `efi` included; upstream's comment (`mountpoint:`) is wrong.
- Not tested in a Kiro install yet.

### Files Modified
- `etc/calamares/modules/partition.conf`, `CHANGELOG.md`

## 2026.12.19

### What Changed
- **The installer knows the xmonad edition.** `kiro_displaymanager` matches `/usr/bin/kiro-xmonad-session` →
  `kiro-xmonad` before the generic xmonad entry, so an install with kiro-xmonad logs in to Kiro's session (which creates
  and compiles the config) and not to the hidden upstream one.

### Files Modified
- `usr/lib/calamares/modules/kiro_displaymanager/main.py`

## 2026.12.18

### What Changed
- **The Hyprland slide in the install slideshow no longer says "Two ISOs".** There are four KiroTux Hyprland ISOs
  now; the line reads "Four ISOs: with Caelestia, DankMaterialShell, Impasto or Noctalia." Same fix as in the KiroTux
  installer (kirotux-calamares-config 26.12-46). The Niri slide keeps "Two ISOs", which is still true.

### Technical Details
- One new string in `show.qml`, its 13 translations reused from kirotux-calamares-config, `lrelease` 95 finished, 0
  unfinished. lupdate also refreshed stale `<location line=...>` numbers in the `.ts` files (no text change).

### Files Modified
- `etc/calamares/branding/kiro/show.qml`, `etc/calamares/branding/kiro/lang/calamares-kiro_*.ts` and `.qm`,
  `CHANGELOG.md`

## 2026.12.17

### What Changed
- **A Kiro tiling WM installed on its own logs into its Kiro session, not the plain upstream one** (from the KiroTux
  installer, kirotux-calamares-config 26.12-44). On an ISO whose only desktop is awesome, bspwm, herbstluftwm, i3,
  leftwm or qtile (a one-edition KIB build), the installer set the WM's upstream entry as the default login, which
  the kiro-<wm> package hides and which never creates a missing config. The default is now `kiro-<wm>`.
- **dusk gets a default session at all:** it was missing from the table; it now matches Kiro's own `dusk.desktop`.
- Tested on the KiroTux i3 ISO (QEMU, 2026-12-17): installer log `selected DE kiro-i3`, SDDM `Session=kiro-i3`,
  the login started `kiro-i3-session`, kiro-audit 133/0/0. That test counts as the -next run, so production and
  -next get it together.

### Technical Details
- `kiro_displaymanager` takes the first entry of `desktop_environments` whose program and session file exist; each
  `DesktopEnvironment('/usr/bin/kiro-<wm>-session', 'kiro-<wm>')` sits right above its generic WM line, so the
  existing order (kiro-xfce first, then ohmychadwm, then the rest) still decides on multi-edition ISOs.
  herbstluftwm's wrapper is `kiro-hlwm-session` with `kiro-herbstluftwm.desktop`.

### Files Modified
- `usr/lib/calamares/modules/kiro_displaymanager/main.py`

## 2026.12.15

### What Changed
- **Two progress lines follow the chosen language.** The Windows partition check and the NVIDIA driver step
  ("…via kiro-hwd...", which also showed users an internal tool name) were English in every language. They now come
  in the same 14 languages as the Windows warning. Mirrored to kiro-calamares-config with the port below.
- **KiroTux installer bug fixes ported** (Erik's rule: a fix that passed a KiroTux test round goes to Kiro
  production and -next at once; tested in the kirotux-awesome v26.12.15 rounds on VMs, riker, picard and msi).
  KiroTux-only features (Extras page, boot-loader choice with Limine, KiroTux names, GRUB note, faster GRUB unlock)
  stay KiroTux.
  - **Every installer step speaks the chosen language.** `kiro_before` ("Preparing the installation"),
    `kiro_remove_nvidia` ("Preparing the graphics drivers"), `kiro_final` ("Finishing the installation"),
    `kiro_strip_secrets`, `kiro_ucode`, `kiro_kernel` and `kiro_displaymanager` showed English (or a docstring such
    as "Execute CPU microcode configuration.") under the progress bar; now 14 languages.
  - **chwd no longer claims "Installing the NVIDIA driver"** on machines without one: the line is "Checking the
    graphics driver" (it shows before the module knows the `driver=` mode or the card).
  - **"Swap (no Hibernate)" really means no hibernation.** The installed system still got `resume=` and the login
    screen offered Hibernate. Now only "Swap (with Hibernate)", "Swap to file" and manual partitioning set up resume;
    with "no Hibernate" a sleep drop-in switches hibernation off.
  - **"Swap to file" can hibernate, on BIOS and UEFI:** the boot line gets `resume=` and `resume_offset=` for the
    swap file. Before, BIOS refused hibernation and UEFI relied on systemd's EFI variable. If the offset can't be
    read the install goes on without it (warning in the log).
  - **No busybox `resume` / `openswap` hooks in a systemd initramfs** (new step `kiro_initcpio_hooks`): mkinitcpio
    warned about them; sd-encrypt and systemd-hibernate-resume do the work.
  - **Old btrfs devices are forgotten before partitioning** (`btrfs device scan --forget`), so a retried install over
    an earlier btrfs doesn't trip over stale device entries.
  - **`liveuser` and `builduser` can't be chosen as user names.**
  - The calamares / calamares-next packages get the matching engine fixes (KIRO-PKG-BUILD-CALAMARES eb3ab28: no
    "Cannot enable systemd unit" for an absent optional unit, 4K-aligned LUKS partitions, spaces in the EFI-size
    warning, Dutch wording).

### Technical Details
- `pretty_name()` picks from a `PRETTY` table with `kiro_ntfscheck`'s existing language lookup (now `_pick(table)`);
  the upstream `calamares-python` catalogue doesn't carry our strings. Same files as kirotux-calamares-config.
- Port from kirotux-calamares-config (2026.12.15), piece by piece, not file by file: Kiro keeps its own
  `kiro_final` (GRUB removal by `loader.conf`, SDDM session preselect, tuned pin) and `kiro_displaymanager` session
  list. Not ported: `kiro_luks_pbkdf` (marked KiroTux-only), Limine code, title plugin, `GRUB_DISTRIBUTOR`.
- `pretty_name()`: a `PRETTY` table per module with the `gettext_languages()` lookup (full locale, then language,
  English fallback); `kiro_strip_secrets` had an English-only `pretty_name()`. `kiro_packages` and `kiro_bootloader`
  keep upstream's gettext names.
- `kiro_bootloader`: `_want_resume()` reads `partitionChoices.swap` (none/small/suspend/file); resume= for a swap
  partition only for `suspend` or when no choice is stored (manual). `strip_grub_resume()` removes the resume= that
  upstream `grubcfg` wrote into `/etc/default/grub`. The encrypted swap is still unlocked at boot (`rd.luks.uuid`).
- `_swapfile_resume_params()` (cached) only for `swap == "file"`: offset in pages from `btrfs inspect-internal
  map-swapfile -r /swap/swapfile` (btrfs) or `filefrag -s -v /swapfile` (ext4/xfs); device `UUID=<root>` or
  `/dev/mapper/<luksMapperName>` on LUKS. `get_kernel_params()` appends them (systemd-boot);
  `set_grub_swapfile_resume()` appends them to `GRUB_CMDLINE_LINUX_DEFAULT`, so grub-mkconfig keeps them.
- `kiro_final`: with `small`, `/etc/systemd/sleep.conf.d/10-kiro-no-hibernate.conf` (`AllowHibernation=no`, also
  hybrid sleep and suspend-then-hibernate), so logind reports CanHibernate=no.
- `kiro_initcpio_hooks` runs between `initcpiocfg` and `initcpio` (initramfs built once) and rewrites `HOOKS=(…)` in
  the target's `/etc/mkinitcpio.conf` only when it holds `systemd` (`useSystemdHook: true` here); a busybox
  initramfs keeps both hooks. Never fatal.
- `kiro_ntfscheck`: `_forget_btrfs_devices()` first in `run()`; a non-zero exit (no btrfs module) is a debug line.
- Checked: ruff (120) and py_compile clean; dry run with a stub `libcalamares` (en, nl_BE, pt_BR, zh_CN, sv → English
  fallback; HOOKS rewrite systemd vs busybox; drop-in only for `small`; GRUB line for small/suspend/file; filefrag
  offset on ext4 + LUKS).

### Files Modified
- `usr/lib/calamares/modules/chwd/main.py`, `usr/lib/calamares/modules/kiro_ntfscheck/main.py`
- `etc/calamares/settings.conf`, `etc/calamares/modules/users.conf`, `etc/calamares/modules/services-systemd.conf`
  (comment)
- `usr/lib/calamares/modules/{chwd,kiro_before,kiro_bootloader,kiro_displaymanager,kiro_final,kiro_kernel,
  kiro_ntfscheck,kiro_remove_nvidia,kiro_strip_secrets,kiro_ucode}/main.py`
- `usr/lib/calamares/modules/kiro_initcpio_hooks/` (new), `CLAUDE.md`

## 2026.12.14

### What Changed
- **Encrypted installs with systemd-boot no longer put the disk key on the EFI partition (security).** The
  Calamares step luksbootkeyfile builds a key file into the initramfs so the passphrase is asked once. With
  systemd-boot (and Limine) the initramfs sits on the unencrypted EFI partition, so anyone with the machine could
  copy the key and unlock the disk (found on the Yoga test install: the key was in both initramfs images on the
  vfat ESP). New `luksbootkeyfile.conf` tells upstream's fix (#2551, in the calamares packages from the 2026-12-14
  fork sync) which bootloader is used: no key file for systemd-boot/Limine, crypttab says `none` and the initramfs
  asks the passphrase at boot. GRUB keeps the key file (its initramfs stays inside the encrypted disk).
- **No more `/var/log/Calamares-install.json` on installed systems** (Erik: "lets just remove the data"). It was a copy
  of the installer's settings, world-readable, with the user's password only obscured (kiro_strip_secrets has blanked
  it since 2026-11-09) and nothing reads it. preservefiles now keeps only `/var/log/Calamares.log`, which names the
  password jobs but never a password (checked on a KiroTux XFCE install).

- **Encrypted btrfs boots** (Erik: "Now", "On all"). An encrypted btrfs root reaches GlobalStorage as fs `Btrfs`;
  `kiro_bootloader`'s `is_btrfs_root()` compared exactly, so the boot line lost `rootflags=subvol=@` and the system
  dropped to emergency mode (seen on KiroTux, Yoga laptop). Kiro offers encryption only through Manual partitioning,
  where the same happens. The fstab side is patch 0006 in the calamares packages (KIRO-PKG-BUILD-CALAMARES).

### Technical Details
- `is_btrfs_root()` / `is_zfs_root()` compare `partition["fs"].lower()`.
- `preservefiles.conf`: the `from: config` entry is gone. `kiro_strip_secrets` stays in the job list: it finds no file
  and logs "nothing to strip". Existing installs are cleaned by kiro-system-files' pacman hook (e078aef).

### Files Modified
- `etc/calamares/modules/luksbootkeyfile.conf` (new: `efiBootLoader: systemd-boot`, Kiro's UEFI default)
- `etc/calamares/modules/preservefiles.conf`, `usr/lib/calamares/modules/kiro_bootloader/main.py`, `CHANGELOG.md`

## 2026.12.11

### What Changed
- **Windows Fast Startup guard (new job `kiro_ntfscheck`, first install step):** with "Install alongside" or manual
  partitioning, a Windows partition that is hibernated (Fast Startup), not cleanly unmounted or scheduled for a disk
  check stops the install before anything on the disk changes, with a message in the user's language (13 + English):
  turn off Fast Startup, shut down, run the installer again. Erase disk and Replace a partition are not checked.
- **More logos in the slideshow (Erik liked the Office slide's logos).** Software slide: Chaotic-AUR. ArchLinux
  Tweak Tool slide: ATT's icon. Rollback slide: Timeshift + Btrfs Assistant, with a new line "On btrfs? ATT → Btrfs
  sets up Snapper with Btrfs Assistant." (ATT's Btrfs page installs snapper, snap-pac and btrfs-assistant).
- **Pure Arch slide: the Arch Linux logo** (Wikimedia Commons "Arch Linux \"Crystal\" icon", the blue Arch mark).
- **Hyprland, Niri and Wayfire slides: their own logos** (Hyprland and Niri from Wikimedia Commons, Niri recoloured
  white so it shows on the dark slide; Wayfire from wayfire.org).
- **Security slide: a firewall icon** (flame in front of a wall, from the Surfn icon theme; firewalld has no logo
  of its own and its own glossy brick-wall icon looked dated).
- **Hardware slide: a memory-stick icon** (Surfn `hardinfo2`), with no caption. Its caption would be the
  English word "Hardware", which would stay untranslated, so the logo row now hides a caption when `name` is empty.
- **Learning slides (Open & teachable, Learn & grow, Learn as you go): a graduation cap** (Papirus
  `applications-education`), with no caption.
- **Archlinux-logout slide: a Kiro icon of its own** (Erik: "we need our own icon"). A white power ring with a
  "k" as the power line, on a Surfn-style disc in the Kiro sky-to-emerald gradient. It replaces nothing on the
  system: the app still ships its red icon.
- **Alacritty-, Fish- and Fastfetch-tweak-tool slides: a Kiro icon family.** A white `>_` prompt on a flat
  Surfn disc, one colour per tool (orange, blue, purple), with its own mark: sliders, a fish, info bars.
  Flat, not gradient: gradients are for neo-candy, and the slideshow follows Surfn (Erik).
- **Performance slide: a speedometer** in the same flat Surfn style, white gauge on a green disc (`#2fb36b`).
- **Design slide: a painter's palette** in the same flat Surfn style, a white palette with four paint dots on an
  amber disc (`#f0a020`).
- **Desktop slide: a monitor with tiled windows** in the same flat Surfn style, on an indigo disc (`#5b5fc7`).
- **Captions only where they add something:** the Hyprland, Niri and Wayfire logos no longer repeat the slide title under the logo. A name now shows only when the title doesn't already say it (Chaotic-AUR, the office suites, Timeshift, Btrfs Assistant, firewalld, Arch Linux, ATT); symbols and the tweak-tool icons stay without one.
- **KiroTux Premium slide: the premium gems.** The premium apps now share one brand icon, a white cut gem on a flat disc in each app's colour. The slide shows the Hyprland (cyan), Niri (rose) and Wayfire (fire red) gems, captioned, matching its line "One for each window manager: Hyprland, Niri and Wayfire."
- **New "Office" slide in the installer slideshow, with the LibreOffice, OnlyOffice and WPS Office logos.** No Kiro
  ISO carries an office suite, and an office study of 13 other distros (Kiro-HQ) showed buyers expect one or a
  choice. ATT's Office page already installs all three, plus mail, editors and PDF tools. The slide, right after
  the ATT slide, says so: "Pick LibreOffice, OnlyOffice or WPS Office in ATT → Office." Translated in all 13
  languages, using ATT's own name for the page (Kantoor, Bureautique, Ofimática…).

### Technical Details
- `kiro_ntfscheck` reads `partitionChoices.install` from GlobalStorage (set by the partition page). Manual checks every
  NTFS partition except on removable/USB disks (which partitions a manual layout touches is only known inside the
  partition job). Per partition `ntfs-3g.probe --readwrite` (exit 13 corrupt, 14 hibernated, 15 unclean), then
  `ntfsresize --info --no-action` for "scheduled for check". ntfsresize alone is not enough: tested on NTFS images,
  it resizes a volume with a `hibr` hiberfil.sys without a word, so Windows would resume onto a changed disk. Messages
  live in the module (Python jobs only get the `calamares-python` gettext domain), picked from `gettext_languages()`.
  ntfs-3g is on the ISO. Same module as kirotux-calamares-config (developed and tested there 2026-12-11), straight to
  production on Erik's call, mirrored into kiro-calamares-config-next.
- Logos `logo-chaotic-aur.png` (aur.chaotic.cx), `logo-archlinux-tweak-tool.png` (ATT's own icon),
  `logo-timeshift.png` (128 px icon from the timeshift package, scaled to 256) and `logo-btrfs-assistant.png`
  (Arch btrfs-assistant 3.1.0). Snapper has no logo of its own, so Btrfs Assistant stands in. They use the same
  `logos` row as the Office slide. 1 new string, translated in 13 languages (ATT keeps "Btrfs" untranslated).
- `KiroSlide` gains an optional `logos: [{ name, image }]` property: a `Row` + `Repeater` of 256 px PNGs
  (`masterHeight * 0.12`) with a caption, drawn under the divider. It is `visible: logos.length > 0`, so a
  `Column` skips it and every other slide renders as before (checked with an offscreen render).
- Logos: LibreOffice = the Writer icon (`libreoffice-writer.svg`, Erik's pick over the grey start-center page);
  OnlyOffice = the ONLYOFFICE symbol (Wikimedia Commons); WPS = `wps-office2023-kprometheus.png` from the
  `wps-office` package.
- 5 new strings, `lupdate` + `lrelease`; 0 unfinished, 0 obsolete.

### Files Modified
- `usr/lib/calamares/modules/kiro_ntfscheck/{module.desc,main.py}` (new), `etc/calamares/settings.conf`
- `etc/calamares/branding/kiro/logo-chaotic-aur.png`, `logo-archlinux-tweak-tool.png`, `logo-timeshift.png`,
  `logo-btrfs-assistant.png` (new)
- `etc/calamares/branding/kiro/logo-arch.png` (new)
- `etc/calamares/branding/kiro/logo-hyprland.png`, `logo-niri.png`, `logo-wayfire.png` (new)
- `etc/calamares/branding/kiro/logo-firewalld.png` (new)
- `etc/calamares/branding/kiro/logo-hardware.png` (new)
- `etc/calamares/branding/kiro/logo-learning.png` (new)
- `etc/calamares/branding/kiro/logo-archlinux-logout.png` (new)
- `etc/calamares/branding/kiro/logo-alacritty-tweak-tool.png`, `logo-fish-tweak-tool.png`,
  `logo-fastfetch-tweak-tool.png` (new)
- `etc/calamares/branding/kiro/logo-performance.png` (new)
- `etc/calamares/branding/kiro/logo-design.png` (new)
- `etc/calamares/branding/kiro/logo-desktop.png` (new)
- `etc/calamares/branding/kiro/logo-premium-hyprland.png`, `logo-premium-niri.png`, `logo-premium-wayfire.png` (new)
- `etc/calamares/branding/kiro/show.qml`
- `etc/calamares/branding/kiro/office-libreoffice.png`, `office-onlyoffice.png`, `office-wps.png` (new)
- `etc/calamares/branding/kiro/lang/calamares-kiro_*.ts` / `.qm` (13 languages)
- `CLAUDE.md` (slideshow note)

## 2026.12.10

### What Changed
- **The installer slideshow says up front that every desktop is one ATT click away.** A reviewer took the Xfce +
  Ohmychadwm ISO to mean "you cannot install the desktop of your choice". The Desktop slide moves from slide 14
  (about 2 min 10 s into the install) to slide 2, and its second line now reads "Want Plasma, GNOME, Cinnamon or a
  tiling WM? Pick any of 29 desktops in ATT after install."

### Technical Details
- `show.qml`: the Desktop `KiroSlide` block now follows the title slide; the other slides keep their order.
- The new string is translated in all 13 `lang/*.ts` (same wording as the website's download card) and the
  `.qm` files are rebuilt with `lrelease`. The `<location>` line numbers in the `.ts` files are left as they were;
  Calamares matches translations by source text.

### Files Modified
- `etc/calamares/branding/kiro/show.qml`
- `etc/calamares/branding/kiro/lang/calamares-kiro_*.ts` and `.qm` (13 languages)

## 2026.12.08

### What Changed
- **Installed systems default to "Kiro Xfce"** when kiro-xfce ships its own session (promoted from
  kiro-xfce-nemesis the same day), instead of the plain Xfce entry that package now hides.

### Technical Details
- `kiro_displaymanager`: `kiro-xfce` (`/usr/bin/kiro-xfce-session`) sits just before `xfce` in the priority list.
  `is_installed` needs both the session file and the executable, so an older kiro-xfce without them still gives
  `xfce`.

- Two docstring typos fixed; `.codespellrc` ignores `chello` (an e-mail domain in the
  copyright header), so the pre-commit spell check passes.

### Files Modified
- `usr/lib/calamares/modules/kiro_displaymanager/main.py`
- `.codespellrc`

## 2026.11.30

### What Changed
- **The normal NVIDIA boot entry now makes the login screen wait for the driver.** With `driver=nonfree` the chwd
  module skipped everything, so kiro-hwd never ran and SDDM's X server could start before the NVIDIA driver had
  loaded and crash ("Failed to read display number from pipe", a black screen; three riker installs on
  2026-11-30). It now runs `kiro-hwd drm-wait --no-initramfs` in the target: offline, nothing downloaded.

### Technical Details
- New `_drm_wait_for_baked_driver()` in `chwd/main.py`, called for `driver=nonfree` only. It runs
  `arch-chroot <root> kiro-hwd drm-wait --no-initramfs` when the target has `/usr/bin/kiro-hwd`; a failure is a
  warning, never a failed install. `drm-wait` does nothing without an installed NVIDIA driver or a GPU that needs it.
- The `initcpio` job comes right after `chwd` (settings.conf: chwd → initcpiocfg → initcpio), so the image is built
  once, without the kms hook on a desktop. No NVIDIA modules go into the initramfs (no early KMS; see
  kiro-hwd-nemesis 57b5b38).
- Needs kiro-hwd-nemesis with `drm-wait` on the ISO (kiro-iso-next ships it). `free` and `nonfreechwd` are unchanged
  (`kiro-hwd install` writes the same files on `nonfreechwd`).

- **kiro_final removes the live ISO's NVIDIA wait** (`71-kiro-live-nvidia-drm.rules`,
  `kiro-live-nvidia-drm.target`, `display-manager.service.d/10-kiro-live-nvidia.conf`, new in kiro-iso-next's
  airootfs). They only belong to the live session; installs get kiro-hwd's own files under other names.

### Files Modified
- `usr/lib/calamares/modules/chwd/main.py`, `usr/lib/calamares/modules/kiro_final/main.py`, `CHANGELOG.md`

## 2026.11.28

### What Changed
- **"Encrypt system" is harder to miss.** On the Erase disk page the checkbox sat small under the swap choice;
  Erik missed it twice (11-24, 11-27) with the Calamares Tweak Tool set to encryption on, so the install went out
  unencrypted. It is now bold, larger and Kiro blue, and the tool can pre-tick it.
- `partition.conf` gains `preCheckEncryption: false`. The Calamares Tweak Tool sets it to `true` together with
  `enableLuksAutomatedPartitioning`, so "encryption on" in CTT means the box is already ticked (the passphrase is
  still asked).

- **The NVIDIA auto-detect path keeps kiro-hwd-nemesis.** kiro-iso-next now ships `kiro-hwd-nemesis` (the testing
  twin of kiro-hwd, same `/usr/bin/kiro-hwd`). The chwd module ran `pacman -S --needed kiro-hwd` in the target,
  which would try to swap the production package in over it; it now installs kiro-hwd only when the target has no
  `/usr/bin/kiro-hwd`.

### Technical Details
- `preCheckEncryption` is an upstream partition-module key: it ticks the encrypt checkbox the first time it is
  shown on Erase, Replace or Alongside. It only has effect while `enableLuksAutomatedPartitioning` is true.
- Styling: `#m_encryptCheckBox { font: bold 18px; color: #0195F7; }` in the branding stylesheet; the object
  name comes from upstream `EncryptWidget.ui`. No Calamares patch to move the row.
- Pairs with calamares-next 0002/0003 (KIRO-PKG-BUILD-CALAMARES) and kiro-calamares-tweak-tool-nemesis.
- Verified 2026-11-28 (kiro-calamares-config-next 26.11-14, VirtualBox UEFI): with CTT encryption on, the Erase
  disk page opened with "Encrypt system" already ticked, and the bold blue checkbox stood out (Erik: "great
  improvement"). The install went out as LUKS2.

### Files Modified
- `etc/calamares/modules/partition.conf`, `etc/calamares/branding/kiro/stylesheet.qss`,
  `usr/lib/calamares/modules/chwd/main.py`, `CHANGELOG.md`

## 2026.11.27

### What Changed
- **Offline AMD microcode refreshed to 20261124-1** (from 20261019-1), the version Arch `[core]` released on
  2026-11-25. `kiro_ucode` installs the bundled package when the install has no internet, so without the refresh
  an offline install of the v26.12.01 ISO would have shipped October microcode to every AMD machine. Intel stays on
  20261110-1, still current in `[extra]`.

### Technical Details
- Swapped `etc/calamares/packages/amd-ucode-20261019-1-any.pkg.tar.zst` (+ `.sig`) for the 20261124-1 package and
  its signature; built as kiro-calamares-config-next 26.11-13 (2026-11-27 05:47) in kiro_repo, so the release ISO picks it up.
- The `kiro_ucode` never-downgrade guard still applies: when the target already has newer microcode, the bundle
  is left alone.

### Files Modified
- `etc/calamares/packages/amd-ucode-20261124-1-any.pkg.tar.zst` (+ `.sig`; 20261019-1 removed), `CHANGELOG.md`

## 2026.11.24

### What Changed
- **Test: the systemd-boot menu uses the screen's highest text resolution** (`console-mode max` instead of `keep`),
  so it is sharp instead of the firmware's stretched default mode. CachyOS made the same switch in 2611 (#299).
  -next only until it has been seen on real hardware: on 4K screens the menu text gets small, and some firmware
  handles `max` badly.

### Technical Details
- One entry in `kiro_bootloader.conf` → `loaderEntries`, written to the installed system's `loader.conf`. UEFI
  installs only; GRUB/BIOS installs are not affected. Production `kiro-calamares-config` keeps `keep`.

### Files Modified
- `etc/calamares/modules/kiro_bootloader.conf`, `CHANGELOG.md`

## 2026.11.21

### What Changed
- **Bundled `intel-ucode` refreshed to `20261110-1`** (was `20260925-1`), the same file production has carried since
  2026-11-20. The `/kiro-ready` drift check found the beta config still installing the September Intel microcode
  offline; now both tracks ship the same bundles.

### Technical Details
- Copied `intel-ucode-20261110-1-any.pkg.tar.zst` + `.sig` from kiro-calamares-config (byte-identical), removed the
  `20260925-1` pair. `kiro_ucode` finds the file by glob, so no code change. `amd-ucode` was already current
  (`20261019-1`). Reaches the ISO only after the `kiro-calamares-config-next` package is rebuilt.

### Files Modified
- `etc/calamares/packages/intel-ucode-20261110-1-any.pkg.tar.zst` (+ `.sig`), added
- `etc/calamares/packages/intel-ucode-20260925-1-any.pkg.tar.zst` (+ `.sig`), removed
- `CHANGELOG.md`

---

## 2026.11.09

### What Changed
- New install step `kiro_strip_secrets` removes the login password (and, on encrypted installs, the disk
  passphrase) from `/var/log/Calamares-install.json`. That file stays world-readable on purpose so an install can be
  checked without sudo, but Calamares only scrambles the password in a way that reverses in one line, and root
  reuses the same password by default — so any local account could read the root password. Found in a security
  audit of a default install on a test box. Testing line only; mirror to `kiro-calamares-config` after a full
  install run.

### Technical Details
- Runs after `preservefiles` (which writes the file) and before `umount`; `kiro_final` runs before `preservefiles`,
  so it could not do this. Walks the JSON recursively and blanks every non-empty string whose key contains
  `password` or `passphrase`, so `partitions[].luksPassphrase` is covered too. Booleans such as
  `reuseRootPassword` and every key stay, so verification still sees what was chosen. The file is rewritten in
  place, so its 0644 mode is kept.
- A missing or unreadable record only logs a warning: a log file must not fail the install at its last step.
- Tested offline with a stub `libcalamares` against a real install record (only `password` changed, keys identical),
  a synthetic encrypted layout (3 values blanked), and missing/broken files.

### Files Modified
- `usr/lib/calamares/modules/kiro_strip_secrets/main.py`, `usr/lib/calamares/modules/kiro_strip_secrets/module.desc`
  (new)
- `etc/calamares/settings.conf`, `CLAUDE.md`, `CHANGELOG.md`

## 2026.11.03

### What Changed
- Removed the five unused `calamares-default_*.ts` files from the branding `lang/` folder. Calamares never loaded
  them (wrong component name, never compiled); only `calamares-kiro_*.qm` is used.
- Better slideshow wording in all 13 languages after a second review by Copilot (gpt-6-luna): unnatural phrases, wrong terms and literal translations fixed (e.g. Dutch "een leraar in de doos", German "Lehrer in der Box", Russian and Polish word choice). German keeps the formal address Calamares itself uses.
- The install slideshow now speaks the user's language. Its slides were hard-coded English, so a German or
  Russian user read English during the whole install while the rest of Calamares (sidebar, buttons, progress) was
  already in their language. All 13 installer languages now cover it. Spotted on a German VirtualBox test install.
- The KiroTux slide was out of date: it only mentioned one Hyprland ISO with DankMaterialShell. It now names the five
  KiroTux ISOs, and is followed by one slide each for Hyprland, Niri and Wayfire and one for the KiroTux Premium
  settings app, so every edition gets seen during the install. Spotted on a French VirtualBox test install. Each of
  those four slides ends with the Ko-fi shop link (the already translated KiroTux-slide line).
- The "NVIDIA proprietary, auto-detect" boot entry now installs the driver with **kiro-hwd**, Kiro's own NVIDIA
  driver picker, instead of CachyOS chwd. It installs the open NVIDIA driver on Turing and newer cards and the
  580xx driver on Maxwell, Pascal and Volta. Kepler and older cards stay on the open nouveau driver; on a 470xx ISO,
  the "keeps nvidia" entry still keeps the baked driver.
- Same change as `kirotux-calamares-config`, where it was tested on a real RTX 2060 the same day: the driver was
  installed, built for both kernels, and the installed system booted on it.
- The NVIDIA auto-detect install no longer removes the NVIDIA driver only to put the same one back. When kiro-hwd
  picks exactly the driver the ISO already ships (the open driver on a Turing or newer card), the installer keeps
  it. That saves about 4 minutes of rebuilding the driver for both kernels. Found on a test box with an RTX 2060.
- That first version never kept the driver: it asked kiro-hwd before kiro-hwd was installed in the new system. Seen
  on a v26.11.03 Kiro ISO on the RTX 2060 test box, where the driver was still removed and rebuilt. The decision
  now happens in the NVIDIA step itself, right after kiro-hwd is installed.

### Technical Details
- Slideshow review: per language one Copilot call over the 102 `show`/bootloader strings; a fix was taken only when it kept every tag, entity and `%1`, then `lrelease`. Fixes are shared by source text across kirotux-calamares-config and the Kiro pair, applied only where the old translation was identical.
- `branding/kiro/show.qml`: 76 strings wrapped in `qsTr`; the `Kiro` wordmark, the `KiroTux` kicker and the app-name
  kickers stay plain. "Kirotux Hyprland Premium" on the KiroTux slide is now spelled "KiroTux". New
  `lang/calamares-kiro_<locale>.{ts,qm}` for 13 locales (76/76 finished each). Calamares already loads
  `calamares-kiro_<locale>.qm` for the `kiro` branding component, and `Slideshow.cpp` retranslates the slideshow
  engine on a language change, so `slideshowAPI: 2` follows the welcome-page choice.
- 71 translations come from `kirotux-calamares-config` (same strings, drafted by Claude per the HQ register rules,
  German in the formal address, like Calamares itself; checked live in German on a KiroTux ISO). The 5 Kiro-only lines (the
  Xfce/Ohmychadwm line and the KiroTux-on-Ko-fi slide) were translated here.
- Edition slides: 88 strings now (88/88 finished per `.qm`). The three Premium-slide strings reuse the
  `kirotux-calamares-config` translations; 11 new lines were translated here. Each claim matches the edition configs
  (Hyprland rounding/blur/animations, niri columns + `toggle-overview`, Wayfire cube/wobbly/blur plugins). The
  `Hyprland`/`Niri`/`Wayfire` kickers stay plain strings. "tilers" stays in the French Xfce line (Erik).
- `modules/chwd/main.py` (module name kept, so settings.conf is unchanged): runs `arch-chroot <root> kiro-hwd
  install` instead of `chwd --autoconfigure`. The CDN mirror lead, the full `-Syu`, the libxnvctrl drop (by the
  real package name, for 470xx/390xx ISOs) and the `/var/log/kiro-chwd-skipped.log` marker stay; the marker and
  warnings now point to `sudo kiro-hwd install`.
- The target is unpacked from the ISO's squashfs, so kiro-hwd is only there if the ISO ships it. The module first
  runs `pacman -S --needed kiro-hwd` in the chroot (from `[nemesis_repo]`; a no-op when present). If that fails,
  it puts libxnvctrl back if it dropped it, writes the skip marker and continues on the open driver.
- libxnvctrl after a successful run: `nvidia-settings` 615 (`[extra]`) no longer depends on libxnvctrl and kiro-hwd
  doesn't install it, so after an nvidia-open pick nothing brought back the libxnvctrl the module dropped, and
  XFCE's `xfce4-sensors-plugin` (which needs it) would be left without it. The module now checks
  `pacman -Q libxnvctrl` at the end and reinstalls it if it was dropped and nothing provides it. A 580xx pick keeps
  `libxnvctrl-580xx` (pulled by `nvidia-580xx-settings`), which provides it, so the drop that avoids the
  "libxnvctrl-580xx and libxnvctrl-615 are in conflict" stop still stands.
- `modules/kiro_packages/main.py`: `operation_try_remove` now skips a package that isn't installed in the target
  (`pacman -Q` first) instead of calling `pacman -R` on it. Before, every remove-list entry the ISO doesn't ship
  failed with "target not found", `num_retries` ran it a second time, and the install log got a false "Could not
  remove package" warning. Ported from `kirotux-calamares-config`, where it runs on every install.
- `modules/kiro_remove_nvidia/main.py`: on `driver=nonfreechwd`, `kiro_hwd_planned_packages()` runs
  `kiro-hwd install --dry-run` in the target and reads its `Package  <repo>/<name>` lines. If every installed
  NVIDIA stack package is in that set, removal is skipped; kiro-hwd's `--needed` install then only adds the rest
  (`nvidia-settings`, `opencl-nvidia`) with no DKMS rebuild. A failed dry-run, an empty plan (Kepler) or a
  different branch (580xx) removes the stack as before. `driver=free` is unchanged.
- Fix of the above: `kiro_remove_nvidia` runs before `chwd`, and the ISO doesn't ship kiro-hwd, so the dry-run
  exited 127 (command not found) and the stack was always removed (Calamares log, 10:10:43). The decision moved to
  `modules/chwd/main.py`: `_baked_nvidia_stack()` reads the stack before the upgrade, then after `pacman -S kiro-hwd`
  `_hwd_planned_packages()` runs the dry-run; subset → keep, else `_remove_baked_stack()` (`-Rns`) plus the
  libxnvctrl drop. The two early exits (failed `-Syu`, kiro-hwd not installable) remove the stack too, so a failed
  run still ends on the open driver. `kiro_remove_nvidia` now removes only on `driver=free`; its dry-run helper is
  gone. Checked with a stubbed libcalamares: Turing keep, 580xx remove, failed dry-run remove, failed upgrade remove.
- Verified on the RTX 2060 test box (v26.11.03 Kiro ISO, `driver=nonfreechwd`, `kiro-calamares-config` 26.11-07
  installed in the live session): `chwd: keeping baked NVIDIA packages, kiro-hwd picks them too`, the chwd job took
  7 s instead of 4 min 6 s, and the installed system runs nvidia-open 615.78.08 built for both kernels.

### Files Modified
- `etc/calamares/branding/kiro/lang/calamares-default_{ar,en,eo,fr,nl}.ts` (deleted)
- `CLAUDE.md`
- `etc/calamares/branding/kiro/lang/calamares-kiro_*.ts` + `.qm` (13 languages)
- `usr/lib/calamares/modules/kiro_remove_nvidia/main.py`
- `etc/calamares/branding/kiro/show.qml`
- `etc/calamares/branding/kiro/lang/calamares-kiro_{nl,de,es,fr,pt_BR,ru,hu,it_IT,tr_TR,pl,ja,zh_CN,ro}.{ts,qm}`
- `usr/lib/calamares/modules/chwd/main.py`
- `usr/lib/calamares/modules/kiro_packages/main.py`
- `CLAUDE.md`
- `CHANGELOG.md`

## 2026.10.18

### chwd removes the baked libxnvctrl by its real name

**What Changed.** A line-3 install (`driver=nonfreechwd`) from a 470xx ISO left `libxnvctrl-470xx` behind, with the warning "could not remove libxnvctrl; a legacy profile may conflict". On a card from another driver branch (for example Pascal on a 470xx or 390xx ISO), chwd's profile would then pull a conflicting `libxnvctrl-<branch>` and the driver install would fail, leaving nouveau. The open ISO was not affected: there the package really is called `libxnvctrl`. The log lines that said "keep the baked nvidia-open-dkms" now say "the baked NVIDIA driver", since the ISO may ship 580xx, 470xx or 390xx instead.

**Technical Details.** A pacman quirk, the same one behind the 390xx `kiro_remove_nvidia` abort: `pacman -Q libxnvctrl` resolves the provide (`libxnvctrl-470xx` provides `libxnvctrl`), but `pacman -Rdd libxnvctrl` does not. `_drop_baked_libxnvctrl` now asks `pacman -Qq libxnvctrl` for the real name and removes that. Found while VM-testing the new 470xx ISO option: line 2 kept the 470xx stack, and line 3 removed it and routed chwd to the virtualbox profile. Into both config packages at once. VM-tested the same day on a complete 470xx ISO (with xfce4-sensors-plugin), line 3: `chwd: removed libxnvctrl-470xx`, no warning, then the virtualbox profile. The cross-branch conflict itself still needs a real NVIDIA card from another branch.

**Files Modified.** `usr/lib/calamares/modules/chwd/main.py`, `usr/lib/calamares/modules/kiro_remove_nvidia/main.py`

### Installed SDDM preselects the ISO's default session

**What Changed.** In a YouTube review, an ISO built with the Kiro ISO Builder (XFCE + Awesome + Qtile, default
session XFCE) came up on the installed system with Qtile Wayland preselected in SDDM. `kiro_final` now writes the
ISO's default session into SDDM's `state.conf`, so the greeter's first boot shows the session the builder picked.
After that, SDDM remembers whatever the user logs into (`RememberLastSession=true`).

**Technical Details.** New `preselect_sddm_session()`, run right after the X11 keymap step:
- It reads `[Autologin] Session=` from the **live** `/etc/sddm.conf.d/kde_settings.conf`. `build-the-iso.sh`
  writes `default_session` there, already mapped (budgie → budgie-desktop, hlwm → herbstluftwm).
- It looks for that `.desktop` file on the target, `xsessions` first, then `wayland-sessions`.
- It writes `[Last] Session=<path>` to `/var/lib/sddm/state.conf` and chowns `/var/lib/sddm` to `sddm`.
- It also sets the target's `[Autologin] Session=`, which the displaymanager module had filled in from its own
  DE priority list, so autologin uses the same choice.

The cause is not confirmed yet. The working theory is that a fresh install has no `state.conf`, so the greeter
falls back to the first entry of its session list, and Wayland sessions are listed first. Tested offline against
a fake target root; a full VM install run is still to do before mirroring to production.

**Files Modified.** `usr/lib/calamares/modules/kiro_final/main.py`.

## 2026.10.11

### f2fs removed from the installer's filesystem choices

**What Changed.** The partition page no longer offers f2fs (ext4, btrfs, xfs remain; ext4 stays the default). On a
QEMU install with f2fs + "swap to file", SDDM took 1 min 32 s to appear: `swapon
/swapfile` hung, systemd killed it after 90 s, and everything up to `sysinit.target` waited on `swap.target`.
kiro-audit flagged the failed `swapfile.swap`. Few users pick f2fs, so it goes rather than being patched.

**Technical Details.** f2fs only takes a swapfile that was pinned (`f2fs_io pinfile set`) before its blocks were
allocated; otherwise the kernel migrates the whole file on every swapon. Calamares' `fstab` `create_swapfile`
handles btrfs (`chattr +C +m`, own subvolume) but nothing for f2fs, and our build sizes the file to RAM (8 GiB
here), so the migration never finishes. Not reported upstream (Codeberg/GitHub searched). `availableFileSystemTypes`
in `partition.conf` now lists ext4/btrfs/xfs. The f2fs line in `mount.conf` stays: it still mounts an existing
f2fs partition kept in manual mode.

**Files Modified.**
- `etc/calamares/modules/partition.conf`
- `CHANGELOG.md`

## 2026.10.08

### Installed root keeps the ArcDark Kvantum theme

**What Changed.** On an installed system, root had no Kvantum setting, so Qt apps run as root (Btrfs Assistant,
qt6ct) fell back to Kvantum's built-in theme instead of the ArcDark the user gets, until ATT had been started once.
`kiro_final` now removes only the live installer's KiroDark theme folder, and root keeps the ArcDark setting.

**Technical Details.** `kiro_final` copies `/etc/skel` to `/root` (which overwrites `kvantum.kvconfig` with skel's
`theme=ArcDark` from kiro-kvantum), then removes live-only paths. That list held `root/.config/Kvantum`, deleting the
whole folder including the fresh ArcDark config; it is now `root/.config/Kvantum/KiroDark`. Found by checking an
install from the v26.10.08 ISO (08:53 build) as user and root: GTK, qt5ct, qt6ct and dconf `prefer-dark` matched,
only root's Kvantum config was missing.

**Files Modified.**
- `usr/lib/calamares/modules/kiro_final/main.py`

---

## 2026.10.07

### What Changed
- **New KiroTux slide in the installer slideshow**, shown just before the closing "Enjoy Kiro"
  slide. It promotes KiroTux, Kiro on Wayland: a lean Hyprland + DankMaterialShell ISO with
  Kirotux Hyprland Premium. It points to `ko-fi.com/erikdubois/shop`.
- **The "Open & teachable" slide now separates the two.** "Free and open, always" became
  "Kiro: free and open, always. KiroTux: made possible by donations. No telemetry, no agenda."
- **Two more tool slides: Fish-tweak-tool and Fastfetch-tweak-tool**, after the
  Alacritty-tweak-tool slide. Both tools ship on the ISO but had no slide.

### Technical Details
- One `KiroSlide` (kicker / headline / three lines), the same component as the other slides.
  The URL is plain text because slideshow slides can't open links.
- Mirrored across `kiro-calamares-config` and `kiro-calamares-config-next`.

### Files Modified
- `etc/calamares/branding/kiro/show.qml`
- `CHANGELOG.md`

## 2026.10.05

### What Changed
- chwd module (`driver=nonfreechwd`): the pre-chwd `pacman -Sy` is now a full `pacman -Syu`. chwd installs
  `linux-headers` with its driver. On an ISO older than the repos those headers were newer than the installed
  kernel, so DKMS found no matching modules tree and built no NVIDIA driver. Upgrading first keeps kernel and
  headers in step. If the upgrade fails, chwd is skipped (with a `/var/log/kiro-chwd-skipped.log` breadcrumb)
  instead of risking that partial upgrade.

### Technical Details
- `_refresh_driver_mirrors()` now runs `-Sy --needed --noconfirm archlinux-keyring` then `-Su --noconfirm` and
  returns True only if both succeed. A failed sync counts as a failure too: `-Su` would otherwise "succeed"
  against stale DBs and chwd's own `-Sy` would bring the partial upgrade back.
- New `_stream_in_chroot()` pipes pacman output through `line_cb`, so Calamares shows progress during a long
  upgrade (kernel + mkinitcpio + DKMS). The old 180 s timeout is gone; killing pacman partway through a
  transaction is worse than waiting.
- The skip breadcrumb now tells the user to run `sudo pacman -Syu` before retrying `chwd --autoconfigure`.

### Files Modified
- `usr/lib/calamares/modules/chwd/main.py`
- `CLAUDE.md`

## 2026.10.03

### What Changed
- `kiro_remove_nvidia` now also removes **`libva-nvidia-driver`** (VA-API for NVIDIA, newly baked into open/580xx
  ISOs) on `driver=free` and `nonfreechwd` installs. It doesn't depend on `nvidia-utils`, so `pacman -Rns` of the
  driver stack left it behind. On `nonfreechwd`, chwd installs it again with its NVIDIA profile.
- `kiro_final` now removes `/etc/udev/rules.d/99-kiro-free-nouveau.rules` from the installed system. kiro-iso-next
  ships that rule so the default `driver=free` boot entry loads `nouveau` on NVIDIA GPUs (the baked `nvidia-utils`
  blacklists it); it only matters in the live session.
- `chwd` module: the `driver=nonfreechwd` (auto-detect) entry now really installs legacy NVIDIA drivers. Tested on
  an MSI GP73 (GTX 1050 Ti, Pascal): chwd picked `nvidia-dkms-580xx.prime`, but pacman stopped on
  `libxnvctrl-580xx and libxnvctrl-615 are in conflict. Remove libxnvctrl? [y/N]`, the non-interactive run answered
  no, and the install silently finished on nouveau. The module now removes the baked `libxnvctrl` before chwd runs.

### Technical Details
- `nvidia_stack_from_names` matches `libva-nvidia-driver` by exact name next to the `nvidia-*-{dkms,utils,settings}`
  pattern, so it's removed in the same single `pacman -Rns` transaction.
- Added to the existing live-only `paths_to_remove` list next to `10-archiso.conf`. Installed systems have no
  `driver=` on the kernel cmdline, so a leftover rule would never fire. It's removed anyway so live-session
  plumbing doesn't end up on installs.
- `libxnvctrl` survives `kiro_remove_nvidia`'s `pacman -Rns` because `xfce4-sensors-plugin` depends on it.
  `_drop_baked_libxnvctrl` removes it with `pacman -Rdd` inside the chroot, only on `nonfreechwd` and only when
  installed. That's safe because `libxnvctrl-580xx` provides `libxnvctrl`, and current profiles pull it back in
  through `nvidia-settings`. If chwd still fails, the module reinstalls `libxnvctrl` so `xfce4-sensors-plugin` isn't
  left with a missing dependency on the nouveau fallback.

### Files Modified
- `usr/lib/calamares/modules/chwd/main.py`
- `usr/lib/calamares/modules/kiro_final/main.py`
- `usr/lib/calamares/modules/kiro_remove_nvidia/main.py`

## 2026.10.01

### What Changed
- `kiro_final` now removes **`broadcom-wl-dkms`** from the installed system unless the machine actually has a
  Broadcom Wi-Fi card. The driver's only hardware match is `pci:v*d*sv*sd*bc02sc80i*`, meaning *any* vendor's PCI
  network controller of class 0280, which is how Intel, Realtek and MediaTek Wi-Fi cards identify themselves too.
  So udev loaded the proprietary `wl` module on nearly every install. Found on the real-metal NUC "mmc" (Intel
  Wireless 7265, v26.10.01): the kernel logged "You are using the broadcom-wl driver, which is not maintained
  and is incompatible with Linux kernel security mitigations", then `WARNING: … Unpatched return thunk in use`
  with a call trace, and marked the kernel tainted (P/O/E). Wi-Fi itself still worked through iwlwifi. The
  package's blacklist file also blocks the open Broadcom drivers (brcmfmac, brcmsmac, b43, bcma) on every machine.
- `kiro_final` now also removes GPU userspace drivers the machine can't use: `vulkan-intel` and
  `intel-media-driver` when there's no Intel GPU, `vulkan-radeon` when there's no AMD GPU. kiro-iso-next ships
  both Vulkan drivers (added 2026-10-01) so either GPU works live; an install keeps only its own vendor's,
  which saves up to ~62 MB.

### Technical Details
- New `has_pci_device(vendor, class_prefix)` (generalised from the first `has_broadcom_wifi()` the same day):
  scans the **live host's** `/sys/bus/pci/devices`, not the chroot's. Calamares runs on the hardware the
  installed system will boot on. Broadcom = `0x14e4` + `0x0280`.
- New "Broadcom wl cleanup" step after the VM cleanup (pacman lock already awaited), before the installer
  removes itself: Broadcom present → skip; otherwise `pacman -R --noconfirm broadcom-wl-dkms` in the target.
  Plain `-R`, not `-Rns`, so `dkms` stays for NVIDIA and VirtualBox modules. Logged in the kiro_final results table.
- The live ISO keeps the package, so Broadcom users still have Wi-Fi during the install.
- Checked: ruff clean; the detection returns False on the build host, and mmc's only class-0280 device is
  Intel (`0x8086`), so it would be removed there. **Needs a full install run** (Intel Wi-Fi: removed and no
  `wl` in `lsmod`; Broadcom Wi-Fi if available: kept) before mirroring to kiro-calamares-config.
- New "GPU driver cleanup" step right after it: Intel = `0x8086`, AMD = `0x1002`, class prefix `0x03`, which
  covers VGA (0300), 3D (0302) and display (0380) controllers. The 0380 case matters: the Yoga 510's Radeon R5
  M330 reports as a display controller, not VGA. Plain `-R`, so `mesa` and the Vulkan loader stay.
- Checked: ruff clean; the detection returns Intel+AMD on the Yoga 510 (nothing removed) and Intel-only on the
  build host (`vulkan-radeon` removed). **Needs a -next install run** (`vulkaninfo --summary` lists the GPU;
  the GPU cleanup line in the kiro_final results) before mirroring.
- **Verified (keep-both case):** Yoga 510 install from the 18:07 kiro-iso-next (config 26.10-03): log shows
  "GPU driver cleanup: SKIPPED (all drivers match the hardware)", all three drivers kept, `vulkaninfo` lists
  Intel ANV + AMD RADV.
- **Verified (removal case):** picard install (Intel HD 630 only), same ISO: "GPU driver cleanup: SUCCESS (removed
  vulkan-radeon)", pacman.log confirms, `vulkan-intel` + `intel-media-driver` kept, `vulkaninfo` lists the HD 630
  (ANV), taint 0, no failed units. Ready to mirror to kiro-calamares-config.

### Files Modified
- `usr/lib/calamares/modules/kiro_final/main.py`
- `CLAUDE.md`

## 2026.09.28

### What Changed
- Installer slideshow: desktop count **30 → 29**, Wayland sessions **15 → 14**. Miracle has been
  dropped from Kiro — `mir` broke on the boost 1.92 soname bump and can no longer be rebuilt (its
  `wlcs` build dependency is gone), so `kiro-miracle`, `miracle-wm-git` and `mir` left nemesis_repo
  and ATT's Wayland page.
- Added `ruff.toml` pinning ruff to the classic rule set (ruff 0.16 widened its defaults and the
  pre-commit hook began failing on untouched code), and fixed the 8 classic findings it still reported.

### Technical Details
- The count is ATT's two lists, counted from source: `desktopr.py` `desktops` (15) + `wayland.py`
  `WAYLAND_WMS` (now 14) = 29.
- Lint fixes are behavior-neutral dead code inherited from upstream Calamares: an unused `progress_match`
  regex and its `import re` in `kiro_packages`, a stray semicolon in `run_xbps`, unused `as e` bindings in
  two test scripts, and a `noqa: F401` on the test's `toml` availability import.

### Files Modified
- `etc/calamares/branding/kiro/show.qml`
- `ruff.toml` (new)
- `usr/lib/calamares/modules/kiro_packages/main.py`
- `usr/lib/calamares/modules/kiro_bootloader/tests/test-bootloader-efiname.py`
- `usr/lib/calamares/modules/kiro_displaymanager/tests/test-dm-greetd.py`

## 2026.09.12

### The installed system now boots the kernel the user actually booted live

Mirrored from `kiro-calamares-config` (commit `ea1e693`); the two module trees are identical.

Which kernel an installed Kiro defaulted to was incidental. `IMAGE_ID=kiro` in `/etc/os-release`
makes Arch's `90-loaderentry.install` give **every** kernel the same `sort-key`, `create_loader()`
writes a `default <machine-id>*` glob matching all of them, and nothing carried the ISO's kernel
choice into the target — `kiro_kernel` stored `names[0]` from `sorted(glob(...))`, alphabetical
order, which no module read. The tie therefore fell to the version string.

- **`kiro_kernel`** resolves the kernel the live session actually booted via
  `/usr/lib/modules/<uname -r>/pkgbase`, writes it to `/etc/kiro/primary-kernel` in the target, and
  stores it in globalstorage as `kiroKernel` — replacing the alphabetical `names[0]`, which named
  the wrong kernel for a `linux-zen linux-lts` pairing. Booting the *fallback* live entry therefore
  installs a system that defaults to that kernel, rather than back to the one that would not boot.
- **`kiro_bootloader`** gains `set_grub_top_level()`, writing
  `GRUB_TOP_LEVEL="/boot/vmlinuz-<primary>"` into `/etc/default/grub` before either `grub-mkconfig`
  call site. `10_linux` moves that kernel to the front of its list, making it menu entry 0.
- `create_loader()` is deliberately unchanged. The systemd-boot half is handled by
  `95-kiro-sort-key.install` in **`kiro-system-files`**, which differentiates the per-kernel
  sort-keys; the `default` glob then resolves to the first entry in sort order.

Verified on the stable line across seven install runs on 2026-09-12 — see
`kiro-iso/DISTRO_TESTING.md`. Not separately re-tested on the beta line; the modules are
byte-identical to the proven ones.

### Files Modified

- `usr/lib/calamares/modules/kiro_kernel/main.py`
- `usr/lib/calamares/modules/kiro_bootloader/main.py`

## 2026.09.12

### `kiro_final` no longer deletes the installed kernel's mkinitcpio preset

`kiro-audit` on a fresh **v26.09.12** install reported `FAIL linux.preset missing` (130 / 0 / 1).
The target had `/boot/initramfs-linux.img` and `linux-lts.preset`, but no `linux.preset` — so
`mkinitcpio -P` silently skipped the primary kernel and its initramfs could no longer be
regenerated.

**What Changed** — the `etc/mkinitcpio.d/linux.preset` entry is removed from `kiro_final`'s
`paths_to_remove` list, replaced by a comment recording why it must not come back.

**Why:** the entry predates the `kiro_kernel` module. It assumed `linux.preset` is always an
archiso live-only artifact and that the real kernel ships a differently-named preset (e.g.
`linux-cachyos.preset`). That assumption breaks on the default `kernel="linux linux-lts"` build,
where `linux` *is* an installed target kernel and `linux.preset` is its real preset.

### Technical Details

Install order is `unpackfs@rootfs` → `kiro_kernel` → `initcpiocfg` → `initcpio` → … → `kiro_final`:

1. `unpackfs` copies the airootfs in, bringing the live `etc/mkinitcpio.d/linux.preset` (210 b).
2. `kiro_kernel` removes the live artifacts **first**, then writes a real preset for every
   detected kernel — including `linux.preset`. Its inline comment already names this hazard;
   the module was correct and is unchanged.
3. `initcpio` runs `mkinitcpio -P`, which built from both presets (`Calamares.log`, 07:59:31:
   `Building image from preset: /etc/mkinitcpio.d/linux.preset`).
4. `kiro_final` then deleted that freshly written preset.

Because `kiro_kernel` has already cleaned up and regenerated by the time `kiro_final` runs, the
entry could only ever delete a legitimate file. `kiro_kernel` returns an error tuple when no
kernel is found, which aborts the install, so no safety-net path needs it — hence a deletion
rather than a new conditional.

Note on diagnosis: a bare-metal box appeared to pass this check, but its `linux.preset` was the
588-byte **stock Arch** file with an mtime *after* Calamares' deletion — Arch's
`90-mkinitcpio-install.hook` had regenerated it during a later kernel-touching transaction. The
defect was present there too; it had simply self-healed.

`etc/mkinitcpio.d/kiro` is still removed by `kiro_kernel` — no kernel is ever named `kiro`.

### Files Modified

- `usr/lib/calamares/modules/kiro_final/main.py`

---

## 2026.08.23

### Sidebar current-step colours restored (pre-3.4 branding keys renamed)

**What Changed**

The two branding keys that colour the *selected* step in the installer sidebar were still using
the names Calamares used before 3.4, so Calamares 3.4.2 did not recognise them and silently
dropped both colours. Every install logged:

```
WARNING: Unknown branding *style* entry "SidebarSelect"
WARNING:     ..  Unknown branding *style* entry "SidebarTextHighlight"
```

and the current step in the sidebar fell back to the application palette instead of the intended
cyan-on-white treatment. Renaming the keys makes the branding take effect again.

Found by `/kiro-check` against a real-metal install (Calamares.log lines 17-18), not by reading
source — the keys were syntactically fine and only the runtime warning exposed them.

**Technical Details**

- `SidebarTextHighlight` → `SidebarBackgroundCurrent` (keeps `#0EA5E9`) and `SidebarSelect` →
  `SidebarTextCurrent` (keeps `#FFFFFF`). Values are unchanged; only the key names move.
- The mapping is not guesswork: `Branding.h` declares exactly four `StyleEntry` values
  (`SidebarBackground`, `SidebarText`, `SidebarTextCurrent`, `SidebarBackgroundCurrent`), and
  `ProgressTreeDelegate.cpp` uses `SidebarTextCurrent` as the pen and `SidebarBackgroundCurrent`
  as the fill — so the cyan belongs on the background key and the white on the text key.
- `sidebar: widget` is in use, which is the code path `ProgressTreeDelegate` drives, so the fix
  applies to the shipped layout rather than only to a QML sidebar.
- The explanatory comment block above the `style:` section was rewritten to use the real key
  names (it had documented the dead ones) and now records that 3.4 renamed them.

**Files Modified**

- `etc/calamares/branding/kiro/branding.desc`

---

## 2026.08.22

### Hostname template reverted to the Calamares default

**What Changed**

The `hostname.template` key added earlier today is removed again, so Calamares falls back to its
built-in default `${first}-${product}` — the behaviour that shipped in every previous ISO.

The key was first set to `kiro-${cpu}`, which reads as if it names the processor but does not:
Calamares expands `${cpu}` to `QSysInfo::currentCpuArchitecture()` — the *architecture* — cleaned
to `x8664`, so every x86_64 machine on earth would have been offered the identical hostname
`kiro-x8664`. Switching to `${product}` was no better in practice: `guessProductName()` reads
`/sys/devices/virtual/dmi/id/product_name`, and most desktop boards ship the placeholder string
`System Product Name`, which cleans up to `kiro-systemproductname`.

Neither variant beat the stock default, so the key is gone rather than replaced. Removing it is
also the smaller surface: one less setting that has to stay correct against upstream.

**Technical Details**

- `etc/calamares/modules/users.conf` — the `template:` line under `hostname:` is deleted. The
  other two changes from this morning stay: `forbidden_names` is still the expanded
  `[ localhost, localhost.localdomain, local ]`, and the system-account `forbidden_names` list
  under `user:` is untouched.
- `${product2}` was considered and rejected — it is `QSysInfo::prettyProductName()`, the OS name,
  not the hardware.

**Files Modified**
- `etc/calamares/modules/users.conf`

---

## 2026.08.18

### Slideshow — correct the desktop count (13 → 30)
- **`etc/calamares/branding/kiro/show.qml`** — the ATT slide now reads
  "Swap between 30 desktops on demand." and the Desktop slide reads
  "30 desktops — 6 full DEs, 9 tilers, 15 Wayland sessions — on demand from ATT."
- **Why:** the old "13 desktops — 7 tilers, 6 full DEs" line predated both the
  two extra X11 tilers and ATT's whole Wayland tab. ATT ships two independent
  lists: `desktopr.py` (15 = 9 tilers + 6 full DEs) and `wayland.py`
  (15 sessions, all `ready`, served from `nemesis_repo`), so the real figure a
  stock Kiro install can reach is 30.

---

## 2026.08.15

### `kiro_bootloader` — surface `bootctl install` failures instead of crashing on `loader.conf`
- **`usr/lib/calamares/modules/kiro_bootloader/main.py`** — `install_systemd_boot()`
  now runs `bootctl install` through `subprocess.run(capture_output=True, text=True)`
  instead of `subprocess.call()`, warns with the exit code and stderr when it fails,
  and logs its stdout. A non-zero exit is deliberately **not** fatal on its own:
  new `systemd_boot_is_installed()` checks the ESP for `loader/` and an `.efi` under
  `EFI/systemd/`, and only when that postcondition fails is a
  `subprocess.CalledProcessError` raised. `create_loader()` additionally creates the
  `loader/` directory with `os.makedirs(..., exist_ok=True)` before writing
  `loader.conf`.
- **Why:** a real-hardware install (Intel, NVMe, systemd-boot, ESP on
  `/dev/nvme0n1p5` mounted at `/boot/efi`) failed at job 38/41 with
  `FileNotFoundError: '<root>/boot/efi/loader/loader.conf'`. `bootctl install`
  creates that directory, so it had clearly failed — but its exit code was
  discarded and its output went to Calamares' stdout rather than the log, so the
  real cause appeared nowhere in the 3766-line install log. The installer then
  ran on for two more `kernel-install` invocations before dying on an unrelated
  traceback. The failure is now reported at the point it happens and lands in the
  existing `subprocess.CalledProcessError` handler in `run()`, which shows the
  command, the exit code and the captured output to the user.
- **Why gate on the postcondition rather than the exit code:** `bootctl install`
  writes the ESP layout and *then* updates EFI variables, and can fail the second
  having completed the first (read-only efivarfs, quirky firmware, VMs). Those
  installs are bootable and used to succeed; failing them on exit code alone would
  have been a regression. Checking what bootctl actually left on the ESP keeps the
  new diagnostics without changing which installs pass.
- **Note:** this converts a misleading traceback into a named cause — it does not
  by itself repair the underlying `bootctl` failure, which is still unidentified.
- Fixed the pre-existing `aditional` → `additional` typo in a debug string
  (codespell).

### `kiro_ucode` — never downgrade microcode already present in the target
- **`usr/lib/calamares/modules/kiro_ucode/main.py`** — added
  `installed_version_in_target()` and `target_has_newer_or_equal()`, which compare
  the bundled package version against what the target already has using `vercmp`
  in the target env. `install_ucode_package()` skips the `pacman -U` when the
  installed version is equal or newer. `find_package_file()` now returns
  `max(files)` instead of an arbitrary `glob` result.
- **Why:** the same install log shows
  `warning: downgrading package intel-ucode (20260812-1 => 20260512-1)` — the ISO
  airootfs already ships current microcode, and the copy bundled in
  `/etc/calamares/packages` is three months older, so every Intel install was
  rolled back to May microcode. The guard makes an ageing bundle inert instead of
  destructive, which is durable in a way that periodically refreshing the blobs is
  not.
- **Still stale (now harmless):** `intel-ucode-20260512-1`,
  `amd-ucode-20260622-1` in `etc/calamares/packages/`.

---

## 2026.06.30

### `kiro_ucode` — bound the detection subprocesses with timeouts (install-hang fix)
- **`usr/lib/calamares/modules/kiro_ucode/main.py`** — added `timeout=` to the two
  detection calls that previously had none: `_detect_target_virt()`'s
  `chroot <target> systemd-detect-virt` (30s) and `detect_cpu_vendor()`'s
  `hwinfo --cpu` probe (60s, switched from `subprocess.getoutput` to a bounded
  `subprocess.run`). On timeout each falls back to its safe default — `"none"`
  (treat as bare metal) and `None` (skip microcode) respectively.
- **Why:** an install was observed wedged indefinitely at this module
  ("Execute CPU microcode configuration", 91%) in a KVM guest — ~1% vCPU, **zero
  disk I/O** for 12+ minutes. Zero disk writes means it never reached `pacman -U`,
  so it was stuck in detection. Both detection calls had no timeout, so a single
  wedged probe could freeze the entire installer with no recovery. The bounded
  fallbacks degrade to "do a little harmless extra work" instead of hanging forever.
- The `pacman -U`/`-R` paths (via `target_env_call`) are unchanged — they were not
  the offender (no disk activity), and the libcalamares chroot helpers don't accept
  a timeout. Bare-metal behaviour is unchanged in the normal (fast) case.
- Kept in lockstep with the production `kiro-calamares-config` copy (identical file).

## 2026.06.26

### Default shell for the installed user: bash → fish
- **`etc/calamares/modules/users.conf`** line 33: `user.shell` changed from `/bin/bash` to
  `/bin/fish`. Calamares' standard `users` module passes this to `useradd -s`, so the human
  user created during install gets fish as their login shell.
- **Why:** make fish Kiro's default interactive shell out of the box. `kiro-fish-config` ships
  the matching `config.fish` into `/etc/skel/.config/fish/` and `depends=('fish')`, so config +
  binary are guaranteed present — full parity with the bash/zsh setup, no regression.
  `.bashrc`/`.zshrc` stay in skel so `tobash`/`tozsh` revert in one command. Root stays on bash.
- The `kiro_final` route (`chsh` after install) was rejected as the wrong layer — `users.conf`
  is the canonical knob. The `kiro_displaymanager` `useradd -s /bin/bash` (greeter system
  account) is intentionally left as-is; it is not the human user.
- **Paired with** the live-session half in **`kiro-iso-next`** (`airootfs/etc/passwd` liveuser →
  `/bin/fish`). Decision record: `KIRO-PROJECTS/kiro-iso/bash-to-fish-conversion.md`.

## 2026.06.24

### Propagate the chosen keyboard layout to Plasma Wayland (AZERTY fix)
- `kiro_final` now writes `XKBLAYOUT=` (+ `XKBMODEL`/`XKBVARIANT`) into the target's
  `/etc/vconsole.conf`, mirrored from the `Option "XkbLayout"` Calamares wrote to
  `/etc/X11/xorg.conf.d/00-keyboard.conf`. New `configure_x11_keymap()` helper, called as
  step 6, layout-agnostic (no hardcoding, no GlobalStorage threading).
- **Why:** Kiro Plasma is a **Wayland-only** edition. Calamares writes `KEYMAP=` (console) to
  `vconsole.conf` and the layout to `00-keyboard.conf`, but `systemd-localed` sources its X11
  layout from `vconsole.conf`'s `XKBLAYOUT=` — which was never written. Result: `localectl`
  reported X11 Layout `unset`, and KWin (Wayland) fell back to `us` regardless of the user's
  choice (e.g. Belgian/AZERTY came up QWERTY). Verified on a live VM: setting the layout via
  `localectl` made `localectl status` report it, and a fresh Plasma login then used it.
- **Paired with** `kiro-plasma-system-settings` shipping `/etc/skel/.config/kwinrc`
  `[Wayland] FollowLocale1=true` (KWin must be told to follow `locale1`). Both halves required.
- **Validation gate:** mirror to production `kiro-calamares-config` only after a full `-next`
  install run with a non-US layout confirms AZERTY on the installed desktop.

## 2026.06.21

### Add the installed user to the `i2c` group
- `users.conf` `defaultGroups` now includes `i2c` (mirrors production `kiro-calamares-config`).
- **Why:** on Plasma, `powerdevil` probes external-monitor brightness over DDC/CI (i2c) at session
  startup before `systemd-logind` applies its `uaccess` ACL — losing the race and flooding the journal
  with `EACCES` on `/dev/i2c-*`. Group membership is present from login, so it removes the race and
  enables external-monitor brightness immediately. Harmless on non-Plasma editions (group unused).
- Live ISO intentionally unchanged (its session only runs for the ~15-minute install).

## 2026.06.19

### Restore the GRUB theme to /boot before grub-mkconfig
- `kiro_before` now copies `/usr/share/grub/themes/kiro` →
  `/boot/grub/themes/kiro` in the target (new `install_grub_theme()` step).
- **Why:** the `kiro-grub-theme` package installs to both `/boot/grub/themes/kiro`
  and `/usr/share/grub/themes/kiro`, but `mkarchiso` strips `airootfs/boot` at
  ISO-build time — so the unpacked target only has the `/usr/share` copy. With
  `GRUB_THEME="/boot/grub/themes/kiro/theme.txt"` in `/etc/default/grub`,
  `kiro_bootloader`'s `grub-mkconfig` wrote the theme path into `grub.cfg` but the
  files weren't there → unthemed boot menu. Restoring to `/boot` (not repointing
  `GRUB_THEME` at `/usr/share`, which would break a LUKS root) fixes it.
- Best-effort: guarded on the source dir existing; a missing theme only costs
  branding, never a bootable system. No-op on UEFI/systemd-boot (theme later
  removed by `kiro_final`).

### Files Modified
- `usr/lib/calamares/modules/kiro_before/main.py`

### Remove the GRUB theme on systemd-boot installs
- `kiro_final`'s systemd-boot cleanup (step 9) now also removes
  **`kiro-grub-theme`** and the **`update-grub`** helper, alongside
  `kiro-bootloader-grub-nemesis` and `grub`. Both depend on `grub`, so they are
  listed before it in the single `pacman -R` transaction. On BIOS/GRUB installs
  they stay (update-grub is a useful helper there).
- **Why:** on UEFI installs `kiro_bootloader` lays down systemd-boot, so GRUB and
  its theme are dead weight. `kiro-grub-theme` `depends=('grub')`, so it is
  removed in the same `pacman -R` transaction (dependents before `grub`). Guarded
  by `is_package_installed`; `kiro-grub-theme` now ships in the `kiro-iso-next`
  package list (parity with production), so the removal fires on UEFI/systemd-boot
  installs.

## 2026.06.13

### What Changed
- `qdd-kiro-repo` now appends `[kiro_repo]` with **`SigLevel = Required DatabaseOptional`** instead of `Never`, so a fresh **-next** install enforces signature verification on the Kiro installer repo out of the box — matching the `nemesis_repo` flip in `kiro-iso-next`. Part of the package-signing rollout (Phase A live, Phase B verified; see [signing study](file:///home/erik/.claude/plans/federated-petting-badger.md)).

### Technical Details
- kiro_repo's 6 packages (calamares + kiro-calamares-config + tweak-tool stack and their `-next`/`-nemesis` betas) are signed + published; the target trusts the Kiro key before `qdd-kiro-repo`'s `pacman -Syyu` runs (kiro-keyring is in the rootfs — pre-seeded at build via `prepopulate_keyring`, or installed via the `kiro-system-files` dependency), so enforcement is satisfiable at install time.
- **-next only.** Production (`kiro-calamares-config`) keeps `Never` until the keyring has propagated across the installed fleet.

### Files Modified
- `usr/local/bin/qdd-kiro-repo` — appended `[kiro_repo]` SigLevel `Never → Required DatabaseOptional`

## 2026-06-09 — move displaymanager/bootloader/packages into config + make the display manager desktop-agnostic

**What Changed**
- The three upstream **Python** Calamares modules `displaymanager`, `bootloader`, `packages` now ship from this config repo as **`kiro_displaymanager` / `kiro_bootloader` / `kiro_packages`** (under `usr/lib/calamares/modules/`), alongside the existing `kiro_*` modules. `settings.conf`'s exec sequence calls the new names.
- **Fixed the "Calamares Initialization Failed — modules could not be loaded" error**: each moved `module.desc` still carried its old upstream `name:` (`displaymanager`/`bootloader`/`packages`), but Calamares requires `name:` to equal the folder name (`ModuleManager.cpp:101-102`, `moduleName == currentDir.dirName()`). Set each `name:` to match its `kiro_*` folder.
- Renamed the module configs to match the new module names so each is found at runtime: `displaymanager.conf`/`bootloader.conf`/`packages.conf` → `kiro_displaymanager.conf` / `kiro_bootloader.conf` / `kiro_packages.conf`.
- **`kiro_displaymanager` is now desktop-agnostic.** Removed the hardcoded `defaultDesktopEnvironment: startxfce4 / xfce` from `kiro_displaymanager.conf`. With no hardcode the module auto-detects the installed session via the priority list in `main.py` (full DEs > xfce > window managers). This is what lets a **no-xfce build** (pure Cinnamon, or a WM-only build) set a valid default session and log in — the old hardcode made such an install fail because `startxfce4` wasn't present.
- Added Kiro's own window managers to that priority list (`exec-chadwm`/`chadwm`, `exec-ohmychadwm`/`ohmychadwm`, `leftwm`/`leftwm`) so a WM-only build is detected (upstream Calamares doesn't know them). `awesome`/`bspwm`/`qtile`/`i3` were already in the list.
- Reordered the window-manager block: **`ohmychadwm` first, then the rest alphabetical**. The DE tier and the `xfce` divider are unchanged, so full desktops still win over any WM. Effect: on a **WM-only build that includes ohmychadwm**, the auto-detected login default is **ohmychadwm**; the standard `xfce + ohmychadwm` build still defaults to xfce.
- Lint: fixed two pre-existing ruff issues in the vendored `main.py` (bare `except` → `except Exception`; removed dead `loopcount` in the unused lightdm path).

**Why**
- Goal: move the install logic into the config repo so the `calamares` package trends toward "just the app," and — the immediate driver — own `displaymanager` so it stops forcing xfce and instead picks whatever desktop/WM the edition actually ships.
- The `calamares-next` engine still ships its own dormant `displaymanager`/`bootloader`/`packages` (different dir names) — no file conflict, and the engine does **not** need rebuilding.

**Files Modified**
- `usr/lib/calamares/modules/kiro_displaymanager/{module.desc, main.py}`, `kiro_bootloader/module.desc`, `kiro_packages/module.desc`
- `etc/calamares/modules/kiro_displaymanager.conf` (+ renamed `kiro_bootloader.conf`, `kiro_packages.conf`)
- `etc/calamares/settings.conf` — exec sequence uses the `kiro_*` names

---

## 2026-06-08 — kiro_final: keep `spice-vdagent` only on QEMU/SPICE guests

**What Changed**
- Added **`spice-vdagent`** to the existing **`qemu`** VM-cleanup profile (`packages: ("qemu-guest-agent", "spice-vdagent")`).

**Why**
- `spice-vdagent` (now shipped on the ISO, kiro-iso-next same date) is a QEMU/SPICE clipboard agent — useless on VMware, VirtualBox, and bare metal. SPICE lives only on **qemu/kvm**, which is exactly `qemu-guest-agent`'s lifecycle, so it folds into the `qemu` profile: **kept on kvm/qemu, stripped on bare-metal / VirtualBox / VMware**. No `disable_services`/`orphan_symlinks` needed for it — `spice-vdagentd.service`/`.socket` are `static` (no enable-symlink ever created), so `pacman -Rns` removing the package cleans the units + `/etc/xdg/autostart/spice-vdagent.desktop`.

**Files Modified**
- `usr/lib/calamares/modules/kiro_final/main.py` — `spice-vdagent` added to the `qemu` cleanup profile.

## 2026-06-08 — kiro_final: remove the GRUB boot-safety hooks alongside grub on systemd-boot

**What Changed**
- `kiro_final`'s bootloader-cleanup branch (the `systemd-boot detected → remove GRUB` path) now removes **`kiro-bootloader-grub-nemesis`** together with `grub`, in a single `pacman -R` transaction (hook package listed first).

**Why**
- `kiro-bootloader-grub-nemesis` (new, bundled in `kiro-iso-next`'s `packages.x86_64`) ships the pacman hooks that re-run `grub-install`/`grub-mkconfig` to keep GRUB systems bootable across upgrades. It must follow grub's exact lifecycle: present on every install, then stripped on systemd-boot installs so the UEFI/systemd-boot majority carry neither grub nor its hooks.
- The package `depends=('grub')`, so it **cannot** be left behind when grub is removed — `pacman -R grub` would fail the dependency. Removing both in one transaction (with the dependent package first) handles this cleanly. The removal is wrapped in the existing `try/except` and uses `is_package_installed` guards, so it is a no-op if either package is already absent.

**Files Modified**
- `usr/lib/calamares/modules/kiro_final/main.py` — bootloader branch removes `kiro-bootloader-grub-nemesis` + `grub` together.

---

## 2026-06-07 — chwd: trusted-CDN mirror refresh on the online install path

**What Changed**
- `chwd/main.py` now refreshes the package mirrors **before** running `chwd --autoconfigure`. New `_refresh_driver_mirrors()` (with helper `_ensure_cdn_first()`): for the chroot's `cachyos-mirrorlist` and `chaotic-mirrorlist`, it prepends a trusted geo-CDN `Server` line if not already present, then runs `arch-chroot … pacman -Sy` (180s timeout). Both steps are best-effort — any failure logs a warning and the install continues.
- **Greppable mirror-refresh log block.** `_refresh_driver_mirrors()` now wraps its work in a `chwd: ──────── mirror refresh ────────` … `chwd: ─────────────────────────────────` banner and logs each step: per mirrorlist `chwd: led <name> → <host>` (or `… unchanged (already CDN-led or absent)`) and the `pacman -Sy` result (`… OK` / non-fatal exit code). New helper `_mirror_host()`. Previously the CDN-lead was silent and the `-Sy` was a single terse debug line easily confused with `kiro_before`'s own step-5 `pacman -Sy` — the block makes chwd's refresh unmistakable in `Calamares.log`. Log-only, no behaviour change.

**Why**
- `driver=nonfreechwd` is the **only** install path that fetches packages online — the open (`free`) and baked-`nvidia-open-dkms` (`nonfree`) paths install entirely from the ISO. The driver chwd pulls comes mainly from `[cachyos]`, some from `[chaotic-aur]`.
- A fresh chroot's pacman sync DBs predate the ISO build, and `chwd` runs `pacman -S` which does **not** refresh them. Without a `-Sy`, chwd could request a driver version the mirror no longer carries → fail → silent fallback to the open driver. The `-Sy` fixes that; leading both repos with the same geo-CDN servers `build-scripts/host-prep.sh` already trusts makes the fetch reliable. Mirrorlists are **prepended, not replaced**, so the installed system keeps its full chaotic-aur mirror pool for future updates.

**Files Modified**
- `usr/lib/calamares/modules/chwd/main.py`
- `CLAUDE.md` (chwd row + `nonfreechwd` mode note)

---

## 2026-06-07 — Fix `kiro_remove_nvidia` for 390xx/580xx ISOs (install-blocking)

**What Changed**
- `kiro_remove_nvidia/main.py` now discovers the **actually-installed** NVIDIA driver stack and removes those real package names, instead of the hardcoded open-variant list `["nvidia-open-dkms","nvidia-utils","nvidia-settings"]`. New `installed_nvidia_stack()` (via `pacman -Qq`) + pure, testable `nvidia_stack_from_names()` matching `nvidia-*` packages ending in `dkms`/`utils`/`settings` — covers open, 390xx and 580xx.

**Why**
- A 390xx/580xx ISO ships `nvidia-390xx-{dkms,utils,settings}`. The old `pacman -Q nvidia-utils` check **resolved the provide** (`nvidia-390xx-utils`) so removal targeted `nvidia-utils`, which `pacman -Rns` can't resolve → `target not found` → `nvidia-remove-failed` → install aborted. Confirmed from a real Calamares log.

**Files Modified**
- `usr/lib/calamares/modules/kiro_remove_nvidia/main.py`

---

## 2026-06-05 — LUKS2 default + firmware-correct partition table

**What Changed**
- **`partition.conf`**: `luksGeneration: luks1 → luks2`.
- **`partition.conf`**: `defaultPartitionTableType: gpt → ""` (empty) → Calamares auto-picks **gpt on UEFI, msdos on BIOS**.

**Why**
- GRUB 2.14 (Arch `grub 2:2.14-1`) added Argon2i/Argon2id KDF support → GRUB unlocks LUKS2/Argon2id, so luks1-on-grub is no longer needed.
- Empty partition-table is the required companion: hardcoded `gpt` crashes legacy-BIOS GRUB installs (no `bios_grub` partition). Empty gives BIOS an MBR, UEFI a GPT+ESP.
- **Tested here first**: BIOS+grub+luks2 (*worf*) and UEFI+grub+luks2 (*picard*) both booted with GRUB unlocking the LUKS2/Argon2id volume. Then ported to production `kiro-calamares-config`. See the nemesis CTT fork's `GRUB+LUKS2.md`.

---

## 2026-06-03 — systemd initramfs hooks, so the encrypted-boot LUKS prompt is visible

**What Changed**
- **New `etc/calamares/modules/initcpiocfg.conf`** with `useSystemdHook: true` (+ `source: /etc/mkinitcpio.conf`).
- **`settings.conf`**: removed `kiro_plymouth` from the exec sequence (now redundant).
- **Deleted the `usr/lib/calamares/modules/kiro_plymouth/` module dir entirely** — not just unwired. It was redundant with stock `initcpiocfg` *and* buggy: it inserted `plymouth` only after a `udev` hook (`re.sub(r"\budev\b", "udev plymouth", …)`) and silently no-op'd on any `systemd`-based HOOKS line — the precise reason the LUKS prompt stayed text on the systemd-hook installs.

**Why**
- On an encrypted install the LUKS passphrase prompt was **invisible / bare text at boot** (user had to type it blind), on ext4/btrfs alike. The busybox `encrypt` hook prompts through the kiro-logo Plymouth theme's script `DisplayPasswordCallback`, which doesn't render reliably at boot. Switching to the **systemd hooks** (`systemd` + `sd-encrypt`) makes `sd-encrypt` ask via `systemd-ask-password`, which Plymouth's **built-in password agent** renders reliably as a themed prompt — exactly how CachyOS ships Plymouth + encryption (`useSystemdHook: true`, reference: `~/Documents/cachyos-calamares` → `settings.conf` lists `plymouthcfg`).
- The rest cascades automatically in Calamares (verified @ g841b478): `initcpiocfg` itself adds the `plymouth` hook via `detect_plymouth()` **before** the encrypt hook — for both `sd-encrypt` and `encrypt` (so `kiro_plymouth` is redundant), and `bootloader/main.py` detects the systemd HOOKS and writes `rd.luks.uuid=…` instead of `cryptdevice=…`, plus `splash`. One flag, whole chain.
- **Validated on the Kiro-next VM** (hand-patched booted state, not yet a fresh install): with `plymouth` present before `sd-encrypt` in the *booted* initrd, the graphical login card renders correctly. Key gotcha for the build: the booted initrd is the BLS/kernel-install copy in the ESP, NOT the loose `/boot/initramfs-*.img` — see [HQ/RESUME.md](../../../Insync/Kiro/Kiro-HQ/RESUME.md).
- Tradeoff: no busybox emergency recovery shell. **Switches ALL installs to the systemd initramfs** — test encrypted AND plain installs.
- **Beta only** — this is `kiro-calamares-config-next`; production `kiro-calamares-config` is untouched (zero risk to the mainstream ISO) until a passing **fresh encrypted test-install** (confirming `detect_plymouth()` fires, i.e. plymouth is installed in the target before `initcpiocfg` runs). Port to production only after that passes.

---

## 2026-06-03 — qdd-kiro-repo: make adding the Kiro repo idempotent

**What Changed**
- `usr/local/bin/qdd-kiro-repo`: guard the append with `grep -q '^\[kiro_repo\]'` — only add the `[kiro_repo]` section if it isn't already in `/etc/pacman.conf`.

**Why**
- The script did a blind `tee --append`, so running it on a system that already had the repo (it's baked into the ISO `pacman.conf`) wrote a **second** `[kiro_repo]` section. pacman then fails every transaction with *"could not register 'kiro_repo' database (database already registered)."* Seen live on a kiro-iso-next VM. The grep guard makes a duplicate impossible no matter how often it runs. (Personal dev utility — bare style like `dev`, not the full bash template; see TEMPLATE_EXCLUSIONS rationale.)

---

## 2026-06-01 — packages: disable update_db so a failing `pacman -Sy` no longer aborts the install

**What Changed**
- `packages.conf`: `update_db: true` → `false`.

**Why**
- A user (kiro-discussions #10) hit *"Package Manager error — the command pacman returned error code 1 / could not prepare updates"* at ~99% on bare metal, on both NVIDIA boot entries. Traced to the Calamares `packages@choice` module's `update_db: true`: it runs a `pacman -Sy` on **every** install (driver-independent — the `nonfree` path downloads no driver), and with `skip_if_no_internet: false` a failed `-Sy` (no internet, or an unreachable mirror in the live `pacman.conf`) is **fatal**. VMs passed only because NAT gave them internet.
- The module's real work is the `try_remove` of the live-only packages, and `pacman -R` needs no synced DB. DB freshness is already handled best-effort (and non-fatally) by `kiro_before.sync_pacman_databases()`. So disabling `update_db` removes the abort with no real loss.

**Testing**
- Needs a full offline install run (no network in the live session) to confirm the install completes and live packages are still removed. Test in -next, then mirror to production.

**Files Modified**
- `etc/calamares/modules/packages.conf`

## 2026-05-31 — Three NVIDIA driver modes (free / nonfree / nonfreechwd) — mirrored from production

**What Changed**
- Mirrors kiro-calamares-config: `kiro_remove_nvidia` removes the baked NVIDIA packages on `free` **and** `nonfreechwd`; plain `nonfree` keeps `nvidia-open-dkms` untouched. `chwd` runs **only** on `nonfreechwd`.

**Why**
- `nonfree` = chwd-free express lane to the baked `nvidia-open-dkms` (modern Turing+); `nonfreechwd` wipes the baked driver first so chwd installs its detected profile with nothing to conflict (fixes the older-card `470xx`/`390xx` collision).

**Files Modified**
- `usr/lib/calamares/modules/kiro_remove_nvidia/main.py`
- `usr/lib/calamares/modules/chwd/main.py`
- `CLAUDE.md`

## 2026-05-29 — Dark installer: KiroDark Kvantum theme + dark branding

**What Changed**

Made the Calamares installer fully **dark**, matching the Kiro website (navy `#0F172A` background, sky-blue `#0EA5E9` accent) instead of the light-grey default. Root cause of the grey: the installer launched with `-style breeze`, but the `breeze` style was never installed, so Qt fell back to its light default. Fix: a custom **KiroDark** Kvantum theme launched via `-style kvantum` (kvantum is already on the ISO — zero new runtime deps). Branding updated for dark: sidebar selected-step highlight to brand blue with white text, nav-button **hover** text to white (it was an unreadable blue-on-light), combo/list/tree selections to brand blue, and a dark-navy K for the welcome logo + window icon.

**Technical Details**

- **KiroDark** = the ArcDark Kvantum theme with its palette remapped to Kiro (greys → navy, Arc blue `#5294e2` → `#0ea5e9`), forced **opaque** (`translucent_windows=false`, `reduce_window_opacity=0` — translucency bled the wallpaper through dense pages like Summary), and white button text (`[PanelButtonCommand]` `text.normal/focus/press/toggle=#ffffff`). It ships in the ISO at `/root/.config/Kvantum/KiroDark/` (Calamares runs as root via pkexec, so it reads root's config) and is selected by `/root/.config/Kvantum/kvantum.kvconfig` → `theme=KiroDark`.
- **branding.desc**: `SidebarTextHighlight #0EA5E9`, `SidebarSelect #FFFFFF`, `productIcon` + `productWelcome` → `welcome.png` (dark-navy K, blends into the panel — no white box).
- **stylesheet.qss**: accent `#0EA5E9` → `#0284C7`; nav-button `:hover` color → `#FFFFFF` (fixes the blue-on-light mush); list/combo/tree selections → white text on `#0284C7`.
- The previously light panel surfaces (e.g. Summary section headers) are now handled by the dark Qt **style**, not per-widget QSS hacks.
- Validated live on the beta VM via an SSH loop (edit theme → relaunch Calamares as root on `:0` → screenshot).
- `kiro_final` now removes `root/.config/Kvantum` from the target — the KiroDark theme styles the installer (run as root) but is live-only cruft on the installed system.

**Files Modified**
- `etc/calamares/branding/kiro/stylesheet.qss`
- `etc/calamares/branding/kiro/branding.desc`
- `etc/calamares/branding/kiro/welcome.png` (new)
- `usr/lib/calamares/modules/kiro_final/main.py`

**Cross-repo:** `kiro-iso-next` ships the KiroDark theme + `kvantum.kvconfig` under `airootfs/root/.config/Kvantum/` and adds `kvantum` to `packages.x86_64`. The launcher change (drop `calamares-wrapper`; set `cal-kiro.desktop` `Exec` → `calamares_polkit -d -style kvantum`) is handled in the KIRO-PKG-BUILD `calamares-next` source.

## 2026-05-29 — Installer visual refresh: brand-aligned chrome + text slideshow

**What Changed**

Gave the Calamares branding a "shining" pass so the installer chrome matches the brand instead of fighting it, and replaced the slideshow with professional brand text slides. The old slideshow cycled nine static Kiro-website screenshots (near-black slate, vivid sky-blue accent), while the surrounding installer used a medium-grey sidebar (`#353945`) and a muted blue accent (`#58B2D7`) — so the frame and the slides looked like two different products. The chrome now uses the website's own palette (sky `#0EA5E9`/`#38BDF8` accent, slate-900 sidebar), and the slideshow is a custom QML text deck — kicker, headline, gradient divider and a few short feature lines per slide on the slate gradient backdrop — with every line sourced from the website feature list.

**Technical Details**

- **branding.desc** — `SidebarBackground` `#353945` → slate-900 `#0F172A`; `SidebarText` → slate-200 `#E2E8F0`. Only the two proven keys were touched (selected-step highlight still falls back to the app palette).
- **stylesheet.qss** — every flat `#58B2D7` (selections, tooltip, progress chunk, scrollbar handle, combo/tree/list highlights) → brand `#0EA5E9` (accent-500, good contrast with white text); the three nav-button `:hover` states use the brighter `#38BDF8` (accent-400). `#sidebarMenuApp` background matched to `#0F172A`; the jarring light `#efefef` scrollbar track darkened to slate-800 `#1E293B`.
- **show.qml / show-backup.qml** — rewritten from a 9-image screenshot loop to a text slideshow: a `z: -1` slate gradient backdrop (`#020617`→`#0F172A`), two inline QML components (`KiroTitleSlide`, `KiroSlide`) for a DRY layout, and 7 slides (title → Pure Arch / Software / Performance / Desktop / Security → "Enjoy Kiro"). Headlines `#F1F5F9`, sky kicker `#38BDF8`, slate body `#CBD5E1`, blue→green gradient dividers, opacity fade-in per slide, 6.5 s auto-advance. No author byline (the website's "creator of ArcoLinux" is stale vs. the current "creator of Kiro"). The `01–12cal.jpg` screenshots are now unused by the QML.
- Rendered and verified on the dev box via the locally-built Calamares fork — see `~/.bin/kiro-calamares-preview.sh`.

**Files Modified**
- `etc/calamares/branding/kiro/branding.desc`
- `etc/calamares/branding/kiro/stylesheet.qss`
- `etc/calamares/branding/kiro/show.qml`
- `etc/calamares/branding/kiro/show-backup.qml`

**Addendum — marketing pass: slide deck expanded 7 → 16, plain-language rewrite**

Did a marketeer pass over the deck: positioning and app slides added, all copy verified against the repo (no invented features — encryption is *not* claimed; partition.conf has `enableLuksAutomatedPartitioning: false`).

- New slides: "Arch Linux, with a teacher in the box" (open/teachable), "Use Kiro today, master Linux for life." (learn & grow), per-app slides for **ATT** (*"Your Arch, one click at a time."*), **alacritty-tweak-tool** (*"Point, click, done. Your terminal, dialled in."*), **Archlinux-logout** (*"Go out in style."*), **Hardware** (*"Detects your hardware. Sorts the rest."* — microcode/NVIDIA/VM-cleanup), **Design** (*"Eye candy, out of the box."*), **Rollback** (*"Break something? Roll back in minutes."* — Timeshift), and "Stuck? There's already a video for that."
- **Performance** slide rewritten from kernel jargon (linux-cachyos, BBR, zram, ananicy-cpp) to plain benefits ("Faster boot, snappier apps, smoother under heavy load").
- De-duplicated: moved Timeshift off the Security slide into its own Rollback slide; dropped the "themed/no ricing" line from Desktop now that Design owns it.
- Removed the unreferenced `show-backup.qml` (branding.desc uses only `show.qml`).

---

## 2026-05-29 — `[cachyos]` repo disabled by default on the installed system

**What Changed**

`kiro_final` now comments out the `[cachyos]` repo (header + its `Include` line) in the target `/etc/pacman.conf` at the end of the install. cachyos stays **enabled during** the install (chwd pulls its driver packages from it) and is only disabled afterward; keyring + mirrorlist remain installed, so a user re-enables it by uncommenting the two lines.

Rationale: keeps `pacman -Syu` from silently swapping base packages for cachyos-optimized rebuilds. Safe for the default kernel because `chaotic-aur` stays enabled and carries `linux-cachyos`/`-headers`. (If `chaotic-aur` is ever dropped, revisit — cachyos would become the sole source for `linux-cachyos`.)

**Technical Details**

- [usr/lib/calamares/modules/kiro_final/main.py](usr/lib/calamares/modules/kiro_final/main.py) — new private `_disable_repo(target_root, repo)` helper (idempotent; comments header + body until a blank line or next `[section]`), called for `cachyos` after the tuned pin and before bootloader config — well after chwd in the exec sequence.
- chwd skip-marker text updated to tell users to uncomment `[cachyos]` if a driver package can't be found.
- Identical to the change mirrored into production [kiro-calamares-config](../kiro-calamares-config/CHANGELOG.md) the same date (kiro_final differs only in its own self-removal package name).

**Files Modified**
- `usr/lib/calamares/modules/kiro_final/main.py`
- `usr/lib/calamares/modules/chwd/main.py`

## 2026-05-29 — chwd failure is now non-fatal (install no longer aborts)

**What Changed**

On a laptop install, `chwd --autoconfigure` selected a driver profile whose package set included a package that none of the configured target repos carried. pacman aborted the transaction, the chwd module returned a `(error_title, error_description)` tuple, and Calamares **aborted the whole installation** — leaving the user with no installed system over a missing driver package.

The chwd module now treats a chwd failure as **non-fatal**. When `chwd --autoconfigure` exits non-zero, the module logs a `libcalamares.utils.warning`, writes a breadcrumb to `/var/log/kiro-chwd-skipped.log` on the target, and returns `None` so the install completes on the open driver (nouveau/mesa, already in the ISO). Safe because pacman transactions are atomic (a missing target installs nothing) and chwd's own `pre_remove` hook removes any mkinitcpio drop-ins it had written, so a failed run leaves no half-configured state.

This change is identical to the one mirrored into production [kiro-calamares-config](../kiro-calamares-config/CHANGELOG.md) on the same date (the chwd `main.py` is byte-identical across both trees).

**Technical Details**

- [usr/lib/calamares/modules/chwd/main.py](usr/lib/calamares/modules/chwd/main.py) — `run()` no longer returns the error tuple from `run_in_host`; on failure it warns, calls the new private `_record_skip(root_mount_point, detail)` helper, sets progress to 1.0, and returns `None`.
- `_record_skip` writes `/var/log/kiro-chwd-skipped.log` (reason + retry hint) into the chroot; an `OSError` while writing is itself non-fatal (warn only).
- Surfaced post-install by `kiro-audit`'s new `check_chwd` ([edu-system-files](/home/erik/EDU/edu-system-files/CHANGELOG.md)).

**Files Modified**
- `usr/lib/calamares/modules/chwd/main.py`

## 2026-05-28 — Hardware-aware install via **chwd**: new Calamares module (paired with `kiro-iso-next`)

First step of the install-time driver-selection experiment. The companion change in [kiro-iso-next](../kiro-iso-next/) added `chwd`, `b43-fwcutter`, `broadcom-wl-dkms`, and `hwdetect` to the live ISO. This repo provides the Calamares wiring that actually invokes chwd during install.

### What Changed

**New module: `usr/lib/calamares/modules/chwd/`**

Two-file Python jobmodule pattern, modelled after CachyOS's own `cachyos-calamares/src/modules/chwd/`:

- **[module.desc](usr/lib/calamares/modules/chwd/module.desc)** — five-line descriptor declaring this as a Python `job` module pointing at `main.py`.
- **[main.py](usr/lib/calamares/modules/chwd/main.py)** — runs `arch-chroot $rootMountPoint chwd --autoconfigure` inside the target chroot. chwd then inspects PCI/USB devices, picks the highest-priority matching TOML profile per device class, and installs the right driver bundle (NVIDIA 470xx / 580xx / nvidia-open-dkms / nouveau / AMD / Intel / Broadcom Wi-Fi / hybrid PRIME variants for laptops detected via DMI chassis types 8/9/10/11). Output is piped into the Calamares debug log via `libcalamares.utils.debug` with a `chwd:` prefix for traceability.

The module **honours the existing GRUB-menu `driver=` kernel cmdline**: when `driver=free` is set, `kernel_cmdline()` returns `"free"` and chwd is skipped entirely — `kiro_remove_nvidia` has already removed proprietary NVIDIA at that point, and nouveau ships in the kernel. Only `driver=nonfree` (or no `driver=` at all) triggers chwd's hardware-detection run.

**Settings.conf — chwd added to exec sequence**

[etc/calamares/settings.conf](etc/calamares/settings.conf) line 36: `chwd` inserted between `kiro_remove_nvidia` and `initcpiocfg`. The position matters: DKMS modules that chwd installs need to be in place before `initcpiocfg` writes the mkinitcpio preset and `initcpio` regenerates the initramfs.

### Why

Up to now Kiro's NVIDIA driver was chosen **at build time** in `kiro-iso-next/build-scripts/build-the-iso.sh` (the `nvidia_driver` variable: `open` / `580xx` / `390xx`) — meaning one ISO per generation. chwd flips that around: one ISO ships with `nvidia-open-dkms` as the sensible default (so the live env boots), and the **installed** system gets the right variant based on what chwd actually detects on the user's hardware. Same ISO serves modern Turing+, legacy Maxwell/Pascal, and old Fermi/Kepler boxes — and laptops with hybrid graphics automatically get `nvidia-prime` + `switcheroo-control` because chwd's `.prime` profile matches DMI chassis types 8/9/10/11.

For non-NVIDIA hardware it's purely additive: chwd installs AMD/Intel-specific bits (currently a no-op since those drivers are in-tree), pulls `broadcom-wl-dkms` if it detects the right Broadcom chipset, and applies handheld-specific tweaks if it's somehow installed on a Steam Deck / ROG Ally / Intel MSI Claw.

### Why keep `kiro_remove_nvidia`

The two modules are complementary, not overlapping:

- `kiro_remove_nvidia` — fast path for `driver=free`: removes the baked-in `nvidia-open-dkms` / `nvidia-utils` / `nvidia-settings` so the user gets a pure nouveau install.
- `chwd` — smart path for `driver=nonfree`: looks at the actual GPU and decides which proprietary variant fits.

A future cleanup could fold both into a single module, but that's a separate refactor — for now keeping them split makes the boundary obvious and means the previously-validated `driver=free` path is untouched.

### chwd source

- Upstream: [github.com/CachyOS/chwd](https://github.com/CachyOS/chwd) — Rust, GPL-3.0
- Profiles: TOML files under `/var/lib/chwd/db/pci/` and `db/usb/`, with NVIDIA device-ID allowlists in `/var/lib/chwd/ids/`
- Installed in the live ISO via `nemesis_repo` (Kiro mirrors the upstream PKGBUILD into our own repo to keep the dependency under our control rather than pinning users to `[cachyos]`)

### Validation pre-merge

Source-reviewed the entire chwd profile catalog (priorities, device_id matching, DMI chassis-type gating) before committing. Compared CachyOS's own integration recipe verbatim against this implementation — same Python jobmodule pattern, same `arch-chroot ... chwd --autoconfigure` invocation, same position relative to `unpackfs`/`initcpiocfg`. Smoke-tested `chwd-arch-git` on the dev host: correct Intel GPU detection, correct profile match.

### Pairs With

- [kiro-iso-next](../kiro-iso-next/) — added `chwd`, `b43-fwcutter`, `broadcom-wl-dkms`, and `hwdetect` to `archiso/packages.x86_64` so the live ISO carries everything the module + its installed-system rerun (`sudo chwd -a`) needs.

**Files modified**
- `usr/lib/calamares/modules/chwd/module.desc` (new)
- `usr/lib/calamares/modules/chwd/main.py` (new)
- `etc/calamares/settings.conf` — `chwd` inserted into exec sequence between `kiro_remove_nvidia` and `initcpiocfg`

---

## 2026-05-28 — install-perf bundle synced from production

All four install-time performance optimisations developed and validated in `kiro-calamares-config` on this same date are now mirrored here. None of these is a beta-only experiment — they all passed a full install + first-boot validation on the production VM before sync.

### Changes synced

**`kiro_before/main.py`** — new `CACHE_TRIGGER_DIRS` tuple + new `snapshot_cache_trigger_mtimes()` step; the old `suppress_mkinitcpio_hook()` is generalised into `suppress_pacman_hooks()` driven by a `SUPPRESSED_HOOKS` tuple covering `90-mkinitcpio-install.hook` plus six heavyweight cache-rebuild hooks (`gtk-update-icon-cache`, `update-desktop-database`, `30-update-mime-database`, `fontconfig`, `dconf-update`, `xorg-mkfontscale`). Each is shadowed to `/dev/null` under `/etc/pacman.d/hooks/` for the duration of the install.

**`kiro_final/main.py`** — mirror `SUPPRESSED_HOOKS` tuple; new `CACHE_REBUILD_STEPS` carrying `(description, shell command, trigger dir)` per cache; new `_cache_trigger_changed()` helper that compares each current trigger-dir mtime against the baseline kiro_before snapshotted pre-install and skips no-op rebuilds; the old single-hook restore is replaced with `restore_suppressed_hooks()` looping over the same tuple; new `rebuild_caches_once()` runs each underlying cache command in the chroot exactly once per install, gated on the mtime check. Without the gate, `update-mime-database` alone cost ~8 s; with the gate, it only runs when something actually changed `/usr/share/mime/packages/`.

**`kiro_ucode/main.py`** — added `_detect_target_virt()` and an early-return at the top of `run()` when `systemd-detect-virt` in the target chroot returns anything other than `none`. Microcode install + wrong-vendor removal is pure waste on a VM (hypervisor handles guest microcode); the VM-skip branch saves ~5 s per VM install. Bare metal is unaffected. Also added an `is_installed_in_target()` guard inside `remove_ucode_package()` so the wrong-vendor `pacman -R` is skipped when nothing's installed (~2-3 s saving when applicable).

### Measured impact

On a VirtualBox install: ~10 s of real work removed (~5 s kiro_ucode VM skip + ~5 s skipped cache rebuilds). Wall-clock didn't visibly drop on a single A/B run because unpackfs/partition variance was on the same order, but across runs the saving is consistent. First-boot freshness is preserved: every cache that could be stale gets rebuilt; only verifiably no-op rebuilds are skipped.

### Beta-specific divergence preserved

`kiro_final` still removes `kiro-calamares-config-next` (not `kiro-calamares-config`) as the installer's self-cleanup step. That one-line difference is the only intentional divergence between this repo and production after the sync.

**Files modified**
- `usr/lib/calamares/modules/kiro_before/main.py`
- `usr/lib/calamares/modules/kiro_final/main.py`
- `usr/lib/calamares/modules/kiro_ucode/main.py`

---

## 2026-05-27 — kiro_final: remove the live-only desktop-launcher trust helper

`kiro_final` now removes **`/usr/local/bin/kiro-trust-desktop-launchers`** from the installed system. That helper is a new live-ISO autostart (added in `kiro-iso-next`) that pre-trusts the **Install kiro** desktop launcher so XFCE/Thunar doesn't prompt — useful only on the live session, so it's added to the `paths_to_remove` list. Its autostart entry under `/home/liveuser/.config/autostart/` needs no explicit cleanup: `removeuser` deletes the live user's home earlier in the sequence, so listing it could even error depending on timing.

## 2026-05-27 — kernel-agnostic installer (new `kiro_kernel` module)

### What Changed

- **New `kiro_kernel` module makes the installer independent of the ISO's kernel package.** Previously three places hardcoded `linux-lqx`: the `unpackfs@vmlinuz` job (copied `vmlinuz-linux-lqx` from the live medium), `kiro_before`'s preset rename (`kiro` → `linux-lqx.preset`), and the static `kiro` preset content. A fork that swapped `linux-lqx` for `linux-zen` (or any kernel) in the ISO would get a broken install. `kiro_kernel` now **detects** the kernel from the live boot medium (`/run/archiso/bootmnt/arch/boot/x86_64/vmlinuz-*`), **copies** the image to `/boot/vmlinuz-<kernel>`, **generates** a matching `/etc/mkinitcpio.d/<kernel>.preset`, and **removes** the live-only preset artifacts (`kiro`, `linux.preset`). Result: changing the ISO's kernel needs **zero edits to the calamares config**.
- **`unpackfs@vmlinuz` removed.** Replaced in the exec sequence by `kiro_kernel` (same slot, right after `unpackfs@rootfs`). The `vmlinuz` unpackfs instance and `unpackfs2.conf` are deleted.
- **`kiro_before` no longer renames the mkinitcpio preset.** `move_mkinitcpio_preset()` and its step are removed; preset handling now lives entirely in `kiro_kernel`.
- **Multi-kernel support.** `kiro_kernel` loops over *every* `vmlinuz-*` on the live medium — copying each image and generating a preset for each — so an ISO that ships several kernels (e.g. the build-side selector picking `linux-zen` + `linux-cachyos`) installs all of them. Presets are removed **before** the per-kernel write loop, so when the plain `linux` kernel is installed its legitimate `linux.preset` is regenerated rather than deleted as the archiso artifact. Stores `kiroKernels` (full list) alongside `kiroKernel` (primary, for back-compat).

### Technical Details

- `initcpio.conf` runs `mkinitcpio -P` (all presets). `kiro_kernel` removes `linux.preset` **before** `initcpio` runs (it was previously removed later in `kiro_final`), so exactly one correct preset is processed and one initramfs (`/boot/initramfs-<kernel>.img`) is built. `kiro_final`'s `linux.preset` removal is left as a guarded no-op for safety.
- The detected kernel name is stored in Calamares globalstorage as `kiroKernel` for downstream use / debugging.
- `bootloader.conf` (`kernelPattern: "^vmlinuz.*"`) and the package-provided `/usr/lib/modules/*` kernel dir already make boot-entry generation kernel-agnostic — no change needed there.
- Developed on branch `feature/kernel-agnostic` (restore point: tag `stable-pre-kernel-agnostic`). **Not yet mirrored to production `kiro-calamares-config`** — pending VM validation. Scope is the installer only; making the *ISO itself* boot a different kernel is a separate `kiro-iso` change (boot entries + airootfs presets).

### Files Modified

- [usr/lib/calamares/modules/kiro_kernel/main.py](usr/lib/calamares/modules/kiro_kernel/main.py) (new)
- [usr/lib/calamares/modules/kiro_kernel/module.desc](usr/lib/calamares/modules/kiro_kernel/module.desc) (new)
- [etc/calamares/settings.conf](etc/calamares/settings.conf)
- [usr/lib/calamares/modules/kiro_before/main.py](usr/lib/calamares/modules/kiro_before/main.py)
- [etc/calamares/modules/unpackfs2.conf](etc/calamares/modules/unpackfs2.conf) (deleted)

## 2026-05-26 — cups printing + logrotate.timer enabled on installed system

### What Changed

- **`services-systemd` now enables `cups.socket`.** Printing was off after a fresh install + reboot. The live ISO enabled CUPS via airootfs symlinks, but those are not carried into the installed system, and the Calamares `services-systemd` unit list (ananicy-cpp, tuned, tuned-ppd, firewalld) never enabled cups. Added a `cups.socket` → `enable` → `mandatory: true` entry. Socket activation only — `cups.service` starts on demand when a client opens the print socket, so there is no always-running daemon. Kept in sync with the production `kiro-calamares-config` fix; paired with `kiro-iso-next` trimming its airootfs cups symlinks to socket-only.
- **`services-systemd` now enables `logrotate.timer`** (`mandatory: false`). Caps unbounded growth of file-based logs (`pacman.log`, Xorg/app logs); journald rotates separately via `SystemMaxUse`. `man-db.timer` reviewed and declined (apropos index only, wakeup churn). Mirrors the production `kiro-calamares-config` change.

### Files Modified

- [etc/calamares/modules/services-systemd.conf](etc/calamares/modules/services-systemd.conf)

## 2026-05-26 — README: community framing, dropped "personal"

### What Changed

- **README no longer calls Kiro "my personal choice".** The defaults list (systemboot, ext4, sddm, xfce4 and chadwm, free software) is now introduced as "Kiro ships with opinionated defaults so it works out of the box" — community framing instead of the early single-user wording. Rule codified in [Kiro-HQ/ASSISTANT.md](../../Insync/Kiro/Kiro-HQ/ASSISTANT.md). README only; no installer behaviour changed, no rebuild needed.

## 2026-05-25 — kiro_final: remove live-only do-not-suspend.conf

### What Changed

- **`kiro_final` now removes `/etc/systemd/logind.conf.d/do-not-suspend.conf` on the installed system.** This drop-in (`HandleSuspendKey` / `HandleHibernateKey` / `HandleLidSwitch=ignore`) ships in the airootfs overlay so the live ISO does not suspend mid-install, but it was never cleaned up afterward — it persisted on every installed system and silently disabled suspend / hibernate / lid handling for end users (notably on laptops). Added it to the `paths_to_remove` list alongside the other live-only artifacts. Kept in sync with the production `kiro-calamares-config` fix.

### Technical Details

- One-line addition to `paths_to_remove` in `kiro_final/main.py`, grouped with the existing live-only cleanups (getty autologin, `linux.preset`, `10-archiso.conf`); reuses the existing `remove_path()` helper, so no change to the removal loop.
- Caught by `kiro-check` on an installed Kiro system. `kiro-audit` has no check for this file, so the leak had been passing the audit clean.

### Files Modified

- `usr/lib/calamares/modules/kiro_final/main.py`
- `CHANGELOG.md`

## 2026-05-22 — Silence "No config file" warnings for kiro_* modules

### What Changed

Added `noconfig: true` to the `module.desc` of all four custom Python modules: `kiro_before`, `kiro_final`, `kiro_remove_nvidia`, `kiro_ucode`. Mirrored from the same fix in `kiro-calamares-config` (production) — kept in sync so beta installs stay quiet too.

### Why

The fix originated from inspecting `/var/log/Calamares.log` on a production install: Calamares only searches `/etc/calamares/modules/<module>.conf` and `/usr/share/calamares/modules/<module>.conf` for module configs, never inside the module's own code directory. None of the four kiro modules actually reads any module-level config — they only use `libcalamares.globalstorage` and `libcalamares.utils`. The `noconfig: true` flag in `module.desc` ([Descriptor.cpp:96](https://codeberg.org/erikdubois/calamares/src/branch/master/src/libcalamares/modulesystem/Descriptor.cpp#L96), [ModuleManager.cpp:165](https://codeberg.org/erikdubois/calamares/src/branch/master/src/libcalamaresui/modulesystem/ModuleManager.cpp#L165)) tells Calamares to skip the config lookup entirely — the truthful, zero-maintenance fix.

### Technical Details

- `noconfig: true` was appended to each of the four `module.desc` files; the indentation matches the existing keys (the `kiro_ucode` descriptor uses padded alignment, the others do not).
- No dummy `.conf` files existed in `-next` so no deletions were required here (production had four misplaced dummies that were deleted in its companion commit).

### Files Modified

- `usr/lib/calamares/modules/kiro_before/module.desc`
- `usr/lib/calamares/modules/kiro_final/module.desc`
- `usr/lib/calamares/modules/kiro_remove_nvidia/module.desc`
- `usr/lib/calamares/modules/kiro_ucode/module.desc`

---

## 2026-05-19 — Liquorix Kernel Experiment Validated and Promoted to Production

### What Changed

The Liquorix kernel experiment that originated in this repo has been declared stable and fully mirrored to `kiro-calamares-config` (production). Kiro now ships `linux-lqx` as the default installed kernel on both the stable and beta ISO tracks.

### Why

The Liquorix kernel (`linux-lqx`) is a patched Linux kernel targeting desktop responsiveness and low latency. By shipping it as the default, Kiro users get improved desktop performance without any manual post-install steps. The beta track validated the installer pipeline handles `linux-lqx` correctly end-to-end before it went to production.

### Technical Details

Seven files were reviewed for promotion. Four were copied verbatim; one required a package-name correction; two were left unchanged because each repo correctly references its own package name.

**Files promoted to `kiro-calamares-config`:**

- **`unpackfs2.conf`** — updated source from `vmlinuz-linux` to `vmlinuz-linux-lqx` and destination from `/boot/vmlinuz-linux` to `/boot/vmlinuz-linux-lqx`. This is the step that physically copies the kernel binary into the installed target root.
- **`kiro_before/main.py`** — the mkinitcpio preset rename now targets `linux-lqx.preset` instead of `linux.preset`. The preset filename must match the kernel package name so mkinitcpio knows which config to use when generating the initramfs.
- **`kiro_final/main.py`** — two improvements merged: (1) `linux.preset` added to the live-only artifact cleanup list, because the archiso environment ships a `linux.preset` for the live system that would otherwise persist into the installed target and conflict with the `linux-lqx.preset` from the kernel package; (2) self-removal pacman command corrected from `kiro-calamares-config-next` to `kiro-calamares-config` (production package name).
- **`kiro_ucode/main.py`** — new `remove_ucode_package()` method added. Previously, the correct microcode was installed but the wrong one (the other vendor's package) could remain on disk. Now the module installs the matching microcode and explicitly removes the non-matching one, keeping the installed system clean.
- **`displaymanager.conf`** — trailing newline normalised (cosmetic).

**Files left at their production values:**

- **`packages.conf`** — removes `calamares` at the end of install (not `calamares-next`). Each repo removes its own package.
- **`PKGBUILD`** — `pkgname=calamares` in production, `pkgname=calamares-next` in this repo. Not changed.

A post-promotion grep scan of the production repo confirmed no stale `-next` references survived in code or config. Legitimate occurrences (Python `__next__`, `provides=('calamares-next')` virtual package, Calamares config key `hide-back-and-next-during-exec`) were verified as intentional.

### Workflow Corrections Logged

Two standing rules were added to memory this session:

1. Always grep production repo for `-next` after any promotion before committing.
2. The calamares config repo always pairs with its matching ISO repo — `kiro-calamares-config-next` → `kiro-iso-next`, never `kiro-iso`.

### Files Modified

- `etc/calamares/modules/unpackfs2.conf`
- `etc/calamares/modules/displaymanager.conf`
- `usr/lib/calamares/modules/kiro_before/main.py`
- `usr/lib/calamares/modules/kiro_final/main.py`
- `usr/lib/calamares/modules/kiro_ucode/main.py`
- `CHANGELOG.md` (this file)
- `TODO.md` — active items marked done
- `IDEAS.md` — stub created
- `~/.claude/projects/.../memory/` — two new memory files written

---

## 2026-04-26
- **`amd-ucode`** package updated → `20260410-1`

---

## 2026-04-15 — Major Module Rewrite Day

### Python Modules
- **`kiro_before/main.py`** — 40+22+8 lines added across 3 commits; expanded pre-install setup logic
- **`kiro_final/main.py`** — 335+171 lines changed across 2 commits; major post-install logic rewrite
- **`kiro_remove_nvidia/main.py`** — 19+11 lines changed; improved Nvidia removal logic
- **`kiro_ucode/main.py`** — 48 lines added (expanded microcode detection), then 6 lines fixed

### Installer Flow
- **Removed `kiro-postinstall`** script (141 lines) — logic fully absorbed into `kiro_final`
- **Removed `shellprocess-final.conf`** + its `settings.conf` entries — now handled natively
- **Removed `pacman-init.service`** symlink — no longer needed at install time
- **`__pycache__`** binaries removed from repo

### Bundled Microcode
- **`intel-ucode-20260227-1`** added as bundled `.pkg.tar.zst`
- **`amd-ucode-20260309-1`** updated
- **`unpackfs2.conf`** updated to reference new ucode paths

### `up.sh`
- Rewritten from 5 → 60 lines — now handles full build-and-deploy flow

---

## 2026-04-14 — Slideshow Overhaul

- **Removed** 3 branding slides (`02cal`, `03cal`, `04cal`) — large originals
- **Replaced** `show.qml` with `show-backup.qml` (209-line full QML slideshow with transitions)
- **Compressed** remaining slides (`09cal`, `10cal`, `11cal`, `12cal`)

---

## 2026-04-09
- **`pkgbuild/`** — added bootloader module schema, tests, `test.yaml`
- **`branding.desc`** — updated product info
- **`up.sh`** — updated

---

## 2026-04-05
- **Branding slides** `06cal`, `07cal`, `08cal` — re-compressed (significant size reduction)

---

## 2026-01-31
- **`kiro_remove_nvidia/main.py`** — expanded (+24 lines), improved detection logic
- **`unpackfs1/2.conf`** — reordered unpack sequences
- **`settings.conf`** — module order updated

---

## 2026-01-11
- **`PKGBUILD`** — version bump, dependency update
- **`packages/main.py`** — minor fix

---

## 2025-12-21
- **`kiro_remove_nvidia/main.py`** — single-line fix

---

## 2025-11-29
- **Branding slides** `01–08cal` — rotated/replaced (6 slides swapped)

## 2025-11-28
- **`partition.conf`** — updated partition layout settings

---

## 2025-11-26
- **`pkgbuild/bootloader/main.py`** — added (966 lines) — custom bootloader module

---

## 2025-11-08/09 — Module Cleanup

- **Removed `displaymanager` module** from pkgbuild (1053-line `main.py`, schema, tests — all gone)
- **`displaymanager.conf`** added to `modules/` (now uses upstream module)
- **`unpackfs1.conf`** — removed (simplified to single unpack)
- **`settings.conf`** — updated module pipeline

---

## 2025-10-21
- **`PKGBUILD`** — version bump

## 2025-10-09
- **Branding** `01cal`, `05cal`, `08cal` — compressed
- **`up.sh`** — rewritten with deploy logic

---

## 2025-07-16 — Full Slideshow Added

- **Added 11 branding slides** (`01cal` through `12cal`) — complete installer slideshow
- **`show.qml`** — rewritten (134 lines) — proper QML slideshow with timed transitions

---

## 2025-07-07
- **`bootloader.conf`** — updated bootloader settings
- **`partition.conf`** — 2 settings added

## 2025-07-03
- **`PKGBUILD`** — significant refactor
- **`build-calamares`** — renamed from `.sh`, logic updated
- **`up.sh`** — rewritten (30 lines changed)

## 2025-07-01
- **`settings.conf`** — module pipeline reordered

---

## 2025-06-25 — PKGBUILD & Wrapper Cleanup

- **Removed `cal-kiro-debugging.desktop`** — debug launcher gone
- **Added `calamares-wrapper`** — proper launch wrapper (38 lines)
- **`PKGBUILD`** — refactored (25 lines changed)
- **Renamed** `calamares-3.3.14.r25.g95aa33f/` → `pkgbuild/` (cleaner folder name)
- **Removed `ucode` module** from pkgbuild (59-line `main.py` gone — now `kiro_ucode` handles it)

---

## 2025-06-24 — Custom Modules Born

All four `kiro_*` Python modules added:
- **`kiro_before/main.py`** — 122 lines — pre-install setup
- **`kiro_final/main.py`** — 304 lines — post-install finalization
- **`kiro_remove_nvidia/main.py`** — 74 lines — Nvidia driver removal
- **`kiro_ucode/main.py`** — 57 lines — CPU microcode installation
- **`pacman-init.service`** added (keyring init at install time)
- **`settings.conf`** simplified — removed many upstream modules
- Added helper scripts: `add-kiro-repo`, `dev`, `kiro-postinstall` (141 lines), `qdd-kiro-repo`

---

## 2025-06-20
- **`services-systemd.conf`** module added (57 lines) — systemd service enable/disable list

---

## 2025-05-29 — Alternate Config Cleanup

- **Removed** all "alternate settings" files: `settings-advanced-remove.conf`, `settings-beginner-remove.conf`, `settings-advanced-no-nivida-remove.conf`
- **Removed** offline/online shellprocess-before variants
- **Renamed** partition/packages configs to `-remove` suffix (cleanup pass)

---

## 2025-05-28 — ArcoLinux Removal

- **Removed all `arcolinux-*` binaries** from `usr/local/bin/` (21 scripts, ~1100 lines total):
  - `arcolinux-all-cores`, `arcolinux-before`, `arcolinux-displaymanager-check`
  - `arcolinux-nvidia-settings` (304 lines), `arcolinux-graphical-target` (60 lines)
  - `arcolinux-virtual-machine-check` (191 lines), `arcolinux-set-bootloader` (87 lines)
  - `arconet-remove-xfce`, `arcopro-remove-sddm`, `arcopro-remove-xfce`, etc.
- **Removed** bundled bootloader `.pkg.tar.zst` files
- **`pacman-init.service`** removed from systemd wants
- All files moved under `etc/calamares/` (was at root `calamares/`)

---

## 2025-05-17 — Build System Bootstrap

- **PKGBUILD** — multiple iterations finalizing calamares build config
- **`build-calamares`** — rewritten from scratch (35→13 line simplification)
- **`.gitignore`** — binary artifacts excluded

---

## 2025-04-29
- **`settings.conf`** — expanded with advanced/beginner/LUKS config variants
- **`unpackfs1/2.conf`** — dual-unpack setup

---

## 2025-04-27 — Initial Commit

- **Full Calamares config bootstrapped** (55 files, 2026 insertions)
  - Branding: `kiro/` theme with logo, stylesheet, language files, 9 slide images
  - Modules: all standard Calamares modules configured
  - Settings: beginner + advanced installer flows
  - PKGBUILD for custom Calamares build
