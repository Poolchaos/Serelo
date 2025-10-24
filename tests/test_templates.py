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
from httpx import AsyncClient

from app.main import app
from app.schemas.billing import PlanType
from app.services.template_service import TemplateService
from app.schemas.template import TemplateCreate, TemplateUpdate, TemplateStructure, TemplateVariable


class TestPlanGating:
    """Test plan-based access control for templates"""

    @pytest.mark.asyncio
    async def test_free_user_cannot_create_custom_template(self, test_db):
        """FREE users should be blocked from creating custom templates"""
        free_user_id = str(ObjectId())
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

        with pytest.raises(Exception) as exc_info:
            await TemplateService.create_template(
                user_id=free_user_id,
                user_plan=PlanType.FREE,
                template_data=template_data
            )

        assert exc_info.value.status_code == 403
        assert "Upgrade to Starter" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_starter_user_can_create_custom_template(self, test_db):
        """STARTER users should be able to create unlimited custom templates"""
        starter_user_id = str(ObjectId())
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
    async def test_free_user_sees_limited_system_templates(self, test_db):
        """FREE users should only see 5 system templates"""
        free_user_id = str(ObjectId())

        # Seed some system templates
        for i in range(10):
            await test_db.templates.insert_one({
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

        templates, total = await TemplateService.list_templates(
            user_id=free_user_id,
            user_plan=PlanType.FREE,
            page=1,
            page_size=20
        )

        # FREE users should only get 5 templates max
        assert len(templates) <= 5

    @pytest.mark.asyncio
    async def test_starter_user_sees_all_templates(self, test_db):
        """STARTER users should see all system templates + their personal templates"""
        starter_user_id = str(ObjectId())

        # Clean up templates first to ensure test isolation
        await test_db.templates.delete_many({})

        # Create 10 system templates
        for i in range(10):
            await test_db.templates.insert_one({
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

        # Create 3 personal templates for this user
        for i in range(3):
            await test_db.templates.insert_one({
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

        templates, total = await TemplateService.list_templates(
            user_id=starter_user_id,
            user_plan=PlanType.STARTER,
            page=1,
            page_size=20
        )

        # Should see all 13 templates (10 system + 3 personal)
        assert total == 13


class TestAccessControl:
    """Test ownership and access control for templates"""

    @pytest.mark.asyncio
    async def test_user_cannot_edit_others_template(self, test_db):
        """Users should not be able to edit templates they don't own"""
        starter_user_id = str(ObjectId())
        other_user_id = str(ObjectId())

        # Create template owned by starter_user
        template = await test_db.templates.insert_one({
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
        })

        template_id = str(template.inserted_id)

        # Try to update as other_user
        updates = TemplateUpdate(name="Hacked Template")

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
    async def test_system_templates_cannot_be_modified(self, test_db):
        """System templates should be read-only"""
        starter_user_id = str(ObjectId())

        # Create system template
        template = await test_db.templates.insert_one({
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
        })

        template_id = str(template.inserted_id)

        # Try to update system template
        updates = TemplateUpdate(name="Modified System Template")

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
    async def test_system_templates_cannot_be_deleted(self, test_db):
        """System templates should not be deletable"""
        starter_user_id = str(ObjectId())

        # Create system template
        template = await test_db.templates.insert_one({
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
        })

        template_id = str(template.inserted_id)

        # Try to delete system template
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
        # Pydantic v2 behavior - options is Optional so None is allowed
        # The validation happens in the validator when options is explicitly empty
        with pytest.raises(ValueError) as exc_info:
            TemplateVariable(
                name="tone",
                label="Tone",
                type="select",
                required=True,
                options=[]  # Explicitly empty array triggers validation
            )

        assert "must have at least one option" in str(exc_info.value)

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
    async def test_duplicate_template_name_prevented(self, test_db):
        """Users should not be able to create templates with duplicate names"""
        starter_user_id = str(ObjectId())

        # Create first template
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

        template1 = await TemplateService.create_template(
            user_id=starter_user_id,
            user_plan=PlanType.STARTER,
            template_data=template_data
        )

        assert template1["name"] == "My Template"

        # Try to create second template with same name
        with pytest.raises(Exception) as exc_info:
            await TemplateService.create_template(
                user_id=starter_user_id,
                user_plan=PlanType.STARTER,
                template_data=template_data
            )

        assert exc_info.value.status_code == 409
        assert "already have a template named" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_different_users_can_have_same_template_name(self, test_db):
        """Different users should be able to use the same template name"""
        starter_user_id = str(ObjectId())
        other_user_id = str(ObjectId())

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
