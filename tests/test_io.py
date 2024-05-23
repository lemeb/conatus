"""I/O testing"""

import io
import secrets
from pathlib import Path

import pytest
from PIL import Image

from conatus.io.file import FileWriter


@pytest.fixture()
def runs_test_other_folder() -> Path:
    return Path(__file__).parent / "tmp" / "runs" / "other" / "log"


runs_base_folder = Path(__file__).parent / "tmp" / "runs"

recurring_writer = FileWriter(base_folder=runs_base_folder)


def test_create_file_writer_instance() -> None:
    """Test creating a file writer instance."""
    writer = FileWriter()
    assert writer
    assert writer.run_id
    assert writer.base_folder == Path.cwd() / "runs"
    assert writer.run_folder == writer.base_folder / writer.run_id
    assert writer.log_folder == writer.base_folder / writer.run_id / "log"
    assert writer.out_folder == writer.base_folder / writer.run_id / "out"


def test_create_file_writer_instance_with_base_folder() -> None:
    """Test creating a file writer instance with a base folder."""
    writer = FileWriter(base_folder=runs_base_folder)
    assert writer
    assert writer.run_id
    assert writer.base_folder == runs_base_folder
    assert writer.run_folder == runs_base_folder / writer.run_id
    assert writer.log_folder == runs_base_folder / writer.run_id / "log"
    assert writer.out_folder == runs_base_folder / writer.run_id / "out"


def test_create_file_writer_instance_with_log_folder(
    runs_test_other_folder: Path,
) -> None:
    """Test creating a file writer instance with a log folder and no
    base folder.
    """
    writer = FileWriter(log_folder=runs_test_other_folder)
    assert writer
    assert writer.run_id
    assert writer.base_folder == Path.cwd() / "runs"
    assert writer.run_folder == writer.base_folder / writer.run_id
    assert writer.out_folder == writer.base_folder / writer.run_id / "out"
    assert writer.log_folder == runs_test_other_folder


def test_write_file_str() -> None:
    """Test writing a file."""
    recurring_writer.write("Hello world", "test.txt")
    assert (recurring_writer.run_folder / "log" / "test.txt").exists()


def test_write_file_pillow_image() -> None:
    """Test writing a file."""
    random_name = f"test_pilimg{secrets.token_urlsafe(3)}.png"
    img = Image.new("RGB", (100, 100), color="red")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    recurring_writer.write(buffer, random_name)
    buffer.close()
    assert (recurring_writer.run_folder / "log" / random_name).exists()


def test_write_file_bytes_io() -> None:
    """Test writing a file."""
    random_name = f"test_bytes_io{secrets.token_urlsafe(3)}.txt"
    data = b"Hello world"
    buffer = io.BytesIO(data)
    recurring_writer.write(buffer, random_name)
    buffer.close()
    assert (recurring_writer.run_folder / "log" / random_name).exists()


def test_write_file_string_io() -> None:
    """Test writing a file."""
    random_name = f"test_string_io{secrets.token_urlsafe(3)}.txt"
    data = "Hello world"
    buffer = io.StringIO(data)
    recurring_writer.write(buffer, random_name)
    buffer.close()
    assert (recurring_writer.run_folder / "log" / random_name).exists()


def test_write_file_bytearray() -> None:
    """Test writing a file."""
    random_name = f"test_bytearray{secrets.token_urlsafe(3)}.txt"
    data = bytearray(b"Hello world")
    recurring_writer.write(data, random_name)
    assert (recurring_writer.run_folder / "log" / random_name).exists()


def test_write_file_memoryview() -> None:
    """Test writing a file."""
    random_name = f"test_memoryview{secrets.token_urlsafe(3)}.txt"
    data = memoryview(b"Hello world")
    recurring_writer.write(data, random_name)
    assert (recurring_writer.run_folder / "log" / random_name).exists()
