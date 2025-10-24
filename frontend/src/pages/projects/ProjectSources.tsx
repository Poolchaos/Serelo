/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState } from 'react';
import { useOutletContext, useParams } from 'react-router-dom';
import { SourcesList } from '../../components/sources/SourcesList';
import { ProjectContextType } from './ProjectLayout';

/**
 * ProjectSources Component
 *
 * Dedicated page for managing project source files.
 * Route: /projects/:id/sources
 */
export function ProjectSources() {
  const { projectId } = useParams<{ projectId: string }>();
  const { sources, setSources } = useOutletContext<ProjectContextType>();
  const [uploading, setUploading] = useState(false);
  const [selectedSources, setSelectedSources] = useState<string[]>([]);

  if (!projectId) return null;

  return (
    <div className="max-w-5xl mx-auto">
      <SourcesList
        projectId={projectId}
        sources={sources}
        selectedSources={selectedSources}
        onSourcesChange={setSources}
        onSelectionChange={setSelectedSources}
        uploading={uploading}
        setUploading={setUploading}
      />
    </div>
  );
}
