import React, { useState, useRef, useEffect } from 'react';
import { useOrganization } from '../../contexts/OrganizationContext';
import { ChevronDown, Check, Plus, Settings } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import CreateOrganizationModal from './CreateOrganizationModal';

const OrganizationSwitcher: React.FC = () => {
  const { currentOrganization, organizations, switchOrganization, isLoading, refreshOrganizations } = useOrganization();
  const [isOpen, setIsOpen] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 px-3 py-2 text-sm text-gray-400">
        <div className="h-6 w-6 rounded bg-gray-700 animate-pulse"></div>
        <div className="h-4 w-32 rounded bg-gray-700 animate-pulse"></div>
      </div>
    );
  }

  const handleCreateSuccess = async (organization: { id: string }) => {
    await refreshOrganizations();
    switchOrganization(organization.id);
  };

  // Show button to create first organization if none exist
  if (!currentOrganization && organizations.length === 0) {
    return (
      <>
        <CreateOrganizationModal
          isOpen={showCreateModal}
          onClose={() => setShowCreateModal(false)}
          onSuccess={handleCreateSuccess}
        />
        <button
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 hover:text-white hover:bg-gray-800 rounded-lg transition-colors border border-gray-700 border-dashed"
        >
          <Plus className="h-4 w-4" />
          <span>Create Organization</span>
        </button>
      </>
    );
  }

  if (!currentOrganization) {
    return null;
  }

  return (
    <>
      <CreateOrganizationModal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        onSuccess={handleCreateSuccess}
      />

      <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 w-full px-3 py-2 text-sm font-medium text-gray-200 hover:bg-gray-800 rounded-lg transition-colors"
      >
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <div className="flex-shrink-0 h-6 w-6 rounded bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-xs font-bold">
            {currentOrganization.name.charAt(0).toUpperCase()}
          </div>
          <span className="truncate">{currentOrganization.name}</span>
        </div>
        <ChevronDown
          className={`h-4 w-4 flex-shrink-0 text-gray-400 transition-transform ${
            isOpen ? 'transform rotate-180' : ''
          }`}
        />
      </button>

      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-1 bg-gray-800 border border-gray-700 rounded-lg shadow-lg overflow-hidden z-50">
          <div className="py-1">
            {organizations.map((org) => (
              <button
                key={org.id}
                onClick={() => {
                  switchOrganization(org.id);
                  setIsOpen(false);
                }}
                className="flex items-center gap-2 w-full px-3 py-2 text-sm text-gray-200 hover:bg-gray-700 transition-colors"
              >
                <div className="flex-shrink-0 h-6 w-6 rounded bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-xs font-bold">
                  {org.name.charAt(0).toUpperCase()}
                </div>
                <span className="flex-1 text-left truncate">{org.name}</span>
                {currentOrganization.id === org.id && (
                  <Check className="h-4 w-4 text-blue-500 flex-shrink-0" />
                )}
              </button>
            ))}
          </div>

          <div className="border-t border-gray-700">
            <button
              onClick={() => {
                setIsOpen(false);
                setShowCreateModal(true);
              }}
              className="flex items-center gap-2 w-full px-3 py-2 text-sm text-blue-400 hover:bg-gray-700 transition-colors"
            >
              <Plus className="h-4 w-4" />
              <span>Create Organization</span>
            </button>
            <button
              onClick={() => {
                setIsOpen(false);
                navigate('/organizations/settings');
              }}
              className="flex items-center gap-2 w-full px-3 py-2 text-sm text-gray-400 hover:bg-gray-700 transition-colors"
            >
              <Settings className="h-4 w-4" />
              <span>Organization Settings</span>
            </button>
          </div>
        </div>
      )}
    </div>
    </>
  );
};

export default OrganizationSwitcher;
