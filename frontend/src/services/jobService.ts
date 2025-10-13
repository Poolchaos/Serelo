import apiClient from './apiClient';

export interface Job {
  id: string;
  userId: string;
  projectId: string | null;
  jobType: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  celeryTaskId: string | null;
  progress: number;
  totalItems: number;
  completedItems: number;
  result: string | null;
  resultPostIds: string[];
  errorMessage: string | null;
  logs: string[];
  createdAt: string;
  updatedAt: string;
  completedAt: string | null;
}

/**
 * Job Service
 *
 * API client for job tracking and status endpoints
 */
class JobService {
  /**
   * Get a single job by ID
   */
  async getJob(jobId: string): Promise<Job> {
    const response = await apiClient.get<Job>(`/api/v1/jobs/${jobId}`);
    return response.data;
  }

  /**
   * Get jobs for a project, optionally filtered by status
   */
  async getJobs(projectId: string, status?: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED'): Promise<Job[]> {
    const params: Record<string, string> = {
      project_id: projectId,
    };

    if (status) {
      params.status = status;
    }

    const response = await apiClient.get<Job[]>('/api/v1/jobs/', { params });
    return response.data;
  }

  /**
   * Get active (PENDING or RUNNING) jobs for a project
   */
  async getActiveJobs(projectId: string): Promise<Job[]> {
    const [pendingJobs, runningJobs] = await Promise.all([
      this.getJobs(projectId, 'PENDING'),
      this.getJobs(projectId, 'RUNNING'),
    ]);

    return [...pendingJobs, ...runningJobs];
  }

  /**
   * Cancel a running or pending job
   */
  async cancelJob(jobId: string): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.post<{ success: boolean; message: string }>(`/api/v1/jobs/${jobId}/cancel`);
    return response.data;
  }
}

export const jobService = new JobService();
