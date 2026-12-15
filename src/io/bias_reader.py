from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.precise.models import BiasRecord


def parse_bias_epoch(value: str) -> datetime:
    """
    Convert a Bias-SINEX YYYY:DDD:SSSSS time tag
    into a datetime object.

    The original GNSS timescale is preserved using
    UTC tzinfo without timescale conversion.
    """
    year, doy, seconds = map(
        int,
        value.strip().split(":"),
    )

    return (
        datetime(year, 1, 1, tzinfo=timezone.utc)
        + timedelta(
            days=doy - 1,
            seconds=seconds,
        )
    )


def read_bias(
    bias_file: str | Path,
) -> list:
    """
    Read satellite OSB and DSB records from
    a Bias-SINEX file.

    Parameters
    ----------
    bias_file : str | Path
        Path to the Bias-SINEX file.

    Returns
    -------
    list[BiasRecord]
        Parsed satellite bias records.
    """

    records = []
    in_solution = False
    solution_found = False

    with open(
        bias_file,
        "r",
        encoding="latin-1",
    ) as f:

        for line_number, line in enumerate(f, start=1):

            if line.startswith("+BIAS/SOLUTION"):
                in_solution = True
                solution_found = True
                continue

            if line.startswith("-BIAS/SOLUTION"):
                in_solution = False
                break

            if not in_solution:
                continue

            if not line.strip() or line.startswith("*"):
                continue

            try:
                bias_type = line[0:5].strip()
                svn = line[6:10].strip()
                sat_id = line[11:14].strip()
                station = line[15:24].strip()
                obs1 = line[25:29].strip()
                obs2 = line[30:34].strip()

                start = parse_bias_epoch(
                    line[35:49]
                )

                end = parse_bias_epoch(
                    line[50:64]
                )

                unit = line[65:69].strip()

                value = float(
                    line[70:91].strip().replace("D", "E")
                )

                std_field = line[92:103].strip()

                std = (
                    float(std_field.replace("D", "E"))
                    if std_field
                    else None
                )

            except (ValueError, IndexError) as exc:
                raise ValueError(
                    f"Invalid bias record at line "
                    f"{line_number}: {line.rstrip()}"
                ) from exc

            if bias_type not in ("OSB", "DSB"):
                continue

            # Ignore receiver bias records.
            if station or not sat_id:
                continue

            if unit == "ns":
                scale = 1e-9
            elif unit == "ps":
                scale = 1e-12
            elif unit == "s":
                scale = 1.0
            else:
                raise ValueError(
                    f"Unsupported bias unit: {unit}"
                )

            records.append(
                BiasRecord(
                    sat_id=sat_id,
                    svn=svn,
                    bias_type=bias_type,
                    obs1=obs1,
                    obs2=obs2 or None,
                    start=start,
                    end=end,
                    value=value * scale,
                    std=(
                        std * scale
                        if std is not None
                        else None
                    ),
                )
            )

    if not solution_found:
        raise ValueError(
            "BIAS/SOLUTION section not found"
        )

    return records