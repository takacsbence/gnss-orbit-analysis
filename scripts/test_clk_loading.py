import logging
from pathlib import Path

from src.io.clk_reader import read_clk
from src.utils.logging_utils import setup_logging


def main():
    setup_logging()

    logger = logging.getLogger(__name__)

    project_root = Path(__file__).resolve().parent.parent

    clk_file = (
        project_root
        / "data"
        / "clk"
        / "COD0OPSRAP_20263460000_01D_30S_CLK.CLK"
    )

    records = read_clk(clk_file)

    satellites = sorted({
        record.sat_id
        for record in records
    })

    logger.info(
        "Loaded %d precise clock records",
        len(records),
    )

    logger.info(
        "Number of satellites: %d",
        len(satellites),
    )

    for sat_id in satellites:

        sat_records = [
            record
            for record in records
            if record.sat_id == sat_id
        ]

        logger.info(
            "%s: %d clock records",
            sat_id,
            len(sat_records),
        )

    # Display first five GPS clock records

    gps_records = [
        record
        for record in records
        if record.gnss_id == "G"
    ]

    for record in gps_records[:5]:

        logger.info(
            "%s epoch=%s clock=%.12e s std=%s",
            record.sat_id,
            record.epoch,
            record.clock,
            record.std,
        )


if __name__ == "__main__":
    main()