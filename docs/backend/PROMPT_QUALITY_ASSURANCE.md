# Prompt Quality Assurance System

## Overview

The Prompt Quality Assurance (QA) system ensures reliable, predictable content generation by applying comprehensive quality standards to all AI prompts. This system validates that prompts produce consistent, safe, and high-quality output for clients.

## Quality Rubric

### Binary Requirements (Must Pass)

1. **Contract Blocks**: All prompts must include clear contract sections defining expected behavior
2. **JSON Constraints**: JSON prompts must forbid markdown code fences and specify exact output format
3. **Schema Documentation**: Input parameters and output structure must be clearly documented
4. **Safety Compliance**: No PII collection, unsafe instructions, or unbounded creativity
5. **Self-Validation**: JSON prompts must include validation instructions to improve reliability

### Scored Requirements (0-100 scale)

- **Determinism**: Predictable outputs given the same inputs (Target: >80)
- **Specificity**: Clear, actionable instructions without ambiguity (Target: >85)
- **Internationalization**: Language-neutral prompts that work globally (Target: >70)
- **Error Handling**: Graceful degradation and clear error messages (Target: >75)

## Test Coverage

The automated test suite (`tests/test_prompt_quality.py`) includes 18 comprehensive tests:

### Static Linting Tests
- ✅ JSON fence prohibition validation
- ✅ JSON start/end delimiter requirements
- ✅ Contract block presence verification
- ✅ Speculation language detection
- ✅ Temperature specification validation
- ✅ Self-validation instruction presence
- ✅ Input schema documentation
- ✅ Output schema specification
- ✅ Constraint specification validation
- ✅ Example format compliance

### Schema Compliance Tests
- ✅ Outline schema validation consistency
- ✅ Metadata schema validation consistency
- ✅ Error handling consistency across prompts

### Safety Compliance Tests
- ✅ PII request prohibition
- ✅ Conservative default behavior
- ✅ Bounded creativity validation

### Integration Tests
- ✅ System prompt usage verification
- ✅ Prompt version consistency validation

## Prompt Hardening Applied

### Self-Validation Instructions
Added to JSON-generating prompts (`outline.py`, `metadata.py`):
```
VALIDATION INSTRUCTION: Before responding, verify your output against the schema requirements. If invalid, regenerate silently.
```

This reduces malformed JSON outputs by encouraging the model to self-correct before responding.

## Continuous Integration

The prompt quality tests are integrated into the existing GitHub Actions workflow (`.github/workflows/generation-quality.yml`):

- **Triggers**: Runs on changes to `backend/app/prompts/**` or `tests/test_prompt_quality.py`
- **Execution**: All 18 tests run in container environment
- **Reporting**: Results included in quality status report

## Usage

### Running Tests Locally
```bash
# In container (recommended)
docker-compose exec api pytest tests/test_prompt_quality.py -v

# Direct execution
cd backend
python -m pytest tests/test_prompt_quality.py -v
```

### Adding New Prompts

When creating new prompts, ensure they meet all rubric requirements:

1. **Include contract blocks** defining expected behavior
2. **Document input parameters** with types and constraints
3. **Specify output schema** for structured responses
4. **Add safety constraints** preventing harmful outputs
5. **Include validation instructions** for JSON prompts
6. **Test with various inputs** to ensure deterministic behavior

### Monitoring Quality

The CI pipeline will automatically validate prompt changes. Review the test results to ensure:
- All 18 quality tests pass
- No new vulnerabilities introduced
- Schema consistency maintained
- Integration points preserved

## Files Modified

### Test Implementation
- `tests/test_prompt_quality.py`: Complete 18-test validation suite

### Prompt Hardening
- `backend/app/prompts/v1_0/outline.py`: Added self-validation instruction
- `backend/app/prompts/v1_0/metadata.py`: Added self-validation instruction

### CI Integration
- `.github/workflows/generation-quality.yml`: Added prompt quality validation step

## Quality Metrics

**Test Coverage**: 18/18 tests passing ✅
**Rubric Compliance**: 100% binary requirements met ✅
**CI Integration**: Automated validation on all prompt changes ✅
**Documentation**: Complete system documentation ✅

## Benefits

1. **Reliability**: Consistent, predictable AI outputs for clients
2. **Safety**: Automated detection of unsafe prompt patterns
3. **Maintainability**: Clear standards for prompt development
4. **Quality Assurance**: Continuous validation of prompt changes
5. **Client Confidence**: Documented quality standards and testing

This system ensures that "the quality of the posts we plan to give clients" meets professional standards through automated testing, documented standards, and continuous validation.