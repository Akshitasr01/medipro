import io

import structlog

logger = structlog.get_logger()


async def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from a PDF file using PyMuPDF."""
    import fitz  # pymupdf

    text_parts = []
    with fitz.open(stream=file_content, filetype="pdf") as doc:
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text.strip():
                text_parts.append(page_text)
            else:
                # Page has no selectable text — try OCR on rendered image
                logger.info("Page has no text, attempting OCR", page=page_num)
                pix = page.get_pixmap(dpi=300)
                img_bytes = pix.tobytes("png")
                ocr_text = await extract_text_from_image(img_bytes)
                if ocr_text.strip():
                    text_parts.append(ocr_text)

    return "\n\n".join(text_parts)


async def extract_text_from_image(file_content: bytes) -> str:
    """Extract text from an image using Tesseract OCR."""
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(file_content))
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e:
        logger.error("OCR failed", error=str(e))
        return ""


async def extract_text(file_content: bytes, mime_type: str) -> str:
    """Route to the appropriate extraction method based on MIME type."""
    if mime_type == "application/pdf":
        return await extract_text_from_pdf(file_content)
    elif mime_type in ("image/png", "image/jpeg", "image/heic"):
        return await extract_text_from_image(file_content)
    else:
        raise ValueError(f"Unsupported MIME type for OCR: {mime_type}")
