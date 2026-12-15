import logging

from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.navigation.loader import (
    load_ephemerides,
    load_rtcm_ephemerides,
)

from src.navigation.orbit_calculator import (
    OrbitCalculator,
)

from src.precise.loader import (
    load_precise_orbits,
)

from src.precise.orbit_calculator import (
    PreciseOrbitCalculator,
)

from src.utils.logging_utils import (
    setup_logging,
)

from src.utils.constants import SPEED_OF_LIGHT

logger = logging.getLogger(__name__)


def main():

    setup_logging()

    EPOCH = datetime(
        2026,
        12,
        12,
        19,
        15,
        20,
        tzinfo=timezone.utc,
    )

    PROJECT_ROOT = (
        Path(__file__)
        .resolve()
        .parent.parent
    )

    nav_file = (
            PROJECT_ROOT
            / "data"
            / "navigation"
            / "BCEP00BKG02634619.rtcm"
    )

    reference_date = datetime(
        2026, 12, 12,
        tzinfo=timezone.utc,
    )

    sp3_file = (
            PROJECT_ROOT
            / "data"
            / "sp3"
            / "COD0OPSRAP_20263460000_01D_05M_ORB.SP3"
    )

    nav_db = load_rtcm_ephemerides(
        nav_file=nav_file,
        reference_date=reference_date,
    )

    logger.info(
        "Loaded %d RTCM broadcast ephemerides",
        len(nav_db),
    )

    precise_db = load_precise_orbits(
        sp3_file,
    )

    logger.info(
        "Loaded %d precise orbit records",
        len(precise_db),
    )

    nav_calc = OrbitCalculator()

    precise_calc = PreciseOrbitCalculator(
        precise_db,
    )

    logger.info(
        "%-4s %12s %12s %12s %12s",
        "SAT",
        "DX[m]",
        "DY[m]",
        "DZ[m]",
        "DR[m]",
    )

    logger.info("-" * 60)

    satellites = sorted(
        precise_db.satellites()
    )

    for sat_id in satellites:

        eph = nav_db.get_closest(
            sat_id,
            EPOCH,
        )

        if eph is None:
            continue

        try:

            nav_pos = (
                nav_calc
                .compute_position(
                    eph,
                    EPOCH,
                )
            )

            precise_pos = (
                precise_calc
                .compute_position(
                    sat_id,
                    EPOCH,
                )
            )




            delta = (
                    nav_pos.ecef
                    - precise_pos.ecef
            )


        except Exception:
            continue



        dr = np.linalg.norm(
            delta
        )

        logger.info(
            "%-4s %12.3f %12.3f %12.3f %12.3f",
            sat_id,
            delta[0],
            delta[1],
            delta[2],
            dr,
        )

    logger.info("")
    logger.info("Clock comparison")
    logger.info(
        "%-4s %12s %12s %12s %12s",
        "SAT",
        "NAV[ns]",
        "SP3[ns]",
        "DCLK[ns]",
        "DCLK[m]",
    )

    logger.info("-" * 72)

    for sat_id in satellites:

        eph = nav_db.get_closest(
            sat_id,
            EPOCH,
        )

        if eph is None:
            continue

        try:

            nav_clock = (
                nav_calc.compute_clock_correction(
                    eph,
                    EPOCH,
                )
            )

            sp3_clock = (
                precise_calc.compute_clock(
                    sat_id,
                    EPOCH,
                )
            )

        except Exception:
            continue

        dclock = (
                nav_clock
                - sp3_clock
        )

        logger.info(
            "%-4s %12.3f %12.3f %12.3f %12.3f",
            sat_id,
            nav_clock * 1e9,
            sp3_clock * 1e9,
            dclock * 1e9,
            dclock * SPEED_OF_LIGHT,
        )


if __name__ == "__main__":
    main()