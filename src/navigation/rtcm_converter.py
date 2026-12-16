import math

from datetime import datetime

from src.navigation.models import BroadcastEphemeris
from src.utils.time_utils import (
    datetime_to_gps_time,
    resolve_full_week,
    gps_time_to_datetime,
)


def convert_rtcm_1019(
    msg,
    reference_date: datetime,
) -> BroadcastEphemeris:
    """
    Convert an RTCM 1019 GPS navigation message
    to a BroadcastEphemeris object.

    Parameters
    ----------
    msg
        Decoded pyrtcm RTCM 1019 message.
    reference_date : datetime
        Approximate recording date expressed on the GPS
        timescale, using UTC tzinfo without UTC conversion.

    Returns
    -------
    BroadcastEphemeris
        Converted GPS broadcast ephemeris.
    """

    if msg.identity != "1019":
        raise ValueError(
            f"Expected RTCM 1019, got {msg.identity}"
        )

    # Determine the approximate full GPS week.
    current_week, _ = datetime_to_gps_time(
        reference_date
    )

    # Resolve the truncated 10-bit GPS week.
    gps_week = resolve_full_week(
        current_week=current_week,
        truncated_week=int(msg.DF076),
        modulus=1024,
    )

    # Time of ephemeris and clock [GPS seconds of week].
    toe = float(msg.DF093)
    toc = float(msg.DF081)

    # Convert GPS week and TOW to GPS datetime.
    toe_epoch = gps_time_to_datetime(
        gps_week,
        toe,
    )

    toc_epoch = gps_time_to_datetime(
        gps_week,
        toc,
    )

    return BroadcastEphemeris(
        gnss_id="G",
        sv_id=int(msg.DF009),

        # Time tags
        epoch=toc_epoch,
        time=toe_epoch,
        gps_week=gps_week,
        gps_tow=toe,

        # Satellite clock
        af0=msg.DF084,
        af1=msg.DF083,
        af2=msg.DF082,

        # Keplerian parameters
        sqrt_a=msg.DF092,
        e=msg.DF090,
        m0=msg.DF088 * math.pi,
        delta_n=msg.DF087 * math.pi,

        omega=msg.DF099 * math.pi,
        omega0=msg.DF095 * math.pi,
        omega_dot=msg.DF100 * math.pi,

        i0=msg.DF097 * math.pi,
        idot=msg.DF079 * math.pi,

        cuc=msg.DF089,
        cus=msg.DF091,
        crc=msg.DF098,
        crs=msg.DF086,
        cic=msg.DF094,
        cis=msg.DF096,

        toe=toe,
        toc=toc,

        # GPS-specific parameters
        tgd=msg.DF101,
        iodc=int(msg.DF085),
        iode=int(msg.DF071),

        # Quality and health
        ura=float(msg.DF077),
        health=int(msg.DF102),
    )

def convert_rtcm_1045(
    msg,
    reference_date: datetime,
) -> BroadcastEphemeris:
    """
    Convert an RTCM 1045 GAL navigation message
    to a BroadcastEphemeris object.

    Parameters
    ----------
    msg
        Decoded pyrtcm RTCM 1045 Galileo F/NAV message.
    reference_date : datetime
        Approximate recording date expressed on the GPS
        timescale, using UTC tzinfo without UTC conversion.

    Returns
    -------
    BroadcastEphemeris
        Converted Galileo broadcast ephemeris.
    """

    if msg.identity != "1045":
        raise ValueError(
            f"Expected RTCM 1045, got {msg.identity}"
        )

    # Determine the approximate full GPS week.
    current_week, _ = datetime_to_gps_time(
        reference_date
    )

    # Resolve the truncated 10-bit GPS week.
    gal_week = resolve_full_week(
        current_week=current_week - 1024,
        truncated_week=int(msg.DF289),
        modulus=4096,
    )
    gps_week = gal_week + 1024

    # Time of ephemeris and clock [GPS seconds of week].
    toe = float(msg.DF304)
    toc = float(msg.DF293)

    # Convert GPS week and TOW to GPS datetime.
    toe_epoch = gps_time_to_datetime(
        gps_week,
        toe,
    )

    toc_epoch = gps_time_to_datetime(
        gps_week,
        toc,
    )

    return BroadcastEphemeris(
        gnss_id="E",
        sv_id=int(msg.DF252),

        # Time tags
        epoch=toc_epoch,
        time=toe_epoch,
        gps_week=gps_week,
        gps_tow=toe,

        # Satellite clock
        af0=msg.DF296,
        af1=msg.DF295,
        af2=msg.DF294,

        # Keplerian parameters
        sqrt_a=msg.DF303,
        e=msg.DF301,
        m0=msg.DF299 * math.pi,
        delta_n=msg.DF298 * math.pi,

        omega=msg.DF310 * math.pi,
        omega0=msg.DF306 * math.pi,
        omega_dot=msg.DF311 * math.pi,

        i0=msg.DF308 * math.pi,
        idot=msg.DF292 * math.pi,

        cuc=msg.DF300,
        cus=msg.DF302,
        crc=msg.DF309,
        crs=msg.DF297,
        cic=msg.DF305,
        cis=msg.DF307,

        toe=toe,
        toc=toc,

        # GPS-specific parameters
        #tgd=msg.DF101,
        #iodc=int(msg.DF085),
        iode=int(msg.DF290),

        # Quality and health
        #ura=float(msg.DF077),
        health=int(msg.DF314),
    )