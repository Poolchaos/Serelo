# Content Templates Implementation - Part 3: Frontend, Testing & Deployment
**Continuation of**: `CONTENT_TEMPLATES_IMPLEMENTATION_PLAN.md`

This document contains the frontend components, testing strategy, system templates, and deployment plan.

---

## Frontend Components (Continued)

### 3.1 Template Card Component

**File**: `frontend/src/components/templates/TemplateCard.tsx` (NEW)

```tsx
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { httpClient } from '../../services/httpClient';
import { toast } from 'react-hot-toast';

interface Template {
  id: string;
  name: string;
  description: string;
  category: string;
  tags: string[];
  type: 'system' | 'personal';
  usageCount: number;
}

interface TemplateCardProps {
  template: Template;
  onDelete?: () => void;
}

export function TemplateCard({ template, onDelete }: TemplateCardProps) {
  const [isDeleting, setIsDeleting] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  const isPersonal = template.type === 'personal';

  const handleDelete = async () => {
    setIsDeleting(true);
    try {
      await httpClient.delete(`/api/v1/templates/${template.id}`);
      toast.success('Template deleted successfully');
      onDelete?.();
    } catch (error) {
      console.error('Error deleting template:', error);
      toast.error('Failed to delete template');
    } finally {
      setIsDeleting(false);
      setShowDeleteConfirm(false);
    }
  };

  const categoryColors = {
    social_media: 'bg-blue-100 text-blue-800',
    blog: 'bg-green-100 text-green-800',
    email: 'bg-purple-100 text-purple-800',
    landing_page: 'bg-orange-100 text-orange-800'
  };

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
      <div className="p-6">
        {/* Header */}
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 mb-1">
              {template.name}
            </h3>
            <div className="flex items-center space-x-2">
              <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                categoryColors[template.category] || 'bg-gray-100 text-gray-800'
              }`}>
                {template.category.replace('_', ' ')}
              </span>
              {isPersonal && (
                <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-100 text-purple-800">
                  <svg className="mr-1 h-3 w-3" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" />
                  </svg>
                  Custom
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Description */}
        <p className="text-sm text-gray-600 mb-4 line-clamp-2">
          {template.description}
        </p>

        {/* Tags */}
        {template.tags && template.tags.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-4">
            {template.tags.slice(0, 3).map(tag => (
              <span
                key={tag}
                className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-700"
              >
                #{tag}
              </span>
            ))}
            {template.tags.length > 3 && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-700">
                +{template.tags.length - 3} more
              </span>
            )}
          </div>
        )}

        {/* Usage Stats */}
        <div className="flex items-center text-xs text-gray-500 mb-4">
          <svg className="mr-1 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          Used {template.usageCount} {template.usageCount === 1 ? 'time' : 'times'}
        </div>

        {/* Actions */}
        <div className="flex space-x-2">
          <Link
            to={`/generate?template=${template.id}`}
            className="flex-1 inline-flex justify-center items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
          >
            Use Template
          </Link>

          {isPersonal && (
            <>
              <Link
                to={`/templates/${template.id}/edit`}
                className="inline-flex items-center px-3 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                title="Edit template"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                </svg>
              </Link>
              <button
                onClick={() => setShowDeleteConfirm(true)}
                className="inline-flex items-center px-3 py-2 border border-red-300 rounded-md shadow-sm text-sm font-medium text-red-700 bg-white hover:bg-red-50"
                title="Delete template"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              Delete Template?
            </h3>
            <p className="text-sm text-gray-600 mb-6">
              Are you sure you want to delete "{template.name}"? This action cannot be undone.
            </p>
            <div className="flex space-x-3">
              <button
                onClick={() => setShowDeleteConfirm(false)}
                disabled={isDeleting}
                className="flex-1 px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                disabled={isDeleting}
                className="flex-1 px-4 py-2 border border-transparent rounded-md text-sm font-medium text-white bg-red-600 hover:bg-red-700 disabled:opacity-50"
              >
                {isDeleting ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
```

---

### 3.2 Dynamic Variable Form Component

**File**: `frontend/src/components/templates/DynamicVariableForm.tsx` (NEW)

This is the **critical component** that renders form fields based on a template's `variables` array.

```tsx
import { useState, useEffect } from 'react';

interface TemplateVariable {
  name: string;
  label: string;
  type: 'text' | 'textarea' | 'select';
  required: boolean;
  placeholder?: string;
  defaultValue?: string;
  options?: string[];
}

interface DynamicVariableFormProps {
  variables: TemplateVariable[];
  values: Record<string, string>;
  onChange: (values: Record<string, string>) => void;
  errors?: Record<string, string>;
}

export function DynamicVariableForm({
  variables,
  values,
  onChange,
  errors = {}
}: DynamicVariableFormProps) {
  const [formValues, setFormValues] = useState<Record<string, string>>(values);

  // Initialize with default values
  useEffect(() => {
    const initialValues = { ...formValues };
    let hasChanges = false;

    variables.forEach(variable => {
      if (!initialValues[variable.name] && variable.defaultValue) {
        initialValues[variable.name] = variable.defaultValue;
        hasChanges = true;
      }
    });

    if (hasChanges) {
      setFormValues(initialValues);
      onChange(initialValues);
    }
  }, [variables]);

  const handleChange = (name: string, value: string) => {
    const newValues = { ...formValues, [name]: value };
    setFormValues(newValues);
    onChange(newValues);
  };

  const renderField = (variable: TemplateVariable) => {
    const value = formValues[variable.name] || '';
    const error = errors[variable.name];
    const fieldId = `variable-${variable.name}`;

    const baseClasses = `
      block w-full rounded-md shadow-sm
      ${error
        ? 'border-red-300 focus:border-red-500 focus:ring-red-500'
        : 'border-gray-300 focus:border-blue-500 focus:ring-blue-500'
      }
    `;

    switch (variable.type) {
      case 'textarea':
        return (
          <textarea
            id={fieldId}
            name={variable.name}
            value={value}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            placeholder={variable.placeholder}
            required={variable.required}
            rows={4}
            className={baseClasses}
          />
        );

      case 'select':
        return (
          <select
            id={fieldId}
            name={variable.name}
            value={value}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            required={variable.required}
            className={baseClasses}
          >
            <option value="">Select an option...</option>
            {variable.options?.map(option => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        );

      default: // text
        return (
          <input
            id={fieldId}
            type="text"
            name={variable.name}
            value={value}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            placeholder={variable.placeholder}
            required={variable.required}
            className={baseClasses}
          />
        );
    }
  };

  return (
    <div className="space-y-6">
      {variables.map(variable => (
        <div key={variable.name}>
          <label
            htmlFor={`variable-${variable.name}`}
            className="block text-sm font-medium text-gray-700 mb-1"
          >
            {variable.label}
            {variable.required && (
              <span className="text-red-500 ml-1">*</span>
            )}
          </label>

          {renderField(variable)}

          {errors[variable.name] && (
            <p className="mt-1 text-sm text-red-600">
              {errors[variable.name]}
            </p>
          )}

          {variable.placeholder && !errors[variable.name] && (
            <p className="mt-1 text-sm text-gray-500">
              {variable.placeholder}
            </p>
          )}
        </div>
      ))}

      {variables.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <p>This template has no variables to fill in.</p>
          <p className="text-sm mt-1">You can use it directly without customization.</p>
        </div>
      )}
    </div>
  );
}
```

---

### 3.3 Template Selector Component

**File**: `frontend/src/components/templates/TemplateSelector.tsx` (NEW)

Used in the generation flow to optionally select a template before generating.

```tsx
import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

interface Template {
  id: string;
  name: string;
  description: string;
  category: string;
  tags: string[];
  structure: {
    promptTemplate: string;
    variables: Array<{
      name: string;
      label: string;
      type: string;
      required: boolean;
    }>;
  };
}

interface TemplateSelectorProps {
  selectedTemplateId: string | null;
  onSelect: (template: Template | null) => void;
  category?: string; // Filter by category
}

export function TemplateSelector({
  selectedTemplateId,
  onSelect,
  category
}: TemplateSelectorProps) {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    loadTemplates();
  }, [category]);

  const loadTemplates = async () => {
    setLoading(true);
    try {
      const params = category ? { category } : {};
      const response = await api.get('/templates', { params });
      setTemplates(response.data.items);
    } catch (error) {
      console.error('Failed to load templates:', error);
    } finally {
      setLoading(false);
    }
  };

  const selectedTemplate = templates.find(t => t.id === selectedTemplateId);

  return (
    <div className="relative">
      <label className="block text-sm font-medium text-gray-700 mb-2">
        Template (Optional)
      </label>

      {/* Selected Template Display */}
      {selectedTemplate ? (
        <div className="border border-blue-300 bg-blue-50 rounded-md p-3">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <h4 className="font-medium text-gray-900">
                {selectedTemplate.name}
              </h4>
              <p className="text-sm text-gray-600 mt-1">
                {selectedTemplate.description}
              </p>
              <div className="flex gap-2 mt-2">
                {selectedTemplate.tags.map(tag => (
                  <span
                    key={tag}
                    className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800"
                  >
                    {tag}
                  </span>
                ))}
              </div>
              {selectedTemplate.structure.variables.length > 0 && (
                <p className="text-xs text-gray-500 mt-2">
                  {selectedTemplate.structure.variables.length} variable(s) to fill
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={() => onSelect(null)}
              className="ml-3 text-gray-400 hover:text-gray-600"
            >
              <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                  clipRule="evenodd"
                />
              </svg>
            </button>
          </div>
        </div>
      ) : (
        /* Template Selector Dropdown */
        <div>
          <button
            type="button"
            onClick={() => setIsOpen(!isOpen)}
            className="w-full flex items-center justify-between px-3 py-2 border border-gray-300 rounded-md shadow-sm bg-white text-sm hover:bg-gray-50"
          >
            <span className="text-gray-500">
              {loading ? 'Loading templates...' : 'Choose a template...'}
            </span>
            <svg
              className={`h-5 w-5 text-gray-400 transition-transform ${
                isOpen ? 'transform rotate-180' : ''
              }`}
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z"
                clipRule="evenodd"
              />
            </svg>
          </button>

          {/* Dropdown Menu */}
          {isOpen && !loading && (
            <div className="absolute z-10 mt-1 w-full bg-white shadow-lg max-h-60 rounded-md py-1 text-base ring-1 ring-black ring-opacity-5 overflow-auto">
              {templates.length === 0 ? (
                <div className="px-3 py-2 text-sm text-gray-500">
                  No templates available
                </div>
              ) : (
                templates.map(template => (
                  <button
                    key={template.id}
                    type="button"
                    onClick={() => {
                      onSelect(template);
                      setIsOpen(false);
                    }}
                    className="w-full text-left px-3 py-2 hover:bg-gray-100 transition-colors"
                  >
                    <div className="font-medium text-gray-900 text-sm">
                      {template.name}
                    </div>
                    <div className="text-xs text-gray-500 mt-0.5 line-clamp-1">
                      {template.description}
                    </div>
                  </button>
                ))
              )}
            </div>
          )}
        </div>
      )}

      <p className="mt-1 text-xs text-gray-500">
        Templates help structure your content with pre-defined variables
      </p>
    </div>
  );
}
```

---

### 3.4 Template Editor Page

**File**: `frontend/src/pages/templates/TemplateEditorPage.tsx` (NEW)

Page for creating and editing custom templates (STARTER+ only).

```tsx
import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api } from '@/lib/api';
import { useFeatureAccess } from '@/hooks/useFeatureAccess';

interface TemplateVariable {
  name: string;
  label: string;
  type: 'text' | 'textarea' | 'select';
  required: boolean;
  placeholder?: string;
  defaultValue?: string;
  options?: string[];
}

interface TemplateFormData {
  name: string;
  description: string;
  category: string;
  tags: string[];
  promptTemplate: string;
  variables: TemplateVariable[];
  defaultTone?: string;
  defaultWordCount?: number;
}

export function TemplateEditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasAccess } = useFeatureAccess('custom_templates');

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState<TemplateFormData>({
    name: '',
    description: '',
    category: 'social_media',
    tags: [],
    promptTemplate: '',
    variables: []
  });

  const [newTag, setNewTag] = useState('');
  const [editingVariable, setEditingVariable] = useState<TemplateVariable | null>(null);

  useEffect(() => {
    if (!hasAccess) {
      navigate('/billing?reason=custom_templates');
      return;
    }

    if (id) {
      loadTemplate(id);
    }
  }, [id, hasAccess]);

  const loadTemplate = async (templateId: string) => {
    setLoading(true);
    try {
      const response = await api.get(`/templates/${templateId}`);
      const template = response.data;
      setFormData({
        name: template.name,
        description: template.description,
        category: template.category,
        tags: template.tags,
        promptTemplate: template.structure.promptTemplate,
        variables: template.structure.variables,
        defaultTone: template.structure.tone,
        defaultWordCount: template.structure.wordCount
      });
    } catch (error) {
      console.error('Failed to load template:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      const payload = {
        name: formData.name,
        description: formData.description,
        category: formData.category,
        tags: formData.tags,
        structure: {
          promptTemplate: formData.promptTemplate,
          variables: formData.variables,
          ...(formData.defaultTone && { tone: formData.defaultTone }),
          ...(formData.defaultWordCount && { wordCount: formData.defaultWordCount })
        }
      };

      if (id) {
        await api.patch(`/templates/${id}`, payload);
      } else {
        await api.post('/templates', payload);
      }

      navigate('/templates');
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to save template');
    } finally {
      setSaving(false);
    }
  };

  const addTag = () => {
    if (newTag && !formData.tags.includes(newTag)) {
      setFormData({ ...formData, tags: [...formData.tags, newTag] });
      setNewTag('');
    }
  };

  const removeTag = (tag: string) => {
    setFormData({ ...formData, tags: formData.tags.filter(t => t !== tag) });
  };

  const addVariable = (variable: TemplateVariable) => {
    setFormData({
      ...formData,
      variables: [...formData.variables, variable]
    });
    setEditingVariable(null);
  };

  const updateVariable = (index: number, variable: TemplateVariable) => {
    const updated = [...formData.variables];
    updated[index] = variable;
    setFormData({ ...formData, variables: updated });
    setEditingVariable(null);
  };

  const removeVariable = (index: number) => {
    setFormData({
      ...formData,
      variables: formData.variables.filter((_, i) => i !== index)
    });
  };

  if (loading) {
    return <div className="p-8">Loading template...</div>;
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      <h1 className="text-2xl font-bold mb-6">
        {id ? 'Edit Template' : 'Create Custom Template'}
      </h1>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Basic Info */}
        <div>
          <label className="block text-sm font-medium mb-1">Template Name</label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
            className="w-full border rounded px-3 py-2"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Description</label>
          <textarea
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            required
            rows={3}
            className="w-full border rounded px-3 py-2"
          />
        </div>

        {/* Category */}
        <div>
          <label className="block text-sm font-medium mb-1">Category</label>
          <select
            value={formData.category}
            onChange={(e) => setFormData({ ...formData, category: e.target.value })}
            className="w-full border rounded px-3 py-2"
          >
            <option value="social_media">Social Media</option>
            <option value="blog">Blog</option>
            <option value="email">Email</option>
            <option value="landing_page">Landing Page</option>
            <option value="other">Other</option>
          </select>
        </div>

        {/* Tags */}
        <div>
          <label className="block text-sm font-medium mb-1">Tags</label>
          <div className="flex gap-2 mb-2">
            <input
              type="text"
              value={newTag}
              onChange={(e) => setNewTag(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addTag())}
              placeholder="Add tag..."
              className="flex-1 border rounded px-3 py-2"
            />
            <button
              type="button"
              onClick={addTag}
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
            >
              Add
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {formData.tags.map(tag => (
              <span
                key={tag}
                className="inline-flex items-center px-3 py-1 rounded-full text-sm bg-gray-200"
              >
                {tag}
                <button
                  type="button"
                  onClick={() => removeTag(tag)}
                  className="ml-2 text-gray-600 hover:text-gray-800"
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Prompt Template */}
        <div>
          <label className="block text-sm font-medium mb-1">
            Prompt Template
            <span className="text-gray-500 ml-2 text-xs">
              Use {{`{{variable_name}}`}} for variables
            </span>
          </label>
          <textarea
            value={formData.promptTemplate}
            onChange={(e) => setFormData({ ...formData, promptTemplate: e.target.value })}
            required
            rows={8}
            className="w-full border rounded px-3 py-2 font-mono text-sm"
            placeholder="Write a {{post_type}} about {{topic}} for {{target_audience}}"
          />
        </div>

        {/* Variables Section - Simplified for brevity */}
        <div>
          <div className="flex justify-between items-center mb-2">
            <label className="block text-sm font-medium">Variables</label>
            <button
              type="button"
              onClick={() => setEditingVariable({ name: '', label: '', type: 'text', required: true })}
              className="text-sm text-blue-600 hover:text-blue-700"
            >
              + Add Variable
            </button>
          </div>
          <div className="space-y-2">
            {formData.variables.map((variable, index) => (
              <div key={index} className="flex items-center gap-2 p-2 border rounded">
                <div className="flex-1">
                  <span className="font-medium">{variable.label}</span>
                  <span className="text-sm text-gray-500 ml-2">({variable.type})</span>
                </div>
                <button
                  type="button"
                  onClick={() => removeVariable(index)}
                  className="text-red-600 hover:text-red-700"
                >
                  Remove
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Actions */}
        <div className="flex gap-3">
          <button
            type="submit"
            disabled={saving}
            className="px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
          >
            {saving ? 'Saving...' : id ? 'Update Template' : 'Create Template'}
          </button>
          <button
            type="button"
            onClick={() => navigate('/templates')}
            className="px-6 py-2 border rounded hover:bg-gray-50"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
```

---

## 4. Example System Templates

These 5 templates should be seeded into the database for all users to access.

### 4.1 LinkedIn Thought Leadership Post

```json
{
  "name": "LinkedIn Thought Leadership Post",
  "description": "Professional post positioning you as an industry expert",
  "category": "social_media",
  "type": "system",
  "tags": ["linkedin", "professional", "thought-leadership"],
  "structure": {
    "promptTemplate": "Write a LinkedIn post about {{topic}} that demonstrates expertise in {{industry}}. The post should share {{insight_type}} and end with a question to drive engagement. Target audience: {{target_audience}}",
    "variables": [
      {
        "name": "topic",
        "label": "Topic",
        "type": "text",
        "required": true,
        "placeholder": "AI in Healthcare, Remote Work Culture, etc."
      },
      {
        "name": "industry",
        "label": "Your Industry",
        "type": "text",
        "required": true,
        "placeholder": "Tech, Finance, Marketing, etc."
      },
      {
        "name": "insight_type",
        "label": "Type of Insight",
        "type": "select",
        "required": true,
        "options": ["a personal experience", "data and statistics", "a contrarian opinion", "practical advice"]
      },
      {
        "name": "target_audience",
        "label": "Target Audience",
        "type": "text",
        "required": true,
        "placeholder": "Marketing managers, startup founders, etc."
      }
    ],
    "tone": "professional",
    "wordCount": 150
  }
}
```

### 4.2 How-To Blog Post

```json
{
  "name": "How-To Blog Post",
  "description": "Step-by-step guide blog post with actionable tips",
  "category": "blog",
  "type": "system",
  "tags": ["how-to", "tutorial", "guide"],
  "structure": {
    "promptTemplate": "Write a comprehensive how-to guide on '{{guide_title}}'. Include {{num_steps}} clear steps. Target audience is {{skill_level}} who want to {{desired_outcome}}. Include practical examples and common pitfalls to avoid.",
    "variables": [
      {
        "name": "guide_title",
        "label": "Guide Title",
        "type": "text",
        "required": true,
        "placeholder": "How to Build a Personal Brand on Twitter"
      },
      {
        "name": "num_steps",
        "label": "Number of Steps",
        "type": "select",
        "required": true,
        "options": ["3", "5", "7", "10"]
      },
      {
        "name": "skill_level",
        "label": "Reader Skill Level",
        "type": "select",
        "required": true,
        "options": ["beginners", "intermediate users", "advanced professionals"]
      },
      {
        "name": "desired_outcome",
        "label": "Desired Outcome",
        "type": "text",
        "required": true,
        "placeholder": "grow their following, increase engagement, etc."
      }
    ],
    "tone": "educational",
    "wordCount": 800
  }
}
```

### 4.3 Product Launch Email

```json
{
  "name": "Product Launch Email",
  "description": "Announcement email for new product or feature launch",
  "category": "email",
  "type": "system",
  "tags": ["product-launch", "announcement", "marketing"],
  "structure": {
    "promptTemplate": "Write a product launch email announcing {{product_name}}. The product solves {{problem}} for {{target_customer}}. Highlight {{key_benefit}} and include a clear call-to-action to {{cta_action}}. Tone should be {{email_tone}}.",
    "variables": [
      {
        "name": "product_name",
        "label": "Product Name",
        "type": "text",
        "required": true,
        "placeholder": "Our new SaaS tool name"
      },
      {
        "name": "problem",
        "label": "Problem It Solves",
        "type": "textarea",
        "required": true,
        "placeholder": "time-consuming manual data entry"
      },
      {
        "name": "target_customer",
        "label": "Target Customer",
        "type": "text",
        "required": true,
        "placeholder": "small business owners, marketing teams, etc."
      },
      {
        "name": "key_benefit",
        "label": "Key Benefit",
        "type": "text",
        "required": true,
        "placeholder": "saves 10 hours per week"
      },
      {
        "name": "cta_action",
        "label": "Call-to-Action",
        "type": "select",
        "required": true,
        "options": ["sign up for free trial", "schedule a demo", "get early access", "learn more"]
      },
      {
        "name": "email_tone",
        "label": "Email Tone",
        "type": "select",
        "required": true,
        "options": ["exciting and energetic", "professional and informative", "friendly and casual"]
      }
    ],
    "tone": "persuasive",
    "wordCount": 250
  }
}
```

### 4.4 Twitter Thread

```json
{
  "name": "Twitter Thread",
  "description": "Multi-tweet thread to share insights or tell a story",
  "category": "social_media",
  "type": "system",
  "tags": ["twitter", "thread", "storytelling"],
  "structure": {
    "promptTemplate": "Create a Twitter thread ({{num_tweets}} tweets) about {{thread_topic}}. The thread should {{thread_goal}}. Start with a hook that grabs attention. Target audience: {{target_audience}}. Each tweet should be under 280 characters.",
    "variables": [
      {
        "name": "thread_topic",
        "label": "Thread Topic",
        "type": "text",
        "required": true,
        "placeholder": "Lessons from building a startup, productivity tips, etc."
      },
      {
        "name": "num_tweets",
        "label": "Number of Tweets",
        "type": "select",
        "required": true,
        "options": ["5", "7", "10"]
      },
      {
        "name": "thread_goal",
        "label": "Thread Goal",
        "type": "select",
        "required": true,
        "options": ["educate readers", "share a personal story", "provide actionable tips", "spark discussion"]
      },
      {
        "name": "target_audience",
        "label": "Target Audience",
        "type": "text",
        "required": true,
        "placeholder": "entrepreneurs, developers, marketers, etc."
      }
    ],
    "tone": "conversational",
    "wordCount": 200
  }
}
```

### 4.5 Product Description (Landing Page)

```json
{
  "name": "Product Description for Landing Page",
  "description": "Compelling product description optimized for conversions",
  "category": "landing_page",
  "type": "system",
  "tags": ["product-description", "sales-copy", "conversion"],
  "structure": {
    "promptTemplate": "Write a compelling product description for {{product_name}}. The product is {{product_category}} that helps {{target_customer}} to {{main_benefit}}. Highlight these key features: {{key_features}}. Address the pain point of {{pain_point}}. Include social proof mentioning {{social_proof}}.",
    "variables": [
      {
        "name": "product_name",
        "label": "Product Name",
        "type": "text",
        "required": true
      },
      {
        "name": "product_category",
        "label": "Product Category",
        "type": "text",
        "required": true,
        "placeholder": "a project management tool, an email marketing platform, etc."
      },
      {
        "name": "target_customer",
        "label": "Target Customer",
        "type": "text",
        "required": true,
        "placeholder": "freelancers, agencies, startups, etc."
      },
      {
        "name": "main_benefit",
        "label": "Main Benefit",
        "type": "text",
        "required": true,
        "placeholder": "streamline their workflow and save time"
      },
      {
        "name": "key_features",
        "label": "Key Features (comma-separated)",
        "type": "textarea",
        "required": true,
        "placeholder": "real-time collaboration, automated reports, integrations"
      },
      {
        "name": "pain_point",
        "label": "Customer Pain Point",
        "type": "text",
        "required": true,
        "placeholder": "juggling multiple tools and losing track of tasks"
      },
      {
        "name": "social_proof",
        "label": "Social Proof",
        "type": "text",
        "required": true,
        "placeholder": "5,000+ happy customers, 4.8/5 star rating, etc."
      }
    ],
    "tone": "persuasive",
    "wordCount": 300
  }
}
```

---

## 5. Testing Strategy

### 5.1 Backend Unit Tests

**File**: `backend/tests/test_templates.py` (NEW)

```python
import pytest
from app.models.user import User, UserPlan
from app.services.template_service import TemplateService

class TestTemplateAccess:
    """Test plan-based access control"""

    def test_free_user_cannot_create_custom_template(self, free_user, db):
        """FREE users blocked from creating custom templates"""
        with pytest.raises(PermissionError, match="Upgrade to Starter"):
            TemplateService.create_template(
                user_id=free_user.id,
                name="My Template",
                category="blog",
                structure={"promptTemplate": "Test"}
            )

    def test_starter_user_can_create_custom_template(self, starter_user, db):
        """STARTER users can create unlimited custom templates"""
        template = TemplateService.create_template(
            user_id=starter_user.id,
            name="My Blog Template",
            category="blog",
            structure={"promptTemplate": "Write about {{topic}}"}
        )
        assert template.userId == starter_user.id
        assert template.type == "personal"

    def test_user_cannot_edit_others_template(self, starter_user, other_user, db):
        """Users cannot edit templates they don't own"""
        template = TemplateService.create_template(
            user_id=starter_user.id,
            name="Starter's Template",
            structure={"promptTemplate": "Test"}
        )

        with pytest.raises(PermissionError, match="You don't own this template"):
            TemplateService.update_template(
                template_id=template.id,
                user_id=other_user.id,
                updates={"name": "Hacked"}
            )

    def test_system_templates_readonly(self, starter_user, db):
        """System templates cannot be edited or deleted"""
        system_template = db.templates.find_one({"type": "system"})

        with pytest.raises(PermissionError, match="Cannot modify system templates"):
            TemplateService.update_template(
                template_id=system_template["_id"],
                user_id=starter_user.id,
                updates={"name": "Modified"}
            )

class TestTemplateValidation:
    """Test Pydantic schema validation"""

    def test_variable_names_must_match_prompt_template(self):
        """Variables defined must exist in prompt template"""
        from app.schemas.template import TemplateCreate

        # This should FAIL validation
        with pytest.raises(ValueError, match="Variable .* not found in promptTemplate"):
            TemplateCreate(
                name="Test",
                category="blog",
                structure={
                    "promptTemplate": "Write about {{topic}}",
                    "variables": [
                        {"name": "missing_var", "label": "Missing", "type": "text", "required": True}
                    ]
                }
            )

    def test_duplicate_variable_names_rejected(self):
        """Variable names must be unique"""
        from app.schemas.template import TemplateCreate

        with pytest.raises(ValueError, match="Duplicate variable name"):
            TemplateCreate(
                name="Test",
                category="blog",
                structure={
                    "promptTemplate": "Write about {{topic}}",
                    "variables": [
                        {"name": "topic", "label": "Topic 1", "type": "text", "required": True},
                        {"name": "topic", "label": "Topic 2", "type": "text", "required": True}
                    ]
                }
            )

    def test_select_type_requires_options(self):
        """Variables with type='select' must have options array"""
        from app.schemas.template import TemplateVariable

        with pytest.raises(ValueError, match="Variables of type 'select' must have options"):
            TemplateVariable(
                name="tone",
                label="Tone",
                type="select",
                required=True
                # Missing options!
            )

class TestTemplateVariableReplacement:
    """Test variable replacement in prompts"""

    def test_all_variables_replaced(self):
        """Service replaces all {{variables}} with provided values"""
        prompt_template = "Write a {{post_type}} about {{topic}} for {{audience}}"
        variables = {
            "post_type": "blog post",
            "topic": "AI ethics",
            "audience": "tech professionals"
        }

        result = TemplateService.apply_variables(prompt_template, variables)

        assert result == "Write a blog post about AI ethics for tech professionals"
        assert "{{" not in result  # No placeholders remain

    def test_missing_required_variable_raises_error(self):
        """Missing required variables cause validation error"""
        template = {
            "structure": {
                "promptTemplate": "Write about {{topic}}",
                "variables": [
                    {"name": "topic", "label": "Topic", "type": "text", "required": True}
                ]
            }
        }

        with pytest.raises(ValueError, match="Required variable 'topic' not provided"):
            TemplateService.apply_variables(
                template["structure"]["promptTemplate"],
                {}  # Empty variables
            )
```

### 5.2 Frontend Component Tests

**File**: `frontend/src/components/templates/__tests__/DynamicVariableForm.test.tsx` (NEW)

```tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { DynamicVariableForm } from '../DynamicVariableForm';

describe('DynamicVariableForm', () => {
  it('renders all variable types correctly', () => {
    const variables = [
      { name: 'title', label: 'Title', type: 'text' as const, required: true },
      { name: 'description', label: 'Description', type: 'textarea' as const, required: false },
      { name: 'tone', label: 'Tone', type: 'select' as const, required: true, options: ['formal', 'casual'] }
    ];

    render(
      <DynamicVariableForm
        variables={variables}
        values={{}}
        onChange={() => {}}
      />
    );

    expect(screen.getByLabelText('Title *')).toBeInTheDocument();
    expect(screen.getByLabelText('Description')).toBeInTheDocument();
    expect(screen.getByLabelText('Tone *')).toBeInTheDocument();
  });

  it('calls onChange when values change', () => {
    const handleChange = jest.fn();
    const variables = [
      { name: 'topic', label: 'Topic', type: 'text' as const, required: true }
    ];

    render(
      <DynamicVariableForm
        variables={variables}
        values={{}}
        onChange={handleChange}
      />
    );

    const input = screen.getByLabelText('Topic *');
    fireEvent.change(input, { target: { value: 'AI Ethics' } });

    expect(handleChange).toHaveBeenCalledWith({ topic: 'AI Ethics' });
  });

  it('displays validation errors', () => {
    const variables = [
      { name: 'topic', label: 'Topic', type: 'text' as const, required: true }
    ];

    render(
      <DynamicVariableForm
        variables={variables}
        values={{}}
        onChange={() => {}}
        errors={{ topic: 'This field is required' }}
      />
    );

    expect(screen.getByText('This field is required')).toBeInTheDocument();
  });
});
```

### 5.3 End-to-End Test (Critical Path)

**File**: `tests/e2e/test_template_workflow.spec.ts` (NEW)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Content Templates - STARTER User Workflow', () => {
  test('complete template creation and usage workflow', async ({ page }) => {
    // 1. Login as STARTER user
    await page.goto('/login');
    await page.fill('[name="email"]', 'starter@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    // 2. Navigate to Templates page
    await page.goto('/templates');
    await expect(page.getByText('My Templates')).toBeVisible();

    // 3. Create a new custom template
    await page.click('button:has-text("Create Custom Template")');
    await expect(page).toHaveURL('/templates/new');

    await page.fill('[name="name"]', 'E2E Test Product Launch');
    await page.fill('[name="description"]', 'Template for announcing new products');
    await page.selectOption('[name="category"]', 'email');

    // Add a tag
    await page.fill('input[placeholder*="Add tag"]', 'product-launch');
    await page.click('button:has-text("Add")');
    await expect(page.getByText('product-launch')).toBeVisible();

    // Set prompt template
    await page.fill(
      'textarea[placeholder*="Write a"]',
      'Announce our new product {{product_name}} that solves {{problem}} for {{target_audience}}'
    );

    // Add variable (simplified - assumes variable builder UI exists)
    await page.click('button:has-text("Add Variable")');
    await page.fill('[name="variableName"]', 'product_name');
    await page.fill('[name="variableLabel"]', 'Product Name');
    await page.selectOption('[name="variableType"]', 'text');
    await page.check('[name="variableRequired"]');
    await page.click('button:has-text("Save Variable")');

    // Save template
    await page.click('button:has-text("Create Template")');
    await expect(page).toHaveURL('/templates');
    await expect(page.getByText('E2E Test Product Launch')).toBeVisible();

    // 4. Use the template to generate content
    await page.click('text=E2E Test Product Launch >> .. >> button:has-text("Use Template")');
    await expect(page).toHaveURL(/\/generate\?template=/);

    // Fill in template variables
    await page.fill('[name="product_name"]', 'SuperTool Pro');
    await page.fill('[name="problem"]', 'manual data entry');
    await page.fill('[name="target_audience"]', 'small business owners');

    // Generate
    await page.click('button:has-text("Generate")');

    // Wait for generation to complete
    await expect(page.getByText('Generation Complete')).toBeVisible({ timeout: 10000 });

    // 5. Verify output contains variable values
    const generatedContent = await page.locator('.generated-content').textContent();
    expect(generatedContent).toContain('SuperTool Pro');
    expect(generatedContent).toContain('manual data entry');
    expect(generatedContent).toContain('small business owners');

    // 6. Verify template usage count increased
    await page.goto('/templates');
    const templateCard = page.locator('text=E2E Test Product Launch >> ..');
    await expect(templateCard.getByText('1 use')).toBeVisible();
  });

  test('FREE user cannot create custom templates', async ({ page }) => {
    // Login as FREE user
    await page.goto('/login');
    await page.fill('[name="email"]', 'free@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');

    // Navigate to templates
    await page.goto('/templates');

    // "Create Custom Template" button should be disabled or show upgrade tooltip
    const createButton = page.locator('button:has-text("Create Custom Template")');
    await expect(createButton).toBeDisabled();

    // Hover to see upgrade tooltip
    await createButton.hover();
    await expect(page.getByText(/Upgrade to Starter/)).toBeVisible();
  });
});
```

---

## 6. Deployment Plan

### 6.1 Database Seed Script

**File**: `backend/scripts/seed_system_templates.py` (NEW)

```python
"""
Seed system templates into the database.
Run this script after deployment to populate initial templates.
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import os

# Import the 5 example templates from section 4
SYSTEM_TEMPLATES = [
    # LinkedIn template (from 4.1)
    {
        "name": "LinkedIn Thought Leadership Post",
        "description": "Professional post positioning you as an industry expert",
        "category": "social_media",
        "type": "system",
        "tags": ["linkedin", "professional", "thought-leadership"],
        "structure": {
            "promptTemplate": "Write a LinkedIn post about {{topic}} that demonstrates expertise in {{industry}}...",
            "variables": [...],  # Full structure from section 4.1
            "tone": "professional",
            "wordCount": 150
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },
    # ... other 4 templates from section 4
]

async def seed_templates():
    """Insert system templates if they don't exist"""
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    client = AsyncIOMotorClient(mongo_uri)
    db = client[os.getenv("MONGODB_DB_NAME", "serelo")]

    templates_collection = db["templates"]

    for template_data in SYSTEM_TEMPLATES:
        # Check if template already exists
        existing = await templates_collection.find_one({
            "name": template_data["name"],
            "type": "system"
        })

        if not existing:
            result = await templates_collection.insert_one(template_data)
            print(f"✅ Seeded: {template_data['name']} (ID: {result.inserted_id})")
        else:
            print(f"⏭️  Skipped: {template_data['name']} (already exists)")

    print(f"\n✅ Seeding complete! {len(SYSTEM_TEMPLATES)} system templates processed.")
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_templates())
```

### 6.2 Migration Steps

1. **Database Indexes** (run before deploying code):
```bash
# Connect to MongoDB and create indexes
db.templates.createIndex({ userId: 1 })
db.templates.createIndex({ type: 1, category: 1 })
db.templates.createIndex({ tags: 1 })
db.templates.createIndex({ isDeleted: 1 })
```

2. **Seed System Templates**:
```bash
# After deploying backend code
cd backend
python scripts/seed_system_templates.py
```

3. **Update Feature Flags** (if using feature flags):
```python
# In backend/app/core/features.py
class Feature(str, Enum):
    CUSTOM_TEMPLATES = "custom_templates"  # Add this

# In plan definitions
PLAN_FEATURES = {
    UserPlan.FREE: [],
    UserPlan.STARTER: [Feature.CUSTOM_TEMPLATES],
    UserPlan.PRO: [Feature.CUSTOM_TEMPLATES],
    UserPlan.BUSINESS: [Feature.CUSTOM_TEMPLATES]
}
```

### 6.3 Rollback Plan

If issues arise post-deployment:

1. **Disable Template Routes**:
```python
# In backend/app/main.py
# Comment out template router temporarily
# app.include_router(templates_router, prefix="/api/v1/templates")
```

2. **Hide Frontend UI**:
```tsx
// In frontend navigation
const SHOW_TEMPLATES = false;  // Feature flag

{SHOW_TEMPLATES && <NavLink to="/templates">Templates</NavLink>}
```

3. **Data Cleanup** (if needed):
```javascript
// Remove any corrupted template data
db.templates.deleteMany({ type: "personal", structure: { $exists: false } })
```

### 6.4 Post-Deployment Verification

1. **Backend Health Check**:
```bash
curl https://api.serelo.io/api/v1/templates
# Should return 200 with system templates
```

2. **Plan Gating Test**:
```bash
# Test FREE user blocked
curl -X POST https://api.serelo.io/api/v1/templates \
  -H "Authorization: Bearer <free_user_token>" \
  -d '{"name": "Test", "category": "blog"}'
# Should return 403 Forbidden
```

3. **Frontend Smoke Test**:
- Login as STARTER user
- Navigate to /templates
- Verify 5 system templates visible
- Click "Create Custom Template"
- Verify form loads without errors

---

## 7. Integration Checklist

Before marking this feature complete:

- [ ] Backend endpoints implemented and tested
- [ ] Plan gating enforced at service layer and endpoint level
- [ ] Database indexes created
- [ ] System templates seeded
- [ ] Frontend components built
- [ ] TemplateSelector integrated into `/generate` page
- [ ] DynamicVariableForm renders correctly from variables array
- [ ] E2E test passes (STARTER user creates template, uses it, verifies output)
- [ ] FREE user blocked from creating custom templates (UI disabled, API returns 403)
- [ ] Update billing copy to accurately reflect "Custom Templates" feature
- [ ] Documentation updated (user guide for creating templates)

---

## Next Steps After Implementation

1. **Monitor Usage**:
   - Track how many users create custom templates (analytics)
   - Most popular system templates (by usageCount field)
   - Template variable patterns (which variables used most)

2. **Future Enhancements** (post-MVP):
   - **Template Marketplace**: Users share templates publicly
   - **Template Categories**: More granular categorization
   - **AI Template Suggestions**: Analyze user content, suggest relevant templates
   - **Team Templates** (BUSINESS plan): Shared templates across team members
   - **Template Versioning**: Track changes to templates over time
   - **Bulk Operations**: Apply same template to multiple posts

3. **Related Features**:
   - **API Keys**: Allow template usage via API
   - **Social Scheduling**: Schedule posts created from templates
   - **Analytics**: Track performance of template-generated content

---

**End of Part 3**

**Full Implementation Plan Status**:
- ✅ Part 1: Database Schema & Pydantic Models (APPROVED)
- ✅ Part 2: API Endpoints & Integration (COMPLETE)
- ✅ Part 3: Frontend Components, Testing & Deployment (COMPLETE)

**Ready for**: User review → Implementation phase → QA testing → Production deployment

