"""Policy retrieval engine implementing top-3 chunk retrieval and explicit Insufficient Evidence handling."""
from typing import List, Dict, Any, Optional
from backend.app.rag.vector_store import LocalVectorStore, vector_store
from backend.app.rag.chunker import TextChunker
from backend.app.core.config import settings


class PolicyRetriever:
    """High-level retrieval service used by LangGraph Node 3 (Policy Retrieval Node)."""

    def __init__(self, store: LocalVectorStore = None, relevance_threshold: float = 0.20):
        self.store = store or vector_store
        # Minimum cosine similarity threshold to consider evidence relevant
        self.relevance_threshold = relevance_threshold

    def index_policy_document(self, title: str, content: str, version: str = "1.0", doc_type: str = "POLICY") -> int:
        """Chunk and index an approved policy document."""
        chunker = TextChunker()
        doc_meta = {
            "title": title,
            "version": version,
            "document_type": doc_type
        }
        chunks = chunker.split_text(content, doc_meta)
        self.store.add_chunks(chunks)
        return len(chunks)

    def retrieve_evidence(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        """
        Retrieve top-3 approved evidence chunks with source metadata.
        
        Strict BRD Section 5.2 requirement:
        - If evidence is missing or stale, mark it 'Not Evidenced / Insufficient Evidence'
          and route to manual review.
        - Otherwise, return grounded evidence chunks.
        """
        top_k = top_k or settings.TOP_K_CHUNKS
        raw_results = self.store.search(query, top_k=top_k)

        if not raw_results:
            return {
                "status": "NOT_EVIDENCED",
                "is_sufficient": False,
                "evidence": [],
                "reason": "No matching knowledge chunks found in approved vector index.",
                "query": query
            }

        # Check for explicitly stale, deprecated, or unapproved chunks
        for r in raw_results:
            ver = str(r.get("document_version", "")).upper()
            status_flag = str(r.get("approval_status", "APPROVED")).upper()
            if r.get("is_stale") or "DEPRECATED" in ver or "EXPIRED" in ver or status_flag != "APPROVED":
                return {
                    "status": "STALE",
                    "is_sufficient": False,
                    "evidence": raw_results,
                    "reason": f"Retrieved policy '{r.get('document_name')}' (v{r.get('document_version')}) is stale, deprecated, or unapproved.",
                    "query": query
                }

        # Check if the top result meets the relevance threshold
        top_score = raw_results[0].get("similarity_score", 0.0)
        if top_score < self.relevance_threshold:
            return {
                "status": "NOT_EVIDENCED",
                "is_sufficient": False,
                "evidence": raw_results,
                "reason": f"Top similarity score ({top_score:.4f}) is below approved relevance threshold ({self.relevance_threshold:.4f}). Evidence is stale or insufficient.",
                "query": query
            }

        # Format evidence citations
        formatted_evidence = []
        for r in raw_results:
            formatted_evidence.append({
                "chunk_id": r["chunk_id"],
                "content": r["content"],
                "similarity_score": r["similarity_score"],
                "document_name": r["document_name"],
                "document_version": r["document_version"],
                "section_reference": r["section_reference"],
                "citation": f"[{r['document_name']} v{r['document_version']}, {r['section_reference']}]"
            })

        return {
            "status": "EVIDENCED",
            "is_sufficient": True,
            "evidence": formatted_evidence,
            "top_similarity_score": top_score,
            "query": query
        }
