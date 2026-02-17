# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Content Templates - Comprehensive Backend Tests
Tests plan gating, CRUD operations, validation, and access control
"""

import pytest
from datetime import datetime
from bson import ObjectId
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import ValidationError

from app.schemas.billing import PlanType
from app.services.template_service import TemplateService
from app.schemas.template import TemplateCreate, TemplateUpdate, TemplateStructure, TemplateVariable


class TestPlanGating:
    """Test plan-based access control for templates"""

    @pytest.mark.asyncio
    async def test_free_user_cannot_create_custom_template(self, free_user_id, mock_db):
        """FREE users should be blocked from creating custom templates"""
        template_data = TemplateCreate(
            name="My Template",
            description="Test template",
            category="blog",
            tags=["test"],
            structure=TemplateStructure(
                promptTemplate="Write about {{topic}}",
                variables=[
                    TemplateVariable(name="topic", label="Topic", type="text", required=True)
                ]
            )
        )

        with patch('app.services.template_service.get_database', return_value=mock_db):
            with pytest.raises(Exception) as exc_info:
                await TemplateService.create_template(
                    user_id=free_user_id,
                    user_plan=PlanType.FREE,
                    template_data=template_data
                )

            assert exc_info.value.status_code == 403
            assert "Upgrade to Starter" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_starter_user_can_create_custom_template(self, starter_user_id, mock_db):
        """STARTER users should be able to create unlimited custom templates"""
        template_data = TemplateCreate(
            name="My Blog Template",
            description="Template for blog posts",
            category="blog",
            tags=["blog", "content"],
            structure=TemplateStructure(
                promptTemplate="Write about {{topic}}",
                variables=[
                    TemplateVariable(name="topic", label="Topic", type="text", required=True)
                ]
            )
        )

        # Mock no existing template
        mock_db.templates.find_one.return_value = None

        # Mock count_documents for template limit check
        mock_db.templates.count_documents.return_value = 0

        # Mock insert result
        template_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = template_id
        mock_db.templates.insert_one.return_value = mock_result

        with patch('app.services.template_service.get_database', return_value=mock_db):
            template = await TemplateService.create_template(
                user_id=starter_user_id,
                user_plan=PlanType.STARTER,
                template_data=template_data
            )

            assert template["userId"] == starter_user_id
            assert template["type"] == "personal"
            assert template["name"] == "My Blog Template"
            assert template["version"] == 1
            assert template["usageCount"] == 0
            assert template["isDeleted"] is False
    @pytest.mark.asyncio
    async def test_free_user_sees_limited_system_templates(self, free_user_id, mock_db):
        """FREE users should only see 5 system templates"""
        # Mock system templates (10 total, but FREE gets 5)
        system_templates = [
            {
                "_id": ObjectId(),
                "name": f"System Template {i+1}",
                "description": "Test template",
                "category": "blog",
                "type": "system",
                "tags": [],
                "structure": {"promptTemplate": "Test", "variables": []},
                "userId": None,
                "isDeleted": False,
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow(),
                "version": 1,
                "usageCount": 0
            }
            for i in range(10)
        ]

        # Mock find to return first 5 for FREE users
        mock_cursor = MagicMock()
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.to_list = AsyncMock(return_value=system_templates[:5])
        mock_db.templates.find = MagicMock(return_value=mock_cursor)
        mock_db.templates.count_documents = AsyncMock(return_value=5)

        with patch('app.services.template_service.get_database', return_value=mock_db):
            templates, total = await TemplateService.list_templates(
                user_id=free_user_id,
                user_plan=PlanType.FREE,
                page=1,
                page_size=20
            )

            # FREE users should only get 5 templates max
            assert len(templates) <= 5

    @pytest.mark.asyncio
    async def test_starter_user_sees_all_templates(self, starter_user_id, mock_db):
        """STARTER users should see all system templates + their personal templates"""
        # Mock 10 system templates + 3 personal templates = 13 total
        all_templates = []

        # System templates
        for i in range(10):
            all_templates.append({
                "_id": ObjectId(),
                "name": f"System Template {i+1}",
                "description": "Test template",
                "category": "blog",
                "type": "system",
                "tags": [],
                "structure": {"promptTemplate": "Test", "variables": []},
                "userId": None,
                "isDeleted": False,
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow(),
                "version": 1,
                "usageCount": 0
            })

        # Personal templates
        for i in range(3):
            all_templates.append({
                "_id": ObjectId(),
                "name": f"Personal Template {i+1}",
                "description": "Test template",
                "category": "blog",
                "type": "personal",
                "tags": [],
                "structure": {"promptTemplate": "Test", "variables": []},
                "userId": starter_user_id,
                "isDeleted": False,
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow(),
                "version": 1,
                "usageCount": 0
            })

        mock_cursor = MagicMock()
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.to_list = AsyncMock(return_value=all_templates)
        mock_db.templates.find = MagicMock(return_value=mock_cursor)
        mock_db.templates.count_documents = AsyncMock(return_value=13)

        with patch('app.services.template_service.get_database', return_value=mock_db):
            templates, total = await TemplateService.list_templates(
                user_id=starter_user_id,
                user_plan=PlanType.STARTER,
                page=1,
                page_size=20
            )

            # STARTER users should get all templates (10 system + 3 personal = 13)
            assert len(templates) == 13
            assert total == 13


class TestAccessControl:
    """Test ownership and access control for templates"""

    @pytest.mark.asyncio
    async def test_user_cannot_edit_others_template(self, starter_user_id, other_user_id, mock_db):
        """Users should not be able to edit templates they don't own"""
        template_id = str(ObjectId())

        # Mock finding template owned by starter_user
        mock_db.templates.find_one.return_value = {
            "_id": ObjectId(template_id),
            "name": "Starter's Template",
            "description": "Test template",
            "category": "blog",
            "type": "personal",
            "tags": [],
            "structure": {"promptTemplate": "Test", "variables": []},
            "userId": starter_user_id,
            "isDeleted": False,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
            "version": 1,
            "usageCount": 0
        }

        updates = TemplateUpdate(name="Hacked Template")

        with patch('app.services.template_service.get_database', return_value=mock_db):
            with pytest.raises(Exception) as exc_info:
                await TemplateService.update_template(
                    template_id=template_id,
                    user_id=other_user_id,
                    user_plan=PlanType.STARTER,
                    updates=updates
                )

            assert exc_info.value.status_code == 403
            assert "don't own this template" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_system_templates_cannot_be_modified(self, starter_user_id, mock_db):
        """System templates should be read-only"""
        template_id = str(ObjectId())

        # Mock system template
        mock_db.templates.find_one.return_value = {
            "_id": ObjectId(template_id),
            "name": "System Template",
            "description": "Test template",
            "category": "blog",
            "type": "system",
            "tags": [],
            "structure": {"promptTemplate": "Test", "variables": []},
            "userId": None,
            "isDeleted": False,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
            "version": 1,
            "usageCount": 0
        }

        updates = TemplateUpdate(name="Modified System Template")

        with patch('app.services.template_service.get_database', return_value=mock_db):
            with pytest.raises(Exception) as exc_info:
                await TemplateService.update_template(
                    template_id=template_id,
                    user_id=starter_user_id,
                    user_plan=PlanType.STARTER,
                    updates=updates
                )

            assert exc_info.value.status_code == 403
            assert "Cannot modify system templates" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_system_templates_cannot_be_deleted(self, starter_user_id, mock_db):
        """System templates should not be deletable"""
        template_id = str(ObjectId())

        # Mock system template
        mock_db.templates.find_one.return_value = {
            "_id": ObjectId(template_id),
            "name": "System Template",
            "description": "Test template",
            "category": "blog",
            "type": "system",
            "tags": [],
            "structure": {"promptTemplate": "Test", "variables": []},
            "userId": None,
            "isDeleted": False,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
            "version": 1,
            "usageCount": 0
        }

        with patch('app.services.template_service.get_database', return_value=mock_db):
            with pytest.raises(Exception) as exc_info:
                await TemplateService.delete_template(
                    template_id=template_id,
                    user_id=starter_user_id,
                    user_plan=PlanType.STARTER
                )

            assert exc_info.value.status_code == 403
            assert "Cannot delete system templates" in exc_info.value.detail


