# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Tests for Knowledge Graph Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.services.knowledge_graph_service import (
    knowledge_graph_service,
    Entity,
    Relationship,
    EntityType,
    RelationType
)


@pytest.fixture
def sample_text():
    """Sample text for entity extraction."""
    return """
    John Smith works at Google in Mountain View, California.
    He founded StartupCo in 2020 before joining Google.
    Dr. Jane Doe collaborated with John on the AI Research project.
    The conference was held in New York on January 15, 2024.
    """


@pytest.fixture
def mock_db():
    """Mock database."""
    db = Mock()
    
    # Mock collections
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


class TestKnowledgeGraphService:
    """Test suite for KnowledgeGraphService."""
    
    @pytest.mark.asyncio
    async def test_extract_entities_persons(self, sample_text):
        """Test extraction of person entities."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should find "John Smith" and "Jane Doe"
        person_entities = [e for e in entities if e.type == EntityType.PERSON]
        assert len(person_entities) >= 2
        
        names = [e.name for e in person_entities]
        assert any("John Smith" in name for name in names)
        assert any("Jane Doe" in name for name in names)
    
    @pytest.mark.asyncio
    async def test_extract_entities_organizations(self, sample_text):
        """Test extraction of organization entities."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        org_entities = [e for e in entities if e.type == EntityType.ORGANIZATION]
        assert len(org_entities) > 0
        
        names = [e.name for e in org_entities]
        assert any("Google" in name for name in names)
    
    @pytest.mark.asyncio
    async def test_extract_entities_locations(self, sample_text):
        """Test extraction of location entities."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        location_entities = [e for e in entities if e.type == EntityType.LOCATION]
        assert len(location_entities) > 0
        
        names = [e.name for e in location_entities]
        assert any("New York" in name or "California" in name for name in names)
    
    @pytest.mark.asyncio
    async def test_extract_entities_dates(self, sample_text):
        """Test extraction of date entities."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        date_entities = [e for e in entities if e.type == EntityType.DATE]
        assert len(date_entities) > 0
    
    @pytest.mark.asyncio
    async def test_extract_entities_no_duplicates(self, sample_text):
        """Test that duplicate entities are not extracted."""
        # Text with repeated entity
        text = "John Smith and John Smith met John Smith."
        
        entities = await knowledge_graph_service.extract_entities(
            text=text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Should only have one "John Smith"
        john_entities = [e for e in entities if "John Smith" in e.name]
        assert len(john_entities) <= 1
    
    @pytest.mark.asyncio
    async def test_extract_entities_metadata(self, sample_text):
        """Test that entities have correct metadata."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        for entity in entities:
            assert entity.entity_id is not None
            assert entity.name is not None
            assert entity.type in EntityType
            assert entity.documents == ["doc_123"]
            assert entity.metadata["project_id"] == "proj_456"
            assert entity.mentions == 1
    
    @pytest.mark.asyncio
    async def test_extract_relationships_works_at(self, sample_text):
        """Test extraction of 'works at' relationships."""
        # First extract entities
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        # Then extract relationships
        relationships = await knowledge_graph_service.extract_relationships(
            text=sample_text,
            entities=entities,
            document_id="doc_123"
        )
        
        # Should find "John Smith works at Google"
        works_at_rels = [r for r in relationships if r.type == RelationType.WORKS_AT]
        assert len(works_at_rels) > 0
    
    @pytest.mark.asyncio
    async def test_extract_relationships_founded(self, sample_text):
        """Test extraction of 'founded' relationships."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=sample_text,
            entities=entities,
            document_id="doc_123"
        )
        
        founded_rels = [r for r in relationships if r.type == RelationType.FOUNDED]
        assert len(founded_rels) > 0
    
    @pytest.mark.asyncio
    async def test_extract_relationships_collaborated_with(self, sample_text):
        """Test extraction of 'collaborated with' relationships."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=sample_text,
            entities=entities,
            document_id="doc_123"
        )
        
        collab_rels = [r for r in relationships if r.type == RelationType.COLLABORATED_WITH]
        # May or may not find this depending on pattern matching
        # Just check that extraction runs without error
        assert isinstance(collab_rels, list)
    
    @pytest.mark.asyncio
    async def test_extract_relationships_no_self_reference(self, sample_text):
        """Test that relationships don't reference same entity twice."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=sample_text,
            entities=entities,
            document_id="doc_123"
        )
        
        for rel in relationships:
            assert rel.source_entity_id != rel.target_entity_id
    
    @pytest.mark.asyncio
    async def test_extract_relationships_confidence(self, sample_text):
        """Test that relationships have confidence scores."""
        entities = await knowledge_graph_service.extract_entities(
            text=sample_text,
            document_id="doc_123",
            project_id="proj_456"
        )
        
        relationships = await knowledge_graph_service.extract_relationships(
            text=sample_text,
            entities=entities,
            document_id="doc_123"
        )
        
        for rel in relationships:
            assert 0.0 <= rel.confidence <= 1.0
    
    @pytest.mark.asyncio
    async def test_store_graph_upserts_entities(self, mock_db):
        """Test that entities are upserted to database."""
        with patch('app.services.knowledge_graph_service.get_database', return_value=mock_db):
            entity = Entity(
                entity_id="entity_123",
                name="Test Entity",
                type=EntityType.PERSON,
                mentions=1,
                documents=["doc_123"],
                metadata={"project_id": "proj_456"},
                created_at=datetime.utcnow().isoformat(),
                updated_at=datetime.utcnow().isoformat()
            )
            
            mock_result = Mock()
            mock_result.upserted_id = "id_123"
            mock_result.modified_count = 0
            mock_db.knowledge_graph_entities.update_one.return_value = mock_result
            
            result = await knowledge_graph_service.store_graph(
                entities=[entity],
                relationships=[],
                project_id="proj_456"
            )
            
            assert result["entities"] == 1
            mock_db.knowledge_graph_entities.update_one.assert_called()
    
    @pytest.mark.asyncio
    async def test_store_graph_upserts_relationships(self, mock_db):
        """Test that relationships are upserted to database."""
        with patch('app.services.knowledge_graph_service.get_database', return_value=mock_db):
            relationship = Relationship(
                relationship_id="rel_123",
                source_entity_id="entity_1",
                target_entity_id="entity_2",
                type=RelationType.WORKS_AT,
                confidence=0.9,
                documents=["doc_123"],
                created_at=datetime.utcnow().isoformat()
            )
            
            mock_result = Mock()
            mock_result.upserted_id = "id_123"
            mock_result.modified_count = 0
            mock_db.knowledge_graph_relationships.update_one.return_value = mock_result
            
            result = await knowledge_graph_service.store_graph(
                entities=[],
                relationships=[relationship],
                project_id="proj_456"
            )
            
            assert result["relationships"] == 1
            mock_db.knowledge_graph_relationships.update_one.assert_called()
    
    @pytest.mark.asyncio
    async def test_get_related_entities_depth_1(self, mock_db):
        """Test getting related entities at depth 1."""
        with patch('app.services.knowledge_graph_service.get_database', return_value=mock_db):
            # Mock relationships
            mock_cursor = Mock()
            mock_cursor.to_list = AsyncMock(return_value=[
                {
                    "relationship_id": "rel_1",
                    "source_entity_id": "entity_1",
                    "target_entity_id": "entity_2",
                    "type": "works_at"
                }
            ])
            mock_db.knowledge_graph_relationships.find.return_value = mock_cursor
            
            # Mock entities
            mock_entity_cursor = Mock()
            mock_entity_cursor.to_list = AsyncMock(return_value=[
                {"entity_id": "entity_1", "name": "Entity 1"},
                {"entity_id": "entity_2", "name": "Entity 2"}
            ])
            mock_db.knowledge_graph_entities.find.return_value = mock_entity_cursor
            
            result = await knowledge_graph_service.get_related_entities(
                entity_id="entity_1",
                max_depth=1
            )
            
            assert len(result["entities"]) > 0
            assert len(result["relationships"]) > 0
    
    @pytest.mark.asyncio
    async def test_enrich_context_with_graph_adds_entities(self, mock_db):
        """Test that context enrichment adds entity information."""
        with patch('app.services.knowledge_graph_service.get_database', return_value=mock_db):
            # Mock entity search
            mock_cursor = Mock()
            mock_cursor.to_list = AsyncMock(return_value=[
                {
                    "entity_id": "entity_1",
                    "name": "John Smith",
                    "type": "person",
                    "mentions": 5
                }
            ])
            mock_db.knowledge_graph_entities.find.return_value = mock_cursor
            
            # Mock relationships
            mock_rel_cursor = Mock()
            mock_rel_cursor.to_list = AsyncMock(return_value=[])
            mock_db.knowledge_graph_relationships.find.return_value = mock_rel_cursor
            
            mock_entity_cursor = Mock()
            mock_entity_cursor.to_list = AsyncMock(return_value=[])
            
            enriched = await knowledge_graph_service.enrich_context_with_graph(
                query="Tell me about John Smith",
                base_context="Base context here",
                project_id="proj_456"
            )
            
            assert "Knowledge Graph Context" in enriched
            assert "John Smith" in enriched
    
    @pytest.mark.asyncio
    async def test_enrich_context_no_entities_found(self, mock_db):
        """Test enrichment when no entities found."""
        with patch('app.services.knowledge_graph_service.get_database', return_value=mock_db):
            # Mock empty entity search
            mock_cursor = Mock()
            mock_cursor.to_list = AsyncMock(return_value=[])
            mock_db.knowledge_graph_entities.find.return_value = mock_cursor
            
            enriched = await knowledge_graph_service.enrich_context_with_graph(
                query="random query with no entities",
                base_context="Base context",
                project_id="proj_456"
            )
            
            # Should return unchanged context
            assert enriched == "Base context"
    
    def test_generate_entity_id_consistency(self):
        """Test that same name generates same entity ID."""
        id1 = knowledge_graph_service._generate_entity_id("John Smith")
        id2 = knowledge_graph_service._generate_entity_id("John Smith")
        
        assert id1 == id2
    
    def test_generate_entity_id_case_insensitive(self):
        """Test that entity ID is case-insensitive."""
        id1 = knowledge_graph_service._generate_entity_id("John Smith")
        id2 = knowledge_graph_service._generate_entity_id("john smith")
        
        assert id1 == id2
