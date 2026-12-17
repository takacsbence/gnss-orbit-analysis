import logging

from pathlib import Path
from datetime import datetime, timezone, timedelta

import numpy as np

from src.navigation.loader import load_ephemerides
from src.navigation.loader import load_rtcm_ephemerides
from src.navigation.orbit_calculator import OrbitCalculator

from src.precise.loader import (
    load_precise_orbits,
    load_precise_clocks,
    load_biases,
)

from src.precise.orbit_calculator import (
    PreciseOrbitCalculator,
)

from src.precise.clock_calculator import (
    PreciseClockCalculator,
)



from src.corrections.loader import load_corrections
from src.corrections.ocb_correction import compute_orbit_correction

from src.antenna.transforms import com_to_apc_orbital, com_to_apc_yaw_steering
from src.antenna.antex import load_antex

from src.corrections.loader_rtcm import load_rtcm_corrections

from src.utils.constants import SPEED_OF_LIGHT

from src.antenna.sun_position import compute_sun_position

from src.utils.logging_utils import setup_logging
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def ecef_to_rac(delta, position, velocity):
    """
    Transform an ECEF position difference into RAC components.

    Parameters
    ----------
    delta : ndarray
        ECEF position difference [m].
    position : ndarray
        Reference satellite position in ECEF [m].
    velocity : ndarray
        Reference satellite velocity in ECEF [m/s].

    Returns
    -------
    ndarray
        Radial, along-track and cross-track components [m].
    """

    er = position / np.linalg.norm(position)

    ec = np.cross(position, velocity)
    ec /= np.linalg.norm(ec)

    ea = np.cross(ec, er)

    return np.array([
        np.dot(delta, er),
        np.dot(delta, ea),
        np.dot(delta, ec),
    ])

def print_orbit_statistics(results):
    """
    Print orbit error statistics for broadcast and
    SSR-corrected satellite positions.
    """

    if not results:
        logger.warning("No orbit comparison results")
        return

    def rms(values):
        values = np.asarray(values, dtype=float)
        return np.sqrt(np.mean(values ** 2))

    logger.info("")
    logger.info("GPS orbit error statistics")
    logger.info("=" * 65)

    logger.info(
        "Number of samples: %d",
        len(results),
    )

    logger.info(
        "%-20s %12s %12s",
        "Metric",
        "NAV [m]",
        "SSR [m]",
    )

    logger.info("-" * 50)

    metrics = [
        ("3D RMS", "nav_3d", "ssr_3d", rms),
        ("3D MEAN", "nav_3d", "ssr_3d", np.mean),
        ("3D MAX", "nav_3d", "ssr_3d", np.max),
        ("Radial RMS", "nav_r", "ssr_r", rms),
        ("Along-track RMS", "nav_a", "ssr_a", rms),
        ("Cross-track RMS", "nav_c", "ssr_c", rms),
    ]

    for label, nav_key, ssr_key, function in metrics:

        nav_values = [
            result[nav_key]
            for result in results
        ]

        ssr_values = [
            result[ssr_key]
            for result in results
        ]

        logger.info(
            "%-20s %12.4f %12.4f",
            label,
            function(nav_values),
            function(ssr_values),
        )

    logger.info("")
    logger.info("Per-satellite 3D RMS")
    logger.info("-" * 55)

    logger.info(
        "%-5s %8s %12s %12s",
        "SAT",
        "N",
        "NAV [m]",
        "SSR [m]",
    )

    satellites = sorted({
        result["sat_id"]
        for result in results
    })

    for sat_id in satellites:

        satellite_results = [
            result
            for result in results
            if result["sat_id"] == sat_id
        ]

        nav_errors = [
            result["nav_3d"]
            for result in satellite_results
        ]

        ssr_errors = [
            result["ssr_3d"]
            for result in satellite_results
        ]

        logger.info(
            "%-5s %8d %12.4f %12.4f",
            sat_id,
            len(satellite_results),
            rms(nav_errors),
            rms(ssr_errors),
        )


