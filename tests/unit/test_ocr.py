"""Tests for the OCR service."""

import pytest

from app.services.ocr import extract_text_from_pdf


@pytest.mark.asyncio
async def test_extract_text_from_pdf():
    """Test PDF text extraction with a minimal valid PDF."""
    # Create a minimal PDF with text using pymupdf
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Discharge Summary\nPatient: John Doe\nDiagnosis: Hypertension")
    pdf_bytes = doc.tobytes()
    doc.close()

    text = await extract_text_from_pdf(pdf_bytes)

    assert "Discharge Summary" in text
    assert "John Doe" in text
    assert "Hypertension" in text


@pytest.mark.asyncio
async def test_extract_text_from_empty_pdf():
    """Test extraction from a PDF with no text."""
    import fitz

    doc = fitz.open()
    doc.new_page()  # blank page
    pdf_bytes = doc.tobytes()
    doc.close()

    text = await extract_text_from_pdf(pdf_bytes)
    # Empty page with no text and no image — should return empty or near-empty
    assert isinstance(text, str)
