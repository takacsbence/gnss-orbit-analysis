from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class PreciseOrbitRecord:
    """
    Single SP3 orbit record.
    """

    gnss_id: str
    sv_id: int

    epoch: datetime

    x: float
    y: float
    z: float

    clock: float | None = None

    def __post_init__(self):

        if self.epoch.tzinfo is None:
            raise ValueError(
                "epoch must be timezone-aware"
            )

        if self.epoch.tzinfo != timezone.utc:
            raise ValueError(
                "epoch must be UTC"
            )

    @property
    def constellation(self) -> str:
        return self.gnss_id

    @property
    def prn(self) -> int:
        return self.sv_id

    @property
    def sat_id(self) -> str:
        return f"{self.gnss_id}{self.sv_id:02d}"

@dataclass
class PreciseClockRecord:
    """
    Precise satellite clock record.

    Attributes
    ----------
    gnss_id : str
        GNSS constellation identifier.
    sv_id : int
        Satellite PRN number.
    epoch : datetime
        Clock epoch on the GPS timescale.
    clock : float
        Satellite clock correction [s].
    std : float | None
        Clock standard deviation [s].
    """

    gnss_id: str
    sv_id: int
    epoch: datetime
    clock: float
    std: float | None = None

    @property
    def sat_id(self) -> str:
        return f"{self.gnss_id}{self.sv_id:02d}"

@dataclass
class BiasRecord:
    """
    Satellite bias record from a Bias-SINEX product.

    Bias values and standard deviations are stored
    in seconds.
    """

    sat_id: str
    svn: str
    bias_type: str
    obs1: str
    obs2: str | None
    start: datetime
    end: datetime
    value: float
    std: float | None = None

    def is_valid(self, epoch: datetime) -> bool:
        """
        Check whether the bias is valid at the epoch.

        The validity interval is [start, end).
        """
        return self.start <= epoch < self.end