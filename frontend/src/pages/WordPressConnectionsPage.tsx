/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

/**
 * WordPress Connections Page
 * Manage WordPress site connections for direct publishing
 */

import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import {
  ExternalLink,
  Plus,
  Trash2,
  CheckCircle,
  XCircle,
  AlertCircle,
  Loader2,
  RefreshCw,
  Globe
} from 'lucide-react';
import toast from 'react-hot-toast';
import ConnectWordPressModal from '../components/wordpress/ConnectWordPressModal';
import { wordpressService, WordPressConnection } from '../services/wordpressService';
import { ConfirmationModal } from '../components/ConfirmationModal';

export default function WordPressConnectionsPage() {
  const [loading, setLoading] = useState(true);
  const [connections, setConnections] = useState<WordPressConnection[]>([]);
  const [connectModalOpen, setConnectModalOpen] = useState(false);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [connectionToDelete, setConnectionToDelete] = useState<{ id: string; name: string } | null>(null);

  useEffect(() => {
    document.title = 'WordPress Connections - Serelo';
    loadConnections();
  }, []);

  const loadConnections = async () => {
    try {
      setLoading(true);
      const data = await wordpressService.listConnections();
      setConnections(data);
    } catch (error) {
      console.error('Error loading WordPress connections:', error);
      toast.error('Failed to load WordPress connections');
    } finally {
      setLoading(false);
    }
  };

  const handleTestConnection = async (connectionId: string) => {
    setTestingId(connectionId);

    try {
      const response = await wordpressService.testConnection(connectionId);

      if (response.status === 'connected') {
        toast.success('Connection successful! WordPress is working correctly.');
      } else {
        toast.error(response.message || 'Failed to connect to WordPress');
      }

      // Reload connections to show updated status
      await loadConnections();
    } catch (error) {
      console.error('Error testing connection:', error);
      toast.error('Failed to test WordPress connection');
    } finally {
      setTestingId(null);
    }
  };

  const handleDeleteConnection = async (connectionId: string, siteName: string) => {
    setConnectionToDelete({ id: connectionId, name: siteName });
    setShowDeleteConfirm(true);
  };

  const handleConfirmedDelete = async () => {
    if (!connectionToDelete) return;

    setShowDeleteConfirm(false);
    setDeletingId(connectionToDelete.id);

    try {
      await wordpressService.deleteConnection(connectionToDelete.id);
      toast.success('WordPress connection deleted successfully');
      await loadConnections();
    } catch (error) {
      console.error('Error deleting connection:', error);
      toast.error('Failed to delete WordPress connection');
    } finally {
      setDeletingId(null);
      setConnectionToDelete(null);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'connected':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300">
            <CheckCircle className="w-3 h-3" />
            Connected
          </span>
        );
      case 'error':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300">
            <XCircle className="w-3 h-3" />
            Error
          </span>
        );
      case 'testing':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
            <Loader2 className="w-3 h-3 animate-spin" />
            Testing
          </span>
        );
      case 'disconnected':
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-neutral-100 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-300">
            <AlertCircle className="w-3 h-3" />
            Disconnected
          </span>
        );
    }
  };

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-3xl font-bold text-neutral-900 dark:text-neutral-100">
              WordPress Connections
            </h1>
            <p className="text-neutral-600 dark:text-neutral-400 mt-1">
              Connect your WordPress sites to publish content directly from Serelo
            </p>
          </div>
          <button
            data-testid="wordpress-connections-add-button"
            onClick={() => setConnectModalOpen(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Connection
          </button>
        </div>

        {/* Loading State */}
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : connections.length === 0 ? (
          /* Empty State */
          <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 p-12 text-center">
            <Globe className="w-16 h-16 text-neutral-400 dark:text-neutral-600 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
              No WordPress Connections
            </h3>
            <p className="text-neutral-600 dark:text-neutral-400 mb-6 max-w-md mx-auto">
              Connect your WordPress site to start publishing content directly from Serelo.
              You can connect multiple WordPress sites for different publishing needs.
            </p>
            <button
              data-testid="wordpress-connections-empty-add-button"
              onClick={() => setConnectModalOpen(true)}
              className="inline-flex items-center gap-2 px-6 py-3 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors"
            >
              <Plus className="w-4 h-4" />
              Connect Your First Site
            </button>
          </div>
        ) : (
          /* Connections List */
          <div className="space-y-4">
            {connections.map((connection) => (
              <div
                key={connection.id}
                data-testid={`wordpress-connection-card-${connection.id}`}
                className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    {/* Connection Header */}
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="text-lg font-semibold text-neutral-900 dark:text-neutral-100">
                        {connection.site_name || 'WordPress Site'}
                      </h3>
                      {getStatusBadge(connection.status)}
                    </div>

                    {/* Site URL */}
                    <a
                      href={connection.site_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-sm text-primary hover:underline mb-2"
                    >
                      {connection.site_url}
                      <ExternalLink className="w-3 h-3" />
                    </a>

                    {/* Connection Details */}
                    <div className="flex flex-wrap items-center gap-4 text-sm text-neutral-600 dark:text-neutral-400 mt-3">
                      <span>Username: {connection.username}</span>
                      {connection.wp_version && (
                        <span>WordPress {connection.wp_version}</span>
                      )}
                      {connection.created_at && (
                        <span>
                          Added {new Date(connection.created_at).toLocaleDateString()}
                        </span>
                      )}
                    </div>

                    {/* Error Message */}
                    {connection.status === 'error' && (
                      <div className="flex items-start gap-2 mt-3 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded">
                        <AlertCircle className="w-4 h-4 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
                        <p className="text-sm text-red-800 dark:text-red-200">
                          Connection error. Please test or reconnect.
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-2 ml-4">
                    <button
                      data-testid={`wordpress-connection-test-${connection.id}`}
                      onClick={() => handleTestConnection(connection.id)}
                      disabled={testingId === connection.id || deletingId === connection.id}
                      className="inline-flex items-center gap-2 px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg text-sm font-medium text-neutral-700 dark:text-neutral-300 hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                      title="Test Connection"
                    >
                      {testingId === connection.id ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Testing...
                        </>
                      ) : (
                        <>
                          <RefreshCw className="w-4 h-4" />
                          Test
                        </>
                      )}
                    </button>
                    <button
                      data-testid={`wordpress-connection-delete-${connection.id}`}
                      onClick={() => handleDeleteConnection(connection.id, connection.site_name || connection.site_url)}
                      disabled={testingId === connection.id || deletingId === connection.id}
                      className="inline-flex items-center gap-2 px-3 py-2 border border-red-300 dark:border-red-600 rounded-lg text-sm font-medium text-red-700 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                      title="Delete Connection"
                    >
                      {deletingId === connection.id ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Deleting...
                        </>
                      ) : (
                        <>
                          <Trash2 className="w-4 h-4" />
                          Delete
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Info Card */}
        <div className="mt-8 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-800 dark:text-blue-200">
              <p className="font-medium mb-1">About WordPress Application Passwords</p>
              <p>
                To connect your WordPress site, you'll need to generate an Application Password
                from your WordPress admin dashboard. This provides secure, revocable access
                without sharing your main password. Application Passwords are available in
                WordPress 5.6 and later.
              </p>
              <a
                href="https://make.wordpress.org/core/2020/11/05/application-passwords-integration-guide/"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-blue-600 dark:text-blue-400 hover:underline mt-2 font-medium"
              >
                Learn more about Application Passwords
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        </div>
      </div>

      {/* Connect Modal */}
      <ConnectWordPressModal
        isOpen={connectModalOpen}
        onClose={() => setConnectModalOpen(false)}
        onSuccess={loadConnections}
      />

      {/* Delete Confirmation Modal */}
      <ConfirmationModal
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setConnectionToDelete(null);
        }}
        onConfirm={handleConfirmedDelete}
        title="Delete Connection?"
        message={
          connectionToDelete
            ? `Are you sure you want to delete the connection to "${connectionToDelete.name}"?`
            : ''
        }
        variant="danger"
        confirmLabel="Delete"
        cancelLabel="Cancel"
      />
    </Layout>
  );
}
