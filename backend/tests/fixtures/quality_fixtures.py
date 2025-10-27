# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Sample data fixtures for quality system tests."""
from typing import Dict, List


# Sample outlines for different post types
SAMPLE_OUTLINE_FEATURE = {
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
            "h2": "Real-World Applications and Case Studies",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Implementation Challenges and Solutions",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Conclusion: The Future of AI Diagnostics",
            "needsTechnicalDetails": False
        }
    ]
}

SAMPLE_OUTLINE_SNIPPET = {
    "h1": "Quick Guide to Python Type Hints",
    "sections": [
        {
            "h2": "What Are Type Hints?",
            "needsTechnicalDetails": False
        },
        {
            "h2": "Common Use Cases",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Getting Started",
            "needsTechnicalDetails": False
        }
    ]
}

SAMPLE_OUTLINE_DEEPDIVE = {
    "h1": "Comprehensive Guide to Kubernetes Networking",
    "sections": [
        {
            "h2": "Introduction to Container Networking",
            "needsTechnicalDetails": False
        },
        {
            "h2": "CNI Plugins and Network Models",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Service Discovery and Load Balancing",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Network Policies and Security",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Ingress Controllers Deep Dive",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Multi-Cluster Networking",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Troubleshooting Network Issues",
            "needsTechnicalDetails": True
        },
        {
            "h2": "Best Practices and Performance Optimization",
            "needsTechnicalDetails": True
        }
    ]
}


# Sample section content
SAMPLE_SECTION_HIGH_QUALITY = """
Machine learning algorithms have revolutionized medical imaging analysis. Modern deep learning models can detect subtle patterns in X-rays, CT scans, and MRIs that might escape human observation.

**Key capabilities include:**

- Automated lesion detection with 95%+ accuracy
- Real-time image analysis during procedures
- Reduction in diagnostic time by 40-60%
- Enhanced early disease detection rates

Leading healthcare systems have integrated AI-powered diagnostic tools into their radiology workflows. The Cleveland Clinic, for example, reports a 30% improvement in diagnosis turnaround time since implementing AI assistance.

**Technical Implementation:**

To implement AI diagnostics, healthcare organizations need:

1. **Data Inputs**: DICOM medical images, patient history, lab results
2. **Integrations**: PACS/DICOM systems, EHR platforms, reporting tools
3. **KPIs**: Diagnostic accuracy %, turnaround time reduction, false positive rate

The technology processes images through convolutional neural networks trained on millions of annotated scans, enabling rapid pattern recognition and anomaly detection.
"""

SAMPLE_SECTION_REDUNDANT = """
Machine learning is transforming healthcare. ML algorithms are changing medical diagnostics. Deep learning models are revolutionizing how we analyze images. AI systems are improving diagnostic accuracy. Automated analysis tools are helping doctors detect diseases. Computer vision technology is enhancing medical imaging. Neural networks are processing scan data more efficiently. Artificial intelligence is making healthcare better.
"""

SAMPLE_SECTION_TOO_SHORT = """
AI helps doctors diagnose diseases faster and more accurately.
"""

SAMPLE_SECTION_NO_TECHNICAL = """
Artificial intelligence is really amazing and has lots of potential. It's being used in many different ways and people are excited about it. The future looks bright for AI technology. Many companies are investing in AI research and development. It's an interesting field to follow.
"""


# Sample post content
SAMPLE_POST_GOOD_QUALITY = {
    "h1": "How AI Transforms Healthcare Diagnostics",
    "sections": [
        {
            "h2": "Introduction to AI in Medical Imaging",
            "content": SAMPLE_SECTION_HIGH_QUALITY
        },
        {
            "h2": "Deep Learning for Disease Detection",
            "content": """
Deep learning models excel at pattern recognition in medical images. These neural networks, particularly convolutional neural networks (CNNs), can identify tumors, fractures, and other abnormalities with remarkable precision.

**Technical Architecture:**

Modern diagnostic AI systems typically use:

- **Data Inputs**: DICOM images (X-ray, CT, MRI), patient metadata
- **Integrations**: HL7/FHIR APIs, PACS systems, cloud storage
- **KPIs**:
  - Detection accuracy: >95%
  - False positive rate: <5%
  - Processing time: <30 seconds per scan

The Stanford ML Group's CheXNet model achieved radiologist-level performance on chest X-ray diagnosis, demonstrating the technology's maturity.
"""
        },
        {
            "h2": "Conclusion: Next Steps for Implementation",
            "content": """
Healthcare organizations ready to adopt AI diagnostics should start with a focused pilot program in one specialty area. Partner with established AI vendors, ensure robust data governance, and maintain human oversight.

**Ready to implement AI diagnostics?**

1. Assess your current imaging infrastructure
2. Identify high-volume use cases
3. Evaluate vendor solutions
4. Establish success metrics
5. Plan gradual rollout with continuous monitoring

The future of healthcare lies in human-AI collaboration, combining medical expertise with computational power.
"""
        }
    ]
}


