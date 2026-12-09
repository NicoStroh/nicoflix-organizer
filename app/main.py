
import time
import logging
import os

import media_organizer
import nzb_organizer


# --------------------------------------------------
# KONFIGURATION
# --------------------------------------------------

SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", "100"))


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger("main")


# --------------------------------------------------
# HAUPTPROGRAMM
# --------------------------------------------------

def main():

    logger.info("Media Management gestartet.")

    while True:

        # ------------------------------------------
        # NZB ORGANIZER
        # ------------------------------------------

        try:
            nzb_organizer.run()

        except Exception:
            logger.exception(
                "Fehler im NZB Organizer."
            )

        # ------------------------------------------
        # MEDIA ORGANIZER
        # ------------------------------------------

        try:
            media_organizer.run()

        except Exception:
            logger.exception(
                "Fehler im Media Organizer."
            )

        # ------------------------------------------
        # WARTEZEIT
        # ------------------------------------------

        time.sleep(SCAN_INTERVAL)


if __name__ == "__main__":
    main()
