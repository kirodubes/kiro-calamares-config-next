# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Role

**BETA / TESTING** — this is the experimental Calamares installer config, paired with `kiro-iso-next`.

| Repo                         | Role                                                     | ISO repo        |
|------------------------------|----------------------------------------------------------|-----------------|
| `kiro-calamares-config`      | **Production** — stable, released to users               | `kiro-iso`      |
| `kiro-calamares-config-next` | **Beta/Testing** — experimental changes under evaluation | `kiro-iso-next` |

Changes here must be tested with a full install run before being mirrored to `kiro-calamares-config`.

**Current experiment:** `packages.conf` `update_db: false` — stop a failing `pacman -Sy` from aborting the install at ~99% (kiro-discussions #10). Needs a full offline install run before mirroring to production.

## Beta Build Workflow

**After making changes here, always follow this order:**

```
1. Push config source:  cd ~/KIRO-ISO-CALAMARES/kiro-calamares-config-next && ./up.sh
2. Build the package:    cd ~/KIRO-PKG-BUILD-CALAMARES/kiro-calamares-config-next && bash build.sh
                         (pulls the just-pushed config, builds via chroot, drops the
                          .pkg.tar.zst into ~/KIRO/kiro_repo/x86_64/)
3. Publish the repo:     cd ~/KIRO/kiro_repo && ./repo.sh && ./up.sh
                         (repo.sh regenerates the pacman db, up.sh pushes to GitHub Pages)
4. Wait 5–10 minutes for kiro_repo (GitHub Pages) to serve the new package
5. Build the ISO:        cd ~/KIRO-ISO-CALAMARES/kiro-iso-next/build-scripts && bash build-the-iso.sh
6. Full install run to validate
```

**Steps 2–3 are mandatory** — `up.sh` here only pushes the config *source* to GitHub. The
Calamares config is repackaged from that GitHub repo by `build.sh` in `KIRO-PKG-BUILD-CALAMARES`, and the
resulting package only reaches the ISO after `kiro_repo` is regenerated and pushed to GitHub Pages.

**Do not build the ISO immediately after step 3** — GitHub Pages needs a few minutes to rebuild.
Building too soon pulls the old Calamares package and your changes won't be in the ISO.

## What This Is

Calamares installer configuration for the Kiro Linux distribution (Arch-based). Contains the full installation pipeline: module configs, custom Python extension modules, branding/QML slideshow, bundled microcode packages, and a custom Calamares PKGBUILD.

Part of the broader Kiro ecosystem:
- **kiro-pkgbuild** — upstream Calamares fork source (PKGBUILD edited there, not here)
- **kiro-iso** — ISO build scripts (sibling repo)
- **kiro-repo** — custom pacman repository at `https://kirodubes.github.io/$repo/$arch`

## Common Commands

```bash
# Commit and push all local changes
./up.sh

# First-time git remote setup (SSH alias git@github.com-edu)
./setup.sh

# Build Calamares (inside pkgbuild dir):
cd etc/calamares/pkgbuild && makepkg -si

# Run tests for the packages module:
cd etc/calamares/pkgbuild/modules/packages/tests && python -m pytest

# Run tests for the bootloader module:
cd etc/calamares/pkgbuild/modules/bootloader/tests && python -m pytest
```

There is no linter configured for this repo. The Python modules in `usr/lib/calamares/modules/` run inside a Calamares chroot at install time — they cannot be run standalone.

`up.sh` does: clean `__pycache__`, verify git remote is configured (runs `setup.sh` if not), `git pull`, then commit + push all changes. **Do not edit `etc/calamares/pkgbuild/PKGBUILD` here** — it must be edited in `~/KIRO-PKG-BUILD-CALAMARES/` and copied manually.

## Installer Pipeline Architecture

**Entry point:** [etc/calamares/settings.conf](etc/calamares/settings.conf) — defines the full execution sequence.

**Show phase** (UI pages shown to user):
`welcome → locale → keyboard → partition → users → summary`

**Exec phase** (automated steps, in order):
```
kiro_ntfscheck → partition → mount
→ unpackfs@rootfs → unpackfs@vmlinuz
→ machineid → locale → keyboard → localecfg
→ luksbootkeyfile → luksopenswaphookcfg
→ fstab → networkcfg
→ kiro_before → kiro_remove_nvidia
→ initcpiocfg → kiro_initcpio_hooks → initcpio → hwclock
→ services-systemd → packages@choice
→ removeuser → users → displaymanager
→ kiro_ucode → grubcfg → bootloader
→ kiro_final → preservefiles → kiro_strip_secrets → umount
```

**Finish phase:** `finished` page.

`unpackfs` and `packages` run as named instances (see `instances:` block in settings.conf): `rootfs` uses `unpackfs1.conf`, `vmlinuz` uses `unpackfs2.conf`, `choice` uses `packages.conf`.

## Custom Python Modules

All four live in [usr/lib/calamares/modules/](usr/lib/calamares/modules/). Each has a `main.py` and `module.desc`.

**Return convention:** all functions return `None` on success or a `(error_title, error_description)` tuple on failure. The `run()` entrypoint aggregates these. Non-fatal errors log via `libcalamares.utils.warning()` and do not abort the install.

| Module               | Position in exec     | Purpose                                                                                                          |
|----------------------|----------------------|------------------------------------------------------------------------------------------------------------------|
| `kiro_before`        | After networkcfg     | Pacman lock wait, keyring init, mkinitcpio preset rename (`kiro` → `linux.preset`), makepkg optimization     |
| `kiro_remove_nvidia` | After kiro_before    | Reads `driver=` kernel param; removes NVIDIA on `free`; on `nonfree` and `nonfreechwd` leaves it (on `nonfreechwd` the `chwd` module decides) |
| `chwd`               | After kiro_remove_nvidia | Runs `kiro-hwd install` (Kiro's NVIDIA picker, replaced CachyOS chwd 2026-11-03; fetched from `[nemesis_repo]` if the ISO lacks it) **only** on `driver=nonfreechwd`; first leads cachyos/chaotic with a trusted geo-CDN mirror + a full `pacman -Syu` (chwd is skipped if that fails, to avoid headers newer than the kernel), then picks the right driver for the detected GPU |
| `kiro_initcpio_hooks`| After initcpiocfg     | Drops the busybox-only `resume` / `openswap` hooks from HOOKS when the initramfs is systemd-based (sd-encrypt + systemd-hibernate-resume do that work); a busybox HOOKS line is left alone |
| `kiro_ucode`         | After displaymanager | Detects CPU (AMD/Intel via hwinfo), installs bundled `.pkg.tar.zst` from `/etc/calamares/packages/`              |
| `kiro_final`         | Before preservefiles | Permissions, skel copy, live-only file cleanup, env config, bootloader cleanup, VM package removal, `broadcom-wl-dkms` removal unless Broadcom Wi-Fi (PCI 14e4, class 0280) is present, self-removal |
| `kiro_strip_secrets` | After preservefiles  | Blanks every non-empty `*password*` / `*passphrase*` string (recursive, incl. `partitions[].luksPassphrase`) in `/var/log/Calamares-install.json`. Calamares only XOR-obscures them and the file stays 0644 on purpose, so the values go and the keys stay. Never fails the install |

### NVIDIA driver modes (`driver=` kernel cmdline)
`kernel_cmdline("driver", default="free")`. Three modes drive `kiro_remove_nvidia` + `chwd` (packages checked: `nvidia-open-dkms`, `nvidia-utils`, `nvidia-settings`):
- **`free`** (default) — `kiro_remove_nvidia` removes the NVIDIA packages; chwd skipped → mesa / open stack.
- **`nonfree`** — both modules skip; the baked `nvidia-open-dkms` is kept untouched (proven express lane for modern Turing+ GPUs).
- **`nonfreechwd`** — `kiro_remove_nvidia` leaves the baked NVIDIA packages alone; the `chwd` module decides once kiro-hwd is in the target (it isn't before: the ISO doesn't ship it, so a dry run in `kiro_remove_nvidia` always failed with exit 127). After the upgrade and the kiro-hwd install it keeps them when `kiro-hwd install --dry-run` lists every one (nvidia-open ISO on a Turing+ card: saves a ~4-minute double DKMS build), else removes them (also on every early exit, so a failed run ends on the open driver), then `kiro-hwd install` installs the driver it picks: nvidia-open (Turing+), 580xx (Maxwell/Pascal/Volta), or nothing for Kepler and older (they stay on nouveau; on a 470xx ISO pick `nonfree` to keep the baked driver) with nothing to conflict. This is the **only online install path** (driver comes mainly from `[cachyos]`, some from `[chaotic-aur]`), so the chwd module first leads both mirrorlists with a trusted geo-CDN server (the same ones `build-scripts/host-prep.sh` uses) and runs a full `pacman -Syu` (keyring first). A bare `-Sy` would let chwd pull `linux-headers` newer than the ISO's kernel, so DKMS builds no driver; if the upgrade fails, chwd is skipped and the install continues on the open driver.

### VM Detection (kiro_final)
Uses `systemd-detect-virt` and removes packages for VMs you are **not** running in. The set-based logic:

| Detected VM           | VMware tools removed? | QEMU agent removed? | VirtualBox utils removed? |
|-----------------------|-----------------------|---------------------|---------------------------|
| `none` (bare metal)   | yes                   | yes                 | yes                       |
| `vmware`              | yes                   | yes                 | yes                       |
| `oracle` (VirtualBox) | yes                   | yes                 | no                        |
| `kvm`                 | yes                   | no                  | yes                       |
| `qemu`                | no                    | no                  | no                        |

## Module Configs

All in [etc/calamares/modules/](etc/calamares/modules/). Key non-obvious settings:

- **partition.conf** — EFI min 2GB, swap as file (no partition), LUKS v2 (grub now unlocks LUKS2/Argon2id via GRUB 2.14), `defaultPartitionTableType` empty so Calamares auto-picks gpt on UEFI / msdos on BIOS, auto-partitioning disabled
- **unpackfs1.conf / unpackfs2.conf** — two separate unpack steps (rootfs + kernel), with different weights (45 vs 5)
- **packages.conf** — removes `calamares`, `mkinitcpio-archiso`, `memtest86+`, `memtest86+-efi` after install; `skip_if_no_internet: false`

## Branding

[etc/calamares/branding/kiro/](etc/calamares/branding/kiro/) — dark theme, 1200×800 window, sidebar widget layout.

**Icons are complete (Erik, 2026-12-11):** no more icons or logos are needed on the slideshow or the installer pages. Don't add or propose new ones unless Erik asks. The images shared by kiro-calamares-config, -next and kirotux-calamares-config are byte-identical (29 files, checked 2026-12-11; kirotux has 5 more for its bootloader page, Limine and the X11 Premium slide): when one changes, copy it to all three.

**Slideshow:** `show.qml` (QML API v2) has picture slides since 2026-12-26 (Erik: "calamares is one way to lead people to Ko-fi"): inline `PictureSlide`, `AppSlide`, `FullSlide` and `ShopCode` (QR code), pictures in `slides/`, plus the older text `KiroSlide`. No `QtQuick.Effects` (invisible without 3D). A new KiroTux edition: add it to `editions` plus its pictures. The **Discover button** (`calamares-sidebar.qml` + `DiscoverWindow.qml`) opens the same slides at any moment; run `lupdate *.qml` over all QML files of the branding folder, never a part. Never a picture with the main dev machine's name in a prompt. Two shows (Erik): the Discover window sets `tour` = all slides in file order; during the install only slides with a `start` number, in that order. Navigate with `go()`/`step()`, never by setting `currentSlide`. Every slide has a `tier` ("free", "paid", "mine") for the tabs at the top; free slides first; "Kiro or KiroTux?" opens the "paid" half, so the green tab lands on it (Erik). The comparison table slide (`tableSlide`) repeats the table of kiroproject.be/kirotux.html, sizes and price included: check it against the page at every ISO round. To add/remove slides, edit the slide blocks in the QML. A `KiroSlide` can carry an optional `logos: [{ name, image }]` row (an empty `name` shows the logo without a caption, for generic icons whose caption would need translating); the Office slide uses `office-libreoffice.png`, `office-onlyoffice.png` and `office-wps.png` (256 px PNGs next to `show.qml`).

**Translations:** Calamares loads only `lang/calamares-<componentName>_<locale>.qm`, here `calamares-kiro_<locale>.qm` (compiled; Calamares locale IDs `it_IT`, `tr_TR`, `pt_BR`, `zh_CN`). The slideshow ships 13 languages (nl de es fr pt_BR ru hu it_IT tr_TR pl ja zh_CN ro) since 2026-11-03, context `show`. After a string change in `show.qml`, run `/usr/lib/qt6/bin/lupdate show.qml -ts lang/calamares-kiro_*.ts` from the branding folder, translate, then `lrelease lang/calamares-kiro_*.ts`; commit both `.ts` and `.qm` (the recipe only copies `etc/`). App names in kickers and the `Kiro`/`KiroTux` names stay plain strings. Calamares retranslates the slideshow on a language change (`Slideshow.cpp`). `kirotux-calamares-config` shares about 70 of these strings, so reuse its translations.

## Microcode Bundling

Pre-downloaded `.pkg.tar.zst` files in [etc/calamares/packages/](etc/calamares/packages/) allow offline microcode installation. The `kiro_ucode` module finds them with `glob` on `/etc/calamares/packages/<vendor>-ucode-*.pkg.tar.zst` and installs via `pacman -U`.

When updating microcode: download the new package into `etc/calamares/packages/`, remove the old `.pkg.tar.zst` and `.sig` files, then commit.

## PKGBUILD Notes

[etc/calamares/pkgbuild/PKGBUILD](etc/calamares/pkgbuild/PKGBUILD) tracks a git snapshot of a Calamares fork on Codeberg (`https://codeberg.org/erikdubois/calamares`). It:
- conflicts with `calamares` and `calamares-git`
- provides `calamares-next`
- applies two patches in `prepare()`: enables config file installation (`"Install configuration files" OFF` → `ON`), increases fstab `desired_size` to 8589MiB (512×1024×1024×16)
- bundles the custom modules from `pkgbuild/modules/` (bootloader + packages overrides copied into the Calamares source tree)

**Do not edit the local PKGBUILD** — edit `~/KIRO-PKG-BUILD-CALAMARES/` instead and copy manually.
