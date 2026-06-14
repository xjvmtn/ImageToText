"""
image_to_text.py — Extract text from image files using EasyOCR.
"""

import os
import sys
from pathlib import Path

try:
    import easyocr
except ImportError as e:
    sys.exit(f"Missing dependency: {e}\nRun: pip install -r requirements.txt")


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}

_readers: dict[str, easyocr.Reader] = {}


def _get_reader(lang: str) -> easyocr.Reader:
    if lang not in _readers:
        _readers[lang] = easyocr.Reader(_parse_langs(lang), gpu=False)
    return _readers[lang]


def _parse_langs(lang: str) -> list[str]:
    """언어 문자열을 EasyOCR 언어 코드 리스트로 변환."""
    mapping = {
        "kor": "ko",
        "eng": "en",
        "chi_tra": "ch_tra",
        "chi_sim": "ch_sim",
        "jpn": "ja",
    }
    codes = []
    for part in lang.split("+"):
        codes.append(mapping.get(part, part))
    return codes


def extract_text(image_path: str | Path, lang: str = "kor+chi_tra+eng") -> str:
    """Return the text content extracted from *image_path*.

    Args:
        image_path: Path to the image file.
        lang: '+' 구분 언어 코드 (예: 'kor+chi_tra+eng', 'jpn').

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

    reader = _get_reader(lang)
    results = reader.readtext(str(path))
    return "\n".join(text for _, text, _ in results).strip()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Extract text from an image file.")
    parser.add_argument("image", help="Path to the image file")
    parser.add_argument(
        "--lang",
        default="kor+chi_tra+eng",
        help="Language code (default: kor+chi_tra+eng). Use '+' to combine.",
    )
    args = parser.parse_args()

    try:
        text = extract_text(args.image, lang=args.lang)
        print(text)
    except (FileNotFoundError, ValueError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
