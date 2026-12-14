"""
Sun position calculation using Astropy.

Provides the geocentric Sun position in the
Earth-fixed ITRS reference frame.
"""

from datetime import datetime

import numpy as np

from astropy.coordinates import (
    get_sun,
    ITRS,
)
from astropy.time import Time
from astropy import units as u
from astropy.utils import iers


# Avoid automatic downloads during processing.
iers.conf.auto_download = False


def compute_sun_position(
    epoch: datetime,
) -> np.ndarray:
    """
    Compute the geocentric Sun position in ECEF coordinates.

    Parameters
    ----------
    epoch : datetime
        Evaluation epoch in UTC. Must be timezone-aware.

    Returns
    -------
    np.ndarray, shape (3,)
        Sun position in ITRS/ECEF coordinates [m].

    Raises
    ------
    ValueError
        If the input datetime is timezone-naive.
    """

    if epoch.tzinfo is None:
        raise ValueError(
            "Epoch must be timezone-aware"
        )

    time = Time(epoch)

    sun_gcrs = get_sun(time)

    sun_itrs = sun_gcrs.transform_to(
        ITRS(obstime=time)
    )

    return np.array([
        sun_itrs.cartesian.x.to_value(u.m),
        sun_itrs.cartesian.y.to_value(u.m),
        sun_itrs.cartesian.z.to_value(u.m),
    ])