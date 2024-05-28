"""WIP: FileWriter class."""

# TODO (lemeb): Finish this
# CTUS-16

import datetime
import logging
from enum import IntEnum
from io import BytesIO, StringIO
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger("conatus")


class OutputType(IntEnum):
    """Output type enumeration."""

    LOG = 1
    OUT = 2


class FileWriter(BaseModel):
    """File writer class."""

    base_folder: Path
    run_folder: Path
    log_folder: Path
    out_folder: Path
    run_id: str | None

    def _standard_base_folder(self) -> tuple[Path, str]:
        """Retrieve the standard base folder.

        This is the default value for the base folder. It is the current
        working directory, with a `runs` folder, and a timestamped folder
        inside of that.

        We will create the folder if it does not exist, even if we need to
        create parents.

        Returns:
            The base folder and the run ID.
        """
        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y%m%d%H%M%S"
        )
        base_folder = Path.cwd() / "runs"
        return base_folder, timestamp

    def __init__(  # noqa: PLR0913
        # It's fine to have more than 5 arguments
        self,
        base_folder: Path | None = None,
        *,
        run_folder: Path | None = None,
        log_folder: Path | None = None,
        out_folder: Path | None = None,
        run_id: str | None = None,
    ) -> None:
        """Initialize the file writer.

        Args:
            base_folder: The base folder to log run outputs to. Defaults to
                the current working directory / "runs".
            run_folder: The folder to write the outputs of a specific run to.
                Defaults to {base_folder} / {Unix UTC timestamp}.
            log_folder: The folder to write logs to. Defaults to {run_folder} /
                "log".
            out_folder: The folder to write outputs to. Defaults to {run_folder}
                / "out".
            run_id: The ID of the run. Defaults to a Unix UTC timestamp.
        """
        # First, let's get the fallback base folder and the fallback run_id
        # TODO (lemeb): Check for weird cases of run_id and base_folder defined
        # together or separately
        # CTUS-17
        _bf, _rid = self._standard_base_folder()
        _bf = _bf if base_folder is None else base_folder
        _rid = _rid if run_id is None else run_id
        run_folder = _bf / _rid if run_folder is None else run_folder
        log_folder = run_folder / "log" if log_folder is None else log_folder
        out_folder = run_folder / "out" if out_folder is None else out_folder
        super().__init__(
            base_folder=_bf,
            run_folder=run_folder,
            log_folder=log_folder,
            out_folder=out_folder,
            run_id=_rid,
        )

    def write(
        self,
        data: str | bytes | BytesIO | StringIO,
        file_name: str,
        output_type: OutputType = OutputType.LOG,
    ) -> None:
        """Write data to a file.

        We only accept `str`, `bytes`, `BytesIO`, and `StringIO` objects.

        We will create the folder if it does not exist, even if we need to
        create parents.

        Args:
            data: The data to write.
            file_name: The name of the file to write to.
            output_type: The type of output. Defaults to `OutputType.LOG`.
        """
        if isinstance(data, bytes | str):
            content = data
        elif isinstance(data, BytesIO | StringIO):
            content = data.read()
        else:  # In case of bytearray or memoryview
            content = bytes(data)
        mode = "w" if isinstance(data, str | StringIO) else "wb"
        folder = (
            self.log_folder
            if output_type == OutputType.LOG
            else self.out_folder
        )
        Path.mkdir(folder, parents=True, exist_ok=True)
        with Path.open(folder / file_name, mode) as file:
            file.write(content)