# Sample sources for generation
SAMPLE_SOURCES = [
    {
        "filename": "ai_healthcare_overview.pdf",
        "file_type": "pdf",
        "extracted_text": """
Artificial Intelligence in Healthcare: A Comprehensive Overview

Recent advances in machine learning have enabled breakthrough applications in medical diagnostics. Deep learning models trained on large medical image datasets can now detect diseases with accuracy comparable to expert radiologists.

Key Statistics:
- 95% accuracy in pneumonia detection from chest X-rays
- 40% reduction in diagnostic turnaround time
- 60% improvement in early cancer detection rates

Major healthcare systems including Mayo Clinic, Cleveland Clinic, and Johns Hopkins have deployed AI diagnostic systems across their networks.
""",
        "status": "parsed"
    },
    {
        "filename": "medical_imaging_ai_whitepaper.pdf",
        "file_type": "pdf",
        "extracted_text": """
Technical Implementation of AI Diagnostics

System Requirements:
- Data Inputs: DICOM medical images, FHIR-compliant patient records, lab results
- Integrations: PACS/DICOM systems, EHR platforms (Epic, Cerner), reporting tools
- Infrastructure: GPU compute clusters, secure cloud storage, HL7/FHIR APIs

Performance Metrics:
- Detection accuracy: 96.3% sensitivity, 94.7% specificity
- Processing time: 15-30 seconds per image
- False positive rate: <3%

The Stanford ML Group's CheXNet model, published in 2017, demonstrated that deep learning could exceed radiologist performance on chest X-ray pathology detection.
""",
        "status": "parsed"
    }
]


# Sample metadata
SAMPLE_METADATA = {
    "seo_title": "AI in Healthcare Diagnostics: Complete Guide 2025",
    "meta_description": "Discover how AI and machine learning are transforming medical diagnostics with deep learning models achieving 95%+ accuracy in disease detection.",
    "url_slug": "ai-healthcare-diagnostics-guide"
}


# Sample technical metadata
SAMPLE_TECHNICAL_METADATA = {
    "dataInputs": [
        "DICOM medical images",
        "Patient medical history",
        "Laboratory test results",
        "Previous diagnostic reports"
    ],
    "integrations": [
        "PACS/DICOM systems",
        "EHR platforms (Epic, Cerner)",
        "HL7/FHIR APIs",
        "Cloud storage (AWS S3, Azure Blob)"
    ],
    "kpis": [
        {
            "metric": "Diagnostic accuracy",
            "target": ">95%",
            "direction": "↑"
        },
        {
            "metric": "Turnaround time",
            "target": "<30 seconds",
            "direction": "↓"
        },
        {
            "metric": "False positive rate",
            "target": "<5%",
            "direction": "↓"
        }
    ]
}


# Sample guardrails metadata for sensitive domains
SAMPLE_GUARDRAILS_HEALTHCARE = {
    "dataPrivacyNotes": "All patient data must be de-identified per HIPAA requirements. PHI should never be exposed in generated content.",
    "complianceRequirements": [
        "HIPAA",
        "HITECH Act",
        "FDA medical device regulations"
    ],
    "humanReviewRequired": True,
    "auditTrailNotes": "Medical claims require verification by licensed healthcare professionals before publication."
}

SAMPLE_GUARDRAILS_FINANCE = {
    "dataPrivacyNotes": "Financial advice must include appropriate disclaimers. No specific investment recommendations without proper licensing.",
    "complianceRequirements": [
        "SEC regulations",
        "FINRA guidelines",
        "Consumer Financial Protection Bureau (CFPB)"
    ],
    "humanReviewRequired": True,
    "auditTrailNotes": "Financial content must be reviewed by qualified financial advisors."
}


def get_sample_outline(length: str = "feature") -> Dict:
    """Get sample outline for specified length."""
    outlines = {
        "snippet": SAMPLE_OUTLINE_SNIPPET,
        "feature": SAMPLE_OUTLINE_FEATURE,
        "deep-dive": SAMPLE_OUTLINE_DEEPDIVE,
        "pillar": SAMPLE_OUTLINE_DEEPDIVE  # Use same as deep-dive for simplicity
    }
    return outlines.get(length, SAMPLE_OUTLINE_FEATURE)


def get_sample_sources() -> List[Dict]:
    """Get sample source documents."""
    return SAMPLE_SOURCES.copy()


def get_sample_metadata() -> Dict:
    """Get sample SEO metadata."""
    return SAMPLE_METADATA.copy()


def get_sample_technical_metadata() -> Dict:
    """Get sample technical implementation metadata."""
    return SAMPLE_TECHNICAL_METADATA.copy()


def get_sample_guardrails(domain: str = "healthcare") -> Dict:
    """Get sample guardrails for specified domain."""
    guardrails = {
        "healthcare": SAMPLE_GUARDRAILS_HEALTHCARE,
        "finance": SAMPLE_GUARDRAILS_FINANCE,
        "legal": {
            "dataPrivacyNotes": "Legal content should not constitute formal legal advice. Include appropriate disclaimers.",
            "complianceRequirements": ["State bar regulations", "Attorney advertising rules"],
            "humanReviewRequired": True,
            "auditTrailNotes": "Legal content must be reviewed by licensed attorneys."
        }
    }
    return guardrails.get(domain, {}).copy()
