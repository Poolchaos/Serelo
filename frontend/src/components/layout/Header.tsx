/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Main application header with user context and plan information
 * Displays usage limits, upgrade prompts, and navigation
 */
import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { useUserPlan } from '../../hooks/useUserPlan';
import { siteConfig } from '../../config/site';
import { trackNavigation } from '../../services/analyticsService';
import OrganizationSwitcher from '../organizations/OrganizationSwitcher';

interface HeaderProps {
  className?: string;
}

export function Header({ className = '' }: HeaderProps) {
  const { user, logout, isAuthenticated } = useAuth();
  const {
    usage,
    subscription,
    getUsageWarningMessage,
    shouldShowUpgradePrompt,
    getUpgradeRecommendation
  } = useUserPlan();
  const location = useLocation();
  const navigate = useNavigate();

  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMoreMenu, setShowMoreMenu] = useState(false);
  const [showUpgradePrompt, setShowUpgradePrompt] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  if (!isAuthenticated || !user) {
    return null;
  }

  const warningMessage = getUsageWarningMessage();
  const shouldPromptUpgrade = shouldShowUpgradePrompt();
  const upgradeRecommendation = getUpgradeRecommendation();

  const getUsageColor = () => {
    if (!usage) return 'text-gray-600';

    if (usage.usage_percentage >= 90) return 'text-red-600';
    if (usage.usage_percentage >= 75) return 'text-orange-600';
    if (usage.usage_percentage >= 50) return 'text-yellow-600';
    return 'text-green-600';
  };

  const formatPlanName = (planType: string | undefined) => {
    if (!planType) return 'Free';
    return planType.charAt(0).toUpperCase() + planType.slice(1);
  };

  const isActivePath = (path: string) => {
    return location.pathname === path || location.pathname.startsWith(path + '/');
  };

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', primary: true },
    { path: '/projects', label: 'Projects', primary: true },
    { path: '/templates', label: 'Templates', primary: false },
    { path: '/prompt-templates', label: 'Prompt Templates', primary: false },
    { path: '/calendar', label: 'Calendar', primary: false },
    { path: '/social-accounts', label: 'Social Accounts', primary: false },
    { path: '/wordpress-connections', label: 'WordPress', primary: false },
    { path: '/billing', label: 'Billing', primary: true },
  ];

  const primaryNavItems = navItems.filter(item => item.primary);
  const secondaryNavItems = navItems.filter(item => !item.primary);

  return (
    <header className={`bg-white border-b border-gray-200 shadow-sm ${className}`}>
      <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo and Navigation */}
          <div className="flex items-center min-w-0 flex-1">
            <div className="flex-shrink-0">
              <Link to="/dashboard" className="flex flex-col">
                <span className="text-base font-bold text-gray-900 leading-tight">{siteConfig.companyName}</span>
                <span className="text-xs text-blue-600 font-medium leading-tight">{siteConfig.productName}</span>
              </Link>
            </div>

            {/* Organization Switcher */}
            <div className="hidden lg:block ml-4 xl:ml-8">
              <OrganizationSwitcher />
            </div>

            {/* Desktop Navigation - Only visible on large screens */}
            <nav className="hidden lg:ml-8 lg:flex lg:space-x-6">
              {primaryNavItems.map((item) => (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`px-3 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
                    isActivePath(item.path)
                      ? 'text-blue-600 border-b-2 border-blue-600'
                      : 'text-gray-700 hover:text-gray-900'
                  }`}
                  onClick={() => {
                    trackNavigation.headerNavClick(item.path, item.label);
                  }}
                >
                  {item.label}
                </Link>
              ))}

              {/* More dropdown for secondary items */}
              {secondaryNavItems.length > 0 && (
                <div className="relative">
                  <button
                    onClick={() => setShowMoreMenu(prev => !prev)}
                    className="px-3 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 transition-colors flex items-center space-x-1"
                  >
                    <span>More</span>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                    </svg>
                  </button>

                  {showMoreMenu && (
                    <div className="absolute right-0 mt-2 w-56 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-50">
                      {secondaryNavItems.map((item) => (
                        <Link
                          key={item.path}
                          to={item.path}
                          className={`block px-4 py-2 text-sm transition-colors ${
                            isActivePath(item.path)
                              ? 'bg-blue-50 text-blue-600 font-medium'
                              : 'text-gray-700 hover:bg-gray-50'
                          }`}
                          onClick={() => {
                            setShowMoreMenu(false);
                            trackNavigation.headerNavClick(item.path, item.label);
                          }}
                        >
                          {item.label}
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </nav>

            {/* Mobile/Tablet menu button - visible below lg */}
            <div className="lg:hidden ml-auto">
              <button
                onClick={() => setShowMobileMenu(!showMobileMenu)}
                className="p-2 text-gray-600 hover:text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 rounded-md"
              >
                <svg
                  className="h-6 w-6"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d={showMobileMenu ? "M6 18L18 6M6 6l12 12" : "M4 6h16M4 12h16M4 18h16"}
                  />
                </svg>
              </button>
            </div>
          </div>

          {/* Usage Display and User Menu */}
          <div className="flex items-center space-x-2 sm:space-x-3 xl:space-x-4 flex-shrink-0">
            {/* Usage Indicator */}
            {usage && (
              <div className="hidden sm:flex items-center space-x-2">
                <div className="text-sm text-gray-600">
                  <span className={getUsageColor()}>
                    {usage.words_used.toLocaleString()}/{usage.words_limit === -1 ? '∞' : usage.words_limit.toLocaleString()}
                  </span>
                  <span className="text-gray-400 ml-1">characters</span>
                </div>

                {/* Usage Bar */}
                <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className={`h-full transition-all duration-300 ${
                      usage.usage_percentage >= 90 ? 'bg-red-500' :
                      usage.usage_percentage >= 75 ? 'bg-orange-500' :
                      usage.usage_percentage >= 50 ? 'bg-yellow-500' :
                      'bg-green-500'
                    }`}
                    style={{ width: `${Math.min(usage.usage_percentage, 100)}%` }}
                  />
                </div>
              </div>
            )}

            {/* Upgrade Button */}
            {shouldPromptUpgrade && (
              <Link
                to="/billing"
                className="hidden sm:block bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-3 py-1.5 rounded-md transition-colors duration-200 whitespace-nowrap"
              >
                Upgrade
              </Link>
            )}

            {/* User Menu */}
            <div className="relative flex-shrink-0">
              <button
                data-testid="user-menu"
                onClick={() => setShowUserMenu(!showUserMenu)}
                className="flex items-center space-x-2 text-sm text-gray-700 hover:text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 rounded-md px-2 py-1"
              >
                {/* Hide user name on smaller screens */}
                <div className="hidden xl:flex flex-col items-end">
                  <span className="font-medium">{user.first_name} {user.last_name}</span>
                  {subscription && (
                    <span className="text-xs text-gray-500 capitalize">
                      {formatPlanName(subscription.plan_type)} Plan
                    </span>
                  )}
                </div>
                <div className="user-avatar w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center text-white font-medium">
                  {user.first_name?.charAt(0) || 'U'}{user.last_name?.charAt(0) || ''}
                </div>
              </button>

              {/* User Menu Dropdown */}
              {showUserMenu && (
                <div className="absolute right-0 mt-2 w-56 bg-white border border-gray-200 rounded-md shadow-lg z-50">
                  <div className="py-1">
                    {/* User Info */}
                    <div className="px-4 py-2 border-b border-gray-100">
                      <p
                        className="text-sm font-medium text-gray-900 truncate"
                        title={user.email}
                      >
                        {user.email}
                      </p>
                      {subscription && (
                        <p className="text-sm text-gray-500 capitalize">
                          {formatPlanName(subscription.plan_type)} Plan
                        </p>
                      )}
                    </div>

                    {/* Usage Info on Mobile */}
                    {usage && (
                      <div className="px-4 py-2 border-b border-gray-100 sm:hidden">
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-gray-600">Usage</span>
                          <span className={`text-sm ${getUsageColor()}`}>
                            {usage.words_used.toLocaleString()}/{usage.words_limit === -1 ? '∞' : usage.words_limit.toLocaleString()} characters
                          </span>
                        </div>
                        <div className="mt-1 w-full h-2 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${
                              usage.usage_percentage >= 90 ? 'bg-red-500' :
                              usage.usage_percentage >= 75 ? 'bg-orange-500' :
                              usage.usage_percentage >= 50 ? 'bg-yellow-500' :
                              'bg-green-500'
                            }`}
                            style={{ width: `${Math.min(usage.usage_percentage, 100)}%` }}
                          />
                        </div>
                      </div>
                    )}

                    {/* Menu Items */}
                    <Link
                      to="/profile"
                      className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                      onClick={() => setShowUserMenu(false)}
                    >
                      Profile Settings
                    </Link>
                    <Link
                      to="/social-accounts"
                      className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                      onClick={() => setShowUserMenu(false)}
                    >
                      Social Accounts
                    </Link>
                    <Link
                      to="/billing"
                      className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                      onClick={() => setShowUserMenu(false)}
                    >
                      Billing & Usage
                    </Link>
                    <button
                      data-testid="logout-button"
                      onClick={handleLogout}
                      className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                    >
                      Sign Out
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Mobile/Tablet Navigation Menu */}
        {showMobileMenu && (
          <div className="lg:hidden border-t border-gray-200 relative z-[60]">
            {/* Organization Switcher - Mobile/Tablet */}
            <div className="px-4 py-3 border-b border-gray-200 lg:hidden">
              <OrganizationSwitcher />
            </div>

            <nav className="px-4 py-2 space-y-1">
              {navItems.map((item) => (
                <Link
                  key={item.path}
                  to={item.path}
                  onClick={() => setShowMobileMenu(false)}
                  className={`block px-3 py-2 text-base font-medium rounded-md transition-colors ${
                    isActivePath(item.path)
                      ? 'text-blue-600 bg-blue-50'
                      : 'text-gray-700 hover:text-gray-900 hover:bg-gray-50'
                  }`}
                >
                  {item.label}
                </Link>
              ))}
            </nav>
          </div>
        )}

        {/* Usage Warning Banner */}
        {warningMessage && (
          <div className={`px-4 py-2 text-sm ${
            usage?.words_limit !== -1 && usage?.words_remaining === 0 ? 'bg-red-50 text-red-800 border-red-200' :
            usage && usage.usage_percentage >= 90 ? 'bg-orange-50 text-orange-800 border-orange-200' :
            'bg-yellow-50 text-yellow-800 border-yellow-200'
          } border-t`}>
            <div className="flex justify-between items-center">
              <span>{warningMessage}</span>
              {shouldPromptUpgrade && upgradeRecommendation && (
                <Link
                  to="/billing"
                  className="ml-4 font-medium underline hover:no-underline"
                >
                  Upgrade to {formatPlanName(upgradeRecommendation.plan_type)}
                </Link>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Upgrade Prompt Modal */}
      {showUpgradePrompt && upgradeRecommendation && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Upgrade Your Plan
            </h3>
            <p className="text-gray-600 mb-4">
              You're approaching your usage limit. Upgrade to {formatPlanName(upgradeRecommendation.plan_type)}
              for {upgradeRecommendation.word_limit.toLocaleString()} characters per month.
            </p>
            <div className="flex space-x-3">
              <Link
                to="/billing"
                className="flex-1 bg-blue-600 hover:bg-blue-700 text-white text-center py-2 px-4 rounded-md font-medium"
              >
                Upgrade Now
              </Link>
              <button
                onClick={() => setShowUpgradePrompt(false)}
                className="flex-1 bg-gray-200 hover:bg-gray-300 text-gray-800 py-2 px-4 rounded-md font-medium"
              >
                Later
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Click Outside Handler */}
      {(showUserMenu || showMobileMenu) && (
        <div
          className="fixed inset-0 z-[30]"
          onClick={() => {
            setShowUserMenu(false);
            setShowMobileMenu(false);
          }}
        />
      )}
    </header>
  );
}