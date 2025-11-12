# Content Templates - Quick Start Guide

## For Developers

### Backend Setup

1. **Database Seeding** (First time setup):
```bash
# Seed 5 system templates
docker compose exec api python scripts/seed_system_templates.py
```

2. **Run Tests**:
```bash
# Run all template tests (15 tests)
docker compose exec api pytest tests/test_templates.py -v

# Run specific test class
docker compose exec api pytest tests/test_templates.py::TestPlanGating -v
```

3. **Verify Indexes**:
```bash
# Indexes are created automatically on startup
# Check logs for: "✅ Database indexes verified"
docker compose logs api | grep -i "template"
```

### Frontend Development

1. **Start Development Server**:
```bash
cd frontend
npm run dev
```

2. **Navigate to Templates**:
- Main page: `http://localhost:5173/templates`
- Generation page: `http://localhost:5173/generate`

### API Endpoints

**List Templates**:
```bash
curl http://localhost:8000/api/v1/templates
```

**Filter by Category**:
```bash
curl "http://localhost:8000/api/v1/templates?category=blog"
```

**Get Single Template**:
```bash
curl http://localhost:8000/api/v1/templates/{template_id}
```

## For Users

### Using Templates in Content Generation

1. Go to **Generate** page (`/generate`)
2. Click **"Browse Templates"** button
3. Browse or search for a template
4. Click on a template to select it
5. Fill in the template variables
6. Click **"Use Template"**
7. The prompt will be auto-filled with your variables
8. Click **"Generate Content"**

### Managing Templates

1. Go to **Templates** page (`/templates`)
2. View all available templates
3. Filter by:
   - Category (Blog, Social Media, Email, etc.)
   - Type (System Templates vs My Templates)
   - Search by name/description/tags

**For STARTER+ users**:
- Click **"Create Template"** to make custom templates (coming in Phase 2)
- Edit or delete your personal templates
- Use variables to create reusable content structures

## Variable Types

Templates support 4 variable types:

1. **Text** - Single line input
   ```json
   {
     "name": "product_name",
     "label": "Product Name",
     "type": "text",
     "required": true,
     "placeholder": "Enter product name..."
   }
   ```

2. **Textarea** - Multi-line input
   ```json
   {
     "name": "description",
     "label": "Description",
     "type": "textarea",
     "required": false
   }
   ```

3. **Select** - Dropdown with predefined options
   ```json
   {
     "name": "tone",
     "label": "Tone",
     "type": "select",
     "required": true,
     "options": ["professional", "casual", "friendly"]
   }
   ```

4. **Number** - Numeric input with min/max
   ```json
   {
     "name": "word_count",
     "label": "Word Count",
     "type": "number",
     "required": true,
     "min": 100,
     "max": 5000
   }
   ```

## Template Structure Example

```json
{
  "name": "Blog Post Template",
  "description": "Standard blog post structure",
  "category": "blog",
  "tags": ["blog", "article"],
  "structure": {
    "promptTemplate": "Write a {{word_count}} word blog post about {{topic}} for {{audience}}. The tone should be {{tone}}.",
    "variables": [
      {
        "name": "topic",
        "label": "Topic",
        "type": "text",
        "required": true,
        "placeholder": "AI in Healthcare, Remote Work, etc."
      },
      {
        "name": "word_count",
        "label": "Word Count",
        "type": "number",
        "required": true,
        "min": 500,
        "max": 3000,
        "defaultValue": 1000
      },
      {
        "name": "audience",
        "label": "Target Audience",
        "type": "text",
        "required": true
      },
      {
        "name": "tone",
        "label": "Tone",
        "type": "select",
        "required": true,
        "options": ["professional", "casual", "friendly", "formal"]
      }
    ],
    "expectedWordCount": 1000,
    "tone": "professional"
  }
}
```

## Troubleshooting

### Templates not loading?
1. Check backend is running: `docker compose ps`
2. Verify database is seeded: Check MongoDB for `templates` collection
3. Check browser console for API errors
4. Verify auth token is valid

### Variables not rendering?
1. Check template structure in database
2. Verify variable names match `{{variable}}` placeholders
3. Check browser console for DynamicVariableForm errors

### Can't create custom template?
1. Verify you have STARTER+ plan
2. Check API response for 403 errors
3. Verify Feature.CUSTOM_TEMPLATES is enabled

## Component Integration

### Using TemplateSelector in your component:

```tsx
import { TemplateSelector } from '../components/templates';
import type { Template, VariableValues } from '../types/template';

function MyComponent() {
  const [showSelector, setShowSelector] = useState(false);

  const handleTemplateSelect = (template: Template, variables: VariableValues) => {
    // Apply variables to template
    let prompt = template.structure.promptTemplate;
    Object.entries(variables).forEach(([key, value]) => {
      prompt = prompt.replace(new RegExp(`{{${key}}}`, 'g'), String(value));
    });

    // Use the prompt
    console.log('Final prompt:', prompt);
  };

  return (
    <>
      <button onClick={() => setShowSelector(true)}>
        Browse Templates
      </button>

      <TemplateSelector
        isOpen={showSelector}
        onClose={() => setShowSelector(false)}
        onSelect={handleTemplateSelect}
      />
    </>
  );
}
```

### Using DynamicVariableForm standalone:

```tsx
import { DynamicVariableForm } from '../components/templates';
import type { TemplateVariable, VariableValues } from '../types/template';

function MyForm() {
  const [values, setValues] = useState<VariableValues>({});

  const variables: TemplateVariable[] = [
    {
      name: 'title',
      label: 'Title',
      type: 'text',
      required: true
    },
    {
      name: 'tone',
      label: 'Tone',
      type: 'select',
      required: true,
      options: ['professional', 'casual']
    }
  ];

  return (
    <DynamicVariableForm
      variables={variables}
      onValuesChange={setValues}
    />
  );
}
```

## API Examples

### Create a Custom Template (STARTER+ only):

```bash
curl -X POST http://localhost:8000/api/v1/templates \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Custom Template",
    "description": "A custom template for my content",
    "category": "blog",
    "tags": ["custom", "blog"],
    "structure": {
      "promptTemplate": "Write about {{topic}} in {{tone}} tone",
      "variables": [
        {
          "name": "topic",
          "label": "Topic",
          "type": "text",
          "required": true
        },
        {
          "name": "tone",
          "label": "Tone",
          "type": "select",
          "required": true,
          "options": ["professional", "casual"]
        }
      ]
    }
  }'
```

### Update a Template:

```bash
curl -X PATCH http://localhost:8000/api/v1/templates/{template_id} \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Updated description"
  }'
```

### Delete a Template:

```bash
curl -X DELETE http://localhost:8000/api/v1/templates/{template_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

**Need Help?**
- Check the full documentation: `docs/TEMPLATES_IMPLEMENTATION.md`
- Review test files: `tests/test_templates.py`
- Check component examples in: `frontend/src/pages/GeneratePage.tsx`
