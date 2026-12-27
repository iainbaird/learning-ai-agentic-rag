from pathlib import Path
from PIL import Image
import pytesseract
from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import Document

# Avoid PATH-based executable resolution.
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

MIN_FINANCIAL_CONFIDENCE = 85
OCR_TIMEOUT = 30
UPSCALE_FACTOR = 2

def extract_image_text(image_path: Path) -> str:
    with Image.open(image_path) as image:
        image = image.resize(
            (
                image.width * UPSCALE_FACTOR,
                image.height * UPSCALE_FACTOR
            ),
            Image.Resampling.LANCZOS
        )

        extracted_text = pytesseract.image_to_string(
            image,
            lang="eng",
            config="--psm 6",
            timeout=OCR_TIMEOUT
        )

        ocr_data = pytesseract.image_to_data(
            image,
            lang="eng",
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
            timeout=OCR_TIMEOUT
        )

    # Reject documents containing low-confidence financial values.
    for word, confidence in zip(ocr_data["text"], ocr_data["conf"]):
        if "\u00A3" in word and float(confidence) < MIN_FINANCIAL_CONFIDENCE:
            raise ValueError(
                f"Low-confidence financial value: {word} "
                f"(confidence: {confidence})"
            )

    return extracted_text

class PNGReader(BaseReader):
    def load_data(self, file: Path, extra_info=None):
        extracted_text = extract_image_text(file)

        return [
            Document(
                text=extracted_text,
                metadata=extra_info or {}
            )
        ]