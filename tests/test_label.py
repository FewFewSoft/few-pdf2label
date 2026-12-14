from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image, ImageChops

from app.label import crop_to_4x6, detect_label_crop
from app.services.export import ExportService


@pytest.mark.parametrize(
    ("source_size", "rotation", "bounds", "corner"),
    [
        ((40, 60), 0, (0, 0, 1200, 1800), (10, 10)),
        ((40, 100), 0, (240, 0, 960, 1800), (250, 10)),
        ((40, 100), 90, (0, 660, 1200, 1140), (1190, 670)),
        ((40, 100), -90, (0, 660, 1200, 1140), (10, 1130)),
        ((40, 100), 180, (240, 0, 960, 1800), (950, 1790)),
        ((100, 40), 0, (240, 0, 960, 1800), (950, 10)),
        ((90, 100), 0, (0, 233, 1200, 1566), (10, 243)),
    ],
)
def test_label_contains_entire_rotated_selection(
    source_size: tuple[int, int],
    rotation: int,
    bounds: tuple[int, int, int, int],
    corner: tuple[int, int],
) -> None:
    width, height = source_size
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    rgb[:10, :10] = (255, 0, 0)

    label = crop_to_4x6(rgb, rotation=rotation)

    assert label.size == (1200, 1800)
    background = Image.new("RGB", label.size, "white")
    assert ImageChops.difference(label, background).getbbox() == bounds
    assert label.getpixel(corner) == (255, 0, 0)


def test_detect_label_crop_finds_large_rectangle() -> None:
    rgb = np.full((300, 240, 3), 255, dtype=np.uint8)
    assert detect_label_crop(rgb) is None

    rgb[60:240, 60:180] = 0
    assert detect_label_crop(rgb) == (59, 59, 121, 181)


def test_failed_export_removes_partial_output(tmp_path: Path) -> None:
    output = tmp_path / "20261213140506007_shipping.label.pdf"
    label = Image.new("RGB", (1200, 1800), "white")
    now = datetime(2026, 12, 13, 14, 5, 6, 7899)

    with output.open("xb") as destination:
        write = destination.write

        def fail_write(pdf: bytes) -> int:
            write(pdf[:10])
            raise OSError("Write failed")

        with patch.object(Path, "open", return_value=destination) as open_output:
            with patch.object(destination, "write", side_effect=fail_write):
                with pytest.raises(OSError, match="Write failed"):
                    ExportService().write(label, "shipping.label.PDF", tmp_path, now)
            open_output.assert_called_once_with("xb")

    assert not output.exists()
