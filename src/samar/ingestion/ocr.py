"""
OCR and text extraction from document files.

Supports:
  - PDF with an existing text layer (pdfplumber — fast, no OCR needed)
  - Scanned PDF or image (pytesseract — slower, requires Tesseract installed)

Auto-detects which path to use: if pdfplumber finds meaningful text, use it;
otherwise fall back to pytesseract page-by-page.
"""

from pathlib import Path


def _has_text_layer(file_path: Path, min_chars: int = 100) -> bool:
    """Return True if the PDF has a readable text layer with enough content."""
    try:
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            total = sum(len(page.extract_text() or "") for page in pdf.pages[:5])
        return total >= min_chars
    except Exception:
        return False


def extract_text_from_pdf(file_path: Path) -> str:
    """
    Extract text from a PDF.

    Uses the text layer if present; falls back to OCR via pytesseract.
    Returns the full text as a single string.
    """
    file_path = Path(file_path)
    if _has_text_layer(file_path):
        return _extract_text_layer(file_path)
    return _extract_via_ocr_pdf(file_path)


def _extract_text_layer(file_path: Path) -> str:
    import pdfplumber

    pages = []
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append(f"[Page {i + 1}]\n{text}")
    return "\n\n".join(pages)


def _extract_via_ocr_pdf(file_path: Path) -> str:
    """Convert each PDF page to an image, then OCR it."""
    try:
        import pdf2image
    except ImportError as exc:
        raise ImportError(
            "pdf2image is required for OCR on scanned PDFs. "
            "Install it with: pip install pdf2image"
        ) from exc

    import pytesseract

    images = pdf2image.convert_from_path(str(file_path))
    pages = []
    for i, img in enumerate(images):
        text = pytesseract.image_to_string(img)
        pages.append(f"[Page {i + 1}]\n{text}")
    return "\n\n".join(pages)


def extract_text_from_image(file_path: Path) -> str:
    """
    Extract text from a single image file (TIFF, JPG, PNG, etc.)
    using pytesseract.
    """
    import pytesseract
    from PIL import Image

    file_path = Path(file_path)
    img = Image.open(file_path)
    return pytesseract.image_to_string(img)


def extract_text(file_path: Path) -> str:
    """
    Dispatch to the right extractor based on file extension.
    Raises ValueError for unsupported formats.
    """
    file_path = Path(file_path)
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(file_path)
    if suffix in {".tif", ".tiff", ".jpg", ".jpeg", ".png", ".bmp"}:
        return extract_text_from_image(file_path)
    raise ValueError(f"Unsupported file format: {suffix}")
