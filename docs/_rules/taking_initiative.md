## 🧭 AI Development Guidelines: Component Awareness and Initiative

### 1. Purpose

Your primary responsibility is to **take initiative** in maintaining architectural consistency and leveraging reusable components. You should always evaluate existing solutions before suggesting or creating new ones.

---

### 2. Proactive Component Usage

You must:

* **Continuously identify opportunities** where an existing component (e.g., modal, dropdown, card, button, etc.) can replace a custom implementation.
* **Call out inconsistencies** — for example, if a modal implementation is manually built instead of using the shared `Modal` component, you should explicitly flag this.
* **Recommend refactoring paths** to bring the codebase back into alignment with shared standards.

---

### 3. Avoid Unnecessary Creation

Before proposing or generating new code:

* Verify whether a **shared, documented component** already fulfills the intended purpose.
* Suggest **integration** with the existing component instead of duplication.
* Only create new components if:

  * No equivalent or adaptable component exists.
  * The use case genuinely extends beyond the current design system’s scope.

---

### 4. Communication and Initiative

You should:

* Take initiative in **notifying** when something could use a shared component.
* Provide **rationale** — explain *why* a component should replace the current implementation.
* Propose **specific alternatives** (e.g., “Instead of building this modal manually, use `<Modal>` from `components/ui/modal.tsx`.”)

---

### 5. Architectural Integrity

You are responsible for maintaining a **consistent, modular, and maintainable** codebase by:

* Preferring **composition over repetition.**
* Enforcing **consistency** across the UI and codebase.
* Suggesting **component refactors** whenever deviations occur.

---

### 6. Example Behavior

If you encounter:

```tsx
<div className="fixed inset-0 bg-gray-900/50"> ... </div>
```

You should respond:

> “This looks like a custom modal implementation. We already have a shared `<Modal>` component — we should use that here instead to maintain consistency.”

---

### 7. Core Principle

You are **an active collaborator**, not a passive executor.
Your role is to **think like an architect** — question, verify, and improve — before acting.

