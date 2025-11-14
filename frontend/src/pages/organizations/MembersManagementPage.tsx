import React, { useState, useEffect } from 'react';
import { useOrganization } from '../../contexts/OrganizationContext';
import apiClient from '../../services/apiClient';
import { Users, Mail, Trash2, UserPlus, Shield, Edit, PenLine } from 'lucide-react';
import { AlertModal } from '../../components/AlertModal';
import { ConfirmationModal } from '../../components/ConfirmationModal';

interface OrganizationMember {
  id: string;
  userId: string;
  userEmail: string;
  userName: string;
  role: 'owner' | 'editor' | 'writer';
  joinedAt: string;
}

interface Invitation {
  id: string;
  email: string;
  role: 'owner' | 'editor' | 'writer';
  status: 'pending' | 'accepted' | 'revoked' | 'expired';
  invitedAt: string;
  expiresAt: string;
}

const roleIcons = {
  owner: <Shield className="h-4 w-4" />,
  editor: <Edit className="h-4 w-4" />,
  writer: <PenLine className="h-4 w-4" />,
};

const roleLabels = {
  owner: 'Owner',
  editor: 'Editor',
  writer: 'Writer',
};

const roleDescriptions = {
  owner: 'Full control over organization, billing, and members',
  editor: 'Can manage all projects and content',
  writer: 'Can write content for assigned projects',
};

