import pytest
from security.binary_analysis.local import inspect


def test_hex(tmp_path):
    path = tmp_path / "test.hex"
    path.write_text(":020000000102FB\n:00000001FF\n")
    assert inspect(path)["payload_entropy_bits_per_byte"] == 1
    path.write_text(":020000000102FF\n")
    with pytest.raises(ValueError):
        inspect(path)


def test_secret_redacted(tmp_path):
    path = tmp_path / "firmware.bin"
    path.write_bytes(b"\0token=EXAMPLE\0")
    result = inspect(path)
    assert result["indicators"] and "EXAMPLE" not in str(result)
