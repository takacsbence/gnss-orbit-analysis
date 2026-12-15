from pathlib import Path
from datetime import datetime

from src.io.rtcm_reader import read_rtcm
from src.corrections.database import CorrectionDatabase
from src.corrections.ocb_rtcm_decoder import (
    decode_rtcm_1060,
    decode_rtcm_1243,
)
from src.utils.time_utils import gps_week_start


def load_rtcm_corrections(
    input_file: Path,
    approximate_date: datetime,
) -> CorrectionDatabase:
    """
    Load RTCM SSR corrections into a correction database.
    """

    db = CorrectionDatabase()

    week_start = gps_week_start(
        approximate_date
    )

    correction_count = 0
    satellite_count = 0

    DECODERS = {
        "1060": decode_rtcm_1060,
        "1243": decode_rtcm_1243,
    }

    for msg in read_rtcm(
        input_file,
        gps_week_start=week_start,
    ):

        decoder = DECODERS.get(msg.identity)
        if not decoder:
            continue

        sats = decoder(msg)
        db.add_ocb_list(sats)
        correction_count += 1
        satellite_count += len(sats)

    return db