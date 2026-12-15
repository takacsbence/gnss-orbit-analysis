from datetime import datetime, timezone
from pathlib import Path

from src.precise.models import (
    PreciseClockRecord,
)


def read_clk(
    clk_file: str | Path,
) -> list:
    """
    Read a RINEX precise clock file.

    Parameters
    ----------
    clk_file : str | Path
        Path to the RINEX CLK file.

    Returns
    -------
    list[PreciseClockRecord]
        Parsed satellite clock records.

    Notes
    -----
    Only AS (satellite clock) records are processed.

    Clock corrections and standard deviations
    are expressed in seconds.

    Epochs are assumed to use the GPS timescale,
    represented with UTC tzinfo without conversion.
    """

    records = []
    header_finished = False

    with open(
        clk_file,
        "r",
        encoding="ascii",
    ) as f:

        for line in f:

            # ------------------------------------------
            # Header
            # ------------------------------------------

            if not header_finished:

                if "END OF HEADER" in line:
                    header_finished = True

                continue

            # ------------------------------------------
            # Satellite clock record
            # ------------------------------------------

            if not line.startswith("AS "):
                continue

            fields = line.split()

            if len(fields) < 10:
                continue

            sat_id = fields[1]

            year = int(fields[2])
            month = int(fields[3])
            day = int(fields[4])
            hour = int(fields[5])
            minute = int(fields[6])

            second = float(fields[7])

            epoch = datetime(
                year,
                month,
                day,
                hour,
                minute,
                tzinfo=timezone.utc,
            )

            from datetime import timedelta

            epoch += timedelta(seconds=second)

            # Number of clock values
            n_values = int(fields[8])

            if n_values < 1:
                continue

            # Satellite clock correction [s]
            clock = float(
                fields[9].replace("D", "E")
            )

            # Clock standard deviation [s]
            std = None

            if n_values >= 2 and len(fields) >= 11:
                std = float(
                    fields[10].replace("D", "E")
                )

            records.append(
                PreciseClockRecord(
                    gnss_id=sat_id[0],
                    sv_id=int(sat_id[1:]),
                    epoch=epoch,
                    clock=clock,
                    std=std,
                )
            )

    if not header_finished:
        raise ValueError(
            "Invalid RINEX CLK file: "
            "END OF HEADER not found"
        )

    return records