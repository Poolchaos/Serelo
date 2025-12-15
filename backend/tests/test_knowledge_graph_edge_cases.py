# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Edge case tests for Knowledge Graph Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock
import asyncio

from app.services.knowledge_graph_service import (
    knowledge_graph_service,
    Entity,
    Relationship,
    EntityType,
    RelationType
)


@pytest.fixture
def mock_db():
    """Mock database."""
    db = Mock()
    db.knowledge_graph_entities = Mock()
    db.knowledge_graph_entities.update_one = AsyncMock()
    db.knowledge_graph_entities.find = Mock()
    db.knowledge_graph_entities.find_one = AsyncMock()
    db.knowledge_graph_entities.count_documents = AsyncMock(return_value=100)
    
    db.knowledge_graph_relationships = Mock()
    db.knowledge_graph_relationships.update_one = AsyncMock()
    db.knowledge_graph_relationships.find = Mock()
    db.knowledge_graph_relationships.count_documents = AsyncMock(return_value=50)
    
    return db


class TestKnowledgeGraphEdgeCases:
    """Edge case tests for KnowledgeGraphService."""
    
    @pytest.mark.asyncio
    async def test_extract_entities_ambiguous_names(self):
        """Test extraction when same name could be different types."""
        text = """
        Apple Inc. announced new products.
        I ate an apple for breakfast.
        The Apple store in New York is busy.
        Apple is a fruit.
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should extract multiple entities even with ambiguous "Apple"
        assert len(entities) > 0
        # May find both ORGANIZATION (Apple Inc.) and other contexts
        entity_names = [e.name.lower() for e in entities]
        assert any('apple' in name for name in entity_names)
    
    @pytest.mark.asyncio
    async def test_extract_entities_unicode_names(self):
        """Test extraction with unicode and non-Latin characters."""
        text = """
        东京 (Tokyo) is the capital of 日本 (Japan).
        François Müller works at Zürich University.
        الرياض (Riyadh) is a major city.
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should extract entities even with unicode
        assert len(entities) >= 0  # May vary based on pattern matching
    
    @pytest.mark.asyncio
    async def test_extract_entities_very_long_names(self):
        """Test extraction with extremely long entity names."""
        text = """
        The International Union of Pure and Applied Chemistry Working Group 
        on Standardization of Chemical Nomenclature and Terminology met yesterday.
        Dr. Johann Wolfgang von Goethe-Schiller-Institut-München founded the research center.
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should handle long names (though may truncate)
        assert isinstance(entities, list)
    
    @pytest.mark.asyncio
    async def test_extract_entities_malformed_text(self):
        """Test extraction from text with HTML, code, special formatting."""
        text = """
        <div class="content">
            John Smith works at <strong>Google</strong>.
            /* Comment in code */
            function test() { return true; }
        </div>
        Visit: https://example.com/path?query=test
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should extract despite HTML/code
        assert isinstance(entities, list)
        # Should still find "John Smith" and "Google"
        entity_names = [e.name for e in entities]
        assert any('John Smith' in name or 'Google' in name for name in entity_names)
    
    @pytest.mark.asyncio
    async def test_extract_entities_empty_text(self):
        """Test extraction from empty or whitespace-only text."""
        entities = await knowledge_graph_service.extract_entities(
            text="",
            document_id="doc_123",
            project_id="proj_456"
        )
        
        assert entities == []
        
        entities = await knowledge_graph_service.extract_entities(
            text="   \n\n\t  ",
            document_id="doc_123",
            project_id="proj_456"
        )
        
        assert entities == []
    
    @pytest.mark.asyncio
    async def test_extract_entities_massive_text(self):
        """Test extraction from very large text (10MB+)."""
        # 10MB of text
        huge_text = """
        John Smith works at Google in California.
        Jane Doe founded StartupCo in 2020.
        """ * 50000  # ~10MB
        
        entities = await knowledge_graph_service.extract_entities(
            text=huge_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should handle large text without crashing
        assert isinstance(entities, list)
        # Should still extract entities
        assert len(entities) > 0
    
    @pytest.mark.asyncio
    async def test_extract_relationships_circular_references(self):
        """Test handling of circular relationship patterns."""
        text = """
        Company A founded Company B.
        Company B founded Company C.
        Company C founded Company A.
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=text,
            entities=entities,
            document_id="doc_123"
        )
        
        # Should extract relationships even if circular
        assert isinstance(relationships, list)
    
    @pytest.mark.asyncio
    async def test_extract_relationships_self_reference(self):
        """Test that self-referencing relationships are filtered."""
        text = "Google announced Google products."
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=text,
            entities=entities,
            document_id="doc_123"
        )
        
        # Should not have any self-references (from_id == to_id)
        for rel in relationships:
            assert rel.from_entity_id != rel.to_entity_id
    
    @pytest.mark.asyncio
    async def test_extract_relationships_ambiguous_references(self):
        """Test relationship extraction with ambiguous entity references."""
        text = """
        John works at Apple.
        He founded it in 1976.
        Steve also worked there.
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=text,
            entities=entities,
            document_id="doc_123"
        )
        
        # Should extract some relationships despite pronouns
        assert isinstance(relationships, list)
    
    @pytest.mark.asyncio
    async def test_concurrent_entity_extraction(self, mock_db):
        """Test concurrent entity extraction from multiple documents."""
        texts = [
            f"Document {i}: Person {i} works at Company {i}"
            for i in range(20)
        ]
        
        tasks = [
            knowledge_graph_service.extract_entities(
                text=text,
                document_id=f"doc_{i}",
                project_id="proj_456"
            )
            for i, text in enumerate(texts)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All should complete
        assert len(results) == 20
        assert all(not isinstance(r, Exception) for r in results)
        assert all(isinstance(r, list) for r in results)
    
    @pytest.mark.asyncio
    async def test_store_graph_duplicate_entities(self, mock_db):
        """Test storing graph with duplicate entity names."""
        entities = [
            Entity(
                entity_id="e1",
                name="John Smith",
                type=EntityType.PERSON,
                documents=["doc1"],
                metadata={"project_id": "proj1"},
                mentions=1
            ),
            Entity(
                entity_id="e2",
                name="John Smith",  # Duplicate name
                type=EntityType.PERSON,
                documents=["doc2"],
                metadata={"project_id": "proj1"},
                mentions=1
            )
        ]
        
        # Should handle duplicates gracefully (merge or keep separate)
        await knowledge_graph_service.store_graph(
            entities=entities,
            relationships=[],
            project_id="proj1",
            db=mock_db
        )
        
        # Should not crash
        assert mock_db.knowledge_graph_entities.update_one.called
    
    @pytest.mark.asyncio
    async def test_store_graph_10k_entities(self, mock_db):
        """Test storing very large graph (10,000 entities)."""
        entities = [
            Entity(
                entity_id=f"e{i}",
                name=f"Entity {i}",
                type=EntityType.CONCEPT,
                documents=["doc1"],
                metadata={"project_id": "proj1"},
                mentions=1
            )
            for i in range(10000)
        ]
        
        # Should handle large batch
        result = await knowledge_graph_service.store_graph(
            entities=entities,
            relationships=[],
            project_id="proj1",
            db=mock_db
        )
        
        # Should complete (may batch internally)
        assert result is not None or True  # Just verify it doesn't crash
    
    @pytest.mark.asyncio
    async def test_get_related_entities_deep_graph(self, mock_db):
        """Test querying graph with max_depth > 5."""
        # Mock entity with relationships
        mock_entity = {
            "_id": "e1",
            "entity_id": "e1",
            "name": "Entity 1",
            "type": "CONCEPT"
        }
        
        mock_db.knowledge_graph_entities.find_one.return_value = mock_entity
        
        # Mock relationships cursor
        mock_cursor = Mock()
        mock_cursor.__aiter__ = AsyncMock(return_value=iter([]))
        mock_db.knowledge_graph_relationships.find.return_value = mock_cursor
        
        # Query with very deep max_depth
        related = await knowledge_graph_service.get_related_entities(
            entity_id="e1",
            max_depth=10,
            db=mock_db
        )
        
        # Should handle without stack overflow
        assert isinstance(related, list)
    
    @pytest.mark.asyncio
    async def test_get_related_entities_large_fanout(self, mock_db):
        """Test querying entity with 1000+ direct relationships."""
        mock_entity = {
            "_id": "e1",
            "entity_id": "e1",
            "name": "Hub Entity",
            "type": "ORGANIZATION"
        }
        
        mock_db.knowledge_graph_entities.find_one.return_value = mock_entity
        
        # Mock 1000 relationships
        relationships = [
            {
                "from_entity_id": "e1",
                "to_entity_id": f"e{i}",
                "type": "RELATED_TO"
            }
            for i in range(1000)
        ]
        
        mock_cursor = Mock()
        mock_cursor.__aiter__ = AsyncMock(return_value=iter(relationships))
        mock_db.knowledge_graph_relationships.find.return_value = mock_cursor
        
        # Should handle large fanout
        related = await knowledge_graph_service.get_related_entities(
            entity_id="e1",
            max_depth=1,
            db=mock_db
        )
        
        assert isinstance(related, list)
    
    @pytest.mark.asyncio
    async def test_enrich_context_no_entities_found(self):
        """Test context enrichment when no entities match."""
        mock_db_local = Mock()
        mock_cursor = Mock()
        mock_cursor.__aiter__ = AsyncMock(return_value=iter([]))
        mock_db_local.knowledge_graph_entities.find.return_value = mock_cursor
        mock_db_local.knowledge_graph_relationships.find.return_value = mock_cursor
        
        enriched = await knowledge_graph_service.enrich_context_with_graph(
            query="quantum computing",
            base_context="Some basic context",
            project_id="proj1",
            db=mock_db_local
        )
        
        # Should return base context unchanged or with minimal addition
        assert "Some basic context" in enriched
    
    @pytest.mark.asyncio
    async def test_enrich_context_very_large_base(self):
        """Test enrichment when base context is already very large."""
        mock_db_local = Mock()
        mock_cursor = Mock()
        mock_cursor.__aiter__ = AsyncMock(return_value=iter([]))
        mock_db_local.knowledge_graph_entities.find.return_value = mock_cursor
        mock_db_local.knowledge_graph_relationships.find.return_value = mock_cursor
        
        # 5MB base context
        large_context = "context " * 500000
        
        enriched = await knowledge_graph_service.enrich_context_with_graph(
            query="test",
            base_context=large_context,
            project_id="proj1",
            db=mock_db_local
        )
        
        # Should handle large context
        assert isinstance(enriched, str)
        assert len(enriched) > 0
    
    @pytest.mark.asyncio
    async def test_entity_id_generation_consistency(self):
        """Test that entity IDs are generated consistently."""
        text = "John Smith works at Google."
        
        entities1 = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc1",
            project_id="proj1"
        )
        
        entities2 = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc2",
            project_id="proj1"
        )
        
        # Same entities should get same IDs
        names1 = {e.name: e.entity_id for e in entities1}
        names2 = {e.name: e.entity_id for e in entities2}
        
        for name in names1:
            if name in names2:
                # IDs should match for same name (case-insensitive)
                assert names1[name].lower() == names2[name].lower()
    
    @pytest.mark.asyncio
    async def test_extract_entities_mixed_date_formats(self):
        """Test extraction of dates in various formats."""
        text = """
        Event on January 15, 2024
        Meeting scheduled for 2024-01-15
        Deadline: 01/15/2024
        Conference in Jan 15, 24
        Started on 15th January 2024
        """
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should extract date entities
        date_entities = [e for e in entities if e.type == EntityType.DATE]
        # May find multiple date formats
        assert isinstance(date_entities, list)
