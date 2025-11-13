import React, { useState, useEffect } from 'react';
import { useOrganization } from '../../contexts/OrganizationContext';
import apiClient from '../../services/apiClient';
import { Clock, Settings, Users as UsersIcon, FileText } from 'lucide-react';

interface AuditLogEntry {
  id: string;
  action: string;
  userEmail: string;
  resourceType: string;
  resourceName: string;
  createdAt: string;
}

const actionLabels: Record<string, string> = {
  'org.created': 'Organization created',
  'org.updated': 'Organization updated',
  'member.invited': 'Member invited',
  'member.joined': 'Member joined',
  'member.role_changed': 'Member role changed',
  'member.removed': 'Member removed',
  'project.created': 'Project created',
  'project.updated': 'Project updated',
  'project.deleted': 'Project deleted',
};

const actionIcons: Record<string, React.ReactNode> = {
  'org.created': <Settings className="h-4 w-4" />,
  'org.updated': <Settings className="h-4 w-4" />,
  'member.invited': <UsersIcon className="h-4 w-4" />,
  'member.joined': <UsersIcon className="h-4 w-4" />,
  'member.role_changed': <UsersIcon className="h-4 w-4" />,
  'member.removed': <UsersIcon className="h-4 w-4" />,
  'project.created': <FileText className="h-4 w-4" />,
  'project.updated': <FileText className="h-4 w-4" />,
  'project.deleted': <FileText className="h-4 w-4" />,
};

const OrganizationActivityPage: React.FC = () => {
  const { currentOrganization } = useOrganization();
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (currentOrganization) {
      fetchActivityLogs();
    }
  }, [currentOrganization]);

  const fetchActivityLogs = async () => {
    if (!currentOrganization) return;

    try {
      setIsLoading(true);
      const response = await apiClient.get(
        `/api/v1/organizations/${currentOrganization.id}/audit-log`,
        {
          params: { limit: 50 },
        }
      );
      setLogs(response.data || []);
    } catch (err) {
      setError('Failed to load activity logs');
    } finally {
      setIsLoading(false);
    }
  };

  if (!currentOrganization) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading organization...</div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white mb-2">Activity Log</h1>
        <p className="text-gray-400">Recent activity in your organization</p>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-400">
          {error}
        </div>
      )}

      <div className="bg-gray-800 rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-700">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Clock className="h-5 w-5" />
            Recent Activity
          </h2>
        </div>

        {isLoading ? (
          <div className="p-8 text-center text-gray-400">Loading activity...</div>
        ) : logs.length === 0 ? (
          <div className="p-8 text-center text-gray-400">No activity yet</div>
        ) : (
          <div className="divide-y divide-gray-700">
            {logs.map((log) => (
              <div key={log.id} className="px-6 py-4 flex items-start gap-3">
                <div className="mt-1 text-gray-400">
                  {actionIcons[log.action] || <Clock className="h-4 w-4" />}
                </div>
                <div className="flex-1">
                  <div className="text-white">
                    <span className="font-medium">{log.userEmail}</span>{' '}
                    <span className="text-gray-400">
                      {actionLabels[log.action] || log.action}
                    </span>
                    {log.resourceName && (
                      <span className="text-gray-400">
                        {' '}· <span className="text-white">{log.resourceName}</span>
                      </span>
                    )}
                  </div>
                  <div className="text-sm text-gray-500 mt-1">
                    {new Date(log.createdAt).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default OrganizationActivityPage;
