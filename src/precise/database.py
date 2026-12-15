from collections import defaultdict
from datetime import datetime

from src.precise.models import (
    PreciseOrbitRecord,
    PreciseClockRecord,
    BiasRecord,
)

class PreciseOrbitDatabase:
    """
    In-memory database of precise orbit records.

    SP3 orbit records are grouped by satellite identifier
    (e.g. G01, E11, C19, R05).

    The database provides efficient access to all records of a
    satellite, retrieval of the record closest to a given epoch
    and access to surrounding records required for interpolation.
    """

    def __init__(self):
        """
        Create an empty precise orbit database.
        """
        self._satellites = defaultdict(list)

    def add(
        self,
        record: PreciseOrbitRecord,
    ):
        """
        Add a precise orbit record to the database.

        Parameters
        ----------
        record : PreciseOrbitRecord
            Precise orbit record to be stored.
        """

        self._satellites[
            record.sat_id
        ].append(record)

    def sort(self):
        """
        Sort records of each satellite by epoch.

        This should be called once after all SP3 records
        have been loaded.
        """

        for records in self._satellites.values():

            records.sort(
                key=lambda r: r.epoch
            )

    def get_all(
        self,
        sat_id: str,
    ) -> list[PreciseOrbitRecord]:
        """
        Return all orbit records of a satellite.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).

        Returns
        -------
        list[PreciseOrbitRecord]
            Orbit records sorted by epoch.
        """

        return self._satellites.get(
            sat_id,
            [],
        )

    def satellites(
            self,
    ) -> list:
        """
        Return all satellites present in the database.

        Returns
        -------
        iterable[str]
            Collection of satellite identifiers.
        """

        return self._satellites.keys()

    def __len__(self):
        """
        Return the total number of orbit records.

        Returns
        -------
        int
            Number of records stored in the database.
        """

        return sum(
            len(records)
            for records in self._satellites.values()
        )

    def get_closest(
            self,
            sat_id: str,
            epoch: datetime,
    )-> PreciseOrbitRecord | None:
        """
        Return the record closest to the requested epoch.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).

        epoch : datetime
            Epoch of interest.

        Returns
        -------
        PreciseOrbitRecord | None
            Orbit record with the closest epoch or None if the
            satellite is not present in the database.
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

    def get_surrounding(
            self,
            sat_id: str,
            epoch: datetime,
            n: int = 9,
    ) -> list[PreciseOrbitRecord]:
        """
        Return orbit records surrounding a requested epoch.

        The returned records are intended for interpolation.
        If fewer than ``n`` records are available, all records
        of the satellite are returned.

        Parameters
        ----------
        sat_id : str
            Satellite identifier (e.g. G01, E11, C19, R05).

        epoch : datetime
            Requested interpolation epoch.

        n : int, optional
            Number of surrounding samples to return.
            Default is 9.

        Returns
        -------
        list[PreciseOrbitRecord]
            Orbit records surrounding the requested epoch.
        """

        records = self.get_all(sat_id)

        if len(records) < n:
            return records

        idx = min(
            range(len(records)),
            key=lambda i: abs(
                (
                        records[i].epoch
                        - epoch
                ).total_seconds()
            ),
        )

        half = n // 2

        start = max(
            0,
            idx - half,
        )

        end = start + n

        if end > len(records):
            end = len(records)
            start = end - n

        return records[start:end]

class PreciseClockDatabase:
    """
    In-memory database of precise satellite clock records.

    RINEX CLK records are grouped by satellite identifier
    (e.g. G01, E11, C19, R05).

    The database provides access to all clock records of a
    satellite, retrieval of the closest record and selection
    of surrounding records required for interpolation.
    """

    def __init__(self):
        """
        Create an empty precise clock database.
        """
        self._satellites = defaultdict(list)

    def add(
        self,
        record: PreciseClockRecord,
    ):
        """
        Add a precise clock record to the database.

        Parameters
        ----------
        record : PreciseClockRecord
            Precise clock record to be stored.
        """
        self._satellites[
            record.sat_id
        ].append(record)

    def sort(self):
        """
        Sort clock records of each satellite by epoch.

        This should be called once after all CLK records
        have been loaded.
        """
        for records in self._satellites.values():
            records.sort(
                key=lambda r: r.epoch
            )

    def get_all(
        self,
        sat_id: str,
    ) -> list:
        """
        Return all clock records of a satellite.

        Parameters
        ----------
        sat_id : str
            Satellite identifier.

        Returns
        -------
        list[PreciseClockRecord]
            Clock records sorted by epoch.
        """
        return self._satellites.get(
            sat_id,
            [],
        )

    def satellites(self) -> list:
        """
        Return all satellites present in the database.
        """
        return list(self._satellites.keys())

    def __len__(self):
        """
        Return the total number of clock records.
        """
        return sum(
            len(records)
            for records in self._satellites.values()
        )

    def get_closest(
        self,
        sat_id: str,
        epoch: datetime,
    ) -> PreciseClockRecord | None:
        """
        Return the clock record closest to the requested epoch.

        Parameters
        ----------
        sat_id : str
            Satellite identifier.
        epoch : datetime
            Requested epoch.

        Returns
        -------
        PreciseClockRecord | None
            Closest clock record, or None if unavailable.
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

    def get_surrounding(
        self,
        sat_id: str,
        epoch: datetime,
        n: int = 2,
    ) -> list:
        """
        Return clock records surrounding a requested epoch.

        Parameters
        ----------
        sat_id : str
            Satellite identifier.
        epoch : datetime
            Requested interpolation epoch.
        n : int, optional
            Number of samples to return. Default is 2.

        Returns
        -------
        list[PreciseClockRecord]
            Clock records surrounding the requested epoch.
        """
        if n < 1:
            raise ValueError(
                "Number of samples must be positive"
            )

        records = self.get_all(sat_id)

        if len(records) <= n:
            return records

        idx = min(
            range(len(records)),
            key=lambda i: abs(
                (
                    records[i].epoch - epoch
                ).total_seconds()
            ),
        )

        half = n // 2

        start = max(
            0,
            idx - half,
        )

        end = start + n

        if end > len(records):
            end = len(records)
            start = end - n

        return records[start:end]

