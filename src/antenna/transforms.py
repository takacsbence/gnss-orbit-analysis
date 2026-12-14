import numpy as np

import numpy as np


def com_to_apc_yaw_steering(
    position_ecef: np.ndarray,
    sun_position_ecef: np.ndarray,
    pco: np.ndarray,
) -> np.ndarray:
    """
    Convert satellite center-of-mass coordinates to
    antenna phase-center coordinates using nominal
    yaw-steering attitude.

    Parameters
    ----------
    position_ecef : ndarray, shape (3,)
        Satellite center-of-mass position in ECEF [m].
    sun_position_ecef : ndarray, shape (3,)
        Sun position in ECEF [m].
    pco : ndarray, shape (3,)
        Satellite antenna offset in body-fixed XYZ [m].

    Returns
    -------
    ndarray, shape (3,)
        Satellite antenna phase-center position in ECEF [m].
    """

    r = np.asarray(position_ecef, dtype=float)
    sun = np.asarray(sun_position_ecef, dtype=float)
    pco = np.asarray(pco, dtype=float)

    # Satellite body Z-axis points toward Earth center.
    k_hat = -r / np.linalg.norm(r)

    # Unit vector from satellite to Sun.
    sun_direction = sun - r
    sun_direction /= np.linalg.norm(sun_direction)

    # Satellite body Y-axis.
    j_hat = np.cross(k_hat, sun_direction)
    j_norm = np.linalg.norm(j_hat)

    if j_norm < 1e-10:
        raise ValueError(
            "Yaw-steering attitude is singular"
        )

    j_hat /= j_norm

    # Satellite body X-axis.
    i_hat = np.cross(j_hat, k_hat)

    rotation = np.column_stack([
        i_hat,
        j_hat,
        k_hat,
    ])

    return r + rotation @ pco

def com_to_apc_orbital(
    position_ecef: np.ndarray,
    velocity_ecef: np.ndarray,
    pco: np.ndarray,
) -> np.ndarray:
    """
    Convert satellite Center of Mass position to
    Antenna Phase Center position.

    Parameters
    ----------
    position_ecef : np.ndarray
        Satellite CoM coordinates [m].

    velocity_ecef : np.ndarray
        Satellite velocity [m/s].

    pco : np.ndarray
        Satellite antenna phase center offset [m]
        in satellite-fixed frame [X, Y, Z].

    Returns
    -------
    np.ndarray
        APC coordinates in ECEF [m].
    """

    k_hat = -position_ecef / np.linalg.norm(position_ecef)

    e_hat = np.cross(position_ecef, velocity_ecef)
    e_hat /= np.linalg.norm(e_hat)

    j_hat = np.cross(k_hat, e_hat)
    j_hat /= np.linalg.norm(j_hat)

    R = np.column_stack([
        j_hat,
        e_hat,
        k_hat,
    ])

    return position_ecef + R @ pco

def apc_to_com(
    position_ecef: np.ndarray,
    velocity_ecef: np.ndarray,
    pco: np.ndarray,
) -> np.ndarray:
    k_hat = -position_ecef / np.linalg.norm(position_ecef)

    e_hat = np.cross(position_ecef, velocity_ecef)
    e_hat /= np.linalg.norm(e_hat)

    j_hat = np.cross(k_hat, e_hat)
    j_hat /= np.linalg.norm(j_hat)

    R = np.column_stack([
        j_hat,
        e_hat,
        k_hat,
    ])

    return position_ecef - R @ pco