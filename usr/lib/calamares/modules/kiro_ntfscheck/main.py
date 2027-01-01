#!/usr/bin/env python3
"""Calamares job: stop before partitioning when a Windows partition is hibernated (Fast Startup) or not clean.

Runs first in the exec phase, so nothing on the disk has changed yet. ntfsresize itself does not stop it: tested
2026-12-11, it shrinks a volume with a hibernation file without a word (Windows then resumes into a changed disk),
and its --info only reports a volume scheduled for check. ntfs-3g.probe --readwrite sees hibernation (exit 14). Only for the "alongside" and "manual" choices: erase and replace wipe the partition or leave
it alone. Manual checks every NTFS partition except those on removable or USB drives (an unplugged USB disk is often
dirty, and rarely part of the layout) and those the user deletes or formats: the Partitions page lists them in
kiroReleasedWindows (our patch 0024). Idea from MainstreamOS's ntfscheck; our own code.

Also the earliest exec step, so it first runs `btrfs device scan --forget` (idea from BigLinux): the live kernel can
still list btrfs devices of an earlier (failed) install, and a stale entry makes the new mkfs.btrfs or mount pick the
wrong device. Harmless without btrfs, never fatal.

For the same reason it notes the UUID of every filesystem here: kiro_bootloader compares them after partitioning, to
know which systems this installation replaced.
"""

import json
import subprocess

import libcalamares

# ntfs-3g.probe exit codes: 13 corrupt, 14 hibernated (Fast Startup), 15 not unmounted cleanly.
PROBE_REFUSED = (13, 14, 15)
# What ntfsresize --info prints for a volume Windows scheduled for a check (lower case).
REFUSAL_MARKERS = ("hibernat", "unclean", "is dirty", "scheduled for check", "chkdsk")

