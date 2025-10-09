### **Front-End Technical Plan & Architecture: Artemis Post Generator**

*   **Version:** 1.0
*   **Date:** October 26, 2023
*   **Purpose:** To provide a complete architectural plan and implementation roadmap for the React front-end, ensuring adherence to modern best practices, scalability, and a world-class developer experience.

#### **1. Core Principles & Philosophy**

The front-end architecture will be guided by the principles you specified:

*   **Separation of Concerns:** A clear distinction will be maintained between UI components (the "what"), state management (the "data"), and API services (the "how").
*   **Modularity (Feature-Sliced Design):** The application will be organized by features (e.g., `authentication`, `projects`, `post-generation`), not by file types. This makes the codebase easier to navigate, test, and scale.
*   **Component-Driven Development:** We will build a library of small, reusable, and independent UI components first, then compose them into larger features.
*   **KISS (Keep It Simple, Stupid):** We will avoid premature optimization and unnecessary complexity. We will choose the simplest, most robust solution for the problem at hand.
*   **SOLID:** The principles of object-oriented design will be applied to our component and state management architecture to ensure flexibility and maintainability.

---

#### **2. Core Technology Stack**

This stack is chosen for its performance, strong typing, and excellent developer experience.

| Category | Technology | Rationale |
| :--- | :--- | :--- |
| **Framework** | **React 18** | The industry-standard for building dynamic, component-based user interfaces. |
| **Build Tool** | **Vite** | Offers a significantly faster development experience (near-instant hot module replacement) compared to Create React App. |
| **Language** | **TypeScript** | Enforces type safety, which drastically reduces runtime errors, improves code quality, and enables better developer tooling. |
| **Styling** | **SASS (SCSS)** | As requested. Provides variables, nesting, and mixins for writing powerful, organized, and maintainable CSS. |
| **Testing** | **Vitest & React Testing Library** | Vitest is a fast, Vite-native testing framework. React Testing Library encourages best practices for testing user interactions. |
| **UI Primitives**| **Headless UI / Radix UI** | These libraries provide unstyled, accessible, and fully-functional UI components (modals, dropdowns, etc.), allowing us to apply our unique design system on top without reinventing core accessibility logic. |

---

#### **3. Directory Structure (Feature-Sliced)**

A well-organized `src/` directory is the foundation of a maintainable application.

```
/src
├── assets/                # Static assets like images, fonts
├── components/            # Shared, reusable UI components (the "Lego bricks")
│   ├── common/            # General components (Button, Input, Modal, Spinner)
│   └── layout/            # Structural components (Navbar, Sidebar, PageWrapper)
├── config/                # App-wide configuration (API base URLs, constants)
├── features/              # The core of our app, organized by domain
│   ├── authentication/    # Login, registration, auth hooks, API calls
│   ├── projects/          # Project list, creation, project dashboard
│   ├── sources/           # File upload zone, source list, parsing status
│   └── post-generation/   # The generation wizard, post review screen
├── hooks/                 # Custom, shared React hooks (e.g., useDebounce)
├── lib/                   # External library configurations (e.g., axios instance)
├── pages/                 # Top-level page components that compose features
├── services/              # API layer, handles all communication with the backend
├── state/                 # Global state management (Zustand stores)
├── styles/                # Global SASS files (variables, resets, mixins)
└── utils/                 # Shared utility functions (e.g., formatDate)
```

---

#### **4. State Management Strategy**

We will use a modern, dual-pronged approach to state management, which is a strong separation of concerns.

*   **Server State & Cache:** **TanStack Query (formerly React Query)**
    *   **Purpose:** To manage all data that comes from our backend API. This is not just a data-fetching library; it's a powerful **server-state cache**.
    *   **Why:** It automatically handles caching, background refetching, loading/error states, and request deduplication. This eliminates tonnes of complex and error-prone boilerplate code, making the app faster and more resilient.
*   **Global UI State:** **Zustand**
    *   **Purpose:** To manage a small amount of global client-side state that affects the entire UI.
    *   **Examples:** The current user's authentication status, the active project ID, the state of a global notification system.
    *   **Why:** Zustand is incredibly simple, lightweight, and unopinionated. It avoids the heavy boilerplate of Redux while providing a robust solution for the few pieces of state that truly need to be global.

---

#### **5. API Integration Strategy**

*   **API Client:** We will create a single, configured **Axios** instance in `src/lib/axios.ts`.
*   **Responsibilities of the Client:**
    1.  **Base URL:** Automatically prepends the API base URL to all requests.
    2.  **Authentication:** Includes an interceptor that automatically attaches the user's JWT access token to the headers of every authenticated request.
    3.  **Token Refresh Logic:** Includes logic to handle expired access tokens by silently using the refresh token to get a new one, providing a seamless user experience.
*   **Service Layer:** All API calls will be defined in the `src/services/` directory, organized by resource (e.g., `projectService.ts`, `authService.ts`). These services will use the configured Axios client. Components will **never** make direct API calls; they will use functions from the service layer.

---

#### **6. Styling Architecture (SASS)**

We will use a structured and modular approach to SASS to keep our styles clean and scalable.

*   **File Structure within `src/styles/`:**
    *   `_variables.scss`: Colors, fonts, spacing units (8pt grid).
    *   `_mixins.scss`: Reusable style blocks.
    *   `_reset.scss`: A modern CSS reset to ensure browser consistency.
    *   `main.scss`: Imports all of the above to create the global stylesheet.
*   **Component-Level Styles:** Each component will have its own co-located SASS module (e.g., `Button.scss`). This keeps styles scoped to the component and prevents unintended side effects.

---

#### **7. Implementation Roadmap (First 3 Sprints)**

This roadmap breaks down the front-end build into logical, achievable sprints.

**Sprint 1: The Foundation & Authentication (1-2 weeks)**

*   **Goal:** A user can log in and see a placeholder dashboard.
*   **Tasks:**
    1.  Scaffold the React + Vite + TypeScript project.
    2.  Implement the core directory structure.
    3.  Set up the global SASS architecture.
    4.  Build the core layout components (`Navbar`, `PageWrapper`).
    5.  Build the `authentication` feature, including Login and Registration pages.
    6.  Configure the Axios client with JWT handling.
    7.  Set up TanStack Query and a Zustand store for auth state.

**Sprint 2: The Project Workspace (1-2 weeks)**

*   **Goal:** A user can create and view projects, and the source upload functionality is in place.
*   **Tasks:**
    1.  Build the "empty state" project dashboard.
    2.  Implement the `Project Creation` modal and API integration.
    3.  Build the main `Project Dashboard` view.
    4.  Build the `sources` feature, including the `FileUploadZone` component.
    5.  Implement the asynchronous file upload and polling logic to display parsing status in real-time.

**Sprint 3: The Magic Moment - First Generation (2 weeks)**

*   **Goal:** The user can successfully generate their first post.
*   **Tasks:**
    1.  Build the `post-generation` feature, including the multi-step `GenerationWizard` component.
    2.  Integrate with the backend `/generate` endpoint.
    3.  Implement the asynchronous job tracking UI on the `Posts` page, mirroring the source parsing UX.
    4.  Build the `Post Review` page to display the final Markdown content.
    5.  Implement the "Copy to Clipboard" functionality.

This plan provides a complete, professional blueprint for building the Artemis Post Generator's front-end. It establishes best practices from day one, ensuring the final product is as well-engineered on the inside as it is beautiful and intuitive on the outside.

You have the green light to begin development.