def print_satellite_rac_statistics(results):
    """
    Print per-satellite RMS and mean SSR orbit differences
    in the radial, along-track and cross-track directions.
    """

    def rms(values):
        values = np.asarray(values, dtype=float)
        return np.sqrt(np.mean(values ** 2))

    logger.info("")
    logger.info("Per-satellite SSR RAC statistics")
    logger.info("-" * 85)

    logger.info(
        "%-5s %10s %10s %10s %10s %10s %10s",
        "SAT",
        "R RMS",
        "A RMS",
        "C RMS",
        "R MEAN",
        "A MEAN",
        "C MEAN",
    )

    satellites = sorted({
        result["sat_id"]
        for result in results
    })

    for sat_id in satellites:

        records = [
            result
            for result in results
            if result["sat_id"] == sat_id
        ]

        r = np.array([
            result["ssr_r"]
            for result in records
        ])

        a = np.array([
            result["ssr_a"]
            for result in records
        ])

        c = np.array([
            result["ssr_c"]
            for result in records
        ])

        logger.info(
            "%-5s %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f",
            sat_id,
            rms(r),
            rms(a),
            rms(c),
            np.mean(r),
            np.mean(a),
            np.mean(c),
        )

def print_clock_statistics(results):
    """ Print GPS satellite clock error statistics.

    Compare broadcast and SSR-corrected satellite clocks
    against precise SP3 clocks.

    All clock differences are expressed in meters.
    """

    if not results:
        logger.warning("No clock comparison results")
        return

    def rms(values):
        values = np.asarray(values, dtype=float)
        return np.sqrt(np.mean(values ** 2))

    nav_errors = np.array([
        result["nav_error"]
        for result in results
    ])

    ssr_errors = np.array([
        result["ssr_error"]
        for result in results
    ])

    logger.info("")
    logger.info("GPS clock error statistics")
    logger.info("=" * 65)
    logger.info("Number of samples: %d", len(results))

    logger.info(
        "%-20s %12s %12s",
        "Metric",
        "NAV [m]",
        "SSR [m]",
    )
    logger.info("-" * 50)

    metrics = [
        ("RMS", rms),
        ("MEAN", np.mean),
        ("STD", np.std),
        ("MIN", np.min),
        ("MAX", np.max),
    ]

    for label, function in metrics:
        logger.info(
            "%-20s %12.4f %12.4f",
            label,
            function(nav_errors),
            function(ssr_errors),
        )

    logger.info("")
    logger.info("Per-satellite clock error statistics")
    logger.info("-" * 85)

    logger.info(
        "%-5s %8s %12s %12s %12s %12s %12s %12s",
        "SAT",
        "N",
        "NAV RMS",
        "SSR RMS",
        "NAV MEAN",
        "SSR MEAN",
        "NAV STD",
        "SSR STD",
    )

    satellites = sorted({
        result["sat_id"]
        for result in results
    })

    for sat_id in satellites:
        records = [
            result
            for result in results
            if result["sat_id"] == sat_id
        ]

        nav = np.array([
            result["nav_error"]
            for result in records
        ])

        ssr = np.array([
            result["ssr_error"]
            for result in records
        ])

        logger.info(
            "%-5s %8d %12.4f %12.4f %12.4f %12.4f %12.4f %12.4f",
            sat_id,
            len(records),
            rms(nav),
            rms(ssr),
            np.mean(nav),
            np.mean(ssr),
            np.std(nav),
            np.std(ssr),
        )