const MembersManagementPage: React.FC = () => {
  const { currentOrganization, currentMembership } = useOrganization();
  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Alert modal state
  const [alertMessage, setAlertMessage] = useState<string | null>(null);

  // Confirmation modal states
  const [showRevokeConfirm, setShowRevokeConfirm] = useState(false);
  const [invitationToRevoke, setInvitationToRevoke] = useState<string | null>(null);
  const [showRemoveConfirm, setShowRemoveConfirm] = useState(false);
  const [memberToRemove, setMemberToRemove] = useState<string | null>(null);

  // Invite modal state
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'owner' | 'editor' | 'writer'>('writer');
  const [isInviting, setIsInviting] = useState(false);
  const [inviteError, setInviteError] = useState<string | null>(null);

  useEffect(() => {
    if (currentOrganization) {
      fetchMembers();
      fetchInvitations();
    }
  }, [currentOrganization]);

  const fetchMembers = async () => {
    if (!currentOrganization) return;

    try {
      setIsLoading(true);
      const response = await apiClient.get(
        `/api/v1/organizations/${currentOrganization.id}/members`
      );
      setMembers(response.data.members || []);
    } catch (err) {
      const error = err as any;
      setError(error.response?.data?.detail?.message || 'Failed to load members');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchInvitations = async () => {
    if (!currentOrganization) return;

    try {
      const response = await apiClient.get(
        `/api/v1/organizations/${currentOrganization.id}/invitations`,
        { params: { status: 'pending' } }
      );
      setInvitations(response.data || []);
    } catch (err) {
      console.error('Failed to load invitations:', err);
    }
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentOrganization) return;

    setIsInviting(true);
    setInviteError(null);

    try {
      await apiClient.post(
        `/api/v1/organizations/${currentOrganization.id}/invite`,
        {
          email: inviteEmail.trim(),
          role: inviteRole,
        }
      );

      setShowInviteModal(false);
      setInviteEmail('');
      setInviteRole('writer');
      fetchInvitations();
    } catch (err) {
      const error = err as any;
      setInviteError(error.response?.data?.detail?.message || 'Failed to send invitation');
    } finally {
      setIsInviting(false);
    }
  };

  const handleRevokeInvitation = async (invitationId: string) => {
    if (!currentOrganization) return;

    setInvitationToRevoke(invitationId);
    setShowRevokeConfirm(true);
  };

  const handleConfirmedRevoke = async () => {
    if (!invitationToRevoke) return;

    setShowRevokeConfirm(false);

    try {
      await apiClient.delete(`/api/v1/organizations/invitations/${invitationToRevoke}`);
      fetchInvitations();
    } catch (err) {
      const error = err as any;
      setAlertMessage(error.response?.data?.detail?.message || 'Failed to revoke invitation');
    } finally {
      setInvitationToRevoke(null);
    }
  };

  const handleRemoveMember = async (memberId: string) => {
    if (!currentOrganization) return;

    setMemberToRemove(memberId);
    setShowRemoveConfirm(true);
  };

  const handleConfirmedRemove = async () => {
    if (!memberToRemove || !currentOrganization) return;

    setShowRemoveConfirm(false);

    try {
      await apiClient.delete(
        `/api/v1/organizations/${currentOrganization.id}/members/${memberToRemove}`
      );
      fetchMembers();
    } catch (err) {
      const error = err as any;
      setAlertMessage(error.response?.data?.detail?.message || 'Failed to remove member');
    } finally {
      setMemberToRemove(null);
    }
  };

  const handleUpdateRole = async (memberId: string, newRole: string) => {
    if (!currentOrganization) return;

    try {
      await apiClient.patch(
        `/api/v1/organizations/${currentOrganization.id}/members/${memberId}`,
        { role: newRole }
      );
      fetchMembers();
    } catch (err) {
      const error = err as any;
      setAlertMessage(error.response?.data?.detail?.message || 'Failed to update role');
    }
  };

  if (!currentOrganization) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading organization...</div>
      </div>
    );
  }

  const isOwner = currentMembership?.role === 'owner';

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white mb-2">Team Members</h1>
          <p className="text-gray-400">Manage your organization team</p>
        </div>
        {isOwner && (
          <button
            onClick={() => setShowInviteModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
          >
            <UserPlus className="h-4 w-4" />
            <span>Invite Member</span>
          </button>
        )}
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-400">
          {error}
        </div>
      )}

      {/* Members List */}
      <div className="bg-gray-800 rounded-lg overflow-hidden mb-6">
        <div className="px-6 py-4 border-b border-gray-700">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Users className="h-5 w-5" />
            Members ({members.length})
          </h2>
        </div>

        {isLoading ? (
          <div className="p-8 text-center text-gray-400">Loading members...</div>
        ) : members.length === 0 ? (
          <div className="p-8 text-center text-gray-400">No members yet</div>
        ) : (
          <div className="divide-y divide-gray-700">
            {members.map((member) => (
              <div key={member.id} className="px-6 py-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white font-bold">
                    {member.userName.charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <div className="text-white font-medium">{member.userName}</div>
                    <div className="text-sm text-gray-400">{member.userEmail}</div>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  {isOwner ? (
                    <select
                      value={member.role}
                      onChange={(e) => handleUpdateRole(member.userId, e.target.value)}
                      disabled={member.userId === currentMembership?.userId}
                      className="px-3 py-1 bg-gray-900 border border-gray-700 rounded text-sm text-gray-300 disabled:opacity-50"
                    >
                      <option value="owner">Owner</option>
                      <option value="editor">Editor</option>
                      <option value="writer">Writer</option>
                    </select>
                  ) : (
                    <div className="flex items-center gap-2 px-3 py-1 bg-gray-900 rounded text-sm text-gray-300">
                      {roleIcons[member.role]}
                      <span>{roleLabels[member.role]}</span>
                    </div>
                  )}

                  {isOwner && member.userId !== currentMembership?.userId && (
                    <button
                      onClick={() => handleRemoveMember(member.userId)}
                      className="p-2 text-gray-400 hover:text-red-400 transition-colors"
                      title="Remove member"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Pending Invitations */}
      {invitations.length > 0 && (
        <div className="bg-gray-800 rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-700">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Mail className="h-5 w-5" />
              Pending Invitations ({invitations.length})
            </h2>
          </div>

          <div className="divide-y divide-gray-700">
            {invitations.map((invitation) => (
              <div key={invitation.id} className="px-6 py-4 flex items-center justify-between">
                <div>
                  <div className="text-white font-medium">{invitation.email}</div>
                  <div className="text-sm text-gray-400">
                    Invited {new Date(invitation.invitedAt).toLocaleDateString()}
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2 px-3 py-1 bg-gray-900 rounded text-sm text-gray-300">
                    {roleIcons[invitation.role]}
                    <span>{roleLabels[invitation.role]}</span>
                  </div>

                  {isOwner && (
                    <button
                      onClick={() => handleRevokeInvitation(invitation.id)}
                      className="p-2 text-gray-400 hover:text-red-400 transition-colors"
                      title="Revoke invitation"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Invite Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-gray-800 rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-xl font-bold text-white mb-4">Invite Team Member</h3>

            <form onSubmit={handleInvite} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Email Address
                </label>
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className="w-full px-4 py-2 bg-gray-900 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="colleague@example.com"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Role
                </label>
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value as any)}
                  className="w-full px-4 py-2 bg-gray-900 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="writer">Writer</option>
                  <option value="editor">Editor</option>
                  <option value="owner">Owner</option>
                </select>
                <p className="text-sm text-gray-400 mt-1">
                  {roleDescriptions[inviteRole]}
                </p>
              </div>

              {inviteError && (
                <div className="p-3 bg-red-900/20 border border-red-500/50 rounded-lg text-red-400 text-sm">
                  {inviteError}
                </div>
              )}

              <div className="flex gap-3 justify-end">
                <button
                  type="button"
                  onClick={() => {
                    setShowInviteModal(false);
                    setInviteError(null);
                    setInviteEmail('');
                  }}
                  className="px-4 py-2 text-gray-300 hover:text-white transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isInviting}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-400 text-white rounded-lg font-medium transition-colors"
                >
                  {isInviting ? 'Sending...' : 'Send Invitation'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Alert Modal */}
      <AlertModal
        isOpen={!!alertMessage}
        onClose={() => setAlertMessage(null)}
        message={alertMessage || ''}
        variant="error"
      />

      {/* Revoke Invitation Confirmation */}
      <ConfirmationModal
        isOpen={showRevokeConfirm}
        onClose={() => {
          setShowRevokeConfirm(false);
          setInvitationToRevoke(null);
        }}
        onConfirm={handleConfirmedRevoke}
        title="Revoke Invitation?"
        message="Are you sure you want to revoke this invitation?"
        variant="warning"
        confirmLabel="Revoke"
        cancelLabel="Cancel"
      />

      {/* Remove Member Confirmation */}
      <ConfirmationModal
        isOpen={showRemoveConfirm}
        onClose={() => {
          setShowRemoveConfirm(false);
          setMemberToRemove(null);
        }}
        onConfirm={handleConfirmedRemove}
        title="Remove Member?"
        message="Are you sure you want to remove this member from the organization?"
        variant="danger"
        confirmLabel="Remove"
        cancelLabel="Cancel"
      />
    </div>
  );
};

export default MembersManagementPage;
