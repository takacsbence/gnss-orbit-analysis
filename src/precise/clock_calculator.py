from bisect import bisect_left
from datetime import datetime

from src.precise.database import (
    PreciseClockDatabase,
)


class PreciseClockCalculator:
    """
    Compute satellite clock corrections from RINEX CLK products.

    Clock corrections are interpolated linearly between
    two surrounding precise clock records.
    """

    def __init__(
        self,
        db: PreciseClockDatabase,
        max_interval: float = 60.0,
    ):
        """
        Create a precise clock calculator.

        Parameters
        ----------
        db : PreciseClockDatabase
            Database containing precise clock records.
        max_interval : float, optional
            Maximum allowed interval between interpolation
            records [s]. Default is 60 seconds.
        """
        self.db = db
        self.max_interval = max_interval

    def compute_clock(
        self,
        sat_id: str,
        epoch: datetime,
    ) -> float:
        """
        Interpolate precise satellite clock correction.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).
        epoch : datetime
            Requested epoch.

        Returns
        -------
        float
            Satellite clock correction [s].

        Raises
        ------
        ValueError
            If clock records are unavailable, the epoch
            is outside the available interval, or the
            interpolation gap is too large.
        """

        records = self.db.get_all(sat_id)

        if not records:
            raise ValueError(
                f"No precise clock records for {sat_id}"
            )

        # Records must be sorted by epoch.
        epochs = [r.epoch for r in records]

        idx = bisect_left(
            epochs,
            epoch,
        )

        # Exact epoch match
        if (
            idx < len(records)
            and records[idx].epoch == epoch
        ):
            return records[idx].clock

        # Extrapolation is not allowed
        if idx == 0 or idx == len(records):
            raise ValueError(
                f"Epoch {epoch} outside CLK interval "
                f"for {sat_id}"
            )

        # Surrounding clock records
        r0 = records[idx - 1]
        r1 = records[idx]

        dt = (
            r1.epoch - r0.epoch
        ).total_seconds()

        if dt <= 0:
            raise ValueError(
                f"Invalid CLK epoch interval for {sat_id}"
            )

        if dt > self.max_interval:
            raise ValueError(
                f"CLK interpolation gap too large "
                f"for {sat_id}: {dt:.1f} s"
            )

        # Relative interpolation time
        tau = (
            epoch - r0.epoch
        ).total_seconds()

        # Linear interpolation
        clock = (
            r0.clock
            + (r1.clock - r0.clock)
            * tau / dt
        )

        return clock