from src.precise.database import (
    PreciseOrbitDatabase,
    PreciseClockDatabase,
    BiasDatabase,
)

from src.io.sp3_reader import read_sp3
from src.io.clk_reader import read_clk
from src.io.bias_reader import read_bias

def load_precise_orbits(
    sp3_file: str,
) -> PreciseOrbitDatabase:
    """
    Load an SP3 file into a PreciseOrbitDatabase.
    """

    records = read_sp3(sp3_file)

    db = PreciseOrbitDatabase()

    for record in records:
        db.add(record)

    db.sort()

    return db

def load_precise_clocks(
    clk_file: str,
) -> PreciseClockDatabase:
    """
    Load a RINEX CLK file into a PreciseClockDatabase.

    Parameters
    ----------
    clk_file : str
        Path to the RINEX CLK file.

    Returns
    -------
    PreciseClockDatabase
        Database containing sorted satellite clock records.
    """
    records = read_clk(clk_file)

    db = PreciseClockDatabase()

    for record in records:
        db.add(record)

    db.sort()

    return db

def load_biases(
    bias_file: str,
) -> BiasDatabase:
    """
    Load a Bias-SINEX file into a BiasDatabase.
    """
    records = read_bias(bias_file)

    db = BiasDatabase()

    for record in records:
        db.add(record)

    db.sort()

    return db