TEXTS = {
    "en": ("Windows was not shut down completely",
           "Windows on {0} is hibernated or was not shut down completely (Fast Startup), so this partition cannot be "
           "resized or kept safely. Nothing on the disk has been changed. Start Windows, turn off Fast Startup in its "
           "power options, shut down, and run the installer again."),
    "nl": ("Windows is niet volledig afgesloten",
           "Windows op {0} staat in slaapstand of is niet volledig afgesloten (Snel opstarten), daardoor kan deze "
           "partitie niet veilig verkleind of behouden worden. Er is niets op de schijf veranderd. Start Windows, zet "
           "Snel opstarten uit in de energie-instellingen, sluit af en start het installatieprogramma opnieuw."),
    "de": ("Windows wurde nicht vollständig heruntergefahren",
           "Windows auf {0} ist im Ruhezustand oder wurde nicht vollständig heruntergefahren (Schnellstart), daher "
           "kann diese Partition nicht sicher verkleinert oder behalten werden. Auf der Festplatte wurde nichts "
           "geändert. Starte Windows, schalte den Schnellstart in den Energieoptionen aus, fahre herunter und starte "
           "das Installationsprogramm erneut."),
    "es": ("Windows no se apagó por completo",
           "Windows en {0} está hibernado o no se apagó por completo (Inicio rápido), así que esta partición no se "
           "puede reducir ni conservar con seguridad. No se ha cambiado nada en el disco. Inicia Windows, desactiva el "
           "Inicio rápido en las opciones de energía, apaga y vuelve a ejecutar el instalador."),
    "fr": ("Windows n'a pas été complètement arrêté",
           "Windows sur {0} est en veille prolongée ou n'a pas été complètement arrêté (Démarrage rapide) : cette "
           "partition ne peut donc pas être réduite ou conservée sans risque. Rien n'a été modifié sur le disque. "
           "Démarrez Windows, désactivez le Démarrage rapide dans les options d'alimentation, arrêtez l'ordinateur et "
           "relancez l'installateur."),
    "pt_BR": ("O Windows não foi desligado por completo",
              "O Windows em {0} está hibernado ou não foi desligado por completo (Inicialização rápida), então esta "
              "partição não pode ser reduzida nem mantida com segurança. Nada foi alterado no disco. Inicie o "
              "Windows, desative a Inicialização rápida nas opções de energia, desligue e execute o instalador de "
              "novo."),
    "ru": ("Windows не была полностью выключена",
           "Windows на {0} находится в режиме гибернации или не была полностью выключена (быстрый запуск), поэтому "
           "этот раздел нельзя безопасно уменьшить или сохранить. На диске ничего не изменено. Запустите Windows, "
           "отключите быстрый запуск в параметрах электропитания, выключите компьютер и снова запустите установщик."),
    "hu": ("A Windows nem állt le teljesen",
           "A(z) {0} partíción lévő Windows hibernált állapotban van, vagy nem állt le teljesen (gyors rendszerindítás), "
           "ezért ez a partíció nem kicsinyíthető és nem tartható meg biztonságosan. A lemezen semmi sem változott. "
           "Indítsd el a Windowst, kapcsold ki a gyors rendszerindítást az energiagazdálkodási beállításokban, állítsd "
           "le a gépet, és futtasd újra a telepítőt."),
    "it": ("Windows non è stato spento del tutto",
           "Windows su {0} è in ibernazione o non è stato spento del tutto (Avvio rapido), quindi questa partizione non "
           "può essere ridotta o mantenuta in sicurezza. Sul disco non è stato modificato nulla. Avvia Windows, "
           "disattiva l'Avvio rapido nelle opzioni di risparmio energia, spegni e avvia di nuovo il programma di "
           "installazione."),
    "tr": ("Windows tamamen kapatılmamış",
           "{0} üzerindeki Windows hazırda bekletmede veya tamamen kapatılmamış (Hızlı başlatma), bu yüzden bu bölüm "
           "güvenle küçültülemez veya korunamaz. Diskte hiçbir şey değiştirilmedi. Windows'u başlat, güç "
           "seçeneklerinde Hızlı başlatmayı kapat, bilgisayarı kapat ve kurulum programını yeniden çalıştır."),
    "pl": ("Windows nie został całkowicie zamknięty",
           "Windows na {0} jest w stanie hibernacji lub nie został całkowicie zamknięty (szybkie uruchamianie), więc "
           "tej partycji nie można bezpiecznie zmniejszyć ani zachować. Na dysku nic nie zmieniono. Uruchom Windows, "
           "wyłącz szybkie uruchamianie w opcjach zasilania, wyłącz komputer i uruchom instalator ponownie."),
    "ja": ("Windows が完全にシャットダウンされていません",
           "{0} の Windows は休止状態か、完全にシャットダウンされていません（高速スタートアップ）。そのため、このパーティションを"
           "安全に縮小・保持できません。ディスクには何も変更されていません。Windows を起動し、電源オプションで高速スタートアップを"
           "オフにしてシャットダウンし、インストーラーをもう一度実行してください。"),
    "zh_CN": ("Windows 未完全关机",
              "{0} 上的 Windows 处于休眠状态或未完全关机（快速启动），因此无法安全地缩小或保留此分区。磁盘上没有做任何更改。"
              "请启动 Windows，在电源选项中关闭快速启动，关机后重新运行安装程序。"),
    "ro": ("Windows nu a fost oprit complet",
           "Windows de pe {0} este în hibernare sau nu a fost oprit complet (Pornire rapidă), așa că această partiție "
           "nu poate fi micșorată sau păstrată în siguranță. Nu s-a modificat nimic pe disc. Pornește Windows, "
           "dezactivează Pornirea rapidă din opțiunile de alimentare, oprește calculatorul și rulează din nou "
           "programul de instalare."),
}


PRETTY = {
    "en": "Checking Windows partitions",
    "nl": "Windows-partities controleren",
    "de": "Windows-Partitionen werden geprüft",
    "es": "Comprobando las particiones de Windows",
    "fr": "Vérification des partitions Windows",
    "pt_BR": "Verificando as partições do Windows",
    "ru": "Проверка разделов Windows",
    "hu": "Windows-partíciók ellenőrzése",
    "it": "Controllo delle partizioni di Windows",
    "tr": "Windows bölümleri denetleniyor",
    "pl": "Sprawdzanie partycji Windows",
    "ja": "Windows パーティションを確認しています",
    "zh_CN": "正在检查 Windows 分区",
    "ro": "Se verifică partițiile Windows",
}


