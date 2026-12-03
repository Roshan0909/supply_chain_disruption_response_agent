"""Text chunker adhering strictly to BRD Section 5 & 15: 500-800 characters with 50-100 overlap."""
import re
from typing import List, Dict, Any
from backend.app.core.config import settings


class TextChunker:
    """Divides enterprise documents into bounded chunks with source metadata."""

    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        # BRD Section 15: simple chunking strategy, such as 500-800 characters with 50-100 character overlap
        self.chunk_size = chunk_size or settings.CHUNK_SIZE  # Default 700 chars
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP  # Default 80 chars
        assert 500 <= self.chunk_size <= 800, "Chunk size must be between 500 and 800 chars per BRD v1.3"
        assert 50 <= self.chunk_overlap <= 100, "Chunk overlap must be between 50 and 100 chars per BRD v1.3"

    def split_text(self, text: str, document_metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Split document text into overlapping chunks preserving section headers where possible."""
        chunks = []
        if not text:
            return chunks

        # Try to split by major sections first
        step = self.chunk_size - self.chunk_overlap
        start = 0
        total_length = len(text)
        chunk_idx = 1

        while start < total_length:
            end = min(start + self.chunk_size, total_length)
            chunk_content = text[start:end].strip()

            if chunk_content:
                # Extract any detected section header inside this chunk
                section_match = re.search(r"((?:SECTION|\d+\.)\s+[A-Z\s]{4,40})", chunk_content)
                section_ref = section_match.group(1).strip() if section_match else f"Section Chunk {chunk_idx}"

                doc_title = document_metadata.get("title", "Approved Policy")
                doc_code = re.sub(r"[^A-Za-z0-9]", "", doc_title)[:8].lower()
                chunk_id = f"chunk-{doc_code}-{chunk_idx:03d}"

                chunks.append({
                    "chunk_id": chunk_id,
                    "content": chunk_content,
                    "document_name": doc_title,
                    "document_version": document_metadata.get("version", "1.0"),
                    "document_type": document_metadata.get("document_type", "POLICY"),
                    "section_reference": section_ref,
                    "char_length": len(chunk_content),
                    "chunk_index": chunk_idx
                })
                chunk_idx += 1

            start += step

        return chunks
