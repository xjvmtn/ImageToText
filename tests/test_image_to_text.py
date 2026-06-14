import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from image_to_text import extract_text, SUPPORTED_EXTENSIONS


def test_supported_extensions_includes_common_formats():
    assert ".png" in SUPPORTED_EXTENSIONS
    assert ".jpg" in SUPPORTED_EXTENSIONS
    assert ".jpeg" in SUPPORTED_EXTENSIONS
    assert ".webp" in SUPPORTED_EXTENSIONS


def test_extract_text_raises_for_missing_file():
    with pytest.raises(FileNotFoundError, match="Image not found"):
        extract_text("nonexistent.png")


def test_extract_text_raises_for_unsupported_extension(tmp_path):
    fake = tmp_path / "doc.pdf"
    fake.write_bytes(b"")
    with pytest.raises(ValueError, match="Unsupported format"):
        extract_text(fake)


@patch("image_to_text.pytesseract.image_to_string", return_value="  Hello World  ")
@patch("image_to_text.Image.open", return_value=MagicMock())
def test_extract_text_strips_whitespace(mock_open, mock_ocr, tmp_path):
    img = tmp_path / "sample.png"
    img.write_bytes(b"")
    result = extract_text(img)
    assert result == "Hello World"


@patch("image_to_text.pytesseract.image_to_string", return_value="")
@patch("image_to_text.Image.open", return_value=MagicMock())
def test_extract_text_returns_empty_string_when_no_text(mock_open, mock_ocr, tmp_path):
    img = tmp_path / "blank.png"
    img.write_bytes(b"")
    result = extract_text(img)
    assert result == ""


@patch("image_to_text.pytesseract.image_to_string", return_value="안녕")
@patch("image_to_text.Image.open", return_value=MagicMock())
def test_extract_text_passes_lang_argument(mock_open, mock_ocr, tmp_path):
    img = tmp_path / "kor.png"
    img.write_bytes(b"")
    extract_text(img, lang="kor")
    mock_ocr.assert_called_once_with(mock_open.return_value, lang="kor")
