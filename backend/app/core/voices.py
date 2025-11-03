# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Voice Presets Configuration

Centralized voice preset definitions with plan-based access control.
Supports both basic (Free plan) and advanced (Starter+) voice options.
"""
from enum import Enum
from typing import List, Dict, Union
from app.schemas.billing import PlanType


class VoicePreset(str, Enum):
    """Available voice presets for content generation."""

    # FREE PLAN VOICES (4 basic presets)
    PROFESSIONAL = "Professional"
    CASUAL = "Casual"
    WITTY = "Witty"
    TECHNICAL = "Technical"

    # STARTER+ PLAN VOICES (7 advanced presets)
    GEN_Z = "Gen Z"
    ACADEMIC = "Academic"
    CORPORATE = "Corporate"
    STORYTELLING = "Storytelling"
    HUMOROUS = "Humorous"
    INSPIRATIONAL = "Inspirational"
    CONVERSATIONAL = "Conversational"


# Voice metadata for UI and validation
VOICE_METADATA: Dict[str, Dict] = {
    # FREE PLAN VOICES
    VoicePreset.PROFESSIONAL: {
        "name": "Professional",
        "description": "Formal, authoritative, third-person. Suitable for enterprise/B2B content.",
        "plan_required": PlanType.FREE,
        "target_audience": "Enterprise, B2B, Corporate",
        "example_use": "White papers, business articles, industry analysis"
    },
    VoicePreset.CASUAL: {
        "name": "Casual",
        "description": "Conversational, friendly, second-person. Relatable and approachable.",
        "plan_required": PlanType.FREE,
        "target_audience": "General consumers, Lifestyle",
        "example_use": "Blog posts, how-to guides, product reviews"
    },
    VoicePreset.WITTY: {
        "name": "Witty",
        "description": "Playful, clever wordplay, light humor. Engaging but professional.",
        "plan_required": PlanType.FREE,
        "target_audience": "Creative marketing, Brand content",
        "example_use": "Social media, newsletters, creative campaigns"
    },
    VoicePreset.TECHNICAL: {
        "name": "Technical",
        "description": "Precise, detailed, assumes expert audience. Code examples and deep-dives.",
        "plan_required": PlanType.FREE,
        "target_audience": "Developers, Engineers, Technical",
        "example_use": "Developer docs, API guides, technical tutorials"
    },

    # STARTER+ PLAN VOICES
    VoicePreset.GEN_Z: {
        "name": "Gen Z",
        "description": "Current slang, short sentences, lowercase casual. For social media savvy audiences.",
        "plan_required": PlanType.STARTER,
        "target_audience": "18-25 year olds, Social media",
        "example_use": "TikTok scripts, Instagram captions, youth marketing"
    },
    VoicePreset.ACADEMIC: {
        "name": "Academic",
        "description": "Scholarly citations, formal structure, research-focused. Graduate-level reading.",
        "plan_required": PlanType.STARTER,
        "target_audience": "Researchers, Educators, Students",
        "example_use": "Research papers, educational content, case studies"
    },
    VoicePreset.CORPORATE: {
        "name": "Corporate",
        "description": "Executive summary style, data-driven, business metrics. Focus on ROI.",
        "plan_required": PlanType.STARTER,
        "target_audience": "C-suite, Business leaders, Enterprise B2B",
        "example_use": "Executive reports, business proposals, strategic briefs"
    },
    VoicePreset.STORYTELLING: {
        "name": "Storytelling",
        "description": "Narrative arc, emotional engagement, character-driven. Show, don't tell.",
        "plan_required": PlanType.STARTER,
        "target_audience": "Brand marketers, Content creators",
        "example_use": "Brand stories, case studies, customer journeys"
    },
    VoicePreset.HUMOROUS: {
        "name": "Humorous",
        "description": "Satire, comedy, clever observations. Balance humor with information.",
        "plan_required": PlanType.STARTER,
        "target_audience": "Entertainment, Creative marketing",
        "example_use": "Viral content, comedy blogs, entertaining newsletters"
    },
    VoicePreset.INSPIRATIONAL: {
        "name": "Inspirational",
        "description": "Empowering, aspirational, motivational. Challenge readers to grow.",
        "plan_required": PlanType.STARTER,
        "target_audience": "Coaches, Leaders, Personal development",
        "example_use": "Motivational content, leadership articles, wellness blogs"
    },
    VoicePreset.CONVERSATIONAL: {
        "name": "Conversational",
        "description": "Warm, relatable, chat-like. Friendly questions and everyday examples.",
        "plan_required": PlanType.STARTER,
        "target_audience": "General consumers, Lifestyle brands",
        "example_use": "Approachable B2C content, friendly guides, community posts"
    },
}


def get_all_voices() -> List[str]:
    """Get list of all available voice presets."""
    return [voice.value for voice in VoicePreset]


def get_free_voices() -> List[str]:
    """Get list of voices available on Free plan."""
    return [
        voice for voice, meta in VOICE_METADATA.items()
        if meta["plan_required"] == PlanType.FREE
    ]


def get_starter_voices() -> List[str]:
    """Get list of voices available on Starter+ plans."""
    return [
        voice for voice, meta in VOICE_METADATA.items()
        if meta["plan_required"] in [PlanType.STARTER, PlanType.PRO]
    ]


def get_available_voices(user_plan: Union[PlanType, str]) -> List[str]:
    """
    Get list of voices available to user based on their plan.

    Args:
        user_plan: User's current subscription plan (PlanType enum or string)

    Returns:
        List of voice preset names available to the user
    """
    # Handle legacy "infinite" plan (treat as enterprise)
    if isinstance(user_plan, str) and user_plan.lower() == "infinite":
        return get_all_voices()

    if user_plan == PlanType.FREE:
        return get_free_voices()
    else:  # Starter, Pro, Business, Enterprise
        return get_all_voices()


def is_valid_voice(voice: str) -> bool:
    """Check if voice is a valid preset."""
    return voice in get_all_voices()


def requires_upgrade(voice: str, user_plan: Union[PlanType, str]) -> bool:
    """
    Check if voice requires plan upgrade for user.

    Args:
        voice: Voice preset name
        user_plan: User's current plan (PlanType enum or string)

    Returns:
        True if user needs to upgrade to access this voice
    """
    if not is_valid_voice(voice):
        return False

    # Handle legacy "infinite" plan (treat as enterprise - no upgrade needed)
    if isinstance(user_plan, str) and user_plan.lower() == "infinite":
        return False

    available = get_available_voices(user_plan)
    return voice not in available


def get_voice_metadata(voice: str) -> Dict:
    """Get metadata for a specific voice preset."""
    return VOICE_METADATA.get(voice, {})
