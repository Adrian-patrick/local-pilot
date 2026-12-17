import pytest
from app.file_service import read_file_content

MAX_READ = 12 * 1024
WARNING = "\n\n[WARNING: File contents truncated to 12KB to ensure lightning-fast generation]"
BINARY_PREFIX = "[Binary file detected. Extracted readable strings:]"


@pytest.mark.parametrize(
    "char",
    ["é", "€", "😀"],
)
def test_multibyte_char_split_at_limit(tmp_path, char):
    encoded = char.encode("utf-8")
    for split in range(1, len(encoded)):
        padding = b"a" * (MAX_READ - split)
        path = tmp_path / f"file_{len(encoded)}_{split}.txt"
        path.write_bytes(padding + encoded)
        assert read_file_content(str(path)) == padding.decode("utf-8") + WARNING


def test_file_exactly_at_limit_not_truncated(tmp_path):
    content = b"a" * MAX_READ
    path = tmp_path / "exact.txt"
    path.write_bytes(content)
    assert read_file_content(str(path)) == content.decode("utf-8")


def test_large_ascii_file_truncated(tmp_path):
    content = b"a" * (MAX_READ + 100)
    path = tmp_path / "large.txt"
    path.write_bytes(content)
    assert read_file_content(str(path)) == "a" * MAX_READ + WARNING


def test_small_utf8_file_unchanged(tmp_path):
    text = "héllo € 😀"
    path = tmp_path / "small_utf8.txt"
    path.write_bytes(text.encode("utf-8"))
    assert read_file_content(str(path)) == text


def test_truncated_file_with_invalid_bytes_is_binary(tmp_path):
    content = b"\xff\xfe" + b"a" * (MAX_READ + 100)
    path = tmp_path / "invalid_large.bin"
    path.write_bytes(content)
    assert read_file_content(str(path)).startswith(BINARY_PREFIX)


def test_small_file_incomplete_char_is_binary(tmp_path):
    content = b"hello" + b"\xc3"
    path = tmp_path / "incomplete_small.txt"
    path.write_bytes(content)
    assert read_file_content(str(path)).startswith(BINARY_PREFIX)