def print_clock_datum_statistics(results):
    """
    Print clock error statistics after removing the
    epoch-wise median clock offset.

    NAV and SSR offsets are estimated independently.
    All differences are expressed in meters.
    """

    if not results:
        logger.warning("No clock comparison results")
        return

    def rms(values):
        values = np.asarray(values, dtype=float)
        return np.sqrt(np.mean(values ** 2))

    # Group clock errors by epoch
    epochs = {}

    for result in results:
        epoch = result["epoch"]

        if epoch not in epochs:
            epochs[epoch] = []

        epochs[epoch].append(result)

    corrected_results = []
    datum_offsets = []

    for epoch, records in sorted(epochs.items()):

        nav_errors = np.array([
            r["nav_error"]
            for r in records
        ])

        ssr_errors = np.array([
            r["ssr_error"]
            for r in records
        ])

        # Estimate common clock offsets
        nav_offset = np.median(nav_errors)
        ssr_offset = np.median(ssr_errors)

        datum_offsets.append({
            "epoch": epoch,
            "nav_offset": nav_offset,
            "ssr_offset": ssr_offset,
            "n_satellites": len(records),
        })

        # Remove epoch-wise common offsets
        for record in records:
            corrected_results.append({
                "sat_id": record["sat_id"],
                "epoch": epoch,
                "nav_error": (
                    record["nav_error"] - nav_offset
                ),
                "ssr_error": (
                    record["ssr_error"] - ssr_offset
                ),
            })

    # Overall statistics
    nav = np.array([
        r["nav_error"]
        for r in corrected_results
    ])

    ssr = np.array([
        r["ssr_error"]
        for r in corrected_results
    ])

    logger.info("")
    logger.info("GPS clock datum-corrected statistics")
    logger.info("=" * 65)

    logger.info(
        "Number of samples: %d",
        len(corrected_results),
    )

    logger.info(
        "Number of epochs: %d",
        len(epochs),
    )

    logger.info(
        "%-20s %12s %12s",
        "Metric",
        "NAV [m]",
        "SSR [m]",
    )

    logger.info("-" * 50)

    metrics = [
        ("RMS", rms),
        ("MEAN", np.mean),
        ("STD", np.std),
        ("MIN", np.min),
        ("MAX", np.max),
    ]

    for label, function in metrics:
        logger.info(
            "%-20s %12.4f %12.4f",
            label,
            function(nav),
            function(ssr),
        )

    # Per-satellite statistics
    logger.info("")
    logger.info("Per-satellite datum-corrected clock statistics")
    logger.info("-" * 85)

    logger.info(
        "%-5s %8s %12s %12s %12s %12s",
        "SAT",
        "N",
        "NAV RMS",
        "SSR RMS",
        "NAV MEAN",
        "SSR MEAN",
    )

    satellites = sorted({
        r["sat_id"]
        for r in corrected_results
    })

    for sat_id in satellites:

        records = [
            r
            for r in corrected_results
            if r["sat_id"] == sat_id
        ]

        nav = np.array([
            r["nav_error"]
            for r in records
        ])

        ssr = np.array([
            r["ssr_error"]
            for r in records
        ])

        logger.info(
            "%-5s %8d %12.4f %12.4f %12.4f %12.4f",
            sat_id,
            len(records),
            rms(nav),
            rms(ssr),
            np.mean(nav),
            np.mean(ssr),
        )

    # Common clock offset statistics
    nav_offsets = np.array([
        r["nav_offset"]
        for r in datum_offsets
    ])

    ssr_offsets = np.array([
        r["ssr_offset"]
        for r in datum_offsets
    ])

    logger.info("")
    logger.info("Epoch-wise median clock offsets")
    logger.info("-" * 50)

    logger.info(
        "%-20s %12s %12s",
        "Metric",
        "NAV [m]",
        "SSR [m]",
    )

    logger.info(
        "%-20s %12.4f %12.4f",
        "MEAN",
        np.mean(nav_offsets),
        np.mean(ssr_offsets),
    )

    logger.info(
        "%-20s %12.4f %12.4f",
        "STD",
        np.std(nav_offsets),
        np.std(ssr_offsets),
    )

def print_clock_correlation_statistics(results):
    """
    Analyze the correlation between broadcast clock errors
    and SSR clock corrections for each satellite.

    All clock differences and corrections are expressed
    in meters.
    """

    if not results:
        logger.warning("No clock comparison results")
        return

    logger.info("")
    logger.info("GPS SSR clock correlation statistics")
    logger.info("=" * 105)

    logger.info(
        "%-5s %6s %11s %11s %11s %10s %11s %11s %10s",
        "SAT",
        "N",
        "NAV MEAN",
        "C0 MEAN",
        "C0 STD",
        "CORR",
        "NAV STD",
        "SSR STD",
        "CHANGE %",
    )

    logger.info("-" * 105)

    satellites = sorted({
        result["sat_id"]
        for result in results
    })

    correlations = []

    for sat_id in satellites:

        records = sorted(
            [
                result
                for result in results
                if result["sat_id"] == sat_id
            ],
            key=lambda r: r["epoch"],
        )

        nav_errors = np.array([
            r["nav_error"]
            for r in records
        ], dtype=float)

        ssr_errors = np.array([
            r["ssr_error"]
            for r in records
        ], dtype=float)

        corrections = np.array([
            r["ssr_clock"]
            for r in records
        ], dtype=float)

        # Remove satellite-specific mean values
        nav_centered = (
            nav_errors - np.mean(nav_errors)
        )

        corr_centered = (
            corrections - np.mean(corrections)
        )

        # Pearson correlation coefficient
        nav_std = np.std(nav_errors)
        corr_std = np.std(corrections)
        ssr_std = np.std(ssr_errors)

        if nav_std > 0 and corr_std > 0:
            correlation = np.corrcoef(
                nav_centered,
                corr_centered,
            )[0, 1]
        else:
            correlation = np.nan

        # Relative change in clock error STD
        if nav_std > 0:
            change = (
                (ssr_std / nav_std - 1.0) * 100.0
            )
        else:
            change = np.nan

        if np.isfinite(correlation):
            correlations.append(correlation)

        logger.info(
            "%-5s %6d %11.4f %11.4f %11.4f "
            "%10.4f %11.4f %11.4f %10.2f",
            sat_id,
            len(records),
            np.mean(nav_errors),
            np.mean(corrections),
            corr_std,
            correlation,
            nav_std,
            ssr_std,
            change,
        )

    if correlations:
        logger.info("")
        logger.info(
            "Mean satellite correlation: %.4f",
            np.mean(correlations),
        )

        logger.info(
            "Median satellite correlation: %.4f",
            np.median(correlations),
        )

