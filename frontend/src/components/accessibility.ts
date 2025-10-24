/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

// Accessibility Components and Hooks
export {
  useAccessibility,
  useKeyboardNavigation,
  useAriaAttributes,
  useFocusManagement,
} from '../hooks/useAccessibility';

export {
  AccessibleInput,
  AccessibleTextarea,
  AccessibleSelect,
  AccessibleCheckbox,
  AccessibleRadioGroup,
} from './AccessibleForm';

export {
  AccessibleButton,
  AccessibleIconButton,
  AccessibleBreadcrumbs,
  AccessiblePagination,
  AccessibleSkipLink,
} from './AccessibleButton';

export {
  AccessibleModal,
  AccessibleDropdown,
  AccessibleMenuItem,
  AccessibleTabs,
} from './AccessibleModal';

export {
  AppLayout,
  PageHeader,
  StatusMessage,
} from './AppLayout';

export { accessibilityService } from '../services/accessibilityService';