def pretty_name():
    return _pick(PRETTY)


def _pick(table):
    for lang in libcalamares.utils.gettext_languages():
        for key in (lang.split(".")[0], lang.split("_")[0]):
            if key in table:
                return table[key]
    return table["en"]


def _texts():
    return _pick(TEXTS)


def _ntfs_partitions(skip_removable):
    try:
        out = subprocess.run(["lsblk", "-J", "-p", "-o", "NAME,FSTYPE,RM,HOTPLUG,TRAN"],
                             capture_output=True, text=True, timeout=30, check=True).stdout
        disks = json.loads(out).get("blockdevices", [])
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        libcalamares.utils.warning(f"kiro_ntfscheck: lsblk failed, no check: {e}")
        return []
    found = []
    for disk in disks:
        # rm, hotplug and tran are set on the disk, not on its partitions.
        if skip_removable and (disk.get("rm") or disk.get("hotplug") or disk.get("tran") == "usb"):
            continue
        for part in disk.get("children") or []:
            if (part.get("fstype") or "").lower() in ("ntfs", "ntfs3"):
                found.append(part["name"])
    return found


def _refused(device):
    try:
        probe = subprocess.run(["ntfs-3g.probe", "--readwrite", device], capture_output=True, text=True, timeout=60)
        if probe.returncode in PROBE_REFUSED:
            libcalamares.utils.debug(f"kiro_ntfscheck: ntfs-3g.probe {device}: exit {probe.returncode}")
            return True
        # A clean volume is scanned in full, which can take a while on a big disk.
        info = subprocess.run(["ntfsresize", "--info", "--no-action", device],
                              capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"kiro_ntfscheck: could not check {device}: {e}")
        return False
    output = (info.stdout + info.stderr).lower()
    return any(marker in output for marker in REFUSAL_MARKERS)


def _forget_btrfs_devices():
    try:
        result = subprocess.run(["btrfs", "device", "scan", "--forget"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"kiro_ntfscheck: btrfs device scan --forget failed: {e}")
        return
    # Without the btrfs module loaded /dev/btrfs-control is missing: nothing to forget, so only a debug line.
    if result.returncode != 0:
        libcalamares.utils.debug(f"kiro_ntfscheck: btrfs device scan --forget exit {result.returncode}: "
                                 f"{result.stderr.strip()}")


def _remember_filesystems():
    """Store the UUIDs from before partitioning in GlobalStorage; kiro_bootloader reads them. Never fatal."""
    try:
        out = subprocess.run(["lsblk", "-rno", "UUID"], capture_output=True, text=True, check=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError) as e:
        libcalamares.utils.warning(f"kiro_ntfscheck: filesystems not noted: {e}")
        return
    libcalamares.globalstorage.insert("kiroFilesystemsBefore", sorted(set(out.lower().split())))


def run():
    _forget_btrfs_devices()
    _remember_filesystems()
    choice = (libcalamares.globalstorage.value("partitionChoices") or {}).get("install")
    if choice not in ("alongside", "manual"):
        libcalamares.utils.debug(f"kiro_ntfscheck: install choice '{choice}', nothing to check")
        return None
    released = (libcalamares.globalstorage.value("kiroReleasedWindows") or []) if choice == "manual" else []
    for device in _ntfs_partitions(skip_removable=choice == "manual"):
        if device in released:
            libcalamares.utils.debug(f"kiro_ntfscheck: {device} is deleted or formatted in the manual layout")
            continue
        if _refused(device):
            libcalamares.utils.warning(f"kiro_ntfscheck: {device} is hibernated or dirty, install stopped ({choice})")
            title, body = _texts()
            return title, body.format(device)
        libcalamares.utils.debug(f"kiro_ntfscheck: {device} is clean")
    return None
