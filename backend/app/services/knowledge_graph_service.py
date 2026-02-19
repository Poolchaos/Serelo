# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Knowledge Graph Service for entity extraction and relationship mapping.

This service builds knowledge graphs from documents to improve context retrieval
by understanding entity relationships (e.g., Person → works at → Company).
"""

import logging
import re
from typing import List, Dict, Optional, Any, Set, Tuple
from datetime import datetime
from enum import Enum

from pydantic import BaseModel
from bson import ObjectId

from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


class EntityType(str, Enum):
    """Types of entities in knowledge graph."""
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    PRODUCT = "product"
    CONCEPT = "concept"
    DATE = "date"
    EVENT = "event"
    OTHER = "other"


class RelationType(str, Enum):
    """Types of relationships between entities."""
    WORKS_AT = "works_at"
    FOUNDED = "founded"
    LOCATED_IN = "located_in"
    PART_OF = "part_of"
    RELATED_TO = "related_to"
    OCCURRED_ON = "occurred_on"
    MENTIONS = "mentions"
    COLLABORATED_WITH = "collaborated_with"
    OTHER = "other"


class Entity(BaseModel):
    """Entity in knowledge graph."""
    entity_id: str
    name: str
    type: EntityType
    aliases: List[str] = []
    mentions: int = 0
    documents: List[str] = []
    metadata: Dict[str, Any] = {}
    created_at: str
    updated_at: str


class Relationship(BaseModel):
    """Relationship between two entities."""
    relationship_id: str
    source_entity_id: str
    target_entity_id: str
    type: RelationType
    confidence: float  # 0-1
    documents: List[str] = []
    context: Optional[str] = None
    created_at: str


class KnowledgeGraphService:
    """Service for building and querying knowledge graphs."""

    def __init__(self):
        """Initialize knowledge graph service."""
        self.entity_patterns = self._build_entity_patterns()

    def _build_entity_patterns(self) -> Dict[EntityType, List[re.Pattern]]:
        """
        Build regex patterns for entity extraction.

        Returns:
            Dictionary of entity types to regex patterns
        """
        return {
            EntityType.PERSON: [
                re.compile(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b'),  # John Smith
                re.compile(r'\b(?:Dr|Mr|Mrs|Ms|Prof)\.?\s+[A-Z][a-z]+\b')  # Dr. Smith
            ],
            EntityType.ORGANIZATION: [
                re.compile(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc|Corp|Ltd|LLC|Company)\b'),
                re.compile(r'\b(?:Google|Microsoft|Apple|Amazon|Meta|IBM|Oracle)\b')
            ],
            EntityType.LOCATION: [
                re.compile(r'\b(?:New York|Los Angeles|London|Paris|Tokyo|Sydney)\b'),
                re.compile(r'\b[A-Z][a-z]+,\s+[A-Z]{2}\b')  # City, ST
            ],
            EntityType.DATE: [
                re.compile(r'\b\d{4}-\d{2}-\d{2}\b'),  # 2024-01-15
                re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b')
            ],
            EntityType.PRODUCT: [
                re.compile(r'\b(?:iPhone|iPad|Windows|macOS|Linux|Android)\b')
            ]
        }

    async def extract_entities(
        self,
        text: str,
        document_id: str,
        project_id: str
    ) -> List[Entity]:
        """
        Extract entities from text using pattern matching and NLP.

        Args:
            text: Text to analyze
            document_id: Source document ID
            project_id: Project ID

        Returns:
            List of extracted entities
        """
        entities = []
        seen_names: Set[str] = set()

        try:
            # Extract using patterns
            for entity_type, patterns in self.entity_patterns.items():
                for pattern in patterns:
                    matches = pattern.finditer(text)

                    for match in matches:
                        name = match.group(0).strip()

                        # Skip duplicates
                        if name.lower() in seen_names:
                            continue

                        seen_names.add(name.lower())

                        # Create entity
                        entity = Entity(
                            entity_id=self._generate_entity_id(name),
                            name=name,
                            type=entity_type,
                            mentions=1,
                            documents=[document_id],
                            metadata={"project_id": project_id},
                            created_at=datetime.utcnow().isoformat(),
                            updated_at=datetime.utcnow().isoformat()
                        )

                        entities.append(entity)

            logger.info(f"Extracted {len(entities)} entities from document {document_id}")
            return entities

        except Exception as e:
            logger.error(f"Entity extraction failed: {str(e)}", exc_info=True)
            return []

    def _generate_entity_id(self, name: str) -> str:
        """
        Generate unique entity ID from name.

        Args:
            name: Entity name

        Returns:
            Entity ID
        """
        import hashlib
        return f"entity_{hashlib.md5(name.lower().encode()).hexdigest()[:12]}"

    async def extract_relationships(
        self,
        text: str,
        entities: List[Entity],
        document_id: str
    ) -> List[Relationship]:
        """
        Extract relationships between entities.

        Args:
            text: Text to analyze
            entities: Extracted entities
            document_id: Source document ID

        Returns:
            List of relationships
        """
        relationships = []

        try:
            # Build entity name to ID mapping
            entity_map = {e.name.lower(): e.entity_id for e in entities}

            # Relationship patterns
            patterns = [
                (r'(.+?)\s+works?\s+(?:at|for)\s+(.+)', RelationType.WORKS_AT, 0.8),
                (r'(.+?)\s+founded\s+(.+)', RelationType.FOUNDED, 0.9),
                (r'(.+?)\s+(?:is|are)\s+located\s+in\s+(.+)', RelationType.LOCATED_IN, 0.8),
                (r'(.+?)\s+(?:is|are)\s+part\s+of\s+(.+)', RelationType.PART_OF, 0.8),
                (r'(.+?)\s+collaborated\s+with\s+(.+)', RelationType.COLLABORATED_WITH, 0.7),
                (r'(.+?)\s+mentions?\s+(.+)', RelationType.MENTIONS, 0.6)
            ]

            # Extract relationships
            for pattern_str, rel_type, confidence in patterns:
                pattern = re.compile(pattern_str, re.IGNORECASE)
                matches = pattern.finditer(text)

                for match in matches:
                    source_text = match.group(1).strip()
                    target_text = match.group(2).strip()

                    # Find matching entities
                    source_id = entity_map.get(source_text.lower())
                    target_id = entity_map.get(target_text.lower())

                    if source_id and target_id and source_id != target_id:
                        relationship = Relationship(
                            relationship_id=f"rel_{source_id}_{target_id}_{rel_type.value}",
                            source_entity_id=source_id,
                            target_entity_id=target_id,
                            type=rel_type,
                            confidence=confidence,
                            documents=[document_id],
                            context=match.group(0)[:200],
                            created_at=datetime.utcnow().isoformat()
                        )

                        relationships.append(relationship)

            logger.info(f"Extracted {len(relationships)} relationships from document {document_id}")
            return relationships

        except Exception as e:
            logger.error(f"Relationship extraction failed: {str(e)}", exc_info=True)
            return []

    async def store_graph(
        self,
        entities: List[Entity],
        relationships: List[Relationship],
        project_id: str,
        user_id: str = None
    ) -> Dict[str, int]:
        """
        Store knowledge graph in MongoDB.

        Args:
            entities: Entities to store
            relationships: Relationships to store
            project_id: Project ID
            user_id: Owner user ID (RT-07: required for tenant isolation)

        Returns:
            Summary of stored items
        """
        try:
            db = get_database()

            # Upsert entities
            entities_upserted = 0
            for entity in entities:
                # RT-07: include user_id in filter and stored document
                entity_filter = {"entity_id": entity.entity_id, "metadata.project_id": project_id}
                set_on_insert = {
                    "entity_id": entity.entity_id,
                    "metadata": entity.metadata,
                    "created_at": entity.created_at
                }
                if user_id:
                    entity_filter["user_id"] = user_id
                    set_on_insert["user_id"] = user_id

                result = await db.knowledge_graph_entities.update_one(
                    entity_filter,
                    {
                        "$set": {
                            "name": entity.name,
                            "type": entity.type.value,
                            "updated_at": datetime.utcnow()
                        },
                        "$addToSet": {
                            "documents": {"$each": entity.documents},
                            "aliases": {"$each": entity.aliases}
                        },
                        "$inc": {"mentions": entity.mentions},
                        "$setOnInsert": set_on_insert
                    },
                    upsert=True
                )
                if result.upserted_id or result.modified_count > 0:
                    entities_upserted += 1

            # Upsert relationships
            relationships_upserted = 0
            for rel in relationships:
                # RT-07: include user_id in filter and stored document
                rel_filter = {"relationship_id": rel.relationship_id}
                rel_set_on_insert = {
                    "relationship_id": rel.relationship_id,
                    "created_at": rel.created_at
                }
                if user_id:
                    rel_filter["user_id"] = user_id
                    rel_set_on_insert["user_id"] = user_id

                result = await db.knowledge_graph_relationships.update_one(
                    rel_filter,
                    {
                        "$set": {
                            "source_entity_id": rel.source_entity_id,
                            "target_entity_id": rel.target_entity_id,
                            "type": rel.type.value,
                            "confidence": rel.confidence,
                            "context": rel.context
                        },
                        "$addToSet": {
                            "documents": {"$each": rel.documents}
                        },
                        "$setOnInsert": rel_set_on_insert
                    },
                    upsert=True
                )
                if result.upserted_id or result.modified_count > 0:
                    relationships_upserted += 1

            logger.info(
                f"Stored knowledge graph: {entities_upserted} entities, "
                f"{relationships_upserted} relationships"
            )

            return {
                "entities": entities_upserted,
                "relationships": relationships_upserted
            }

        except Exception as e:
            logger.error(f"Failed to store knowledge graph: {str(e)}", exc_info=True)
            return {"entities": 0, "relationships": 0}

    async def get_related_entities(
        self,
        entity_id: str,
        max_depth: int = 2,
        user_id: str = None
    ) -> Dict[str, Any]:
        """
        Get entities related to a given entity (breadth-first search).

        Args:
            entity_id: Starting entity ID
            max_depth: Maximum relationship depth
            user_id: Owner user ID (RT-07: required for tenant isolation)

        Returns:
            Dictionary with entities and relationships
        """
        try:
            db = get_database()

            visited_entities: Set[str] = {entity_id}
            related_entities = []
            related_relationships = []

            current_level = [entity_id]

            for depth in range(max_depth):
                if not current_level:
                    break

                # Find relationships from current level (RT-07: scoped to user)
                rel_query = {
                    "$or": [
                        {"source_entity_id": {"$in": current_level}},
                        {"target_entity_id": {"$in": current_level}}
                    ]
                }
                if user_id:
                    rel_query["user_id"] = user_id

                cursor = db.knowledge_graph_relationships.find(rel_query)

                relationships = await cursor.to_list(length=None)
                next_level = []

                for rel in relationships:
                    related_relationships.append(rel)

                    # Add connected entities to next level
                    for eid in [rel["source_entity_id"], rel["target_entity_id"]]:
                        if eid not in visited_entities:
                            visited_entities.add(eid)
                            next_level.append(eid)

                current_level = next_level

            # Fetch all related entities (RT-07: scoped to user)
            if visited_entities:
                entity_query = {
                    "entity_id": {"$in": list(visited_entities)}
                }
                if user_id:
                    entity_query["user_id"] = user_id

                cursor = db.knowledge_graph_entities.find(entity_query)
                related_entities = await cursor.to_list(length=None)

            logger.info(
                f"Found {len(related_entities)} entities and {len(related_relationships)} "
                f"relationships (depth: {max_depth})"
            )

            return {
                "entities": related_entities,
                "relationships": related_relationships,
                "depth": max_depth
            }

        except Exception as e:
            logger.error(f"Failed to get related entities: {str(e)}", exc_info=True)
            return {"entities": [], "relationships": [], "depth": 0}

    async def enrich_context_with_graph(
        self,
        query: str,
        base_context: str,
        project_id: str,
        max_entities: int = 5,
        user_id: str = None
    ) -> str:
        """
        Enrich context with knowledge graph information.

        Args:
            query: User query
            base_context: Base context from RAG
            project_id: Project ID
            max_entities: Maximum entities to include
            user_id: Owner user ID (RT-07: required for tenant isolation)

        Returns:
            Enriched context
        """
        try:
            db = get_database()

            # Extract potential entity names from query
            words = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', query)

            if not words:
                return base_context

            # Find matching entities (RT-07: scoped to user)
            entity_query = {
                "name": {"$in": words},
                "metadata.project_id": project_id
            }
            if user_id:
                entity_query["user_id"] = user_id

            cursor = db.knowledge_graph_entities.find(entity_query).limit(max_entities)

            entities = await cursor.to_list(length=None)

            if not entities:
                return base_context

            # Build enrichment section
            enrichment = "\n\n## Knowledge Graph Context\n\n"

            for entity in entities:
                enrichment += f"### {entity['name']} ({entity['type']})\n"
                enrichment += f"Mentions: {entity.get('mentions', 0)}\n"

                # Get relationships (RT-07: pass user_id for isolation)
                rels = await self.get_related_entities(
                    entity['entity_id'], max_depth=1, user_id=user_id
                )

                if rels['relationships']:
                    enrichment += "Relationships:\n"
                    for rel in rels['relationships'][:3]:  # Limit to 3
                        enrichment += f"- {rel['type']}: {rel.get('context', '')[:100]}\n"

                enrichment += "\n"

            return base_context + enrichment

        except Exception as e:
            logger.error(f"Failed to enrich context: {str(e)}", exc_info=True)
            return base_context


# Singleton instance
knowledge_graph_service = KnowledgeGraphService()
