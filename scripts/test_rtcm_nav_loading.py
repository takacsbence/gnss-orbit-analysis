from pathlib import Path
import logging
from collections import Counter

from src.io.rtcm_nav_reader import (
    read_rtcm_nav,
    NAV_MESSAGE_TYPES,
)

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

    messages = read_rtcm_nav(RTCM_FILE)

    counts = Counter(
        msg.identity for msg in messages
    )

    logger.info("RTCM broadcast navigation summary:")

    for msg_type, constellation in NAV_MESSAGE_TYPES.items():

        logger.info(
            "RTCM %s %-15s %d",
            msg_type,
            constellation,
            counts[msg_type],
        )

    # Display the first decoded message of each type
    for msg_type in NAV_MESSAGE_TYPES:

        msg = next(
            (
                m for m in messages
                if m.identity == msg_type
            ),
            None,
        )

        if msg is None:
            continue

        logger.info(
            "Example RTCM %s message:\n%s",
            msg_type,
            msg,
        )


if __name__ == "__main__":

    setup_logging()
    main()