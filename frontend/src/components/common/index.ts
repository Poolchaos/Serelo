/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Common Components Index
 *
 * Centralized exports for standardized UI components.
 * Part of the UI/UX standardization initiative (Phase 1-2).
 */

// Card Component System
export {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
  type CardVariant,
  type CardPadding,
  type CardProps,
  type CardHeaderProps,
  type CardTitleProps,
  type CardDescriptionProps,
  type CardContentProps,
  type CardFooterProps
} from './Card';

// Banner/Alert Component
export {
  Banner,
  type BannerVariant,
  type BannerProps
} from './Banner';

// Form Field Component
export {
  FormField,
  type FormFieldType,
  type FormFieldOption,
  type FormFieldProps
} from './FormField';

// Existing Common Components
export { Modal, type ModalSize } from './Modal';
export { GenerationLoader } from './GenerationLoader';
export { UpgradePrompt } from './UpgradePrompt';
export { default as ConfirmDialog } from './ConfirmDialog';
export { ScrollToTop } from './ScrollToTop';
export { BackToTopButton } from './BackToTopButton';
export { Breadcrumb } from './Breadcrumb';
export { GradientBackground } from './GradientBackground';
export { ErrorBoundary } from './ErrorBoundary';
export { UsageGate } from './UsageGate';

// Skeleton Loaders
export {
  Skeleton,
  SkeletonText,
  SkeletonCard,
  SkeletonAvatar,
  SkeletonStatCard,
  SkeletonListItem,
  SkeletonTableRow,
  SkeletonChart,
  SkeletonButton,
  SkeletonProjectCard
} from './Skeleton';

// Cookie Consent
export { CookieConsentBanner } from './CookieConsentBanner';

// Theme Toggle
export { ThemeToggle } from './ThemeToggle';
