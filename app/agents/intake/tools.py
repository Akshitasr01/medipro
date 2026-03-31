from langchain_core.tools import tool

from app.services.file_storage import get_file_storage
from app.services.ocr import extract_text


@tool
async def extract_document_text(file_key: str, mime_type: str) -> str:
    """Extract text content from a document file (PDF or image).

    Args:
        file_key: The storage key for the file.
        mime_type: The MIME type of the file (application/pdf, image/png, image/jpeg).

    Returns:
        The extracted text content from the document.
    """
    storage = get_file_storage()
    content = await storage.download(file_key)
    return await extract_text(content, mime_type)
