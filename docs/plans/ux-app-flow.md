### **UX Flow & User Journey Specification: Artemis Post Generator**

*   **Version:** 1.0
*   **Date:** October 26, 2023
*   **Purpose:** To define the primary user journey and interface interactions after login, ensuring a seamless and guided experience from project setup to content generation.

#### **1. Core UX Principles**

The entire user experience will be built on these foundational principles:

1.  **Guided Action:** The interface will actively guide the user to the next logical step. Buttons for actions that cannot yet be performed will be disabled with clear explanations (e.g., you cannot generate a post without sources).
2.  **Clarity & Focus:** Each screen will have a clear, primary purpose. We will avoid clutter and overwhelming users with too many options at once.
3.  **Contextual Workspace:** The **Project** is the central organizing unit. All actions (uploading sources, generating posts) occur within the context of the currently active project.
4.  **Asynchronous Feedback:** For long-running actions like parsing files or generating content, the UI will provide immediate feedback that the task has started and will update its status in real-time without blocking the user.

---

#### **2. Information Architecture (IA)**

The application will use a simple, two-level navigation structure to maintain clarity.

*   **Level 1 - Global Navigation:**
    *   **Projects:** A link that always returns the user to their main dashboard/project list.
    *   **User Account Menu:** (Dropdown) Access to Billing, Settings, Logout.

*   **Level 2 - Project-Specific Navigation (Visible only when inside a project):**
    *   A sub-navigation bar or tab set for the active project.
    *   **Dashboard:** An overview of the project's status and recent activity.
    *   **Sources:** The library for managing all source files for this project.
    *   **Posts:** The library of all generated content for this project.
    *   **Settings:** Project-specific settings (e.g., project name, default voice).

---

#### **3. Detailed User Flows**

##### **Flow 1: First-Time Login & Project Creation (The "Empty State")**

*   **Context:** A user has just completed onboarding and logs in for the first time. They have no projects.
*   **Screen: The Main Dashboard (Empty State)**
    *   **View:** The page is clean and simple. A prominent message reads: "Welcome to Artemis. Let's create your first project to get started."
    *   **Primary Call-to-Action (CTA):** A large, centered button labeled **[+ Create New Project]**. This is the only major interactive element on the page.
*   **Interaction:**
    1.  User clicks **[+ Create New Project]**.
    2.  A simple modal window appears with a single input field: `Project Name`.
    3.  User enters a name (e.g., "My SaaS Blog") and clicks the **[Create Project]** button in the modal.
    4.  **System Response:** The modal closes, and the user is **immediately redirected** to the **Project Dashboard** for their newly created project. This avoids an unnecessary extra click.

##### **Flow 2: The Project Dashboard (The Central Hub)**

*   **Context:** The user has entered a project. This is their primary workspace.
*   **Screen: Project Dashboard for "My SaaS Blog"**
    *   **Header:** Clearly displays the project name: "Project: My SaaS Blog".
    *   **Sub-Navigation:** The `Dashboard` tab is active. The `Sources`, `Posts`, and `Settings` tabs are visible.
    *   **Primary CTAs (Top Right):**
        *   A prominent button: **[+ Upload Sources]**.
        *   A secondary button: **[Generate Post]**.
            *   **Crucial UX Detail:** If the project has zero successfully parsed sources, this button is **disabled**. A tooltip on hover explains: "You need to upload at least one source file before you can generate a post."
    *   **Content Area:**
        *   **Quick Stats:** Cards displaying "Sources: 0" and "Posts: 0".
        *   **Getting Started Guide:** Since there are no sources, this area displays a short, 2-step guide: "1. Upload your source files (PDFs, DOCX, etc.)." "2. Click 'Generate Post' to create your first article."

##### **Flow 3: Source File Upload & Parsing (The Next Logical Step)**

*   **Context:** The user is on the Project Dashboard and needs to add their raw material.
*   **Interaction:**
    1.  User clicks the **[+ Upload Sources]** button (or navigates to the `Sources` tab).
    2.  They are taken to the **Sources Screen**.
*   **Screen: The `Sources` Tab**
    *   **View:** The main content area is a large, clearly marked **File Upload Zone**.
        *   Text inside reads: "Drag & drop files here or click to browse."
        *   A list of supported formats is displayed directly below: "Supports: DOCX, PDF, MD, CSV. Max 20MB per file."
    *   Below the upload zone is a table titled "Project Sources," which is currently empty.
*   **The Upload & Parsing Journey (Handling States):**
    1.  **User Action:** The user drags three files (a DOCX, a valid PDF, and an image-only PDF) into the dropzone.
    2.  **System Response (Immediate Feedback):**
        *   The three files instantly appear in the "Project Sources" table below, each with a status indicator.
        *   `my_document.docx` - **[Uploading... 75%]** (Progress bar)
        *   `valid_research.pdf` - **[Uploading... 45%]** (Progress bar)
        *   `bad_scan.pdf` - **[Uploading... 90%]** (Progress bar)
    3.  **System Response (Parsing State):**
        *   As each file finishes uploading, its status changes.
        *   `my_document.docx` - **[Processing...]** (Spinner icon)
        *   `valid_research.pdf` - **[Processing...]** (Spinner icon)
        *   `bad_scan.pdf` - **[Processing...]** (Spinner icon)
    4.  **System Response (Final States):**
        *   The statuses update one by one as the backend finishes parsing.
        *   `my_document.docx` - **[✔ Parsed]** (Green checkmark icon)
        *   `valid_research.pdf` - **[✔ Parsed]** (Green checkmark icon)
        *   `bad_scan.pdf` - **[✖ Error]** (Red X icon). A tooltip on hover reveals the specific error: "Parsing failed. This PDF appears to be image-based and contains no selectable text."
*   **Outcome:** The user now has a clear view of which sources are ready for use. The **[Generate Post]** button in the main navigation is now **enabled**.

##### **Flow 4: Generating a Single Post**

*   **Context:** The user has successfully uploaded and parsed sources and is ready to create content.
*   **Interaction:**
    1.  User clicks the now-enabled **[Generate Post]** button.
    2.  A full-screen modal or a dedicated page appears for the **Generation Wizard**. A multi-step process is best to avoid overwhelming the user.
*   **Screen: Generation Wizard**
    *   **Step 1: The Brief**
        *   Large text input for "Topic or Brief".
        *   Dropdown for "Select Voice/Tone" (e.g., Professional, Casual, Technical).
        *   A **[Next]** button.
    *   **Step 2: Select Sources**
        *   A list of all **successfully parsed** sources for this project is displayed, each with a checkbox. The source with the error (`bad_scan.pdf`) is not shown in this list.
        *   A search bar at the top allows filtering if the list is long.
        *   A counter shows "2 Sources Selected".
        *   Buttons for **[< Back]** and **[Generate Post]**.
    *   **Step 3: Generation in Progress**
        *   User clicks **[Generate Post]**.
        *   **System Response:** The wizard closes. The user is redirected to the `Posts` tab. At the top of the post list, a new entry has appeared:
            *   **Title:** "How to Integrate APIs" (derived from the brief)
            *   **Status:** **[Generating...]** (Spinner icon)
            *   The rest of the row is faded out.
*   **Final State:**
    *   After 30-60 seconds, the spinner is replaced with **[✔ Complete]**. The row becomes fully visible, and the user can now click on it to review. This asynchronous flow allows the user to perform other actions (like uploading more sources) while the AI works.