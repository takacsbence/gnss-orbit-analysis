import logging
from pathlib import Path
from datetime import datetime, timezone

from src.precise.loader import load_biases
from src.utils.logging_utils import setup_logging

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

    for sat_id in ("G01", "G07", "G16", "G24"):

        for signal in ("C1W", "C2W"):

            record = bias_db.get_bias(
                sat_id=sat_id,
                epoch=reference_date,
                obs1=signal,
            )

            if record is None:
                logger.warning(
                    "%s %s: no OSB found",
                    sat_id,
                    signal,
                )
                continue

            logger.info(
                "%s %s OSB = %.4f ns",
                sat_id,
                signal,
                record.value * 1e9,
            )

if __name__ == "__main__":
    main()