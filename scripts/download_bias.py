import logging
from datetime import datetime, timezone
from pathlib import Path

from src.precise.download_bias_file import (
    download_igs_bias,
)
from src.navigation.download_nav_file import (
    decompress_gzip,
)
from src.utils.logging_utils import setup_logging


def main():
    setup_logging()

    logger = logging.getLogger(__name__)

    project_root = Path(__file__).resolve().parent.parent

    output_dir = (
        project_root
        / "data"
        / "bias"
    )

    compressed_bias_file = download_igs_bias(
        epoch=datetime(
            2026, 12, 12,
            tzinfo=timezone.utc,
        ),
        output_dir=output_dir,
        product="RAP",
    )

    decompressed_bias_file = decompress_gzip(
        compressed_bias_file
    )

    logger.info(
        "Bias file ready: %s",
        decompressed_bias_file,
    )


if __name__ == "__main__":
    main()