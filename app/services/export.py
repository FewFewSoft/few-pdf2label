from datetime import datetime
from pathlib import Path

from PIL import Image

from app.label import encode_label_pdf


# Export is a single operation so naming and exclusive writing stay together.
class ExportService:  # pylint: disable=too-few-public-methods
    def write(self, label: Image.Image, source: str, directory: Path, now: datetime) -> Path:
        stamp = f"{now:%Y%m%d%H%M%S}{now.microsecond // 1000:03d}"
        output = directory / f"{stamp}_{Path(source).stem}.pdf"

        pdf = encode_label_pdf(label)
        directory.mkdir(parents=True, exist_ok=True)
        try:
            destination = output.open("xb")  # pylint: disable=consider-using-with
        except FileExistsError as exc:
            raise FileExistsError(f"A file already exists at:\n{output}") from exc
        try:
            with destination:
                destination.write(pdf)
        except OSError:
            output.unlink(missing_ok=True)
            raise
        return output
