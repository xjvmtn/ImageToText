# ImageToText

Extract text from image files using [Tesseract OCR](https://github.com/tesseract-ocr/tesseract).

## Requirements

- Python 3.10+
- Tesseract installed on your system → [Installation guide](https://github.com/tesseract-ocr/tesseract#installing-tesseract)

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Basic usage (English)
python image_to_text.py screenshot.png

# Korean + English mixed
python image_to_text.py photo.jpg --lang eng+kor
```

## Supported formats

`.png` `.jpg` `.jpeg` `.bmp` `.tiff` `.webp`

## Run tests

```bash
pytest tests/
```
