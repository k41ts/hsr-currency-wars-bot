"""Text recognition with the OCR engine built into Windows (offline)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "libs"))

from PIL import Image
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.storage.streams import DataWriter

ENGINE = OcrEngine.try_create_from_language(Language("en-US"))


def read(image, box=None, scale=1.0, prepare=None):
    """Return [(text, x0, y0, x1, y1)] per word line; positions are fractions of the full image."""
    width, height = image.size
    x0, y0, x1, y1 = box or (0, 0, 1, 1)
    left, top = round(x0 * width), round(y0 * height)
    crop = image.crop((left, top, round(x1 * width), round(y1 * height))).convert("RGB")
    if scale != 1:
        crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.LANCZOS)
    if prepare:
        crop = prepare(crop)
    writer = DataWriter()
    writer.write_bytes(crop.convert("RGBA").tobytes())
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.RGBA8, crop.width, crop.height)
    bitmap = SoftwareBitmap.convert(bitmap, BitmapPixelFormat.BGRA8)
    lines = []
    for line in ENGINE.recognize_async(bitmap).get().lines:
        rects = [w.bounding_rect for w in line.words]
        lines.append((line.text,
                      (min(r.x for r in rects) / scale + left) / width,
                      (min(r.y for r in rects) / scale + top) / height,
                      (max(r.x + r.width for r in rects) / scale + left) / width,
                      (max(r.y + r.height for r in rects) / scale + top) / height))
    return lines
