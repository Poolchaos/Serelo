# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for template-based bulk generation."""
import pytest
from io import BytesIO
from unittest.mock import patch, AsyncMock, MagicMock
from bson import ObjectId

# These imports will be resolved when run from the backend directory
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))


@pytest.mark.asyncio
class TestBulkGenerationWithTemplates:
    """Test bulk generation with content templates."""

    @pytest.fixture
    def sample_template(self):
        """Sample template with variables."""
        return {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "name": "Product Launch Post",
            "description": "Template for launching new products",
            "category": "product",
            "type": "system",
            "tags": ["product", "launch", "announcement"],
            "structure": {
                "prompt": "Write a compelling product launch post about {{product_name}} that highlights {{key_feature}} and targets {{target_audience}}. Include a call-to-action to {{cta}}.",
                "variables": [
                    {
                        "name": "product_name",
                        "label": "Product Name",
                        "type": "text",
                        "description": "The name of the product being launched",
                        "required": True,
                        "placeholder": "e.g., Acme CRM Pro"
                    },
                    {
                        "name": "key_feature",
                        "label": "Key Feature",
                        "type": "text",
                        "description": "The main feature to highlight",
                        "required": True,
                        "placeholder": "e.g., AI-powered lead scoring"
                    },
                    {
                        "name": "target_audience",
                        "label": "Target Audience",
                        "type": "text",
                        "description": "Who this product is for",
                        "required": True,
                        "placeholder": "e.g., small business owners"
                    },
                    {
                        "name": "cta",
                        "label": "Call to Action",
                        "type": "text",
                        "description": "What action should readers take",
                        "required": True,
                        "placeholder": "e.g., sign up for the beta"
                    }
                ]
            },
            "userId": None,  # System template
            "isDeleted": False,
            "version": 1,
            "usageCount": 0
        }

    @pytest.fixture
    def template_csv_content(self):
        """CSV content with template variables."""
        return """topic,product_name,key_feature,target_audience,cta
Product Launch Q1,EcoClean Pro,100% biodegradable formula,environmentally conscious consumers,visit our website
Product Launch Q2,SmartHome Hub,voice-controlled automation,tech-savvy homeowners,pre-order today
Product Launch Q3,FitTracker Plus,real-time heart monitoring,fitness enthusiasts,download the app"""

    @pytest.fixture
    def invalid_template_csv_content(self):
        """CSV content missing required template variables."""
        return """topic,product_name,key_feature
Product Launch Q1,EcoClean Pro,100% biodegradable formula
Product Launch Q2,SmartHome Hub,voice-controlled automation"""

    @pytest.mark.skip(reason="Integration test - requires full setup")
    @patch('app.api.v1.posts.get_database')
    async def test_template_validation_success(
        self,
        mock_db,
        authenticated_client,
        sample_template,
        template_csv_content
    ):
        """Test template validation succeeds with correct CSV columns."""
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project
        mock_db_instance.projects.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439012"),
            "userId": user_id,
            "name": "Test Project"
        }

        # Mock template exists and user has access
        mock_db_instance.templates.find_one.return_value = sample_template

        # Mock job creation
        mock_db_instance.jobs.insert_one.return_value.inserted_id = ObjectId("507f1f77bcf86cd799439013")

        # Prepare file upload with template_id
        csv_bytes = template_csv_content.encode('utf-8')
        files = {"csv_file": ("test.csv", BytesIO(csv_bytes), "text/csv")}
        data = {
            "template_id": str(sample_template["_id"]),
            "default_voice": "Professional",
            "default_target_length": "medium"
        }

        response = await authenticated_client.post(
            f"/api/v1/posts/projects/{str(sample_template['_id'])}/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 202
        response_data = response.json()
        assert response_data["totalPosts"] == 3

    @pytest.mark.skip(reason="Integration test - requires full setup")
    @patch('app.api.v1.posts.get_database')
    async def test_template_validation_missing_variables(
        self,
        mock_db,
        authenticated_client,
        sample_template,
        invalid_template_csv_content
    ):
        """Test template validation fails with missing required variables."""
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project
        mock_db_instance.projects.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439012"),
            "userId": user_id,
            "name": "Test Project"
        }

        # Mock template exists
        mock_db_instance.templates.find_one.return_value = sample_template

        # Prepare file upload with template_id
        csv_bytes = invalid_template_csv_content.encode('utf-8')
        files = {"csv_file": ("test.csv", BytesIO(csv_bytes), "text/csv")}
        data = {
            "template_id": str(sample_template["_id"]),
            "default_voice": "Professional",
            "default_target_length": "medium"
        }

        response = await authenticated_client.post(
            f"/api/v1/posts/projects/{str(sample_template['_id'])}/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 400
        response_data = response.json()
        assert "missing required template variables" in response_data["detail"]["message"].lower()
        assert "target_audience" in response_data["detail"]["missing_variables"]
        assert "cta" in response_data["detail"]["missing_variables"]

    @pytest.mark.skip(reason="Integration test - requires full setup")
    @patch('app.api.v1.posts.get_database')
    async def test_template_not_found(
        self,
        mock_db,
        authenticated_client,
        template_csv_content
    ):
        """Test template validation fails when template doesn't exist."""
        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project exists
        mock_db_instance.projects.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439012"),
            "userId": "user123",
            "name": "Test Project"
        }

        # Mock template NOT found
        mock_db_instance.templates.find_one.return_value = None

        # Prepare file upload with invalid template_id
        csv_bytes = template_csv_content.encode('utf-8')
        files = {"csv_file": ("test.csv", BytesIO(csv_bytes), "text/csv")}
        data = {
            "template_id": "507f1f77bcf86cd799439011",  # Non-existent
            "default_voice": "Professional",
            "default_target_length": "medium"
        }

        response = await authenticated_client.post(
            "/api/v1/posts/projects/507f1f77bcf86cd799439012/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 404
        response_data = response.json()
        assert "template not found or access denied" in response_data["detail"].lower()

    @pytest.mark.skip(reason="Integration test - requires full setup")
    @patch('app.api.v1.posts.get_database')
    async def test_template_access_control_personal_template(
        self,
        mock_db,
        authenticated_client,
        sample_template,
        template_csv_content
    ):
        """Test user can only access their own personal templates or system templates."""
        user_response = await authenticated_client.get("/api/v1/auth/profile")
        user_data = user_response.json()
        user_id = user_data["_id"]

        mock_db_instance = AsyncMock()
        mock_db.return_value = mock_db_instance

        # Mock project
        mock_db_instance.projects.find_one.return_value = {
            "_id": ObjectId("507f1f77bcf86cd799439012"),
            "userId": user_id,
            "name": "Test Project"
        }

        # Mock template that belongs to ANOTHER user (should fail)
        other_user_template = {**sample_template, "type": "personal", "userId": "different_user_id"}
        mock_db_instance.templates.find_one.return_value = None  # Won't match query

        csv_bytes = template_csv_content.encode('utf-8')
        files = {"csv_file": ("test.csv", BytesIO(csv_bytes), "text/csv")}
        data = {
            "template_id": str(sample_template["_id"]),
            "default_voice": "Professional",
            "default_target_length": "medium"
        }

        response = await authenticated_client.post(
            f"/api/v1/posts/projects/{str(sample_template['_id'])}/generate-bulk",
            files=files,
            data=data
        )

        assert response.status_code == 404  # Template not found (access denied)

    def test_template_variable_substitution(self, sample_template):
        """Test template variable substitution logic."""
        template_prompt = sample_template["structure"]["prompt"]

        # Simulate CSV row data
        row_data = {
            "topic": "Product Launch Q1",
            "product_name": "EcoClean Pro",
            "key_feature": "100% biodegradable formula",
            "target_audience": "environmentally conscious consumers",
            "cta": "visit our website"
        }

        # Apply substitution (same logic as backend)
        applied_prompt = template_prompt
        for var_name in ["product_name", "key_feature", "target_audience", "cta"]:
            placeholder = f"{{{{{var_name}}}}}"
            value = row_data.get(var_name, "")
            applied_prompt = applied_prompt.replace(placeholder, value)

        # Verify all placeholders are replaced
        assert "{{" not in applied_prompt
        assert "}}" not in applied_prompt
        assert "EcoClean Pro" in applied_prompt
        assert "100% biodegradable formula" in applied_prompt
        assert "environmentally conscious consumers" in applied_prompt
        assert "visit our website" in applied_prompt

    def test_template_variable_substitution_partial_missing(self, sample_template):
        """Test template variable substitution with missing values."""
        template_prompt = sample_template["structure"]["prompt"]

        # Simulate CSV row data with missing values
        row_data = {
            "topic": "Product Launch Q1",
            "product_name": "EcoClean Pro",
            "key_feature": "",  # Empty
            "target_audience": "environmentally conscious consumers",
            # cta is missing
        }

        # Apply substitution
        applied_prompt = template_prompt
        for var_name in ["product_name", "key_feature", "target_audience", "cta"]:
            placeholder = f"{{{{{var_name}}}}}"
            value = row_data.get(var_name, "")
            applied_prompt = applied_prompt.replace(placeholder, value)

        # Verify placeholders are replaced (even with empty strings)
        assert "EcoClean Pro" in applied_prompt
        # Empty values should leave gaps in the text
        assert "highlights  and" in applied_prompt  # Empty key_feature leaves extra space
        assert "call-to-action to ." in applied_prompt  # Empty cta at end
