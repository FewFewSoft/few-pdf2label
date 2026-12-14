"""Generate the few-pdf2label application icon."""

from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = ROOT / "assets" / "references" / "assets" / "elfew-pointing.png"
ICON_PATH = ROOT / "app" / "few-pdf2label.ico"
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)
# Keep the ears, bow and winking face in the square crop.
FACE_CROP = (105, 75, 775, 745)


def app_icon() -> None:
    with Image.open(MASTER_PATH) as master:
        artwork = master.convert("RGBA").crop(FACE_CROP)
        frames = [
            ImageOps.pad(artwork, (size, size), Image.Resampling.LANCZOS, color=(0, 0, 0, 0)) for size in ICON_SIZES
        ]
    frames[-1].save(ICON_PATH, sizes=[frame.size for frame in frames], append_images=frames[:-1])


if __name__ == "__main__":
    app_icon()
    print("few-pdf2label application icon generated.")