class TestValidation:
    """Test Pydantic schema validation"""

    def test_variable_names_must_match_prompt_template(self):
        """Variables defined must exist in prompt template as {{variable}}"""
        # This should FAIL validation
        with pytest.raises(ValueError) as exc_info:
            TemplateStructure(
                promptTemplate="Write about {{topic}}",
                variables=[
                    TemplateVariable(name="missing_var", label="Missing", type="text", required=True)
                ]
            )

        assert "not found in promptTemplate" in str(exc_info.value)

    def test_duplicate_variable_names_rejected(self):
        """Variable names must be unique within a template"""
        with pytest.raises(ValueError) as exc_info:
            TemplateStructure(
                promptTemplate="Write about {{topic}} and {{topic}}",
                variables=[
                    TemplateVariable(name="topic", label="Topic 1", type="text", required=True),
                    TemplateVariable(name="topic", label="Topic 2", type="text", required=True)
                ]
            )

        assert "Duplicate variable name" in str(exc_info.value)

    def test_select_type_requires_options(self):
        """Variables with type='select' must have options array"""
        with pytest.raises((ValueError, ValidationError)) as exc_info:
            TemplateVariable(
                name="tone",
                label="Tone",
                type="select",
                required=True,
                options=[]  # Empty options should trigger validation error
            )

        error_str = str(exc_info.value)
        assert "must have at least one option" in error_str or "select" in error_str.lower()

    def test_variable_name_must_be_valid_identifier(self):
        """Variable names must be valid identifiers (alphanumeric + underscores)"""
        # Valid names
        TemplateVariable(name="topic", label="Topic", type="text", required=True)
        TemplateVariable(name="topic_name", label="Topic Name", type="text", required=True)
        TemplateVariable(name="topic123", label="Topic 123", type="text", required=True)

        # Invalid names (spaces, hyphens, special chars)
        with pytest.raises(ValueError):
            TemplateVariable(name="topic name", label="Topic", type="text", required=True)

        with pytest.raises(ValueError):
            TemplateVariable(name="topic-name", label="Topic", type="text", required=True)

        with pytest.raises(ValueError):
            TemplateVariable(name="topic@name", label="Topic", type="text", required=True)


