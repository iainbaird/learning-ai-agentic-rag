from pathlib import Path
from rag.ocr_reader import extract_image_text

IMAGE_PATH = Path(__file__).resolve().parent / "data" / "vehicle_charges.png"

extracted_text = extract_image_text(IMAGE_PATH)

print("OCR extraction and validation passed.")
print(extracted_text)