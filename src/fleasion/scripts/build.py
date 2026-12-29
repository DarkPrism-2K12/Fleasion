"""Build the standalone DarkPrism desktop application."""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

from ._logger import setup_script_logging
from ._pyinstaller import run_pyinstaller

log = logging.getLogger(__name__)

CLEAN_BUILD_ENV = "DARKPRISM_CLEAN_BUILD"
REPRODUCIBLE_ENV = {
    "PYTHONHASHSEED": "0",
    "SOURCE_DATE_EPOCH": "0",
    "LC_ALL": "C.UTF-8",
    "TZ": "UTC",
}


class _BuildArgumentParser(argparse.ArgumentParser):
    """Argument parser for the standalone DarkPrism build."""

    def __init__(self) -> None:
        super().__init__(description="Build the standalone DarkPrism application.")
        self.add_argument(
            "--clean",
            action="store_true",
            help="discard PyInstaller caches and temporary build files",
        )


def main(arguments: list[str] | None = None) -> int:
    """Build DarkPrism with its platform-aware PyInstaller specification."""
    options = _BuildArgumentParser().parse_args(arguments)
    setup_script_logging()

    # Environment changes such as PYTHONHASHSEED only apply after a new interpreter starts.
    if any(os.environ.get(name) != value for name, value in REPRODUCIBLE_ENV.items()):
        environment = os.environ.copy()
        environment.update(REPRODUCIBLE_ENV)
        command = [sys.executable, "-m", "fleasion.scripts.build"]
        if options.clean:
            command.append("--clean")
        log.info("Restarting build with reproducible environment")
        result = subprocess.run(
            command,
            cwd=Path.cwd(),
            env=environment,
            check=False,
            shell=False,
        )
        return result.returncode

    os.environ[CLEAN_BUILD_ENV] = "1" if options.clean else "0"
    pyinstaller_arguments = ["--noconfirm", "DarkPrism.spec"]
    if options.clean:
        pyinstaller_arguments.insert(0, "--clean")

    log.info("Building DarkPrism from %s", Path.cwd())
    run_pyinstaller(pyinstaller_arguments, skip_setup_logging=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
