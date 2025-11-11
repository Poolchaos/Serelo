/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { useAccessibility, useFocusManagement } from '../hooks/useAccessibility';

export interface AccessibleModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  closeOnEscape?: boolean;
  initialFocus?: React.RefObject<HTMLElement>;
}

export const AccessibleModal: React.FC<AccessibleModalProps> = ({
  isOpen,
  onClose,
  title,
  children,
  size = 'md',
  closeOnEscape = true,
  initialFocus,
}) => {
  const modalRef = useRef<HTMLDivElement>(null);
  const { announce, trapFocus } = useAccessibility();
  const { saveFocus, restoreFocus, focusFirst } = useFocusManagement();

  const sizeClasses = {
    sm: 'max-w-md',
    md: 'max-w-lg',
    lg: 'max-w-2xl',
    xl: 'max-w-4xl',
  };

  useEffect(() => {
    if (isOpen) {
      // Save current focus before opening modal
      saveFocus();

      // Announce modal opening
      announce({
        message: `${title} dialog opened`,
        priority: 'polite',
      });

      // Focus management
      const timer = setTimeout(() => {
        if (modalRef.current) {
          if (initialFocus?.current) {
            initialFocus.current.focus();
          } else {
            focusFirst(modalRef.current);
          }
        }
      }, 100);

      // Set up focus trap
      let cleanupFocusTrap: (() => void) | undefined;
      if (modalRef.current) {
        cleanupFocusTrap = trapFocus(modalRef.current);
      }

      // Handle escape key
      const handleEscape = (event: KeyboardEvent) => {
        if (closeOnEscape && event.key === 'Escape') {
          onClose();
        }
      };

      document.addEventListener('keydown', handleEscape);

      return () => {
        clearTimeout(timer);
        document.removeEventListener('keydown', handleEscape);
        if (cleanupFocusTrap) {
          cleanupFocusTrap();
        }
      };
    } else {
      // Restore focus when modal closes
      restoreFocus();
    }
  }, [isOpen, onClose, closeOnEscape, title, announce, saveFocus, restoreFocus, focusFirst, trapFocus, initialFocus]);

  // Background clicks should NOT close modal (per core_rules.md modal standards)
  const handleOverlayClick = (event: React.MouseEvent) => {
    // Intentionally do nothing - modals only close via ESC or close button
    event.stopPropagation();
  };

  if (!isOpen) {
    return null;
  }

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      aria-modal="true"
      role="dialog"
      aria-labelledby="modal-title"
    >
      {/* Overlay */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={handleOverlayClick}
        aria-hidden="true"
      />

      {/* Modal */}
      <div
        ref={modalRef}
        className={`
          relative bg-white rounded-lg shadow-xl max-h-[90vh] overflow-hidden
          ${sizeClasses[size]} w-full mx-4
        `}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          <h2 id="modal-title" className="text-lg font-semibold text-gray-900">
            {title}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="
              p-2 text-gray-400 hover:text-gray-600 focus:outline-none
              focus:ring-2 focus:ring-blue-500 rounded-md
            "
            aria-label={`Close ${title} dialog`}
            data-close
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="p-4 overflow-y-auto max-h-[calc(90vh-8rem)]">
          {children}
        </div>
      </div>
    </div>,
    document.body
  );
};

export interface AccessibleDropdownProps {
  trigger: React.ReactNode;
  children: React.ReactNode;
  isOpen: boolean;
  onToggle: () => void;
  onClose: () => void;
  placement?: 'bottom-start' | 'bottom-end' | 'top-start' | 'top-end';
  label?: string;
}

export const AccessibleDropdown: React.FC<AccessibleDropdownProps> = ({
  trigger,
  children,
  isOpen,
  onToggle,
  onClose,
  placement = 'bottom-start',
  label,
}) => {
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const { announce, trapFocus } = useAccessibility();

  const placementClasses = {
    'bottom-start': 'top-full left-0 mt-1',
    'bottom-end': 'top-full right-0 mt-1',
    'top-start': 'bottom-full left-0 mb-1',
    'top-end': 'bottom-full right-0 mb-1',
  };

  useEffect(() => {
    if (isOpen) {
      announce({
        message: `${label || 'Menu'} expanded`,
        priority: 'polite',
      });

      // Focus first menu item
      const timer = setTimeout(() => {
        if (menuRef.current) {
          const firstItem = menuRef.current.querySelector(
            '[role="menuitem"], button, a'
          ) as HTMLElement;
          if (firstItem) {
            firstItem.focus();
          }
        }
      }, 100);

      // Set up focus trap
      let cleanupFocusTrap: (() => void) | undefined;
      if (menuRef.current) {
        cleanupFocusTrap = trapFocus(menuRef.current);
      }

      // Handle clicks outside
      const handleClickOutside = (event: MouseEvent) => {
        if (
          menuRef.current &&
          triggerRef.current &&
          !menuRef.current.contains(event.target as Node) &&
          !triggerRef.current.contains(event.target as Node)
        ) {
          onClose();
        }
      };

      // Handle escape key
      const handleEscape = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          onClose();
          triggerRef.current?.focus();
        }
      };

      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleEscape);

      return () => {
        clearTimeout(timer);
        document.removeEventListener('mousedown', handleClickOutside);
        document.removeEventListener('keydown', handleEscape);
        if (cleanupFocusTrap) {
          cleanupFocusTrap();
        }
      };
    }
  }, [isOpen, onClose, label, announce, trapFocus]);

  return (
    <div className="relative">
      {/* Trigger */}
      <button
        ref={triggerRef}
        type="button"
        onClick={onToggle}
        aria-expanded={isOpen}
        aria-haspopup="true"
        aria-label={label}
        className="
          inline-flex items-center justify-center
          focus:outline-none focus:ring-2 focus:ring-blue-500 rounded-md
        "
      >
        {trigger}
      </button>

      {/* Menu */}
      {isOpen && (
        <div
          ref={menuRef}
          role="menu"
          aria-label={label}
          className={`
            absolute z-10 bg-white border border-gray-200 rounded-md shadow-lg
            ${placementClasses[placement]}
          `}
        >
          {children}
        </div>
      )}
    </div>
  );
};

