from pathlib import Path
import logging

from pyrtcm import RTCMReader

logger = logging.getLogger(__name__)


# RTCM broadcast navigation message types
NAV_MESSAGE_TYPES = {
    "1019": "GPS",
    "1020": "GLONASS",
    "1042": "BEIDOU",
    "1044": "QZSS",
    "1045": "GALILEO_FNAV",
    "1046": "GALILEO_INAV",
}


def read_rtcm_nav(
    filename: str | Path,
) -> list:
    """
    Read broadcast navigation messages from an RTCM3 file.

    Parameters
    ----------
    filename : str | Path
        Path to the RTCM3 input file.

    Returns
    -------
    list
        Decoded RTCM navigation messages.

    Notes
    -----
    Only broadcast ephemeris messages are retained.
    Other RTCM message types are ignored.
    """

    filename = Path(filename)

    messages = []

    with filename.open("rb") as stream:

        reader = RTCMReader(
            stream,
            quitonerror=1,
        )

        for raw, msg in reader:

            if msg.identity not in NAV_MESSAGE_TYPES:
                continue

            messages.append(msg)

    logger.info(
        "Loaded %d broadcast navigation messages from %s",
        len(messages),
        filename.name,
    )

    return messages