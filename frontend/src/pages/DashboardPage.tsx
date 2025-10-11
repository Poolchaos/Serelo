import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { authService } from '../services/authService';
import { projectService, Project } from '../services/projectService';
import { CreateProjectModal } from '../components/CreateProjectModal';

export function DashboardPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Load projects on mount
  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await projectService.getProjects();
      setProjects(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load projects');
      console.error('[Dashboard] Error loading projects:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (data: { name: string; description: string }) => {
    const newProject = await projectService.createProject(data);
    setProjects([...projects, newProject]);
  };

  const handleDeleteProject = async (id: string) => {
    if (!confirm('Are you sure you want to delete this project?')) {
      return;
    }

    try {
      await projectService.deleteProject(id);
      setProjects(projects.filter(p => p.id !== id));
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete project');
    }
  };

  const handleLogout = async () => {
    try {
      await authService.logout();
      navigate('/login');
    } catch (error) {
      console.error('Logout failed:', error);
      // Force logout even if API call fails - clear localStorage directly
      localStorage.removeItem('access_token');
      navigate('/login');
    }
  };

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Navigation Bar */}
      <nav className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <h1 className="text-xl font-bold text-gray-900">Artemis Innovations</h1>
            </div>
            <div className="flex items-center">
              <button
                onClick={handleLogout}
                className="btn btn-secondary"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0">
          {/* Welcome Card */}
          <div className="card mb-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              Welcome to Artemis Innovations! 🚀
            </h2>
            <p className="text-gray-600">
              You are successfully authenticated with HttpOnly cookies and CSRF protection.
            </p>
          </div>

          {/* Projects Section */}
          <div className="card">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xl font-bold text-gray-900">Your Projects</h3>
              <button
                onClick={() => setIsModalOpen(true)}
                className="btn btn-primary"
              >
                + Create Project
              </button>
            </div>

            {error && (
              <div className="error-text mb-4">
                {error}
              </div>
            )}

            {loading ? (
              <div className="text-center py-8">
                <p className="text-gray-600">Loading projects...</p>
              </div>
            ) : projects.length === 0 ? (
              <div className="bg-gray-50 rounded-lg p-6 text-center">
                <p className="text-gray-600 mb-4">No projects yet. Get started by creating your first project!</p>
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {projects.map((project) => (
                  <div key={project.id} className="card hover:shadow-lg transition-shadow">
                    <h4 className="font-bold text-lg text-gray-900 mb-2">{project.name}</h4>
                    <p className="text-gray-600 text-sm mb-4 line-clamp-2">
                      {project.description || 'No description'}
                    </p>
                    <div className="flex gap-2">
                      <button
                        onClick={() => navigate(`/projects/${project.id}`)}
                        className="btn btn-secondary flex-1 text-sm"
                      >
                        View
                      </button>
                      <button
                        onClick={() => handleDeleteProject(project.id)}
                        className="btn btn-danger text-sm"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Create Project Modal */}
          <CreateProjectModal
            isOpen={isModalOpen}
            onClose={() => setIsModalOpen(false)}
            onSubmit={handleCreateProject}
          />

          {/* Security Info */}
          <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <span className="text-2xl">🔒</span>
              </div>
              <div className="ml-3">
                <h4 className="text-sm font-medium text-blue-800">
                  Security Features Active
                </h4>
                <ul className="mt-2 text-sm text-blue-700 list-disc list-inside">
                  <li>HttpOnly cookies for refresh tokens</li>
                  <li>CSRF protection on all state-changing requests</li>
                  <li>Automatic token refresh every 14 minutes</li>
                  <li>Rate limiting on API endpoints</li>
                  <li>Security headers enabled</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
