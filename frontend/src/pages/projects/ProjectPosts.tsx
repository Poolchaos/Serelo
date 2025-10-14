import { useOutletContext, useParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { PostsList } from '../../components/posts/PostsList';
import { ProjectContextType } from './ProjectLayout';

/**
 * ProjectPosts Component
 *
 * Dedicated page for viewing and managing generated posts.
 * Route: /projects/:id/posts
 */
export function ProjectPosts() {
  const { projectId } = useParams<{ projectId: string }>();
  const { project, posts, setPosts } = useOutletContext<ProjectContextType>();

  const handleExportCSV = () => {
    if (posts.length === 0) {
      toast.error('No posts to export');
      return;
    }

    const headers = ['Title', 'Slug', 'Status', 'Word Count', 'Created Date', 'Meta Description', 'Keywords'];
    const rows = posts.map(post => [
      `"${(post.title || '').replace(/"/g, '""')}"`,
      `"${(post.slug || '').replace(/"/g, '""')}"`,
      post.status || 'draft',
      post.wordCount || 0,
      new Date(post.createdAt).toLocaleDateString(),
      `"${(post.metaDescription || '').replace(/"/g, '""')}"`,
      `"${(post.keywords || []).join(', ').replace(/"/g, '""')}"`
    ]);

    const csvContent = [headers.join(','), ...rows.map(row => row.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${project.name.replace(/[^a-z0-9]/gi, '_')}_posts_metadata.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success('CSV exported successfully!');
  };

  const handleExportZIP = async (format: 'markdown' | 'html' = 'markdown') => {
    if (!projectId || posts.length === 0) {
      toast.error('No posts to export');
      return;
    }

    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        toast.error('Please log in to export');
        return;
      }

      toast.loading('Preparing ZIP export...', { id: 'zip-export' });

      const response = await fetch(
        `http://localhost:8000/api/v1/posts/projects/${projectId}/export?format=${format}`,
        {
          method: 'GET',
          headers: { 'Authorization': `Bearer ${token}` },
        }
      );

      if (!response.ok) throw new Error('Export failed');

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${project.name.replace(/[^a-z0-9]/gi, '_')}_posts.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      toast.success('ZIP exported successfully!', { id: 'zip-export' });
    } catch (error) {
      console.error('ZIP export error:', error);
      toast.error('Failed to export ZIP', { id: 'zip-export' });
    }
  };

  return (
    <div className="max-w-5xl mx-auto">
      <PostsList
        posts={posts}
        onPostsChange={setPosts}
        onExportCSV={handleExportCSV}
        onExportZIP={handleExportZIP}
      />
    </div>
  );
}
