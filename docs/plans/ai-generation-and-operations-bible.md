### **AI Generation Quality & Operations Bible**

*   **Version:** 1.0
*   **Date:** October 26, 2023
*   **Purpose:** To provide the definitive specification for the AI content generation pipeline, including quality standards, prompt architecture, provider strategy, user configurations, and failure protocols.

#### **1. Guiding Principles of AI Generation**

Every decision regarding the AI pipeline must adhere to these non-negotiable principles:

1.  **Source-First, Verify-Always:** The AI's primary directive is to synthesize information from user-provided, verified sources. It is forbidden from inventing facts, statistics, or URLs.
2.  **Deterministic Quality:** Quality is not subjective. It is defined by a set of measurable, objective metrics that can be automatically validated.
3.  **Configurable Guardrails:** The system will provide users with clear, understandable controls to influence the output's tone, scope, and factual strictness.
4.  **Graceful Degradation:** The system is designed to fail safely. A failed job with a clear error message is infinitely better than a completed job with hallucinated content.
5.  **Model Agnosticism:** The core logic is decoupled from any single LLM provider, allowing us to use the best model for the job (balancing cost, speed, and quality).

---

#### **2. The Five-Stage Generation Pipeline**

Each generation job follows this precise, sequential pipeline:

1.  **Pre-Processing & Context Assembly:** The system loads the selected source documents, parses their text, and chunks them into contextually relevant segments. It assembles the initial context package for the LLM.
2.  **Stage 1: Outline Generation:** The AI creates a logical, SEO-friendly structure (H1-H3s) based on the user's topic and the provided source material.
3.  **Stage 2: Sectional Draft Generation:** The AI writes the content for *each section of the outline individually*. This granular approach forces the AI to focus on a smaller context window, significantly improving factual adherence.
4.  **Stage 3: SEO & Metadata Enrichment:** Using the complete draft, the AI generates all technical metadata (title, meta description, JSON-LD, etc.).
5.  **Post-Processing & Validation:** The final output is assembled, and a suite of automated checks (as defined in Section 3) is run against it. If it passes, the job is marked as "Complete." If not, it is marked as "Failed" or "Needs Review."

---

#### **3. Definitive Quality Specification**

A generated post is considered "world-class" if and only if it meets the following measurable targets. These will be used for automated testing and manual QA.

| Category | Metric | Target | Method of Measurement |
| :--- | :--- | :--- | :--- |
| **Factual Accuracy** | **Traceability Score** | **100%** | Every factual claim in the output must be algorithmically traceable to a specific chunk of the provided source documents. |
| | **Hallucination Rate** | **0%** | The generation fails with `[NEEDS_INPUT]` if sources are insufficient. No unsupported facts are allowed. |
| **SEO Technical** | **Metadata Completion** | **100%** | Title, Meta Desc, H1, OG/Twitter tags, and valid `Article` JSON-LD must be present. |
| | **Link Health** | **100%** | All external URLs must pass the link-check microservice (200-level status). |
| | **Internal Link Density** | **1-3 links per 500 words** | Measured by the post-processing validator. |
| **Originality** | **Internal Duplication** | **SimHash Hamming Distance ≥ 6** | Compared against all other posts within the same user project. |
| | **External Plagiarism** | **Copyscape Score < 5%** | API check on relevant plans. |
| **Readability** | **Flesch Reading-Ease** | **50-70** | Calculated post-generation. |

---

#### **4. Prompt Architecture & Versioning**

Prompts will be managed as version-controlled files (e.g., `prompts/v1.2/outline.txt`) separate from the application code to allow for rapid iteration.

*   **Global System Prompt (The "Constitution"):**
    > `You are Artemis, a precision AI writing assistant. Your absolute primary directive is to use ONLY the information provided in the user's sources. DO NOT invent facts, statistics, names, or URLs. If the provided sources do not contain enough information to fulfill a request, you MUST respond with only the phrase: [NEEDS_INPUT]. You will follow all instructions precisely. Your tone is helpful, but your adherence to facts is non-negotiable.`

*   **Stage 1: Outline Prompt (Key Inputs):** `{topic}`, `{source_chunks}`.
*   **Stage 2: Draft Prompt (Key Inputs):** `{section_heading}`, `{source_chunks}`, `{voice}`. (This runs in a loop for each section).
*   **Stage 3: SEO Prompt (Key Inputs):** `{full_draft_text}`.

---

#### **5. User-Facing Configurations**

Users will be given the following controls to influence the generation process:

| Control | Level | Options | Description |
| :--- | :--- | :--- | :--- |
| **Default Voice/Tone** | Project-level | Dropdown (Professional, Casual, Witty, Technical) | Sets the default writing style for all posts in a project. |
| **Custom Instructions** | Project-level | Text Area | Allows users to specify rules like "Always refer to our company as 'Artemis Inc.'" or "Never use emojis." |
| **Sources** | Per-Job | Checkbox list | The user must explicitly select which parsed sources to use for each generation job. |
| **Topic / Brief** | Per-Job | Text Area | The primary input to guide the content's focus. |
| **Voice Override** | Per-Job | Dropdown | Allows the user to override the project's default voice for a specific post. |

---

#### **6. LLM Provider Strategy & Integration**

This specifies how we use and manage different AI models.

*   **Architectural Pattern:** The system will use a strict **Adapter Pattern**, allowing `llm.generate()` to be called without the core logic knowing which underlying provider is being used.
*   **Tiered Model Usage:**
    *   **Free & Starter Plans:** Will default to a highly cost-effective, high-speed model optimized for bulk work (e.g., **OpenAI GPT-4o-mini**, **Claude 3 Haiku**).
    *   **Pro Plan:** Will default to a premium model offering a superior balance of quality, speed, and cost (e.g., **Claude 3.5 Sonnet**, **Gemini 1.5 Pro**).
*   **User Validation for New AI Models (Founder's Directive):**
    1.  **Internal Vetting:** Before any user exposure, new models will be rigorously tested internally against our "Golden Set" evaluation harness.
    2.  **Pro User Beta:** A new, vetted model will first be released as an optional, opt-in "Beta" choice for **Pro Plan users only**.
    3.  **Feedback & Rollout:** We will collect feedback from Pro users on the model's performance. Based on positive validation, we will decide whether to make it the new default for a specific plan or keep it as an optional choice. This ensures our users are part of the quality validation process.

---

#### **7. Failure & Edge Case Handling Protocol**

This defines the system's response when the pipeline fails. This is a contract with the user about reliability.

| Scenario | Trigger | System Response & User Feedback |
| :--- | :--- | :--- |
| **Insufficient Information** | AI returns `[NEEDS_INPUT]` at any stage. | **Immediate Job Failure.** The post is marked "Failed." The UI displays the error: "Generation failed. The provided sources did not contain enough information to write the section: '[Section Title]'." |
| **LLM API Error** | The provider's API returns a 5xx error or times out. | **Retry with Exponential Backoff.** The system will attempt the API call up to 3 times. If it still fails, the job is marked "Failed." The UI displays: "Generation failed due to a temporary issue with our AI provider. Please try again in a few minutes." |
| **Quality Validation Failure** | The generated post fails a check in Section 3 (e.g., SimHash too close, metadata missing). | **Job marked as "Needs Review."** The UI displays: "Generation complete, but requires review. Our automated quality check flagged a potential issue with [originality/SEO metadata]." |
| **Violates Custom Instructions** | The output contradicts a user's explicit negative constraint (e.g., "never mention competitor X"). | **(Phase Two Feature)** Implement a final validation step where an AI checks the output against the custom instructions. If it fails, trigger a re-generation of that section. |