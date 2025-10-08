This document represents the official plan for the **Artemis Post Generator**.

---

### **Final Project Blueprint: The Artemis Post Generator**

#### **1. Executive Summary**

This blueprint outlines the execution path for the Artemis Post Generator, a world-class, SEO-driven content automation tool. We will adopt the technical blueprint from **"Idea B"** due to its superior engineering rigor, evidence-based research, detailed unit economics, and advanced SEO strategies.

The project's core differentiator will be its **"source-first, verify-always"** methodology, programmatically enforced to eliminate AI hallucinations and build verifiable trust with users.

The most critical initial action is to adapt the proposed data model to meet the founder's directive of using **MongoDB** as the primary database. This blueprint addresses that requirement directly in the architecture section and places the necessary design spike as the first task in the execution roadmap.

#### **2. Guiding Principles**

The development of this project will adhere to the following principles:

*   **Verifiable Accuracy:** Every claim must be traceable to a provided source. The system will fail a generation job (`[NEEDS_INPUT]`) rather than invent information.
*   **Production-Grade SEO:** We will move beyond basic metadata to implement sophisticated, measurable SEO strategies, including structured data, internal link graph management, and near-duplicate prevention.
*   **Evidence-Based Engineering:** Technical decisions will be grounded in data, industry standards (RFCs), and best practices, as demonstrated in the chosen proposal.
*   **Cost-Efficiency by Design:** The architecture will be optimized for low operational costs, enabling aggressive and sustainable pricing, with a clear understanding of our unit economics.
*   **Practicality and Precision:** The tool must be simple for non-technical users while providing the precise, reliable output that technical and professional teams demand.

#### **3. Consolidated Feature Specification (MVP)**

The 6-week MVP will deliver the following core features:

| Feature | Acceptance Criteria (AC) |
| :--- | :--- |
| **Project & Source Management** | User can upload DOCX, Markdown, PDF, and CSV files (up to 20MB); text is correctly extracted and indexed. |
| **Core Post Generation** | From a topic and selected sources, the system generates a complete post including title, slug, meta, H1-H3, OpenGraph/Twitter tags, and valid Article JSON-LD. Fails with `[NEEDS_INPUT]` if sources are insufficient. |
| **Bulk Generation** | Supports multi-topic generation via CSV/XLSX upload (e.g., 100 rows yield 100 drafts) with per-row status reporting. |
| **Advanced Hyperlinking** | Inserts validated external citations and proposes *bidirectional* internal links to prevent orphan pages, while enforcing anchor text diversity. |
| **Real-Data URL Validation** | An async microservice validates 100% of external links, respecting `robots.txt` and `crawl-delay`, following redirects, and finding canonical URLs. |
| **Compliance & Originality** | Implements internal SimHash/MinHash checks for near-duplicate prevention and offers an optional Copyscape API integration. |
| **Data Exports** | Provides clean exports in Markdown, HTML, and a well-defined CSV format for easy CMS integration. |
| **Containerization** | The entire stack is fully containerized with Docker and orchestrated with `docker-compose` for reproducible development and deployment. |

#### **4. Finalized Technical Architecture**

The architecture will be a scalable, microservices-oriented system built on Python.

*   **API Framework:** **FastAPI**
*   **Asynchronous Tasks:** **Celery** with a **Redis** broker/backend.
*   **Object Storage:** **S3-Compatible** (MinIO for local development).
*   **LLM Layer:** A provider-agnostic **Adapter Pattern**, defaulting to a cost-effective model like **OpenAI GPT-4o-mini**, with options for higher-tier or self-hosted models.
*   **Database:** Per founder directive, the primary database will be **MongoDB**.

**MongoDB Data Model Adaptation:**

The relational schema from the proposal will be adapted to a document-based model. This involves denormalization for performance and clarity.

*   **`users` Collection:** Stores user identity, authentication, and plan details.
*   **`projects` Collection:** A container for a user's sites or content initiatives.
*   **`sources` Collection:** Stores metadata about uploaded files, with parsed text potentially stored alongside or in a related document.
*   **`posts` Collection (Primary Document):** This will be a rich, embedded document.
    *   **Top-level fields:** `_id`, `projectId`, `userId`, `status`, `title`, `slug`, `body_md`, `word_count`.
    *   **Embedded SEO data:** An object `seo: { meta_description, og_json, twitter_json, schema_json }`.
    *   **Embedded Links:** An array of objects `links: [{ target_url, type: 'internal'|'external', anchor_text }]`.
    *   **Embedded Version History:** An array `versions: [{ version_num, diff, created_at }]`.
