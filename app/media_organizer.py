
import os
import shutil
import logging
import subprocess
import re
import requests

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

SABNZBD_URL = os.getenv(
    "SABNZBD_URL", "http://localhost:8080"
).rstrip("/")

SABNZBD_API_KEY = os.getenv("SABNZBD_API_KEY")

SABNZBD_TIMEOUT = 10

logger = logging.getLogger("media-organizer")

# --------------------------------------------------
# STATUS DES VERZEICHNIS IN SABNZBD
# --------------------------------------------------

def get_sabnzbd_state_of_directory(directory: Path) -> str:

    if not SABNZBD_API_KEY:
        logger.error("SABnzbd API-Key fehlt.")
        return False

    try:

        response = requests.get(
            f"{SABNZBD_URL}/api",
            params={
                "mode": "history",
                "apikey": SABNZBD_API_KEY,
                "output": "json"
            },
            timeout=SABNZBD_TIMEOUT
        )
        response.raise_for_status()

        result = response.json()
        history = result.get("history", {})
        slots = history.get("slots", [])

        for slot in slots:
            if slot.get("name") == directory.name:
                return slot.get("status")

        return "Not Found"

    except Exception:

        logger.exception(
            "SABnzbd-Status konnte nicht abgefragt werden. "
            "Verschieben wird vorsichtshalber übersprungen."
        )

        return False

# --------------------------------------------------
# ZIELBESTIMMUNG
# --------------------------------------------------

def determine_season_path(name: str, match: re.Match[str]) -> str:
    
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
    
    series_path = SERIES_DIR / series_name
    season_path = series_path / season
    return season_path


# --------------------------------------------------
# ZIELBESTIMMUNG
# --------------------------------------------------

def determine_destination(directory: Path):

    name = directory.name

    season_match = re.search(
        r'(?:^|[._\s-])S(0[1-9]|[1-9]\d)(?=$|[._\s-])',
        name,
        re.IGNORECASE
    )

    episode_match = re.search(
        r'(?:^|[._\s-])S(0[1-9]|[1-9]\d)E(0[1-9]|[1-9]\d)(?=$|[._\s-])',
        name,
        re.IGNORECASE
    )

    # FILM
    if not season_match and not episode_match:

        destination_path = MOVIES_DIR / name
        
        logger.info(
            f"Film erkannt. Ziel: {destination_path}"
        )
        
        return destination_path

    # EPISODE
    if episode_match:

        season_path = determine_season_path(name, episode_match)

        logger.info(
            f"Episode erkannt: {name}"
        )
        
        return season_path / name

    # SERIE
    if season_match:

        return determine_season_path(name, season_match)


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
                f"UNPACK-Verzeichnis gefunden. Überspringe: {directory}"
            )
            continue

        try:

            logger.info(
                f"Verarbeite Verzeichnis: {directory}"
            )

            # Check state of found directory. Only move it, when sabnzbd completed the job
            sabnzbd_state = get_sabnzbd_state_of_directory(directory)
            logger.info(
                f"Verzeichnis Sabnzbd Status: {sabnzbd_state}"
            )
            if sabnzbd_state != "Completed":
                continue

            # Erst jetzt verschieben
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
