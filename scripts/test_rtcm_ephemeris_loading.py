from pathlib import Path
from datetime import datetime, timezone
import logging

from src.navigation.loader import load_rtcm_ephemerides
from src.utils.logging_utils import setup_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RTCM_FILE = (
    PROJECT_ROOT
    / "data"
    / "navigation"
    / "BCEP00BKG02634619.rtcm"
)


def main():

    reference_date = datetime(
        2026, 12, 12,
        tzinfo=timezone.utc,
    )

    db = load_rtcm_ephemerides(
        nav_file=RTCM_FILE,
        reference_date=reference_date,
    )

    logger.info("RTCM navigation database loaded")

    # Database inspection will be added after checking
    # the EphemerisDatabase interface.


if __name__ == "__main__":

    setup_logging()
    main()