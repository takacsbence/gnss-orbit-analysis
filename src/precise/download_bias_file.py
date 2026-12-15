import logging
from datetime import date
from pathlib import Path
from netrc import netrc

import requests

from src.utils.time_utils import datetime_to_gps_time

logger = logging.getLogger(__name__)


def build_bias_filename(
    epoch: date,
    product: str = "RAP",
) -> str:
    """
    Build CODE OSB Bias-SINEX filename.
    """
    year = epoch.year
    doy = epoch.timetuple().tm_yday

    return (
        f"COD0OPS{product}_"
        f"{year}{doy:03d}0000_"
        f"01D_01D_OSB.BIA.gz"
    )


def build_bias_url(
    epoch: date,
    product: str = "RAP",
) -> str:
    """
    Build CDDIS URL for a CODE OSB product.
    """
    week, _ = datetime_to_gps_time(epoch)

    filename = build_bias_filename(
        epoch=epoch,
        product=product,
    )

    return (
        f"https://cddis.nasa.gov/archive/gnss/products/"
        f"{week}/{filename}"
    )


def download_igs_bias(
    epoch: date,
    output_dir: Path,
    product: str = "RAP",
) -> Path:
    """
    Download a CODE OSB Bias-SINEX file.

    Returns
    -------
    Path
        Path to the compressed bias file.
    """
    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    filename = build_bias_filename(
        epoch=epoch,
        product=product,
    )

    output_file = output_dir / filename

    if output_file.is_file():
        logger.info(
            "Bias file already exists: %s",
            output_file,
        )
        return output_file

    url = build_bias_url(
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

    logger.info("Downloading bias file: %s", url)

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
        "Downloaded bias file: %s",
        output_file,
    )

    return output_file