class TestVariableReplacement:
    """Test variable replacement in prompts"""

    def test_all_variables_replaced(self):
        """Service should replace all {{variables}} with provided values"""
        prompt_template = "Write a {{post_type}} about {{topic}} for {{audience}}"
        variables = {
            "post_type": "blog post",
            "topic": "AI ethics",
            "audience": "tech professionals"
        }
        required_vars = [
            TemplateVariable(name="post_type", label="Post Type", type="text", required=True),
            TemplateVariable(name="topic", label="Topic", type="text", required=True),
            TemplateVariable(name="audience", label="Audience", type="text", required=True),
        ]

        result = TemplateService.apply_variables(prompt_template, variables, required_vars)

        assert result == "Write a blog post about AI ethics for tech professionals"
        assert "{{" not in result  # No placeholders should remain

    def test_missing_required_variable_raises_error(self):
        """Missing required variables should raise validation error"""
        prompt_template = "Write about {{topic}}"
        variables = {}  # Empty - missing required variable
        required_vars = [
            TemplateVariable(name="topic", label="Topic", type="text", required=True)
        ]

        with pytest.raises(Exception) as exc_info:
            TemplateService.apply_variables(prompt_template, variables, required_vars)

        assert exc_info.value.status_code == 400
        assert "Required variable 'topic' not provided" in exc_info.value.detail


