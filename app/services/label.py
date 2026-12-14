from PIL import Image

from app import label
from app.label import Crop
from app.pdf import RenderedPage


class LabelService:
    def detect(self, page: RenderedPage) -> Crop | None:
        return label.detect_label_crop(page.rgb)

    def generate(self, page: RenderedPage | None, crop: Crop | None, rotation: int) -> Image.Image:
        if page is None or crop is None:
            raise ValueError("Select a label before exporting.")
        return label.crop_to_4x6(page.rgb, crop, rotation=rotation)
