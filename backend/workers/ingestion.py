"""Run the independent ingestion worker against the configured backend."""

import argparse
import logging
from time import sleep

from app.core.config import Settings
from app.core.runtime import open_runtime
from app.modules.ingestion import run_once


def main() -> None:
    """Poll durable document work until interrupted, or run a single queue pass."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    with open_runtime(Settings()) as runtime:
        while True:
            try:
                run_once(runtime.platform, runtime.models, runtime.settings)
            except Exception as error:
                if args.once:
                    raise
                logger.warning("worker_poll_failed type=%s", type(error).__name__)
            if args.once:
                return
            sleep(runtime.settings.worker_poll_seconds)


if __name__ == "__main__":
    main()
