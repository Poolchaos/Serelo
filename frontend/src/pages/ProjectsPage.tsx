/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Projects List Page
 * Shows all user projects with complete CRUD operations
 */
import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { ProjectsList } from '../components/projects/ProjectsList';
import { projectService, Project } from '../services/projectService';
import { Banner } from '../components/common/Banner';
import { AccessibleButton } from '../components/AccessibleButton';
import { AlertModal } from '../components/AlertModal';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'ProjectsPage' });

export function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [alertMessage, setAlertMessage] = useState<string | null>(null);

  useEffect(() => {
    document.title = 'Projects - Serelo';
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await projectService.getProjects();
      setProjects(data);
    } catch (err) {
      log.error('Error loading projects', { error: err });
      setError(err instanceof Error ? err.message : 'Failed to load projects');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateProject = async (data: { name: string; description: string }) => {
    const newProject = await projectService.createProject(data);
    setProjects([newProject, ...projects]);
  };

  const handleUpdateProject = async (
    id: string,
    data: { name?: string; description?: string }
  ) => {
    const updatedProject = await projectService.updateProject(id, data);
    setProjects(projects.map((p) => (p.id === id ? updatedProject : p)));
  };

  const handleDeleteProject = async (id: string) => {
    try {
      await projectService.deleteProject(id);
      setProjects(projects.filter((p) => p.id !== id));
    } catch (err) {
      log.error('Error deleting project', { error: err, projectId: id });
      setAlertMessage(err instanceof Error ? err.message : 'Failed to delete project');
    }
  };

  if (error) {
    return (
      <Layout>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <Banner
            variant="error"
            title="Error Loading Projects"
            message={error}
            actions={
              <AccessibleButton
                onClick={loadProjects}
                variant="danger"
                size="md"
              >
                Try Again
              </AccessibleButton>
            }
          />
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <ProjectsList
          projects={projects}
          isLoading={isLoading}
          onCreateProject={handleCreateProject}
          onUpdateProject={handleUpdateProject}
          onDeleteProject={handleDeleteProject}
        />
      </div>

      {/* Error Alert Modal */}
      <AlertModal
        isOpen={!!alertMessage}
        onClose={() => setAlertMessage(null)}
        message={alertMessage || ''}
        variant="error"
      />
    </Layout>
  );
}
