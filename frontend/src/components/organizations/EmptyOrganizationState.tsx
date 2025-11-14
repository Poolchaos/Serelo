import React, { useState } from 'react';
import { Building2, Users, Sparkles } from 'lucide-react';
import CreateOrganizationModal from './CreateOrganizationModal';

interface EmptyOrganizationStateProps {
  onOrganizationCreated: (organization: { id: string }) => void;
}

const EmptyOrganizationState: React.FC<EmptyOrganizationStateProps> = ({
  onOrganizationCreated,
}) => {
  const [showCreateModal, setShowCreateModal] = useState(false);

  return (
    <>
      <CreateOrganizationModal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        onSuccess={onOrganizationCreated}
      />

      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="max-w-md w-full text-center">
          {/* Icon */}
          <div className="mx-auto w-24 h-24 bg-gradient-to-br from-blue-500/10 to-purple-500/10 rounded-2xl flex items-center justify-center mb-6 border border-blue-500/20">
            <Building2 className="h-12 w-12 text-blue-600" />
          </div>

          {/* Title */}
          <h2 className="text-3xl font-bold text-gray-900 mb-3">
            Welcome to Serelo!
          </h2>
          <p className="text-gray-600 mb-8 text-base">
            Get started by creating your first organization. Organizations help you manage teams,
            projects, and collaborate with others.
          </p>

          {/* Features */}
          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-8 text-left space-y-4 shadow-sm">
            <div className="flex items-start gap-4">
              <div className="mt-1 flex-shrink-0">
                <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center">
                  <Users className="h-5 w-5 text-blue-600" />
                </div>
              </div>
              <div>
                <h3 className="text-base font-semibold text-gray-900 mb-1">
                  Team Collaboration
                </h3>
                <p className="text-sm text-gray-600">
                  Invite team members and work together on projects
                </p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="mt-1 flex-shrink-0">
                <div className="w-10 h-10 rounded-lg bg-purple-50 flex items-center justify-center">
                  <Sparkles className="h-5 w-5 text-purple-600" />
                </div>
              </div>
              <div>
                <h3 className="text-base font-semibold text-gray-900 mb-1">
                  Organized Workspace
                </h3>
                <p className="text-sm text-gray-600">
                  Keep your projects and content organized in one place
                </p>
              </div>
            </div>
          </div>

          {/* CTA Button */}
          <button
            onClick={() => setShowCreateModal(true)}
            className="w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white font-semibold py-3.5 px-6 rounded-lg transition-all duration-200 shadow-lg hover:shadow-xl"
          >
            Create Your First Organization
          </button>

          <p className="text-sm text-gray-500 mt-4">
            You can create more organizations later
          </p>
        </div>
      </div>
    </>
  );
};

export default EmptyOrganizationState;