*   **`link_checks` Collection:** A cache for URL validation results, keyed by the normalized URL to prevent redundant checks across the platform. `(url -> {status_code, effective_url, ...})`
*   **`jobs` Collection:** Tracks the state and logs of individual generation tasks run by Celery.

This model leverages MongoDB's strengths by co-locating frequently accessed data (a post and its associated links/SEO) within a single document, reducing the need for complex joins.

#### **5. Core Algorithms & SEO Strategy**

*   **Prompt Chain:** A multi-stage chain (Outline → Draft → SEO Enrichment) with a strict global guardrail: **"Use *only* information from provided sources or validated URLs."**
*   **Internal Link Graph:** The system will maintain a graph of all posts within a project. When generating a new post, it will suggest 5-10 contextually relevant internal links to ensure a minimum in-degree for every page, preventing orphans.
*   **Near-Duplicate Detection:** We will use **SimHash** to calculate a perceptual hash of each generated post. Posts within the same project must have a Hamming distance ≥ 6 to pass, preventing low-value, repetitive content.
*   **Measurable Quality Bar:** Every generated post will be evaluated against objective criteria:
    *   **Readability:** Flesch Reading-Ease score between 50-70.
    *   **Link Health:** 100% of external links return a 200-level status code.
    *   **Originality:** SimHash distance pass and optional Copyscape score < 5%.
    *   **Technical SEO:** Valid Article JSON-LD, OG/Twitter tags present and correct.

#### **6. Business Model**

We will proceed with the well-researched, three-tiered pricing model based on the calculated unit economics of **< 1.5 cents per post**.

*   **Free:** For trial and individual use (e.g., 10 posts/mo).
*   **Starter ($29/mo):** For solopreneurs and small businesses (e.g., 150 posts/mo).
*   **Pro ($99/mo):** For agencies and content teams needing scale (e.g., 1,000 posts/mo).

This pricing aggressively undercuts competitors while delivering superior, verifiable quality.

#### **7. Actionable Execution Roadmap (6-Week MVP)**

**Week 0: Foundational Alignment (Critical First Step)**

*   **Task 1: MongoDB Design Spike.** Dedicate 2-3 engineering days to finalizing the collection schemas, indexing strategies, and data access patterns. This must be completed and approved before any other coding begins.
*   **Task 2: Project Scaffolding.** Initialize the Git repository, set up the Docker environment skeleton, and configure CI/CD pipelines.

**Week 1: Core Services & Ingestion**

*   Implement the FastAPI boilerplate, user authentication, and project creation endpoints.
*   Build the file upload pipeline to S3/MinIO and the source parsing logic for DOCX, MD, and PDF.

**Week 2: The Generation Engine**

*   Implement the LLM adapter pattern and the core Celery task for the multi-stage generation pipeline (Outline & Draft stages).

**Week 3: SEO & Linking Intelligence**

*   Build the SEO enrichment stage of the pipeline.
*   Implement the internal link-graph logic and the CSV bulk ingestion feature.

**Week 4: Verification & Validation**

*   Build and deploy the async URL-check microservice.
*   Integrate the Celery worker with the microservice and implement the broken-link reporting feature.

**Week 5: Compliance & User Interface**

*   Integrate the SimHash/MinHash algorithms for originality checks.
*   Develop a minimal viable UI for the core user flow: upload -> generate -> review -> export.

**Week 6: Commercialization & Polish**

*   Integrate Stripe for plans and usage-based limits/metering.
*   Conduct end-to-end QA, accessibility testing (WCAG 2.2 AA), documentation, and prepare for MVP launch.

#### **8. Immediate Next Steps**

1.  **Formal Approval:** Approve this final project blueprint.
2.  **Resource Allocation:** Assign lead engineers to conduct the **Week 0 MongoDB Design Spike** immediately.
3.  **Environment Setup:** Provision the necessary development tools (Git repository, Docker Hub, cloud credentials).
4.  **Project Kickoff:** Schedule a kickoff meeting with the assigned team to review this blueprint and begin Week 0 tasks.