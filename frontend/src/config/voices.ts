/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Voice Presets Configuration
 *
 * Centralized configuration for all voice presets with plan gating.
 * Must stay in sync with backend/app/core/voices.py
 */

export enum VoicePreset {
  // FREE PLAN VOICES
  PROFESSIONAL = "Professional",
  CASUAL = "Casual",
  WITTY = "Witty",
  TECHNICAL = "Technical",

  // STARTER+ PLAN VOICES
  GEN_Z = "Gen Z",
  ACADEMIC = "Academic",
  CORPORATE = "Corporate",
  STORYTELLING = "Storytelling",
  HUMOROUS = "Humorous",
  INSPIRATIONAL = "Inspirational",
  CONVERSATIONAL = "Conversational",
}

export type PlanType = "FREE" | "STARTER" | "PRO";

export interface VoiceMetadata {
  name: string;
  description: string;
  planRequired: PlanType;
  targetAudience: string;
  exampleUse: string;
  icon?: string; // Optional icon for UI
}

export const VOICE_METADATA: Record<VoicePreset, VoiceMetadata> = {
  [VoicePreset.PROFESSIONAL]: {
    name: "Professional",
    description: "Formal, authoritative tone for enterprise and B2B content",
    planRequired: "FREE",
    targetAudience: "Business executives, industry professionals",
    exampleUse: "White papers, business reports, corporate blogs",
  },
  [VoicePreset.CASUAL]: {
    name: "Casual",
    description: "Conversational and friendly for consumer-facing content",
    planRequired: "FREE",
    targetAudience: "General consumers, lifestyle readers",
    exampleUse: "Blog posts, how-to guides, lifestyle content",
  },
  [VoicePreset.WITTY]: {
    name: "Witty",
    description: "Playful and clever with light humor and wordplay",
    planRequired: "FREE",
    targetAudience: "Engaged readers looking for entertainment",
    exampleUse: "Marketing content, newsletters, social posts",
  },
  [VoicePreset.TECHNICAL]: {
    name: "Technical",
    description: "Precise and detailed for expert technical audiences",
    planRequired: "FREE",
    targetAudience: "Developers, engineers, technical professionals",
    exampleUse: "Documentation, tutorials, technical blogs",
  },
  [VoicePreset.GEN_Z]: {
    name: "Gen Z",
    description: "Current slang and short sentences for younger audiences",
    planRequired: "STARTER",
    targetAudience: "18-25 year olds, social media natives",
    exampleUse: "TikTok scripts, Instagram captions, youth marketing",
  },
  [VoicePreset.ACADEMIC]: {
    name: "Academic",
    description: "Scholarly structure with citations and formal analysis",
    planRequired: "STARTER",
    targetAudience: "Researchers, students, academics",
    exampleUse: "Research papers, educational content, case studies",
  },
  [VoicePreset.CORPORATE]: {
    name: "Corporate",
    description: "Executive summary style with data-driven insights",
    planRequired: "STARTER",
    targetAudience: "C-suite executives, business stakeholders",
    exampleUse: "Executive reports, strategic briefs, board presentations",
  },
  [VoicePreset.STORYTELLING]: {
    name: "Storytelling",
    description: "Narrative arc with emotional engagement and character development",
    planRequired: "STARTER",
    targetAudience: "Engaged readers seeking compelling narratives",
    exampleUse: "Brand stories, customer journeys, case narratives",
  },
  [VoicePreset.HUMOROUS]: {
    name: "Humorous",
    description: "Satire and comedy balanced with informative content",
    planRequired: "STARTER",
    targetAudience: "Readers seeking entertainment and laughs",
    exampleUse: "Viral content, comedy blogs, entertaining newsletters",
  },
  [VoicePreset.INSPIRATIONAL]: {
    name: "Inspirational",
    description: "Empowering and aspirational language with motivational tone",
    planRequired: "STARTER",
    targetAudience: "People seeking motivation and growth",
    exampleUse: "Motivational content, leadership articles, wellness blogs",
  },
  [VoicePreset.CONVERSATIONAL]: {
    name: "Conversational",
    description: "Warm, friendly tone like chatting over coffee",
    planRequired: "STARTER",
    targetAudience: "General audience seeking approachable content",
    exampleUse: "Friendly guides, community posts, approachable B2C content",
  },
};

/**
 * Get all available voice presets
 */
export function getAllVoices(): VoicePreset[] {
  return Object.values(VoicePreset);
}

/**
 * Get free plan voices
 */
export function getFreeVoices(): VoicePreset[] {
  return [
    VoicePreset.PROFESSIONAL,
    VoicePreset.CASUAL,
    VoicePreset.WITTY,
    VoicePreset.TECHNICAL,
  ];
}

/**
 * Get Starter+ exclusive voices
 */
export function getStarterVoices(): VoicePreset[] {
  return [
    VoicePreset.GEN_Z,
    VoicePreset.ACADEMIC,
    VoicePreset.CORPORATE,
    VoicePreset.STORYTELLING,
    VoicePreset.HUMOROUS,
    VoicePreset.INSPIRATIONAL,
    VoicePreset.CONVERSATIONAL,
  ];
}

/**
 * Get available voices based on user's plan
 */
export function getAvailableVoices(userPlan: PlanType): VoicePreset[] {
  if (userPlan === "FREE") {
    return getFreeVoices();
  }
  return getAllVoices(); // STARTER and PRO get all voices
}

/**
 * Check if a voice requires an upgrade for the given plan
 */
export function requiresUpgrade(voice: VoicePreset, userPlan: PlanType): boolean {
  const metadata = VOICE_METADATA[voice];
  if (!metadata) return false;

  if (userPlan === "FREE" && metadata.planRequired !== "FREE") {
    return true;
  }

  return false;
}

/**
 * Check if a voice is valid
 */
export function isValidVoice(voice: string): voice is VoicePreset {
  return Object.values(VoicePreset).includes(voice as VoicePreset);
}

/**
 * Get voice metadata
 */
export function getVoiceMetadata(voice: VoicePreset): VoiceMetadata | undefined {
  return VOICE_METADATA[voice];
}

/**
 * Voice dropdown option for UI components
 */
export interface VoiceOption {
  value: VoicePreset;
  label: string;
  description: string;
  icon?: string;
  locked?: boolean;
  planRequired?: PlanType;
}

/**
 * Get voice options for dropdown with plan gating
 */
export function getVoiceOptions(userPlan: PlanType): VoiceOption[] {
  return getAllVoices().map((voice) => {
    const metadata = VOICE_METADATA[voice];
    const locked = requiresUpgrade(voice, userPlan);

    return {
      value: voice,
      label: metadata.name,
      description: metadata.description,
      icon: metadata.icon,
      locked,
      planRequired: locked ? metadata.planRequired : undefined,
    };
  });
}
