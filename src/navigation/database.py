from datetime import datetime
from collections import defaultdict

from src.navigation.models import (
    BroadcastEphemeris,
)

class EphemerisDatabase:
    """
    In-memory ephemeris database.

    Ephemerides are grouped by satellite using the tuple

        (constellation, prn)

    as key.

    The database provides efficient retrieval of all
    ephemerides for a satellite and lookup of the record
    closest to a requested epoch.
    """

    def __init__(self):
        """
        Create an empty ephemeris database.
        """

        self._satellites = defaultdict(list)

        self._ephemerides = {}

        self._ephemeris_keys = set()

        # GPS Klobuchar coefficients
        self.klobuchar_alpha = None
        self.klobuchar_beta = None

    def add(
            self,
            eph: BroadcastEphemeris,
            deduplicate: bool = False,
    ) -> bool:
        """
        Add an ephemeris record to the database.

        Parameters
        ----------
        eph : BroadcastEphemeris
            Broadcast ephemeris to add.
        deduplicate : bool
            Skip duplicate ephemerides if True.

        Returns
        -------
        bool
            True if the record was added, False if it was a duplicate.
        """

        key = (
            eph.sat_id,
            eph.gps_week,
            eph.toe,
            eph.iode,
            eph.iodc,
        )

        if deduplicate and key in self._ephemeris_keys:
            return False

        self._satellites[eph.sat_id].append(eph)

        self._ephemeris_keys.add(key)

        return True

    def sort(self):
        """
        Sort ephemerides of each satellite by epoch.

        This should be called once after all records
        have been loaded.
        """

        for records in self._satellites.values():

            records.sort(
                key=lambda r: r.epoch
            )

    def size(self):
        """
        Return the total number of ephemeris records.
        """

        return sum(
            len(v)
            for v in self._satellites.values()
        )

    def satellites(self):
        """
        Return all satellites present in the database.

        Returns
        -------
        iterable
            Collection of (constellation, prn) keys.
        """

        return self._satellites.keys()

    def get_all(
            self,
            sat_id: str,
    ):
        """
        Return all ephemerides for a satellite.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).

        Returns
        -------
        list[Ephemeris]
            All ephemerides available for the satellite.
        """

        return self._satellites.get(
            sat_id,
            [],
        )

    def get_closest(
            self,
            sat_id: str,
            epoch,
    ):
        """
        Return the ephemeris whose reference epoch is closest to the
        requested epoch.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).

        epoch : datetime
            Epoch of interest.

        Returns
        -------
        Ephemeris | None
            Ephemeris with the closest reference epoch,
            regardless of whether that reference epoch
            is before or after the requested epoch.

            Returns None if the satellite is not present
            in the database.
        """

        records = self.get_all(sat_id)

        if not records:
            return None

        return min(
            records,
            key=lambda r: abs(
                (r.epoch - epoch).total_seconds()
            ),
        )

    def get_by_iode(
            self,
            sat_id: str,
            iode: int,
            epoch: datetime,
    ) -> BroadcastEphemeris | None:
        """
        Return the ephemeris matching the specified IODE.

        If multiple records have the same IODE, select the
        ephemeris whose reference epoch is closest to the
        requested epoch.

        Parameters
        ----------
        sat_id : str
            Canonical satellite identifier.
        iode : int
            Issue of Data Ephemeris.
        epoch : datetime
            Requested epoch.

        Returns
        -------
        BroadcastEphemeris | None
            Matching ephemeris or None.
        """

        matches = [
            eph
            for eph in self.get_all(sat_id)
            if eph.iode == iode
        ]

        if not matches:
            return None

        return min(
            matches,
            key=lambda eph: abs(
                (eph.epoch - epoch).total_seconds()
            ),
        )

    def __len__(self):
        """
        Return the number of ephemeris records.
        """

        return sum(
            len(records)
            for records in self._satellites.values()
        )