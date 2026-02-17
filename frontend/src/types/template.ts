/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Content Templates Type Definitions
 *
 * Types for the Content Templates feature (custom templates for STARTER+ users)
 */

export type VariableType = 'text' | 'textarea' | 'select' | 'number';
export type TemplateType = 'system' | 'personal';
export type TemplateCategory = 'blog' | 'social_media' | 'email' | 'landing_page' | 'product' | 'other';

export interface TemplateVariable {
  name: string;
  label: string;
  type: VariableType;
  required: boolean;
  placeholder?: string;
  defaultValue?: string | number;
  options?: string[]; // For 'select' type
  min?: number; // For 'number' type
  max?: number; // For 'number' type
}

export interface TemplateStructure {
  promptTemplate: string; // Template with {{variable}} placeholders
  variables: TemplateVariable[];
  expectedWordCount?: number;
  tone?: string;
  style?: string;
}

export interface Template {
  _id: string;  // Maps to 'id' from API response
  name: string;
  description: string;
  category: TemplateCategory;
  type: TemplateType;
  tags: string[];
  structure: TemplateStructure;
  userId?: string;
  createdAt: string;
  updatedAt: string;
  version: number;
  usageCount: number;
  isDeleted: boolean;
}

export interface CreateTemplateData {
  name: string;
  description: string;
  category: TemplateCategory;
  tags: string[];
  structure: TemplateStructure;
}

export interface UpdateTemplateData {
  name?: string;
  description?: string;
  category?: TemplateCategory;
  tags?: string[];
  structure?: TemplateStructure;
}

export interface TemplateListResponse {
  items: Template[];  // Maps from API 'items'
  total: number;
  page: number;
  pageSize: number;
  hasMore: boolean;
  personal_template_count: number;  // User's current personal template count
  template_limit: number;           // Plan's max custom templates (-1 = unlimited)
}

export interface TemplateFilters {
  category?: TemplateCategory;
  tags?: string[];
  page?: number;
  pageSize?: number;
}

export interface ApplyTemplateRequest {
  templateId: string;
  variables: Record<string, string | number>;
}

/**
 * Variable values collected from the DynamicVariableForm
 */
export type VariableValues = Record<string, string | number>;