def main():
    setup_logging()

    nav_file = (
            PROJECT_ROOT
            / "data"
            / "navigation"
            / "BCEP00BKG02634619.rtcm"
    )

    rtcm_file = (
            PROJECT_ROOT
            / "data"
            / "corrections"
            / "SSRA00BKG02634619.rtcm"
    )

    reference_date = datetime(
        2026, 12, 12,
        tzinfo=timezone.utc,
    )

    sp3_file = (
            PROJECT_ROOT
            / "data"
            / "sp3"
            / "COD0OPSRAP_20263460000_01D_05M_ORB.SP3"
    )

    clk_file = (
            PROJECT_ROOT
            / "data"
            / "clk"
            / "COD0OPSRAP_20263460000_01D_30S_CLK.CLK"
    )

    bias_file = (
            PROJECT_ROOT
            / "data"
            / "bias"
            / "COD0OPSRAP_20263460000_01D_01D_OSB.BIA"
    )

    spartn_file = PROJECT_ROOT / "data" / "corrections" / "20261212185914.spartn"


    antex_db = load_antex(
        PROJECT_ROOT
        / "data"
        / "antenna"
        / "igs20.atx"
    )

    logger.info(
        "Loaded %d antennas",
        len(antex_db.records),
    )

    """
    nav_db = load_ephemerides(
        nav_file
    )

    logger.info(
        "Loaded %d ephemerides",
        len(nav_db),
    )
    """

    nav_db = load_rtcm_ephemerides(
        nav_file=nav_file,
        reference_date=reference_date,
    )

    logger.info(
        "Loaded %d RTCM broadcast ephemerides",
        len(nav_db),
    )

    precise_db = load_precise_orbits(
        sp3_file,
    )

    logger.info(
        "Loaded %d precise orbit records",
        len(precise_db),
    )

    
    corr_db = load_corrections(spartn_file)
    stats = corr_db.statistics()

    logger.info(
        "Loaded corrections: "
        "OCB=%d records (%d satellites), "
        "HPAC=%d records (%d areas), "
        "GAD=%d records (%d areas)",
        stats["ocb_records"],
        stats["ocb_satellites"],
        stats["hpac_records"],
        stats["hpac_area_ids"],
        stats["gad_records"],
        stats["gad_area_ids"],
    )
    
    """
    corr_db = load_rtcm_corrections(
        input_file=rtcm_file,
        approximate_date=reference_date,
    )
    """
    stats = corr_db.statistics()

    logger.info(
        "Loaded RTCM corrections: "
        "OCB=%d records (%d satellites)",
        stats["ocb_records"],
        stats["ocb_satellites"],
    )

    clock_db = load_precise_clocks(clk_file)

    logger.info(
        "Loaded %d precise clock records",
        len(clock_db),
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


    clock_calc = PreciseClockCalculator(
        clock_db,
    )

    nav_calc = OrbitCalculator()

    precise_calc = PreciseOrbitCalculator(
        precise_db,
    )

    results = []
    clock_results = []

    validation_results = []

    processed = set()

    sun_positions = {}

    for sat_id, corrections in corr_db.ocb.items():

        if not sat_id.startswith(("G", "E")):
            continue

        for corr in corrections[:]:

            key = (sat_id, corr.epoch)

            if key in processed:
                continue

            processed.add(key)

            if not corr.orbit_present:
                continue

            epoch = corr.epoch

            if epoch not in sun_positions:
                sun_epoch = epoch - timedelta(seconds=18)
                sun_positions[epoch] = compute_sun_position(sun_epoch)

            sun_pos = sun_positions[epoch]

            orbit_corr = corr

            iode = orbit_corr.get_iode()

            if iode is None:
                print(sat_id, epoch)
                continue

            eph = nav_db.get_by_iode(
                sat_id,
                orbit_corr.get_iode(),
                epoch,
            )

            if eph is None:
                logger.debug(
                    "Skipping %s: no ephemeris found",
                    sat_id,
                )
                continue

            if eph.iode is None:
                logger.debug(
                    "Skipping %s: no ephemeris iode found",
                    sat_id,
                )
                continue

            ssr_iode = orbit_corr.get_iode()

            iode_match = eph.iode == ssr_iode

            toe_age = (
                    epoch - eph.time
            ).total_seconds()

            validation_results.append({
                "sat_id": sat_id,
                "epoch": epoch,
                "ssr_iode": ssr_iode,
                "eph_iode": eph.iode,
                "toe_age": toe_age,
                "iode_match": iode_match,
            })

            nav_pos = nav_calc.compute_position(
                eph,
                epoch,
            )

            dxyz = compute_orbit_correction(
                nav_pos.pos,
                nav_pos.vel,
                orbit_corr,
            )

            if not precise_db.get_all(sat_id):
                logger.debug(
                    "Skipping %s: not present in SP3",
                    sat_id,
                )
                continue

            try:
                precise_pos = precise_calc.compute_position(
                    sat_id,
                    epoch,
                )
            except (ValueError, IndexError) as exc:
                logger.debug(
                    "Skipping %s at %s: SP3 interpolation failed: %s",
                    sat_id,
                    epoch,
                    exc,
                )
                continue


            if sat_id.startswith("G"):
                frequency = "G01"
            elif sat_id.startswith("E"):
                frequency = "E01"
            else:
                continue

            pco = antex_db.get_pco(
                sat_id=sat_id,
                epoch=epoch,
                frequency=frequency,
            )

            pco_vector = np.array([
                pco.north,
                pco.east,
                pco.up,
            ])

            sp3_apc = com_to_apc_yaw_steering(
                position_ecef=precise_pos.pos,
                sun_position_ecef=sun_pos,
                pco=pco_vector,
            )

            corrected_pos = nav_pos.pos - dxyz

            nav_delta = nav_pos.pos - sp3_apc
            ssr_delta = corrected_pos - sp3_apc

            nav_rac = ecef_to_rac(
                nav_delta,
                precise_pos.pos,
                precise_pos.vel,
            )

            ssr_rac = ecef_to_rac(
                ssr_delta,
                precise_pos.pos,
                precise_pos.vel,
            )


            results.append({
                "sat_id": sat_id,
                "epoch": epoch,
                "nav_3d": np.linalg.norm(nav_delta),
                "ssr_3d": np.linalg.norm(ssr_delta),
                "nav_r": nav_rac[0],
                "nav_a": nav_rac[1],
                "nav_c": nav_rac[2],
                "ssr_r": ssr_rac[0],
                "ssr_a": ssr_rac[1],
                "ssr_c": ssr_rac[2],
            })

            # Satellite clock validation

            nav_clock = nav_calc.compute_clock_correction(
                eph,
                epoch,
            )

            if not corr.clock_present:
                continue

            clock_corr = corr

            ssr_clock = clock_corr.get_clock_correction(
                epoch
            )

            try:
                """
                precise_clock = precise_calc.compute_clock(
                    sat_id,
                    epoch,
                )
                """
                precise_clock = clock_calc.compute_clock(sat_id, epoch)
            except (ValueError, IndexError) as exc:
                logger.debug(
                    "%s %s: SP3 clock interpolation failed: %s",
                    epoch,
                    sat_id,
                    exc,
                )
                continue

            # Convert clock values to meters

            nav_clock_m = nav_clock * SPEED_OF_LIGHT
            precise_clock_m = precise_clock * SPEED_OF_LIGHT

            # Broadcast clock error relative to SP3

            nav_error = nav_clock_m - precise_clock_m

            # SSR-corrected clock error relative to SP3

            ssr_error = (
                    nav_clock_m
                    + ssr_clock
                    - precise_clock_m
            )

            clock_results.append({
                "sat_id": sat_id,
                "epoch": epoch,
                "nav_clock": nav_clock_m,
                "precise_clock": precise_clock_m,
                "ssr_clock": ssr_clock,
                "nav_error": nav_error,
                "ssr_error": ssr_error,
                "clock_age": (
                        epoch - corr.epoch
                ).total_seconds(),
            })

    #print_orbit_statistics(results)

    print_satellite_rac_statistics(results)

    print_clock_statistics(clock_results)

    #print_clock_datum_statistics(clock_results)

    #print_clock_correlation_statistics(clock_results)

if __name__ == "__main__":
    main()