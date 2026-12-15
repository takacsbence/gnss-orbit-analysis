import logging
from datetime import date
from pathlib import Path
from netrc import netrc

import requests

from src.utils.time_utils import datetime_to_gps_time

logger = logging.getLogger(__name__)


def build_clk_filename(
    epoch: date,
    product: str = "RAP",
) -> str:
    """
    Build CODE precise clock filename.
    """
    year = epoch.year
    doy = epoch.timetuple().tm_yday

    return (
        f"COD0OPS{product}_"
        f"{year}{doy:03d}0000_"
        f"01D_30S_CLK.CLK.gz"
    )


def build_clk_url(
    epoch: date,
    product: str = "RAP",
) -> str:
    """
    Build CDDIS URL for a CODE precise clock product.
    """
    week, _ = datetime_to_gps_time(epoch)

    filename = build_clk_filename(
        epoch=epoch,
        product=product,
    )

    return (
        f"https://cddis.nasa.gov/archive/gnss/products/"
        f"{week}/{filename}"
    )


def download_igs_clk(
    epoch: date,
    output_dir: Path,
    product: str = "RAP",
) -> Path:
    """
    Download a CODE precise clock file from CDDIS.

    Returns
    -------
    Path
        Path to the downloaded compressed CLK file.
    """
    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    filename = build_clk_filename(
        epoch=epoch,
        product=product,
    )

    output_file = output_dir / filename

    if output_file.is_file():
        logger.info(
            "CLK file already exists: %s",
            output_file,
        )
        return output_file

    url = build_clk_url(
        epoch=epoch,
        product=product,
    )

    auth = netrc().authenticators(
        "urs.earthdata.nasa.gov"
    )

    if auth is None:
        raise RuntimeError(
            "Earthdata credentials not found in .netrc/_netrc"
        )

    username, _, password = auth

    logger.info("Downloading CLK: %s", url)

    with requests.get(
        url,
        auth=(username, password),
        stream=True,
        timeout=60,
    ) as response:

        response.raise_for_status()

        with open(output_file, "wb") as f:
            for chunk in response.iter_content(
                chunk_size=8192
            ):
                if chunk:
                    f.write(chunk)

    logger.info(
        "Downloaded CLK file: %s",
        output_file,
    )

    return output_file