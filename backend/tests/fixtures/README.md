# Test Fixtures

This directory contains reusable test data and fixtures for the Serelo test suite, particularly for quality system and generation pipeline testing.

## Structure

- `quality_fixtures.py` - Sample data for quality system testing (outlines, sections, metadata)
- `llm_fixtures.py` - Mock LLM responses for generation pipeline testing
- `pytest_fixtures.py` - Pytest fixtures that wrap the sample data for easy use in tests

## Usage

### Using Pytest Fixtures

Import fixtures in your test file:

```python
from tests.fixtures.pytest_fixtures import (
    sample_outline_feature,
    high_quality_section,
    mock_outline_response,
)

def test_something(sample_outline_feature):
    """Test using a sample outline fixture."""
    assert "h1" in sample_outline_feature
    assert len(sample_outline_feature["sections"]) > 0
```

### Using Raw Sample Data

For more control, import sample data directly:

```python
from tests.fixtures.quality_fixtures import (
    get_sample_outline,
    get_sample_sources,
    SAMPLE_SECTION_HIGH_QUALITY,
)

def test_with_raw_data():
    outline = get_sample_outline("feature")
    sources = get_sample_sources()
    # ... use the data
```

## Available Fixtures

### Outline Fixtures

- `sample_outline_feature` - Feature-length post outline (4-5 sections)
- `sample_outline_snippet` - Short post outline (2-3 sections)
- `sample_outline_deepdive` - Long-form post outline (8+ sections)

### Content Fixtures

- `high_quality_section` - Well-written section with technical details
- `redundant_section` - Repetitive content for redundancy testing
- `short_section` - Too-short content for validation testing
- `non_technical_section` - Content without technical metadata

### Metadata Fixtures

- `sample_sources` - Source documents for generation
- `sample_metadata` - SEO metadata (title, description, slug)
- `sample_technical_metadata` - Technical implementation details (data inputs, integrations, KPIs)
- `sample_guardrails_healthcare` - Healthcare domain guardrails
- `sample_guardrails_finance` - Finance domain guardrails

### Mock LLM Response Fixtures

- `mock_outline_response` - Mock LLM response for outline generation
- `mock_section_intro_response` - Mock intro section response
- `mock_section_technical_response` - Mock technical section response
- `mock_section_conclusion_response` - Mock conclusion response
- `mock_metadata_response` - Mock metadata generation response
- `mock_invalid_json_response` - Invalid response with JSON in code fences
- `mock_incomplete_outline_response` - Incomplete outline for error testing
- `mock_empty_response` - Empty response for error handling

### Composite Fixtures

- `sample_post_for_scoring` - Complete post structure for quality scoring tests
- `sample_content_blocks` - List of ContentBlock objects for redundancy testing

## Examples

### Testing Quality Scoring

```python
from tests.fixtures.pytest_fixtures import sample_post_for_scoring

def test_quality_scoring(sample_post_for_scoring):
    from app.core.quality import score_post_quality

    score = score_post_quality(sample_post_for_scoring, "feature")
    assert score.overall_score >= 60
    assert score.length_compliance >= 80
```

### Testing Section Validation

```python
from tests.fixtures.pytest_fixtures import high_quality_section

def test_section_validation(high_quality_section):
    from app.core.quality import validate_section

    result = validate_section(
        content=high_quality_section,
        word_budget=(150, 250)
    )
    assert result.passed
    assert len(result.issues) == 0
```

### Testing Redundancy Detection

```python
from tests.fixtures.pytest_fixtures import sample_content_blocks

def test_redundancy_detection(sample_content_blocks):
    from app.core.quality import calculate_redundancy_score

    score = calculate_redundancy_score(sample_content_blocks)
    assert score >= 70  # High score = low redundancy
```

### Mock LLM Testing

```python
from tests.fixtures.pytest_fixtures import mock_outline_response
from unittest.mock import patch

def test_outline_generation(mock_outline_response):
    with patch('app.llm_provider.generate') as mock_generate:
        mock_generate.return_value = mock_outline_response

        # Your test code here
        # The LLM will return the mocked response
```

## Adding New Fixtures

When adding new fixtures:

1. **Add sample data** to `quality_fixtures.py` or `llm_fixtures.py`
2. **Create pytest fixture** in `pytest_fixtures.py` that wraps the data
3. **Document** the new fixture in this README
4. **Add example usage** showing how to use the fixture

## Best Practices

- **Keep fixtures minimal** - Only include data necessary for testing
- **Use factories** - For complex objects, create factory functions like `get_sample_outline(length)`
- **Isolate test data** - Don't modify fixture data; copy it if needed
- **Document intent** - Add docstrings explaining what each fixture tests
- **Reuse liberally** - These fixtures reduce test setup duplication
