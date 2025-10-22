/**
 * Main Application Layout Component
 * Provides consistent layout structure with header, breadcrumbs, and content area
 */
import { ReactNode } from 'react';
import { Header } from './Header';
import { Footer } from './Footer';
import { Breadcrumb } from '../common/Breadcrumb';
import { BackToTopButton } from '../common/BackToTopButton';

interface LayoutProps {
  children: ReactNode;
  className?: string;
  showBreadcrumbs?: boolean;
  customBreadcrumbs?: Array<{
    label: string;
    path?: string;
    current?: boolean;
  }>;
}

export function Layout({
  children,
  className = '',
  showBreadcrumbs = true,
  customBreadcrumbs
}: LayoutProps) {
  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      {showBreadcrumbs && (
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <Breadcrumb customItems={customBreadcrumbs} />
        </div>
      )}

      <main className={`max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 ${showBreadcrumbs ? 'pb-8' : 'py-8'} ${className}`}>
        {children}
      </main>

      <Footer />

      <BackToTopButton />
    </div>
  );
}