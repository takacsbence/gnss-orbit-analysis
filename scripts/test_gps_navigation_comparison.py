import logging
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.navigation.loader import (
    load_ephemerides,
    load_rtcm_ephemerides,
)
from src.navigation.orbit_calculator import OrbitCalculator
from src.utils.logging_utils import setup_logging
from src.utils.constants import SPEED_OF_LIGHT


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RINEX_FILE = (
    PROJECT_ROOT
    / "data"
    / "navigation"
    / "BRDC00IGS_R_20263460000_01D_MN.rnx"
)

RTCM_FILE = (
    PROJECT_ROOT
    / "data"
    / "navigation"
    / "BCEP00BKG02634619.rtcm"
)

REFERENCE_DATE = datetime(
    2026, 12, 12,
    tzinfo=timezone.utc,
)

def compare_ephemeris_parameters(rinex_eph, rtcm_eph):
    """
    Compare decoded broadcast ephemeris parameters.
    """

    logger.info("")
    logger.info(
        "Ephemeris parameters: %s",
        rtcm_eph.sat_id,
    )

    logger.info(
        "%-20s %22s %22s %15s",
        "PARAMETER",
        "RINEX",
        "RTCM",
        "DIFFERENCE",
    )

    logger.info("-" * 85)

    for name, rinex_value in vars(rinex_eph).items():

        if not hasattr(rtcm_eph, name):
            continue

        rtcm_value = getattr(rtcm_eph, name)

        if (
            isinstance(rinex_value, (int, float))
            and isinstance(rtcm_value, (int, float))
        ):

            difference = rinex_value - rtcm_value

            logger.info(
                "%-20s %22.12g %22.12g %15.6g",
                name,
                rinex_value,
                rtcm_value,
                difference,
            )

def compare_gps_ephemerides(rinex_db, rtcm_db):
    """
    Compare GPS, GAL broadcast ephemerides from RINEX and RTCM.

    Ephemerides are matched by satellite ID, IODE,
    GPS week and TOE.

    Positions and clock corrections are computed at
    the RTCM ephemeris reference epoch.

    Returns
    -------
    list[tuple[str, float, float]]
        Satellite ID, position difference [m],
        clock difference [m].
    """

    calculator = OrbitCalculator()

    results = []

    logger.info("")
    logger.info("GPS RINEX vs RTCM navigation comparison")

    logger.info(
        "%-4s %5s %10s %12s %12s",
        "SAT",
        "IODE",
        "TOE",
        "DPOS[m]",
        "DCLK[m]",
    )

    logger.info("-" * 55)

    satellites = sorted(rtcm_db.satellites())

    for sat_id in satellites:

        if not sat_id.startswith(("G", "E")):
            continue

        for rtcm_eph in rtcm_db.get_all(sat_id):

            rinex_eph = rinex_db.get_by_iode(
                sat_id,
                rtcm_eph.iode,
                rtcm_eph.epoch,
            )

            if rinex_eph is None:
                logger.warning(
                    "%s IODE=%s: no matching RINEX ephemeris",
                    sat_id,
                    rtcm_eph.iode,
                )
                continue

            if (
                rinex_eph.gps_week != rtcm_eph.gps_week
                or abs(rinex_eph.toe - rtcm_eph.toe) > 1e-6
            ):
                logger.warning(
                    "%s IODE=%s: GPS week or TOE mismatch",
                    sat_id,
                    rtcm_eph.iode,
                )
                continue

            if sat_id == "G01":
                compare_ephemeris_parameters(
                    rinex_eph,
                    rtcm_eph,
                )

            epoch = rtcm_eph.epoch

            logger.info(
                "%s RINEX epoch=%s RTCM epoch=%s",
                sat_id,
                rinex_eph.epoch,
                rtcm_eph.epoch,
            )

            try:
                rinex_pos = calculator.compute_position(
                    rinex_eph,
                    epoch,
                )

                rtcm_pos = calculator.compute_position(
                    rtcm_eph,
                    epoch,
                )

                delta = rinex_pos.ecef - rtcm_pos.ecef

                dpos = np.linalg.norm(delta)

                rinex_clock = calculator.compute_clock_correction(
                    rinex_eph,
                    epoch,
                )

                rtcm_clock = calculator.compute_clock_correction(
                    rtcm_eph,
                    epoch,
                )

                dclock = (
                    rinex_clock - rtcm_clock
                ) * SPEED_OF_LIGHT

            except Exception:
                logger.exception(
                    "Calculation failed for %s at %s",
                    sat_id,
                    epoch,
                )
                continue

            logger.info(
                "%-4s %5d %10.1f %12.6f %12.6f",
                sat_id,
                rtcm_eph.iode,
                rtcm_eph.toe,
                dpos,
                dclock,
            )

            results.append(
                (sat_id, dpos, dclock)
            )

    return results


def print_statistics(results):
    """
    Print summary statistics of position and clock differences.
    """

    if not results:
        logger.warning("No matching GPS ephemerides found")
        return

    position_errors = np.array([
        result[1]
        for result in results
    ])

    clock_errors = np.array([
        result[2]
        for result in results
    ])

    logger.info("")
    logger.info("Summary statistics")
    logger.info("-" * 40)

    logger.info(
        "Compared ephemerides: %d",
        len(results),
    )

    logger.info(
        "Position RMS: %.6f m",
        np.sqrt(np.mean(position_errors ** 2)),
    )

    logger.info(
        "Position MAX: %.6f m",
        np.max(position_errors),
    )

    logger.info(
        "Clock RMS: %.6f m",
        np.sqrt(np.mean(clock_errors ** 2)),
    )

    logger.info(
        "Clock MAX ABS: %.6f m",
        np.max(np.abs(clock_errors)),
    )


def main():

    setup_logging()

    logger.info("Loading RINEX navigation file")

    rinex_db = load_ephemerides(
        RINEX_FILE,
    )

    logger.info(
        "Loaded %d RINEX ephemerides",
        len(rinex_db),
    )

    logger.info("Loading RTCM navigation file")

    rtcm_db = load_rtcm_ephemerides(
        nav_file=RTCM_FILE,
        reference_date=REFERENCE_DATE,
    )

    logger.info(
        "Loaded %d RTCM ephemerides",
        len(rtcm_db),
    )

    results = compare_gps_ephemerides(
        rinex_db,
        rtcm_db,
    )

    print_statistics(results)


if __name__ == "__main__":
    main()