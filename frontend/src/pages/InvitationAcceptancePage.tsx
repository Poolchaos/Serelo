import React, { useState } from 'react';
import { X, Mail, CheckCircle, AlertCircle, Loader2, Building2 } from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import apiClient from '../services/apiClient';

const InvitationAcceptancePage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get('token');

  const [isAccepting, setIsAccepting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [orgName, setOrgName] = useState<string>('');

  React.useEffect(() => {
    if (!token) {
      setError('Invalid invitation link - missing token');
    }
  }, [token]);

  const handleAccept = async () => {
    if (!token) return;

    setIsAccepting(true);
    setError(null);

    try {
      const response = await apiClient.post('/api/v1/invitations/accept', {
        token: token,
      });

      setOrgName(response.data.organization_name || 'the organization');
      setSuccess(true);

      // Redirect to dashboard after 2 seconds
      setTimeout(() => {
        navigate('/dashboard');
      }, 2000);
    } catch (err) {
      console.error('Failed to accept invitation:', err);
      const error = err as { response?: { data?: { detail?: string; message?: string } } };
      setError(
        error.response?.data?.detail ||
          error.response?.data?.message ||
          'Failed to accept invitation'
      );
    } finally {
      setIsAccepting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-lg shadow-xl p-8">
          {/* Logo/Header */}
          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-purple-500/10 rounded-full flex items-center justify-center mx-auto mb-4">
              <Mail className="h-8 w-8 text-purple-400" />
            </div>
            <h1 className="text-2xl font-bold text-white mb-2">
              Organization Invitation
            </h1>
            <p className="text-gray-400">
              You've been invited to join a team workspace
            </p>
          </div>

          {/* Success State */}
          {success && (
            <div className="space-y-4">
              <div className="flex items-start gap-3 p-4 bg-green-500/10 border border-green-500/20 rounded-lg">
                <CheckCircle className="h-5 w-5 text-green-400 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <h4 className="text-sm font-medium text-green-400">
                    Invitation Accepted!
                  </h4>
                  <p className="text-sm text-green-300 mt-1">
                    You've successfully joined {orgName}. Redirecting to dashboard...
                  </p>
                </div>
              </div>

              <div className="flex justify-center">
                <Loader2 className="h-6 w-6 text-purple-400 animate-spin" />
              </div>
            </div>
          )}

          {/* Error State */}
          {error && !success && (
            <div className="space-y-4">
              <div className="flex items-start gap-3 p-4 bg-red-500/10 border border-red-500/20 rounded-lg">
                <AlertCircle className="h-5 w-5 text-red-400 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <h4 className="text-sm font-medium text-red-400">Error</h4>
                  <p className="text-sm text-red-300 mt-1">{error}</p>
                </div>
              </div>

              <button
                onClick={() => navigate('/dashboard')}
                className="w-full px-4 py-3 bg-gray-800 text-white rounded-lg hover:bg-gray-700 transition-colors font-medium border border-gray-700"
              >
                Go to Dashboard
              </button>
            </div>
          )}

          {/* Default State - Ready to Accept */}
          {!success && !error && token && (
            <div className="space-y-6">
              <div className="flex items-start gap-3 p-4 bg-purple-500/10 border border-purple-500/20 rounded-lg">
                <Building2 className="h-5 w-5 text-purple-400 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <h4 className="text-sm font-medium text-purple-400">
                    What happens next?
                  </h4>
                  <ul className="text-sm text-purple-300 mt-2 space-y-1 list-disc list-inside">
                    <li>Join the organization workspace</li>
                    <li>Collaborate with team members</li>
                    <li>Access shared projects and templates</li>
                    <li>Start creating content together</li>
                  </ul>
                </div>
              </div>

              <button
                onClick={handleAccept}
                className="w-full px-4 py-3 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                disabled={isAccepting}
              >
                {isAccepting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Accepting...
                  </>
                ) : (
                  <>
                    <CheckCircle className="h-4 w-4" />
                    Accept Invitation
                  </>
                )}
              </button>

              <button
                onClick={() => navigate('/dashboard')}
                className="w-full px-4 py-3 bg-gray-800 text-white rounded-lg hover:bg-gray-700 transition-colors font-medium border border-gray-700"
                disabled={isAccepting}
              >
                <X className="h-4 w-4 inline mr-2" />
                Decline
              </button>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="text-center mt-6 text-sm text-gray-400">
          <p>
            Having issues?{' '}
            <a href="/support" className="text-purple-400 hover:text-purple-300">
              Contact Support
            </a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default InvitationAcceptancePage;