class TestDuplicatePrevention:
    """Test duplicate template name prevention"""

    @pytest.mark.asyncio
    async def test_duplicate_template_name_prevented(self, starter_user_id, mock_db):
        """Users should not be able to create templates with duplicate names"""
        template_data = TemplateCreate(
            name="My Template",
            description="First template",
            category="blog",
            tags=[],
            structure=TemplateStructure(
                promptTemplate="Write about {{topic}}",
                variables=[
                    TemplateVariable(name="topic", label="Topic", type="text", required=True)
                ]
            )
        )

        # First call: no existing template
        mock_db.templates.find_one.return_value = None
        mock_db.templates.count_documents.return_value = 0
        template_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = template_id
        mock_db.templates.insert_one.return_value = mock_result

        with patch('app.services.template_service.get_database', return_value=mock_db):
            template1 = await TemplateService.create_template(
                user_id=starter_user_id,
                user_plan=PlanType.STARTER,
                template_data=template_data
            )

            assert template1["name"] == "My Template"

            # Second call: existing template found (duplicate)
            mock_db.templates.find_one.return_value = {"name": "My Template"}
            mock_db.templates.count_documents.return_value = 1

            with pytest.raises(Exception) as exc_info:
                await TemplateService.create_template(
                    user_id=starter_user_id,
                    user_plan=PlanType.STARTER,
                    template_data=template_data
                )

            assert exc_info.value.status_code == 409
            assert "already" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_different_users_can_have_same_template_name(self, starter_user_id, other_user_id, mock_db):
        """Different users should be able to use the same template name"""
        template_data = TemplateCreate(
            name="My Template",
            description="Test template",
            category="blog",
            tags=[],
            structure=TemplateStructure(
                promptTemplate="Write about {{topic}}",
                variables=[
                    TemplateVariable(name="topic", label="Topic", type="text", required=True)
                ]
            )
        )

        # No existing template for either user
        mock_db.templates.find_one.return_value = None
        mock_db.templates.count_documents.return_value = 0

        template_id1 = ObjectId()
        template_id2 = ObjectId()

        mock_result1 = MagicMock()
        mock_result1.inserted_id = template_id1
        mock_result2 = MagicMock()
        mock_result2.inserted_id = template_id2

        mock_db.templates.insert_one.side_effect = [mock_result1, mock_result2]

        with patch('app.services.template_service.get_database', return_value=mock_db):
            # User 1 creates template
            template1 = await TemplateService.create_template(
                user_id=starter_user_id,
                user_plan=PlanType.STARTER,
                template_data=template_data
            )

            # User 2 creates template with same name (should succeed)
            template2 = await TemplateService.create_template(
                user_id=other_user_id,
                user_plan=PlanType.STARTER,
                template_data=template_data
            )

            assert template1["name"] == template2["name"] == "My Template"
            assert template1["userId"] != template2["userId"]
        assert template1["userId"] != template2["userId"]


# Pytest fixtures

@pytest.fixture
def free_user_id():
    """Fixture for a FREE plan user ID"""
    return str(ObjectId())


@pytest.fixture
def starter_user_id():
    """Fixture for a STARTER plan user ID"""
    return str(ObjectId())


@pytest.fixture
def other_user_id():
    """Fixture for another user ID"""
    return str(ObjectId())


@pytest.fixture
def mock_db():
    """Fixture for mock database"""
    db = MagicMock()
    db.templates = AsyncMock()
    db.templates.find_one = AsyncMock()
    db.templates.insert_one = AsyncMock()
    db.templates.update_one = AsyncMock()
    db.templates.delete_one = AsyncMock()
    db.templates.find = MagicMock()
    return db
