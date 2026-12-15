import logging
from pathlib import Path
from datetime import datetime, timezone

from src.precise.loader import load_biases
from src.utils.logging_utils import setup_logging
from src.utils.constants import SPEED_OF_LIGHT

def main():
    setup_logging()

    logger = logging.getLogger(__name__)

    project_root = Path(__file__).resolve().parent.parent

    bias_file = (
        project_root
        / "data"
        / "bias"
        / "COD0OPSRAP_20263460000_01D_01D_OSB.BIA"
    )

    bias_db = load_biases(bias_file)

    logger.info(
        "Loaded %d satellite bias records",
        len(bias_db),
    )

    logger.info(
        "Satellites with bias records: %d",
        len(bias_db.satellites()),
    )

    reference_date = datetime(
        2026, 12, 12, 12, 0, 0,
        tzinfo=timezone.utc,
    )

    f1 = 1575.42e6
    f2 = 1227.60e6

    alpha = f1**2 / (f1**2 - f2**2)
    beta = -f2**2 / (f1**2 - f2**2)

    logger.info("")
    logger.info("GPS L1/L2 P(Y) ionosphere-free biases")
    logger.info("=" * 75)

    logger.info(
        "%-5s %12s %12s %12s %12s %12s",
        "SAT",
        "C1W [ns]",
        "C2W [ns]",
        "IF [ns]",
        "IF [m]",
        "DCB [ns]",
    )

    for sat_id in bias_db.satellites():

        if not sat_id.startswith("G"):
            continue

        b1 = bias_db.get_bias(
            sat_id=sat_id,
            epoch=reference_date,
            obs1="C1W",
        )

        b2 = bias_db.get_bias(
            sat_id=sat_id,
            epoch=reference_date,
            obs1="C2W",
        )

        if b1 is None or b2 is None:
            logger.warning(
                "%s: missing C1W/C2W OSB",
                sat_id,
            )
            continue

        # OSB values are stored in seconds
        bias_if = (
            alpha * b1.value
            + beta * b2.value
        )

        dcb = b2.value - b1.value

        logger.info(
            "%-5s %12.4f %12.4f %12.6f %12.4f %12.4f",
            sat_id,
            b1.value * 1e9,
            b2.value * 1e9,
            bias_if * 1e9,
            bias_if * SPEED_OF_LIGHT,
            dcb * 1e9,
        )

if __name__ == "__main__":
    main()