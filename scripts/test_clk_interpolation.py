import logging
from pathlib import Path

import numpy as np

from src.precise.loader import load_precise_clocks
from src.utils.constants import SPEED_OF_LIGHT
from src.utils.logging_utils import setup_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CLK_FILE = (
    PROJECT_ROOT
    / "data"
    / "clk"
    / "COD0OPSRAP_20263460000_01D_30S_CLK.CLK"
)

DEGREES = (1, 2, 3)
MAX_GAP = 90.0


def interpolate_clock(
    records,
    epoch,
    degree,
):
    """
    Interpolate satellite clock using a local polynomial.

    Parameters
    ----------
    records : list
        Sorted precise clock records.
    epoch : datetime
        Requested interpolation epoch.
    degree : int
        Polynomial degree (1, 2 or 3).

    Returns
    -------
    float | None
        Interpolated clock correction [s].
    """

    if len(records) < degree + 1:
        return None

    times = np.array([
        (r.epoch - epoch).total_seconds()
        for r in records
    ])

    # Find the first record after the target epoch.
    idx = np.searchsorted(times, 0.0)

    if idx == 0 or idx == len(records):
        return None

    # Check the bracketing interval.
    gap = times[idx] - times[idx - 1]

    if gap <= 0 or gap > MAX_GAP:
        return None

    n = degree + 1

    # Select a local interpolation window.
    start = max(0, idx - n // 2)
    start = min(start, len(records) - n)

    selected_times = times[start:start + n]

    clocks = np.array([
        r.clock
        for r in records[start:start + n]
    ])

    # Reject interpolation across missing epochs.
    gaps = np.diff(selected_times)

    if np.any(gaps <= 0) or np.any(gaps > MAX_GAP):
        return None

    # Remove the clock offset for numerical stability.
    clock_reference = clocks[0]

    coefficients = np.polynomial.polynomial.polyfit(
        selected_times,
        clocks - clock_reference,
        degree,
    )

    # The requested epoch corresponds to t = 0.
    return float(
        clock_reference + coefficients[0]
    )


def compute_statistics(errors):
    """
    Compute interpolation error statistics.

    Parameters
    ----------
    errors : array-like
        Clock interpolation errors [m].

    Returns
    -------
    tuple
        RMS, mean, STD and maximum absolute error [m].
    """

    values = np.asarray(errors, dtype=float)

    if len(values) == 0:
        return None

    rms = np.sqrt(np.mean(values ** 2))
    mean = np.mean(values)
    std = np.std(values)
    max_abs = np.max(np.abs(values))

    return rms, mean, std, max_abs


def main():
    setup_logging()

    clock_db = load_precise_clocks(
        str(CLK_FILE)
    )

    logger.info(
        "Loaded %d precise clock records",
        len(clock_db),
    )

    all_errors = {
        degree: []
        for degree in DEGREES
    }

    satellite_results = {}

    for sat_id in sorted(clock_db.satellites()):

        if not sat_id.startswith(("G", "E")):
            continue

        records = clock_db.get_all(sat_id)

        if len(records) < 8:
            continue

        # Retain every second record.
        reference_records = records[::2]

        # Use omitted records for validation.
        test_records = records[1::2]

        errors = {
            degree: []
            for degree in DEGREES
        }

        for test_record in test_records:

            epoch = test_record.epoch
            true_clock = test_record.clock

            for degree in DEGREES:

                interpolated_clock = interpolate_clock(
                    reference_records,
                    epoch,
                    degree,
                )

                if interpolated_clock is None:
                    continue

                error = (
                    interpolated_clock - true_clock
                ) * SPEED_OF_LIGHT

                errors[degree].append(error)
                all_errors[degree].append(error)

        satellite_results[sat_id] = errors

    # --------------------------------------------------
    # Overall statistics
    # --------------------------------------------------

    logger.info("")
    logger.info("CLK interpolation statistics")
    logger.info("=" * 85)

    logger.info(
        "%-12s %8s %12s %12s %12s %12s",
        "METHOD",
        "N",
        "RMS [mm]",
        "MEAN [mm]",
        "STD [mm]",
        "MAX [mm]",
    )

    for degree in DEGREES:

        errors = all_errors[degree]

        stats = compute_statistics(errors)

        if stats is None:
            continue

        rms, mean, std, max_abs = stats

        logger.info(
            "%-12s %8d %12.4f %12.4f %12.4f %12.4f",
            f"Degree {degree}",
            len(errors),
            rms * 1000,
            mean * 1000,
            std * 1000,
            max_abs * 1000,
        )

    # --------------------------------------------------
    # Per-satellite statistics
    # --------------------------------------------------

    logger.info("")
    logger.info("Per-satellite CLK interpolation RMS")
    logger.info("=" * 65)

    logger.info(
        "%-5s %8s %12s %12s %12s",
        "SAT",
        "N",
        "LINEAR",
        "QUADRATIC",
        "CUBIC",
    )

    for sat_id, errors in satellite_results.items():

        rms_values = []

        for degree in DEGREES:

            stats = compute_statistics(
                errors[degree]
            )

            if stats is None:
                rms_values.append(float("nan"))
            else:
                rms_values.append(
                    stats[0] * 1000
                )

        logger.info(
            "%-5s %8d %12.4f %12.4f %12.4f",
            sat_id,
            len(errors[1]),
            *rms_values,
        )


if __name__ == "__main__":
    main()