export interface AccessibleMenuItemProps {
  children: React.ReactNode;
  onClick?: () => void;
  href?: string;
  disabled?: boolean;
  className?: string;
}

export const AccessibleMenuItem: React.FC<AccessibleMenuItemProps> = ({
  children,
  onClick,
  href,
  disabled,
  className = '',
}) => {
  const Component = href ? 'a' : 'button';

  const props = {
    role: 'menuitem',
    className: `
      block w-full text-left px-4 py-2 text-sm text-gray-700
      hover:bg-gray-100 focus:bg-gray-100 focus:outline-none
      disabled:opacity-50 disabled:cursor-not-allowed
      ${className}
    `,
    ...(href ? { href } : { type: 'button' as const }),
    ...(onClick ? { onClick } : {}),
    ...(disabled ? { disabled, 'aria-disabled': true } : {}),
  };

  return <Component {...props}>{children}</Component>;
};

export interface AccessibleTabsProps {
  tabs: { id: string; label: string; content: React.ReactNode; disabled?: boolean }[];
  activeTab: string;
  onTabChange: (tabId: string) => void;
  orientation?: 'horizontal' | 'vertical';
}

export const AccessibleTabs: React.FC<AccessibleTabsProps> = ({
  tabs,
  activeTab,
  onTabChange,
  orientation = 'horizontal',
}) => {
  const { announce } = useAccessibility();

  const handleTabClick = (tabId: string) => {
    onTabChange(tabId);
    const tab = tabs.find(t => t.id === tabId);
    if (tab) {
      announce({
        message: `${tab.label} tab selected`,
        priority: 'polite',
      });
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent, tabId: string) => {
    const currentIndex = tabs.findIndex(tab => tab.id === tabId);
    let newIndex = currentIndex;

    switch (event.key) {
      case 'ArrowRight':
      case 'ArrowDown':
        event.preventDefault();
        newIndex = (currentIndex + 1) % tabs.length;
        break;
      case 'ArrowLeft':
      case 'ArrowUp':
        event.preventDefault();
        newIndex = currentIndex === 0 ? tabs.length - 1 : currentIndex - 1;
        break;
      case 'Home':
        event.preventDefault();
        newIndex = 0;
        break;
      case 'End':
        event.preventDefault();
        newIndex = tabs.length - 1;
        break;
      default:
        return;
    }

    // Skip disabled tabs
    while (tabs[newIndex]?.disabled && newIndex !== currentIndex) {
      newIndex = (newIndex + 1) % tabs.length;
    }

    if (!tabs[newIndex]?.disabled) {
      onTabChange(tabs[newIndex].id);
    }
  };

  const activeTabContent = tabs.find(tab => tab.id === activeTab)?.content;

  return (
    <div className={`${orientation === 'vertical' ? 'flex' : ''}`}>
      {/* Tab List */}
      <div
        role="tablist"
        aria-orientation={orientation}
        className={`
          ${orientation === 'horizontal'
            ? 'flex space-x-1 border-b border-gray-200'
            : 'flex flex-col space-y-1 border-r border-gray-200 pr-4 mr-4'
          }
        `}
      >
        {tabs.map((tab) => (
          <button
            key={tab.id}
            role="tab"
            type="button"
            aria-selected={activeTab === tab.id}
            aria-controls={`panel-${tab.id}`}
            id={`tab-${tab.id}`}
            disabled={tab.disabled}
            onClick={() => handleTabClick(tab.id)}
            onKeyDown={(e) => handleKeyDown(e, tab.id)}
            className={`
              px-4 py-2 text-sm font-medium rounded-t-md
              focus:outline-none focus:ring-2 focus:ring-blue-500
              disabled:opacity-50 disabled:cursor-not-allowed
              ${activeTab === tab.id
                ? 'bg-white text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }
            `}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Panel */}
      <div
        role="tabpanel"
        id={`panel-${activeTab}`}
        aria-labelledby={`tab-${activeTab}`}
        className={`
          ${orientation === 'horizontal' ? 'mt-4' : 'flex-1'}
        `}
      >
        {activeTabContent}
      </div>
    </div>
  );
};