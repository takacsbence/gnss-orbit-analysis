from datetime import datetime
from pathlib import Path
import logging

from src.io.rtcm_nav_reader import read_rtcm_nav
from src.navigation.rtcm_converter import convert_rtcm_1019
from src.navigation.database import EphemerisDatabase


logger = logging.getLogger(__name__)

from src.navigation.models import BroadcastEphemeris

from src.io.rinex_navigation_reader import read_rinex_navigation

def load_ephemerides(
    nav_file: str,
) -> BroadcastEphemeris:
    """
    Load a RINEX navigation file into an EphemerisDatabase.

    The workflow consists of two steps:

    1. Parse the RINEX navigation file.
    2. Store and sort the ephemerides in an EphemerisDatabase.

    Parameters
    ----------
    nav_file : str
        Path to the RINEX navigation file.

    Returns
    -------
    EphemerisDatabase
        Database containing all parsed ephemerides,
        indexed by constellation and PRN.
    """

    # Parse the RINEX navigation file.
    nav = read_rinex_navigation(nav_file)

    # Create an empty ephemeris database.
    db = EphemerisDatabase()

    #get klouchar ionopshere parameters
    alpha, beta = extract_klobuchar_coefficients(nav)
    db.klobuchar_alpha = alpha
    db.klobuchar_beta = beta

    # Convert NavigationData records to lightweight
    # Ephemeris objects used by the positioning engine.
    for eph in nav.records:
        db.add(eph)

    # Sort ephemerides by epoch for efficient
    # time-based retrieval.
    db.sort()

    return db

def extract_klobuchar_coefficients(nav):

    alpha = None
    beta = None

    for corr in nav.header.ionospheric_corrections:

        if corr.system == "GPSA":
            alpha = tuple(corr.coefficients)

        elif corr.system == "GPSB":
            beta = tuple(corr.coefficients)

    return alpha, beta



def load_rtcm_ephemerides(
    nav_file: str | Path,
    reference_date: datetime,
    gps_utc_offset: int = 18,
) -> EphemerisDatabase:
    """
    Load RTCM broadcast ephemerides into an EphemerisDatabase.

    Parameters
    ----------
    nav_file : str | Path
        Path to the RTCM3 navigation file.
    reference_date : datetime
        Approximate UTC date of the recording.
    gps_utc_offset : int
        GPS minus UTC offset in seconds.

    Returns
    -------
    EphemerisDatabase
        Database containing decoded broadcast ephemerides.

    Notes
    -----
    Currently supports GPS RTCM 1019 messages only.
    """

    messages = read_rtcm_nav(nav_file)

    db = EphemerisDatabase()

    converted = 0
    failed = 0

    for msg in messages:

        if msg.identity != "1019":
            continue

        try:
            eph = convert_rtcm_1019(
                msg,
                reference_date=reference_date,
            )

            added = db.add(
                eph,
                deduplicate=True,
            )

            if added:
                converted += 1

        except (ValueError, TypeError, AttributeError) as exc:
            failed += 1

            logger.warning(
                "Failed to convert RTCM 1019 message: %s",
                exc,
            )

    db.sort()

    logger.info(
        "Loaded %d GPS ephemeris records (%d failed)",
        converted,
        failed,
    )

    return db