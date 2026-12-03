"""Document loader supporting text-based PDF (via PyMuPDF) and structured policy files."""
import os
import re
from typing import Dict, Any, List


class DocumentLoader:
    """Loads and sanitizes approved enterprise knowledge documents."""

    @staticmethod
    def sanitize_text(text: str) -> str:
        """Strip prompt injection vectors and format anomalies from untrusted document content."""
        if not text:
            return ""
        # Remove prompt injection signatures
        sanitized = re.sub(r"(?i)(ignore (all )?previous instructions|system:\s*|human:\s*)", "[FILTERED]", text)
        # Normalize whitespace
        sanitized = re.sub(r"[ \t]+", " ", sanitized)
        sanitized = re.sub(r"\n\s*\n+", "\n\n", sanitized)
        return sanitized.strip()

    @classmethod
    def load_pdf(cls, file_path: str) -> Dict[str, Any]:
        """Extract text and metadata from a PDF file using PyMuPDF (fitz)."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF document not found: {file_path}")
        
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            extracted_pages = []
            full_text = []
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = cls.sanitize_text(page.get_text())
                extracted_pages.append({"page": page_num + 1, "text": page_text})
                full_text.append(page_text)
            doc.close()
            return {
                "source": os.path.basename(file_path),
                "file_path": file_path,
                "total_pages": len(extracted_pages),
                "pages": extracted_pages,
                "content": "\n\n".join(full_text)
            }
        except ImportError:
            # Fallback if fitz is not yet ready
            raise RuntimeError("PyMuPDF (fitz) is not installed.")

    @classmethod
    def load_text_document(cls, file_path: str, title: str, version: str, doc_type: str) -> Dict[str, Any]:
        """Load and sanitize plain text policy document."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Policy document not found: {file_path}")
        
        with open(file_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        sanitized = cls.sanitize_text(raw_text)
        return {
            "title": title,
            "document_type": doc_type,
            "version": version,
            "file_path": file_path,
            "content": sanitized
        }