class BiasDatabase:
    """
    In-memory database of satellite bias records.

    Records are indexed by satellite, bias type
    and observation identifiers.
    """

    def __init__(self):
        self._biases = defaultdict(list)

    def add(
        self,
        record: BiasRecord,
    ):
        """
        Add a satellite bias record.
        """
        key = (
            record.sat_id,
            record.bias_type,
            record.obs1,
            record.obs2,
        )

        self._biases[key].append(record)

    def sort(self):
        """
        Sort bias records by validity start epoch.
        """
        for records in self._biases.values():
            records.sort(
                key=lambda r: r.start
            )

    def get_all(
        self,
        sat_id: str,
        bias_type: str = "OSB",
        obs1: str | None = None,
        obs2: str | None = None,
    ) -> list:
        """
        Return matching satellite bias records.
        """
        results = []

        for key, records in self._biases.items():
            sat, kind, signal1, signal2 = key

            if sat != sat_id:
                continue

            if kind != bias_type:
                continue

            if obs1 is not None and signal1 != obs1:
                continue

            if obs2 is not None and signal2 != obs2:
                continue

            results.extend(records)

        return sorted(
            results,
            key=lambda r: r.start,
        )

    def get_bias(
        self,
        sat_id: str,
        epoch: datetime,
        obs1: str,
        obs2: str | None = None,
        bias_type: str = "OSB",
    ) -> BiasRecord | None:
        """
        Return the bias valid at the requested epoch.
        """
        key = (
            sat_id,
            bias_type,
            obs1,
            obs2,
        )

        records = self._biases.get(key, [])

        for record in records:
            if record.is_valid(epoch):
                return record

        return None

    def satellites(self) -> list:
        """
        Return satellite identifiers in the database.
        """
        return sorted({
            key[0]
            for key in self._biases
        })

    def __len__(self):
        """
        Return the total number of bias records.
        """
        return sum(
            len(records)
            for records in self._biases.values()
        )