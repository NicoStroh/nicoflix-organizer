
import os
import shutil
import logging
import subprocess
import re
import platform

from pathlib import Path


# --------------------------------------------------
# KONFIGURATION
# --------------------------------------------------

DOWNLOAD_DIR = Path(os.getenv(
    "DOWNLOAD_DIR", "/Volumes/Festplatte/downloads/complete"
))

MOVIES_DIR = Path(os.getenv(
    "MOVIES_DIR", "/Volumes/Festplatte/media/movies"
))

SERIES_DIR = Path(os.getenv(
    "SERIES_DIR", "/Volumes/Festplatte/media/series"
))

CLEANUP_PATH = os.getenv(
    "CLEANUP_PATH", "/Volumes/Festplatte"
)

OS = os.getenv(
    "OS", "Linux"
)


logger = logging.getLogger("media-organizer")


# --------------------------------------------------
# ZIELBESTIMMUNG
# --------------------------------------------------

def determine_destination(directory: Path):

    name = directory.name

    match = re.search(
        r'(?:^|[._\s-])S(0[1-9]|[1-9]\d)(?=$|[._\s-])',
        name,
        re.IGNORECASE
    )

    # FILM
    if not match:

        destination_path = MOVIES_DIR / name

        logger.info(
            f"Film erkannt. Ziel: {destination_path}"
        )

        return destination_path

    # SERIE
    series_name = name[:match.start()].strip(
        "._- "
    ).replace(".", " ")

    if not series_name:
        logger.warning(
            f"Serienname konnte nicht ermittelt werden: {name}"
        )
        return None

    season_number = match.group(1)
    season = f"Season {season_number}"

    destination_path = (
        SERIES_DIR /
        series_name /
        season
    )

    logger.info(f"Serie erkannt: {series_name}")
    logger.info(f"Staffel erkannt: {season}")
    logger.info(f"Ziel: {destination_path}")

    return destination_path


# --------------------------------------------------
# VERZEICHNIS VERSCHIEBEN
# --------------------------------------------------

def move_directory(source: Path):

    destination = determine_destination(source)

    if destination is None:
        logger.warning("Kein Ziel gefunden.")
        return False

    if destination.exists():
        logger.warning(
            f"Ziel existiert bereits: {destination}"
        )
        return False

    try:

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.move(
            str(source),
            str(destination)
        )

        logger.info(
            f"Verzeichnis verschoben: {source} -> {destination}"
        )

        return True

    except Exception:

        logger.exception(
            f"Fehler beim Verschieben von {source}"
        )

        return False


# --------------------------------------------------
# METADATEN BEREINIGEN
# --------------------------------------------------

def cleanup_metadata():

    if OS != "macOS":
        logger.info(
            "Keine Metadaten-Bereinigung erforderlich."
        )
        return

    logger.info(
        f"Bereinige AppleDouble-Dateien: {CLEANUP_PATH}"
    )

    if not Path(CLEANUP_PATH).exists():
        logger.warning(
            "Cleanup-Verzeichnis nicht gefunden."
        )
        return

    try:

        result = subprocess.run(
            [
                "find",
                CLEANUP_PATH,
                "-name",
                "._*",
                "-delete"
            ],
            capture_output=True,
            text=True
        )

        if result.stderr:
            logger.debug(
                f"find-Hinweise: {result.stderr.strip()}"
            )

        if result.returncode == 0:
            logger.info(
                "Metadaten-Bereinigung abgeschlossen."
            )
        else:
            logger.warning(
                f"Metadaten-Bereinigung mit Rückgabecode "
                f"{result.returncode} beendet."
            )

    except Exception:
        logger.exception(
            "Fehler bei der Metadaten-Bereinigung."
        )


# --------------------------------------------------
# DOWNLOAD-ORDNER SCANNEN
# --------------------------------------------------

def scan_downloads():

    if not DOWNLOAD_DIR.exists():
        logger.warning(
            f"Download-Verzeichnis existiert nicht: {DOWNLOAD_DIR}"
        )
        return

    moved_something = False

    directories = [
        directory
        for directory in DOWNLOAD_DIR.iterdir()
        if directory.is_dir()
    ]

    for directory in directories:

        if "UNPACK" in directory.name.upper():
            logger.info(
                "UNPACK-Verzeichnis gefunden. Überspringe es."
            )
            continue

        try:

            logger.info(
                f"Verarbeite Verzeichnis: {directory}"
            )

            if move_directory(directory):
                moved_something = True

        except Exception:

            logger.exception(
                f"Fehler bei Verzeichnis {directory}"
            )

    if moved_something:
        cleanup_metadata()


# --------------------------------------------------
# EINMALIGER DURCHLAUF
# --------------------------------------------------

def run():

    logger.info("Media Organizer: Starte Scan.")

    scan_downloads()

    logger.info("Media Organizer: Scan abgeschlossen.")
