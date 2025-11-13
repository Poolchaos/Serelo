/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Prompt Template Type Definitions
 *
 * Types for custom prompt templates for multi-LLM content generation
 */

export type PromptVariableType = 'text' | 'textarea' | 'select' | 'number';
export type PromptTemplateScope = 'system' | 'user' | 'organization';
export type LLMProvider = 'openai' | 'anthropic' | 'google';

export interface PromptVariable {
  name: string;
  label: string;
  type: PromptVariableType;
  required: boolean;
  default_value?: string;
  placeholder?: string;
  options?: string[];
  min_value?: number;
  max_value?: number;
}

export interface PromptTemplate {
  _id: string;
  name: string;
  description: string;
  template_text: string;
  variables: PromptVariable[];
  scope: PromptTemplateScope;
  user_id?: string;
  organization_id?: string;
  llm_provider?: LLMProvider;
  temperature?: number;
  max_tokens?: number;
  tags: string[];
  is_active: boolean;
  usage_count: number;
  created_at: string;
  updated_at: string;
}

export interface CreatePromptTemplateData {
  name: string;
  description: string;
  template_text: string;
  variables: PromptVariable[];
  scope: PromptTemplateScope;
  llm_provider?: LLMProvider;
  temperature?: number;
  max_tokens?: number;
  tags?: string[];
}

export interface UpdatePromptTemplateData {
  name?: string;
  description?: string;
  template_text?: string;
  variables?: PromptVariable[];
  llm_provider?: LLMProvider;
  temperature?: number;
  max_tokens?: number;
  tags?: string[];
}

export interface RenderTemplateRequest {
  variable_values: Record<string, string>;
}

export interface RenderTemplateResponse {
  template_id: string;
  rendered_text: string;
  variable_values: Record<string, string>;
}

export interface PromptTemplateListResponse {
  templates: PromptTemplate[];
  total: number;
  skip: number;
  limit: number;
}
