# Smart Framework Detection with User Override

## Problem Solved

Previously, framework detection would sometimes interfere with user intentions when they provided detailed custom structure in Additional Instructions. For example:

- User asks for "5 areas" or "10 deployments" in Additional Instructions
- System detected framework from topic and enforced 5-stage framework template
- Result: System ignored user's explicit instructions

## Solution: Smart Override System

Framework enforcement is now **automatically disabled** when users provide custom structure in Additional Instructions.

### Detection Logic

```python
def is_framework_topic(topic: str, custom_instructions: str | None = None) -> bool:
    """
    Detects if a topic is requesting a framework-style post.

    Framework enforcement is DISABLED if user provides detailed custom instructions
    that specify their own structure.
    """
    # If user provides detailed custom structure, respect it
    if custom_instructions:
        custom_lower = custom_instructions.lower()
        custom_structure_indicators = [
            "5 areas", "10 items", "10 deployments", "list 10", "list 5",
            "1.", "2.", "3.",  # Numbered lists
            "1)", "2)", "3)",  # Alternative numbering
            "group into", "categories", "sections:",
            "hook:", "cta:", "each 1 sentence"  # Detailed format specs
        ]
        if any(indicator in custom_lower for indicator in custom_structure_indicators):
            return False  # User wants custom structure, disable framework

    # Otherwise check topic for framework indicators...
```

### Custom Structure Indicators

System detects when user wants custom structure by looking for:

1. **Numbered items**: "5 areas", "10 items", "10 deployments", "list 10", "list 5"
2. **Numbered lists**: "1.", "2.", "3." or "1)", "2)", "3)"
3. **Grouping instructions**: "group into", "categories"
4. **Format specifications**: "hook:", "cta:", "each 1 sentence", "sections:"

### Behavior Examples

#### Example 1: Framework Enforced (No Additional Instructions)

**Topic**: "How to Operationalize Hospital AI in 90 Days"
**Additional Instructions**: *(empty)*

**Result**:
- Framework detected: ✅ True
- Enforcement applied: ✅ Yes
- Output: 5 stages, 300-500 words, all constraints enforced

---

#### Example 2: Framework Overridden (Custom Structure)

**Topic**: "The First 30 Days of Hospital AI"
**Additional Instructions**:
```
5 areas (2 sentences each):
1. Stakeholder alignment
2. Data readiness
3. Workflow mapping
4. KPI definition
5. Compliance
```

**Result**:
- Framework detected: ❌ False (user provided "5 areas" → custom structure)
- Enforcement applied: ❌ No
- Output: Follows user's custom structure exactly

---

#### Example 3: Listicle (No Framework)

**Topic**: "Top 10 Clinical AI Deployments Every Hospital Should Prioritize"
**Additional Instructions**:
```
List 10 high-impact deployments.
Group into 3 categories.
```

**Result**:
- Framework detected: ❌ False (listicle + "list 10" in instructions)
- Enforcement applied: ❌ No
- Output: 10 items in 3 categories as requested

---

#### Example 4: Framework Keyword in Topic, But Custom Structure

**Topic**: "5-Step Process for Hospital AI Implementation"
**Additional Instructions**:
```
Hook: Why most hospitals fail
List 5 steps (1 sentence each)
CTA: Start in 7 days
```

**Result**:
- Framework detected: ❌ False (despite "5-step" in topic, instructions have "list 5 steps" → custom)
- Enforcement applied: ❌ No
- Output: Follows user's format (1 sentence per step, not 2 + KPI)

## Benefits

### ✅ User Control
- Additional Instructions always take precedence
- System respects explicit user formatting requests
- No unexpected overrides of user intent

### ✅ Smart Defaults
- Framework topics without instructions → automatic enforcement
- "How to" topics without instructions → framework template
- Empty instructions → system makes best decision

### ✅ Flexible Generation
- Users can request any structure via Additional Instructions
- System adapts to custom formatting needs
- Frameworks only enforced when appropriate

## Implementation Details

### Files Updated

1. **backend/app/prompts/v1_0/gold_standard.py**
   - `is_framework_topic()` now accepts `custom_instructions` parameter
   - Checks for custom structure indicators before returning True

2. **backend/app/prompts/v1_0/outline.py**
   - Passes `custom_instructions` to `is_framework_topic()`
   - Logs when framework detection is disabled due to custom structure

3. **backend/app/prompts/v1_0/section.py**
   - Passes `custom_instructions` to `is_framework_topic()`
   - Logs override decision for debugging

4. **backend/app/tasks/generation.py**
   - CTA injection respects custom structure override
   - Only adds framework CTA when enforcement is active

5. **backend/app/prompts/v1_0/validators.py**
   - Validators accept `custom_instructions` parameter
   - Only validate framework constraints when appropriate

### Diagnostic Logging

System now logs override decisions:

```
[OUTLINE] Framework detection for topic 'The First 30 Days...': False
[OUTLINE] Framework detection disabled - user provided custom structure
```

This helps debug why framework enforcement was or wasn't applied.

## Testing Recommendations

### Test Case 1: Pure Framework (No Instructions)
- Topic: "From Prototype to Production: A Framework for AI"
- Instructions: *(empty)*
- Expected: 5 stages, 2 sentences + KPI each, 300-500 words

### Test Case 2: Custom Structure Override
- Topic: "Hospital AI Implementation Guide"
- Instructions: "5 areas (1 sentence each): alignment, data, workflow, KPI, compliance"
- Expected: 5 areas with 1 sentence each (not 2 + KPI)

### Test Case 3: Listicle
- Topic: "Top 10 AI Use Cases for Hospitals"
- Instructions: "List 10 items. Group into clinical, operational, financial."
- Expected: 10 items in 3 categories (no framework template)

### Test Case 4: Detailed Format Spec
- Topic: "Healthcare AI Best Practices"
- Instructions: "Hook: Most AI fails. 3 sections: Planning, Execution, Monitoring. CTA: Start today."
- Expected: Exactly that structure (no 5-stage override)

## Future Enhancements

### Potential Additions to Custom Structure Detection

- **Word count specs**: "each section 100 words"
- **Bullet point requests**: "bullet points", "use bullets"
- **Table requests**: "create a table", "comparison table"
- **Paragraph count**: "3 paragraphs per section"

### Advanced Override Logic

Could add severity levels:
- **Weak indicators**: "sections", "parts" → might still apply framework
- **Strong indicators**: "exactly 10 items", "list format" → always override
- **Explicit rejection**: "no framework", "ignore templates" → never apply

## Key Takeaway

**Additional Instructions always win.** The system now intelligently detects when users want custom structure and respects their explicit formatting requests, while still providing smart framework enforcement for generic topics.
