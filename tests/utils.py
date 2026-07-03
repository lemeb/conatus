"""Utility functions for tests."""

from pathlib import Path

from conatus_common.io.file import FileWriter

runs_base_folder = Path(__file__).parent / "tmp" / "runs"

recurring_writer = FileWriter(base_folder=runs_base_folder)

fixtures_folder = Path(__file__).parent / "fixtures"
