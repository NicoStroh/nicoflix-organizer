
import os
import logging
import requests

from pathlib import Path
from send2trash import send2trash


# --------------------------------------------------
# KONFIGURATION
# --------------------------------------------------

NZB_DIR = Path(os.getenv(
    "NZB_DIR", "E:/Nicoflix/nicoflix/nzbs"
))

SABNZBD_URL = os.getenv(
    "SABNZBD_URL", "http://localhost:8080"
).rstrip("/")

SABNZBD_API_KEY = Path(os.getenv(
    "SABNZBD_API_KEY", "3a6c4ca498484402a1ff25a2a2ffd99d"
))

SABNZBD_TIMEOUT = 30


logger = logging.getLogger("nzb-organizer")


# --------------------------------------------------
# NZB HOCHLADEN
# --------------------------------------------------

def upload_nzb(nzb: Path) -> bool:

    if not SABNZBD_API_KEY:
        logger.error(
            "SABnzbd API-Key ist nicht konfiguriert."
        )
        return False

    api_url = f"{SABNZBD_URL}/api"

    params = {
        "mode": "addfile",
        "apikey": SABNZBD_API_KEY,
        "output": "json",
    }

    try:

        with nzb.open("rb") as file:

            response = requests.post(
                api_url,
                params=params,
                files={
                    "name": (
                        nzb.name,
                        file,
                        "application/x-nzb"
                    )
                },
                timeout=SABNZBD_TIMEOUT
            )

        response.raise_for_status()

        result = response.json()

        # SABnzbd muss den Upload bestätigen.
        if not result.get("status", False):
            logger.error(
                f"SABnzbd hat den Upload abgelehnt: {nzb.name}"
            )
            return False

        # Prüfen, ob SABnzbd eine Download-ID zurückgegeben hat.
        nzo_ids = result.get("nzo_ids", [])

        if not nzo_ids:
            logger.error(
                f"SABnzbd hat keine Download-ID zurückgegeben: {nzb.name}"
            )
            return False

        logger.info(
            f"NZB erfolgreich an SABnzbd übergeben: "
            f"{nzb.name} (ID: {nzo_ids[0]})"
        )

        return True

    except requests.exceptions.Timeout:

        logger.error(
            f"Timeout beim Upload von {nzb.name}"
        )

    except requests.exceptions.RequestException:

        logger.exception(
            f"HTTP-Fehler beim Upload von {nzb.name}"
        )

    except ValueError:

        logger.exception(
            f"Ungültige JSON-Antwort von SABnzbd: {nzb.name}"
        )

    except OSError:

        logger.exception(
            f"Dateifehler beim Lesen von {nzb.name}"
        )

    return False


# --------------------------------------------------
# NZB LÖSCHEN
# --------------------------------------------------

def delete_nzb(nzb: Path) -> bool:

    try:

        send2trash(str(nzb))

        logger.info(
            f"NZB-Datei in den Papierkorb verschoben: {nzb}"
        )

        return True

    except OSError:

        logger.exception(
            f"Fehler beim Verschieben in den Papierkorb: {nzb}"
        )

        return False


# --------------------------------------------------
# NZB-ORDNER SCANNEN
# --------------------------------------------------

def scan_nzbs():

    if not NZB_DIR.exists():

        logger.warning(
            f"NZB-Verzeichnis existiert nicht: {NZB_DIR}"
        )
        return

    if not NZB_DIR.is_dir():

        logger.error(
            f"NZB-Pfad ist kein Verzeichnis: {NZB_DIR}"
        )
        return

    # Nur NZB-Dateien direkt im Verzeichnis berücksichtigen.
    nzb_files = sorted(
        file
        for file in NZB_DIR.iterdir()
        if file.is_file() and file.suffix.lower() == ".nzb"
    )

    if not nzb_files:
        logger.debug("Keine NZB-Dateien gefunden.")
        return

    logger.info(
        f"{len(nzb_files)} NZB-Datei(en) gefunden."
    )

    for nzb in nzb_files:

        try:

            logger.info(
                f"Verarbeite NZB: {nzb.name}"
            )

            if upload_nzb(nzb):

                logger.info(
                    f"Upload erfolgreich. Lösche lokale Datei: {nzb.name}"
                )

            else:

                logger.warning(
                    f"Upload fehlgeschlagen. "
                    f"Datei wird trotzdem gelöscht, da sie vermutlich fehlerhaft ist: {nzb.name}"
                )

            delete_nzb(nzb)

        except Exception:

            logger.exception(
                f"Unerwarteter Fehler bei {nzb.name}"
            )


# --------------------------------------------------
# EINMALIGER DURCHLAUF
# --------------------------------------------------

def run():

    logger.info("NZB Organizer: Starte Scan.")

    scan_nzbs()

    logger.info("NZB Organizer: Scan abgeschlossen.")
