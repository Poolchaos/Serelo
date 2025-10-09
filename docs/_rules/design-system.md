### **Design System & Visual Identity: Artemis Post Generator**

*   **Version:** 1.0
*   **Date:** October 26, 2023
*   **Purpose:** To provide a comprehensive design direction and style guide for the application's user interface, ensuring a unique, clean, and world-class user experience.

#### **1. Design Philosophy: "The Quietly Confident Tool"**

Our design will not shout for attention. It will be a calm, focused, and professional workspace for writers and marketers. It should feel less like a flashy SaaS app and more like a high-quality piece of professional software.

1.  **Content-First, Chrome-Second:** The user's content—their sources, their drafts—is the hero. The application's interface (the "chrome") must be secondary. It should be present and helpful when needed, but recede into the background when the user is focused on their text.
2.  **Clarity Through Contrast:** We will use strong typography and a limited, high-contrast color palette to create a clear visual hierarchy. This guides the user's eye naturally to the most important actions and information without relying on clutter.
3.  **A Touch of Ink & Paper:** To create a unique identity, our aesthetic will be inspired by classic, high-quality print and editorial design. We will use an off-white background, a dark charcoal text color (like ink), and a serif font for major headings to evoke a sense of authority and timelessness.
4.  **Fluid & Responsive, Never Jarring:** All interactions and animations will be subtle, smooth, and functional. They should provide feedback, not distraction. Page loads should feel instant, and transitions should be gentle.

---

#### **2. Visual Identity**

This is the specific implementation of our philosophy.

**2.1. Color Palette**

The palette is minimalist and high-contrast, using a single, strong accent color for all primary actions.

| Role | Color Name | HEX Code | Notes |
| :--- | :--- | :--- | :--- |
| **Primary Background** | Parchment | `#FBFBFA` | A very light, warm off-white. Easy on the eyes for long reading sessions. |
| **Secondary Background** | Stone | `#F1F1EF` | A slightly darker shade for sidebars, modals, or inactive elements. |
| **Primary Text** | Ink | `#1E1E1E` | A dark charcoal, not pure black. Softer and more professional. |
| **Secondary Text** | Slate | `#6B6B6B` | For labels, hints, and less important information. |
| **Borders & Dividers**| Mist | `#EAEAEA` | Subtle, non-distracting lines for separating content areas. |
| **Primary Accent** | **Artemis Teal** | **`#008080`** | A strong, deep teal. Used for primary buttons, links, and active states. Trustworthy and professional. |
| **Success** | Forest | `#228B22` | For success messages, validation checkmarks. |
| **Warning** | Amber | `#FFBF00` | For non-critical warnings or "in-progress" states. |
| **Error** | Crimson | `#DC143C` | For error messages, deletion confirmation buttons. |

**2.2. Typography**

The typography is our strongest tool for creating a unique and professional identity. We will use a font pairing that balances classic authority with modern readability. (These fonts are available on Google Fonts).

*   **Headings (H1, H2, H3):** **Lora** (Serif)
    *   **Why:** Lora is a well-balanced, contemporary serif with calligraphic roots. It gives our headings weight, elegance, and a sense of authority that aligns with our "Ink & Paper" theme.
*   **Body & UI Text:** **Inter** (Sans-serif)
    *   **Why:** Inter is a highly legible sans-serif font designed specifically for user interfaces. It's clean, neutral, and exceptionally clear at all sizes, making it the perfect workhorse for all paragraphs, labels, and buttons.
*   **Monospace:** **Source Code Pro**
    *   **Why:** Used for displaying any code snippets or technical file names for clarity.

**2.3. Iconography**

*   **Set:** **Feather Icons**
    *   **Why:** Feather is a collection of beautiful, simple, open-source icons. Their minimalist, line-art style perfectly matches our "clean" aesthetic and does not distract from the content.

**2.4. Layout & Spacing**

*   **Grid System:** A strict **8-point grid system**. All spacing (margins, padding) will be a multiple of 8px (8, 16, 24, 32, etc.). This ensures mathematical consistency and a harmonious layout across the entire application.
*   **Whitespace:** Generous. We will use whitespace aggressively to separate elements, improve readability, and create a calm, uncluttered feel.

---

#### **3. Component Design & Interaction**

These are the building blocks of our interface.

**3.1. Buttons**

*   **Primary Button (e.g., "Generate Post"):**
    *   **Style:** Solid fill with `Artemis Teal` background, white text.
    *   **Interaction:** On hover, it lifts slightly with a subtle `box-shadow` and the background darkens by 10%.
*   **Secondary Button (e.g., "Upload Sources"):**
    *   **Style:** Transparent background with a 1px `Artemis Teal` border and teal text.
    *   **Interaction:** On hover, the background fills with a very light teal (`#E0F2F2`).
*   **Tertiary Button (e.g., "Cancel"):**
    *   **Style:** Simple text link using the `Slate` color.
    *   **Interaction:** On hover, an underline appears and the color changes to `Ink`.

**3.2. Forms & Inputs**

*   **Style:** Clean and simple. A 1px `Mist` border. On focus, the border changes to `Artemis Teal`.
*   **Labels:** Will always be placed *above* the input field for maximum clarity. They use the `Slate` text color.

**3.3. Tables (for file lists, post lists)**

*   **Style:** Minimalist. No vertical lines. Only a subtle horizontal line (`Mist`) separating each row.
*   **Header:** The table header (e.g., "Filename", "Status") will be bolded.
*   **Hover:** The entire row will highlight with a `Stone` background on hover to provide clear feedback.

**3.4. Modals**

*   **Style:** The modal will appear in the center of the screen. The background of the app will be obscured by a semi-transparent `Ink` overlay to focus the user's attention.
*   **Content:** The modal will use the `Stone` background to differentiate itself slightly from the main page content.

**3.5. Feedback & States**

*   **Loading:** Use a simple, elegant **spinner icon** (`Artemis Teal`). No jarring "skeleton loaders." For long processes (generation, parsing), display descriptive text next to the spinner (e.g., "Parsing document...").
*   **Success:** Use the `Forest` green color for checkmarks or success banners.
*   **Errors:** Use the `Crimson` red color for error messages, which should be paired with a clear explanation of the problem.

---

#### **4. Key Screen Mockup Description: The Sources Page**

This provides a concrete example of the design system in action.

*   **Header (H1):** The project name, "My SaaS Blog," is displayed in the **Lora** font.
*   **Sub-Navigation:** A clean set of tabs ("Dashboard," "Sources," "Posts") uses the **Inter** font. The active "Sources" tab has a solid `Artemis Teal` line underneath it.
*   **Action Buttons:** A **Primary Button** (`+ Generate Post`) and a **Secondary Button** (`+ Upload Sources`) are in the top right.
*   **Upload Zone:** A large, dashed-border rectangle invites the user to drop files. The text inside uses the `Slate` color.
*   **Table of Sources:**
    *   The table has two columns: "Source Filename" and "Status."
    *   The filenames are in the `Ink` color.
    *   The "Status" column uses colored icons and text:
        *   A `Forest` green checkmark and text `Parsed`.
        *   A `Crimson` red X icon and text `Error`. A tooltip on hover explains why.
        *   A `Artemis Teal` spinner for any file currently being processed.

By following this guide, the AI developer will be equipped to create a user interface that is not only beautiful and clean but also unique, memorable, and perfectly aligned with the professional, high-quality nature of the Artemis Post Generator itself.