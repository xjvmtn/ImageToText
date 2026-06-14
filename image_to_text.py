"""
image_to_text.py — Extract text from image files using Tesseract OCR.
"""

import sys
from pathlib import Path

try:
    from PIL import Image
    import pytesseract
except ImportError as e:
    sys.exit(f"Missing dependency: {e}\nRun: pip install -r requirements.txt")

# Windows 기본 설치 경로 자동 감지
if sys.platform == "win32":
    import shutil
    if not shutil.which("tesseract"):
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


def extract_text(image_path: str | Path, lang: str = "eng") -> str:
    """Return the text content extracted from *image_path*.

    Args:
        image_path: Path to the image file.
        lang: Tesseract language code (e.g. 'eng', 'kor', 'eng+kor').

    Raises:
        FileNotFoundError: If the image file does not exist.
        ValueError: If the file extension is not supported.
    """
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported format '{path.suffix}'. "
            f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    image = Image.open(path)
    return pytesseract.image_to_string(image, lang=lang).strip()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Extract text from an image file.")
    parser.add_argument("image", help="Path to the image file")
    parser.add_argument(
        "--lang",
        default="eng",
        help="Tesseract language code (default: eng). Use 'eng+kor' for mixed.",
    )
    args = parser.parse_args()

    try:
        text = extract_text(args.image, lang=args.lang)
        print(text)
    except (FileNotFoundError, ValueError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
