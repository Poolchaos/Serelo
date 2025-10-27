# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Mock LLM response fixtures for testing generation pipeline."""
from typing import Dict


# Mock LLM responses for different stages of generation

MOCK_OUTLINE_RESPONSE = {
    "h1": "How AI Transforms Healthcare Diagnostics",
    "sections": [
        {
            "h2": "Introduction to AI in Medical Imaging",
            "needsTechnicalDetails": False
        },
        {
            "h2": "Deep Learning for Disease Detection",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Real-World Implementation and Results",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Conclusion: The Future of AI Diagnostics",
            "needsTechnicalDetails": False
        }
    ]
}

MOCK_SECTION_RESPONSE_INTRO = """
# Introduction to AI in Medical Imaging

Artificial intelligence is revolutionizing medical diagnostics, particularly in the field of medical imaging analysis. Modern deep learning models can now detect patterns in X-rays, CT scans, and MRIs with remarkable accuracy, often matching or exceeding human expert performance.

The integration of AI into healthcare workflows has reduced diagnostic turnaround times by up to 40% while improving detection rates for early-stage diseases. Major healthcare systems worldwide have begun deploying these technologies, marking a significant shift in how medical imaging is interpreted and utilized.

As we explore this transformation, we'll examine the technical capabilities, real-world applications, and implementation considerations that are shaping the future of AI-powered diagnostics.
"""

MOCK_SECTION_RESPONSE_TECHNICAL = """
# Deep Learning for Disease Detection

Modern AI diagnostic systems leverage convolutional neural networks (CNNs) trained on millions of annotated medical images. These models excel at identifying subtle patterns that indicate disease presence, from early-stage tumors to cardiovascular abnormalities.

**Technical Implementation Requirements:**

To deploy AI diagnostics effectively, healthcare organizations need:

- **Data Inputs**: DICOM medical images (X-ray, CT, MRI), patient medical history, laboratory results, previous diagnostic reports
- **Integrations**: PACS/DICOM systems for image storage and retrieval, EHR platforms (Epic, Cerner) via HL7/FHIR APIs, cloud infrastructure for processing
- **KPIs**:
  - Diagnostic accuracy: Target >95% sensitivity and specificity
  - Processing time: <30 seconds per image
  - False positive rate: <3%
  - Turnaround time reduction: 40-60%

**Performance in Practice:**

The Stanford ML Group's CheXNet model achieved radiologist-level performance on chest X-ray diagnosis, correctly identifying 14 different pathologies. Similarly, Google's DeepMind demonstrated 94% accuracy in detecting breast cancer from mammograms, reducing false negatives by 9.4%.

Leading healthcare systems report significant improvements:
- Cleveland Clinic: 30% faster diagnostic workflows
- Mayo Clinic: 50% reduction in missed findings
- Johns Hopkins: 25% improvement in early cancer detection

The technology continues to evolve, with new architectures like Vision Transformers showing promise for even more accurate and efficient analysis.
"""

MOCK_SECTION_RESPONSE_CONCLUSION = """
# Conclusion: The Future of AI Diagnostics

The integration of AI into medical diagnostics represents one of healthcare's most promising technological advances. As these systems continue to improve and become more widely adopted, we can expect significant improvements in patient outcomes, diagnostic efficiency, and healthcare accessibility.

**Implementation Roadmap:**

Healthcare organizations ready to adopt AI diagnostics should follow a structured approach:

1. **Assessment**: Evaluate current imaging infrastructure and identify high-volume use cases
2. **Vendor Selection**: Partner with established AI diagnostic providers with proven track records
3. **Pilot Program**: Start with a focused deployment in one specialty area
4. **Integration**: Ensure seamless workflow integration with existing PACS and EHR systems
5. **Training**: Educate clinical staff on AI-assisted interpretation
6. **Monitoring**: Establish continuous quality metrics and performance tracking
7. **Expansion**: Gradually scale to additional departments and specialties

**Ready to transform your diagnostic capabilities?**

The path forward requires careful planning, stakeholder buy-in, and a commitment to maintaining human oversight while leveraging AI's analytical power. The future of healthcare diagnostics lies not in replacing radiologists, but in augmenting their capabilities with powerful computational tools.

Organizations that successfully implement AI diagnostics today will be well-positioned to deliver superior patient care, operational efficiency, and clinical outcomes in the years ahead.
"""

MOCK_METADATA_RESPONSE = {
    "seoTitle": "AI in Healthcare Diagnostics: Complete Implementation Guide 2025",
    "metaDescription": "Learn how AI and deep learning are transforming medical diagnostics with 95%+ accuracy. Technical requirements, real-world results, and implementation roadmap.",
    "urlSlug": "ai-healthcare-diagnostics-implementation-guide"
}


# Mock LLM API responses with token counts
def get_mock_llm_response(stage: str, content: str) -> Dict:
    """Generate a mock LLM response structure."""
    return {
        "content": content,
        "prompt_tokens": 500,
        "completion_tokens": len(content.split()) * 1.3,  # Rough estimate
        "total_tokens": 500 + len(content.split()) * 1.3,
        "model": "gpt-4o-2024-05-13",
        "finish_reason": "stop"
    }


def get_mock_outline_response() -> Dict:
    """Get mock outline generation response."""
    import json
    return get_mock_llm_response(
        "outline",
        json.dumps(MOCK_OUTLINE_RESPONSE)
    )


def get_mock_section_response(section_type: str = "intro") -> Dict:
    """Get mock section generation response."""
    sections = {
        "intro": MOCK_SECTION_RESPONSE_INTRO,
        "technical": MOCK_SECTION_RESPONSE_TECHNICAL,
        "conclusion": MOCK_SECTION_RESPONSE_CONCLUSION
    }
    return get_mock_llm_response(
        "section",
        sections.get(section_type, MOCK_SECTION_RESPONSE_INTRO)
    )


def get_mock_metadata_response() -> Dict:
    """Get mock metadata generation response."""
    import json
    return get_mock_llm_response(
        "metadata",
        json.dumps(MOCK_METADATA_RESPONSE)
    )


# Mock responses for error scenarios
MOCK_INVALID_JSON_RESPONSE = """
Here's the outline:
```json
{
  "h1": "Test Title",
  "sections": []
}
```
"""

MOCK_INCOMPLETE_OUTLINE_RESPONSE = """
{
  "h1": "Test Title"
}
"""

MOCK_EMPTY_RESPONSE = ""

MOCK_MALFORMED_JSON_RESPONSE = """
{
  "h1": "Test Title",
  "sections": [
    {
      "h2": "Section 1",
      // This is invalid JSON
      "needsTechnicalDetails": false
    }
  ]
"""
