# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Citation tracking and source attribution service."""
import logging
import hashlib
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Citation(BaseModel):
    """A single citation linking generated text to source material."""
    
    citation_id: str = Field(..., description="Unique citation identifier")
    text_snippet: str = Field(..., description="The generated text that references this source")
    source_document_id: str = Field(..., description="Source document ID")
    source_document_name: str = Field(..., description="Source document filename")
    page_number: Optional[int] = Field(None, description="Page number in source document")
    paragraph_index: Optional[int] = Field(None, description="Paragraph index on page")
    confidence_score: float = Field(..., description="Confidence of citation match (0-1)", ge=0, le=1)
    context: Optional[str] = Field(None, description="Surrounding context from source")
    
    class Config:
        json_schema_extra = {
            "example": {
                "citation_id": "cite_abc123",
                "text_snippet": "According to the study, 75% of users prefer...",
                "source_document_id": "doc_xyz789",
                "source_document_name": "market_research.pdf",
                "page_number": 12,
                "confidence_score": 0.92,
                "context": "The comprehensive survey of 1,000 participants showed that 75% of users prefer intuitive interfaces..."
            }
        }


class ContentWithCitations(BaseModel):
    """Generated content with inline citations."""
    
    content: str = Field(..., description="Generated content with citation markers [^1], [^2], etc.")
    citations: List[Citation] = Field(default_factory=list, description="List of citations")
    footnotes: str = Field(default="", description="Formatted footnotes section")
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "According to recent studies[^1], the market is growing rapidly...",
                "citations": [...],
                "footnotes": "[^1]: market_research.pdf, page 12"
            }
        }


class CitationTracker:
    """Service for tracking and managing citations in generated content."""
    
    def __init__(self):
        """Initialize citation tracker."""
        self.citations_cache: Dict[str, List[Citation]] = {}
    
    def generate_citation_id(self, text_snippet: str, source_id: str) -> str:
        """Generate unique citation ID from text and source."""
        combined = f"{text_snippet}:{source_id}:{datetime.utcnow().isoformat()}"
        hash_obj = hashlib.sha256(combined.encode())
        return f"cite_{hash_obj.hexdigest()[:12]}"
    
    def create_citation(
        self,
        text_snippet: str,
        source_document_id: str,
        source_document_name: str,
        page_number: Optional[int] = None,
        paragraph_index: Optional[int] = None,
        confidence_score: float = 0.0,
        context: Optional[str] = None
    ) -> Citation:
        """
        Create a citation object.
        
        Args:
            text_snippet: The generated text that references the source
            source_document_id: Source document ID
            source_document_name: Source document filename
            page_number: Page number in source (optional)
            paragraph_index: Paragraph index on page (optional)
            confidence_score: Confidence of citation accuracy (0-1)
            context: Surrounding context from source (optional)
            
        Returns:
            Citation object
        """
        citation_id = self.generate_citation_id(text_snippet, source_document_id)
        
        return Citation(
            citation_id=citation_id,
            text_snippet=text_snippet,
            source_document_id=source_document_id,
            source_document_name=source_document_name,
            page_number=page_number,
            paragraph_index=paragraph_index,
            confidence_score=confidence_score,
            context=context
        )
    
    def add_inline_citations(
        self,
        content: str,
        citations: List[Citation]
    ) -> str:
        """
        Add inline citation markers to content.
        
        Replaces text snippets with markers like [^1], [^2], etc.
        
        Args:
            content: Original generated content
            citations: List of citations to add
            
        Returns:
            Content with inline citation markers
        """
        # Sort citations by position in content (longer snippets first to avoid partial replacements)
        sorted_citations = sorted(
            citations,
            key=lambda c: (-len(c.text_snippet), content.find(c.text_snippet))
        )
        
        cited_content = content
        citation_map = {}  # Map citation_id to marker number
        marker_counter = 1
        
        for citation in sorted_citations:
            if citation.text_snippet in cited_content:
                # Assign marker number
                if citation.citation_id not in citation_map:
                    citation_map[citation.citation_id] = marker_counter
                    marker_counter += 1
                
                marker = f"[^{citation_map[citation.citation_id]}]"
                
                # Find first occurrence and add marker
                idx = cited_content.find(citation.text_snippet)
                if idx != -1:
                    # Insert marker at end of snippet
                    insert_pos = idx + len(citation.text_snippet)
                    cited_content = (
                        cited_content[:insert_pos] +
                        marker +
                        cited_content[insert_pos:]
                    )
        
        return cited_content
    
    def generate_footnotes(
        self,
        citations: List[Citation],
        format_style: str = "standard"
    ) -> str:
        """
        Generate formatted footnotes section.
        
        Args:
            citations: List of citations
            format_style: Citation format (standard, apa, mla, chicago, bluebook)
            
        Returns:
            Formatted footnotes text
        """
        if not citations:
            return ""
        
        # Sort citations by appearance order (using citation_id hash as proxy)
        sorted_citations = sorted(citations, key=lambda c: c.citation_id)
        
        footnotes_lines = ["\n\n## Sources\n"]
        
        for idx, citation in enumerate(sorted_citations, start=1):
            footnote = self._format_citation(citation, idx, format_style)
            footnotes_lines.append(footnote)
        
        return "\n".join(footnotes_lines)
    
    def _format_citation(
        self,
        citation: Citation,
        number: int,
        format_style: str
    ) -> str:
        """Format a single citation according to style."""
        
        if format_style == "bluebook":  # Legal citation format
            page_ref = f" at {citation.page_number}" if citation.page_number else ""
            return f"[^{number}]: {citation.source_document_name}{page_ref}."
        
        elif format_style == "apa":  # APA format
            page_ref = f", p. {citation.page_number}" if citation.page_number else ""
            return f"[^{number}]: {citation.source_document_name}{page_ref}"
        
        elif format_style == "mla":  # MLA format
            page_ref = f" {citation.page_number}" if citation.page_number else ""
            return f"[^{number}]: {citation.source_document_name}.{page_ref}"
        
        elif format_style == "chicago":  # Chicago format
            page_ref = f", {citation.page_number}" if citation.page_number else ""
            return f"[^{number}]: {citation.source_document_name}{page_ref}."
        
        else:  # Standard format
            page_ref = f", page {citation.page_number}" if citation.page_number else ""
            confidence = f" (confidence: {citation.confidence_score:.0%})" if citation.confidence_score < 0.9 else ""
            return f"[^{number}]: {citation.source_document_name}{page_ref}{confidence}"
    
    def add_citations_to_content(
        self,
        content: str,
        citations: List[Citation],
        format_style: str = "standard"
    ) -> ContentWithCitations:
        """
        Add complete citation system to content.
        
        Args:
            content: Original generated content
            citations: List of citations
            format_style: Citation format style
            
        Returns:
            ContentWithCitations with inline markers and footnotes
        """
        # Add inline markers
        cited_content = self.add_inline_citations(content, citations)
        
        # Generate footnotes
        footnotes = self.generate_footnotes(citations, format_style)
        
        return ContentWithCitations(
            content=cited_content,
            citations=citations,
            footnotes=footnotes
        )
    
    def extract_citations_from_chunks(
        self,
        generated_chunks: List[str],
        source_chunks: List[Dict],
        min_confidence: float = 0.7
    ) -> List[Citation]:
        """
        Extract citations by matching generated text to source chunks.
        
        Args:
            generated_chunks: List of generated text chunks
            source_chunks: List of source chunk dicts with {text, document_id, page, ...}
            min_confidence: Minimum confidence score to include citation
            
        Returns:
            List of extracted citations
        """
        citations = []
        
        for gen_chunk in generated_chunks:
            # Find best matching source chunk (simplified - real impl would use embeddings)
            best_match = None
            best_score = 0.0
            
            for source_chunk in source_chunks:
                # Simple word overlap score (real impl would use semantic similarity)
                gen_words = set(gen_chunk.lower().split())
                source_words = set(source_chunk["text"].lower().split())
                
                if len(gen_words) == 0:
                    continue
                
                overlap = len(gen_words & source_words)
                score = overlap / len(gen_words)
                
                if score > best_score:
                    best_score = score
                    best_match = source_chunk
            
            # Create citation if confidence above threshold
            if best_match and best_score >= min_confidence:
                citation = self.create_citation(
                    text_snippet=gen_chunk[:200],  # First 200 chars
                    source_document_id=best_match.get("document_id", "unknown"),
                    source_document_name=best_match.get("document_name", "Unknown Source"),
                    page_number=best_match.get("page_number"),
                    paragraph_index=best_match.get("paragraph_index"),
                    confidence_score=best_score,
                    context=best_match.get("text", "")[:300]
                )
                citations.append(citation)
                
                logger.debug(
                    f"Citation created: {citation.source_document_name}, "
                    f"page {citation.page_number}, confidence {best_score:.2f}"
                )
        
        return citations
    
    def validate_citations(
        self,
        citations: List[Citation],
        source_documents: List[Dict]
    ) -> Tuple[List[Citation], List[str]]:
        """
        Validate citations against source documents.
        
        Args:
            citations: List of citations to validate
            source_documents: List of source document dicts
            
        Returns:
            Tuple of (valid_citations, error_messages)
        """
        valid_citations = []
        errors = []
        
        # Build document ID map
        doc_map = {doc["id"]: doc for doc in source_documents}
        
        for citation in citations:
            # Check if source document exists
            if citation.source_document_id not in doc_map:
                errors.append(
                    f"Citation {citation.citation_id}: Source document "
                    f"{citation.source_document_id} not found"
                )
                continue
            
            doc = doc_map[citation.source_document_id]
            
            # Check page number validity
            if citation.page_number is not None:
                total_pages = doc.get("total_pages", 0)
                if total_pages > 0 and citation.page_number > total_pages:
                    errors.append(
                        f"Citation {citation.citation_id}: Page {citation.page_number} "
                        f"exceeds document length ({total_pages} pages)"
                    )
                    continue
            
            # Check confidence threshold
            if citation.confidence_score < 0.5:
                errors.append(
                    f"Citation {citation.citation_id}: Low confidence score "
                    f"({citation.confidence_score:.2f})"
                )
                continue
            
            valid_citations.append(citation)
        
        return valid_citations, errors


# Singleton instance
citation_tracker = CitationTracker()
